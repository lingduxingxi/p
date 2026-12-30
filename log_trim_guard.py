# -*- coding: UTF-8 -*-
"""异步日志体积守护（8MB 触发，删除最前面的 1~188 行）。

覆盖三类日志：
  1. pid_err_<type>_crash_*.log                    -> monitor.py
  2. <type>_YYYYMMDD_HHMMSS_output_log.txt         -> 各主程序 stdout Logger / AI_all_auto.py
  3. <type>_<port>_log_YYYYMMDD_HH0000.txt         -> run_port_exe.LogManager

设计要点：
  - 阈值 LOG_MAX_BYTES = 8MB；每次触发只删前 LOG_TRIM_HEAD_LINES = 188 行。
  - 真正的「读文件 + 重写」由独立 daemon 线程完成，主程序写日志只做 Event.set()，不干活。
  - 二进制读写，绕开 utf-8 / gbk 编码异常；先写 .trim_tmp 再 os.replace 原子替换，
    避免裁剪中途崩溃或进程被杀留下半截日志。
  - 裁剪瞬间需要短暂持有写锁（关闭追加句柄 -> 原子替换 -> 重新打开），
    这是 Windows 文件共享限制所必需的；8MB 文件该过程通常仅几十毫秒。
"""

import datetime
import os
import sys
import threading
import time
from threading import Event, RLock

LOG_MAX_BYTES = 8 * 1024 * 1024   # 8MB，达到即触发裁剪
LOG_TRIM_HEAD_LINES = 188         # 每次删除第 1~188 行
GUARD_INTERVAL = 1.0              # 守护线程兜底轮询间隔（秒）


def trim_head_batches(path, batch_lines=LOG_TRIM_HEAD_LINES, max_bytes=LOG_MAX_BYTES,
                      max_batches=200, retries=3):
    """超过 max_bytes 时按「每批 batch_lines 行」连续丢弃头部，一次读一次原子写。

    比起每批都重写整个 8MB 文件，这样 I/O 和持锁时间都降低几十倍；
    删除的行数始终是 batch_lines(188) 的整数倍，且至少删一批。
    返回实际删除的行数。
    """
    tmp = path + '.trim_tmp'
    for attempt in range(retries):
        try:
            if not os.path.exists(path):
                return 0
            with open(path, 'rb') as f:
                data = f.read()
            if len(data) <= max_bytes:
                return 0
            lines = data.splitlines(keepends=True)
            if len(lines) <= batch_lines:
                return 0
            mark = (
                f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
                f"[异步日志裁剪] 超过 {max_bytes} 字节，按每批 {batch_lines} 行删除头部\n"
            ).encode('utf-8')
            kept_bytes = len(data)
            idx = 0
            max_drop = min(len(lines) - 1, batch_lines * max_batches)
            # 至少丢弃一批 188 行，然后继续按批丢直到降到阈值以下
            while idx < max_drop and (kept_bytes + len(mark) > max_bytes or idx == 0):
                step = min(batch_lines, max_drop - idx)
                for k in range(idx, idx + step):
                    kept_bytes -= len(lines[k])
                idx += step
            with open(tmp, 'wb') as f:
                f.write(mark)
                f.writelines(lines[idx:])
            os.replace(tmp, path)
            return idx
        except PermissionError:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            if attempt < retries - 1:
                time.sleep(0.05)
        except Exception as e:
            print(f"异步日志裁剪失败({os.path.basename(path)}): {e}")
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            return 0
    return 0


def trim_head_lines(path, head_lines=LOG_TRIM_HEAD_LINES, max_bytes=LOG_MAX_BYTES, retries=3):
    """同步执行单次裁剪：超过 max_bytes 时删除最前面 head_lines 行。

    仅供后台守护线程调用；返回实际删除的行数（0 = 未触发或被占用）。
    """
    tmp = path + '.trim_tmp'
    for attempt in range(retries):
        try:
            if not os.path.exists(path):
                return 0
            if os.path.getsize(path) <= max_bytes:
                return 0
            with open(path, 'rb') as f:
                lines = f.readlines()
            if len(lines) <= head_lines:
                return 0
            kept = lines[head_lines:]
            mark = (
                f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
                f"[异步日志裁剪] 超过 {max_bytes} 字节，删除头部 {head_lines} 行\n"
            ).encode('utf-8')
            with open(tmp, 'wb') as f:
                f.write(mark)
                f.writelines(kept)
            os.replace(tmp, path)
            return head_lines
        except PermissionError:
            # Windows 下其他进程仍持有句柄，稍后重试；不破坏原文件
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            if attempt < retries - 1:
                time.sleep(0.05)
        except Exception as e:
            print(f"异步日志裁剪失败({os.path.basename(path)}): {e}")
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            return 0
    return 0


class AsyncLogTrimmer:
    """单个日志文件的异步裁剪守护线程。

    lock / close_handle / reopen_handle 由日志写入方提供，用来在原子替换前释放追加句柄。
    monitor.py 这类每次 open/close 的写法无需传这三个参数。
    """

    def __init__(self, path, max_bytes=LOG_MAX_BYTES, head_lines=LOG_TRIM_HEAD_LINES,
                 interval=GUARD_INTERVAL, lock=None, close_handle=None,
                 reopen_handle=None, on_trimmed=None):
        self.path = path
        self.max_bytes = max(1024, int(max_bytes))
        self.head_lines = max(1, int(head_lines))
        self.interval = max(0.1, float(interval))
        self.lock = lock
        self.close_handle = close_handle
        self.reopen_handle = reopen_handle
        self.on_trimmed = on_trimmed
        self._event = Event()
        self._stop = Event()
        self._thread = threading.Thread(
            target=self._run,
            name=f"LogTrimGuard-{os.path.basename(path)}",
            daemon=True,
        )
        self._thread.start()

    def notify(self):
        """非阻塞唤醒后台裁剪线程（写日志路径只调用这个）。"""
        if not self._stop.is_set():
            self._event.set()

    def stop(self):
        self._stop.set()
        self._event.set()
        t = self._thread
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=2)

    def _run(self):
        while not self._stop.is_set():
            self._event.wait(self.interval)
            self._event.clear()
            if self._stop.is_set():
                break
            try:
                if not os.path.exists(self.path):
                    continue
                if os.path.getsize(self.path) <= self.max_bytes:
                    continue
                if self.lock is not None:
                    with self.lock:
                        dropped = self._trim_once()
                else:
                    dropped = self._trim_once()
                if dropped:
                    print(f"[异步日志裁剪] {os.path.basename(self.path)} "
                          f"删除头部 {dropped} 行（每批 {self.head_lines} 行）")
            except Exception as e:
                print(f"日志体积守护异常({os.path.basename(self.path)}): {e}")

    def _trim_once(self):
        # 调用者已持有 self.lock（若有）。
        # 先关闭自己持有的追加句柄，否则 Windows 下 os.replace 会报 WinError 5。
        if self.close_handle:
            self.close_handle()
        try:
            dropped = trim_head_batches(self.path, self.head_lines, self.max_bytes)
            if dropped and self.on_trimmed:
                self.on_trimmed()
            return dropped
        finally:
            if self.reopen_handle:
                self.reopen_handle()


# 同一进程内按路径复用同一个守护线程（monitor.py 的 log / log_many 共用）
_trimmers = {}
_trimmers_lock = threading.Lock()


def get_trimmer(path, max_bytes=LOG_MAX_BYTES, head_lines=LOG_TRIM_HEAD_LINES):
    key = os.path.normcase(os.path.abspath(path))
    with _trimmers_lock:
        t = _trimmers.get(key)
        if t is None or not t._thread.is_alive():
            t = AsyncLogTrimmer(path, max_bytes=max_bytes, head_lines=head_lines)
            _trimmers[key] = t
    return t


def notify_trim(path, max_bytes=LOG_MAX_BYTES, head_lines=LOG_TRIM_HEAD_LINES):
    """非阻塞通知：文件大小超过阈值时唤醒后台线程裁剪。"""
    try:
        if os.path.getsize(path) <= max_bytes:
            return
    except OSError:
        return
    get_trimmer(path, max_bytes=max_bytes, head_lines=head_lines).notify()


class _SharedLogTarget:
    """同一进程内同一路径共享一个文件句柄、一把锁和一个裁剪线程。

    SSR2.py 会把 sys.stdout 和 sys.stderr 都指向同一份日志文件，
    如果各自开句柄/各自裁剪，Windows 下会互相抢文件导致 os.replace 失败。
    """

    def __init__(self, path, max_bytes, head_lines, interval):
        self.path = path
        self.max_bytes = max(1024, int(max_bytes))
        self.lock = RLock()
        self.handle = open(path, 'a', encoding='utf-8')
        try:
            self.approx_bytes = os.path.getsize(path)
        except OSError:
            self.approx_bytes = 0
        self.users = 0
        self.trimmer = AsyncLogTrimmer(
            path,
            max_bytes=self.max_bytes,
            head_lines=head_lines,
            interval=interval,
            lock=self.lock,
            close_handle=self._close_handle,
            reopen_handle=self._reopen_handle,
            on_trimmed=self._reset_counter,
        )

    def _close_handle(self):
        if self.handle:
            try:
                self.handle.flush()
                self.handle.close()
            except OSError:
                pass
            self.handle = None

    def _reopen_handle(self):
        self.handle = open(self.path, 'a', encoding='utf-8')
        self._reset_counter()

    def _reset_counter(self):
        try:
            self.approx_bytes = os.path.getsize(self.path)
        except OSError:
            self.approx_bytes = 0


_targets = {}
_targets_lock = threading.Lock()


def _get_target(log_file, max_bytes=LOG_MAX_BYTES, head_lines=LOG_TRIM_HEAD_LINES,
                interval=GUARD_INTERVAL):
    key = os.path.normcase(os.path.abspath(log_file))
    with _targets_lock:
        target = _targets.get(key)
        if target is None or not target.trimmer._thread.is_alive():
            target = _SharedLogTarget(key, max_bytes, head_lines, interval)
            _targets[key] = target
        target.users += 1
    return target


class AsyncFileLogger:
    """带异步裁剪的 stdout 双写 Logger，替代各主程序里没有体积限制的旧 Logger。"""

    def __init__(self, log_file, terminal=None, max_bytes=LOG_MAX_BYTES,
                 head_lines=LOG_TRIM_HEAD_LINES, interval=GUARD_INTERVAL):
        self.log_file = log_file
        self.terminal = sys.stdout if terminal is None else terminal
        self.max_bytes = max(1024, int(max_bytes))
        self._target = _get_target(log_file, self.max_bytes, head_lines, interval)
        self.lock = self._target.lock
        self._trimmer = self._target.trimmer

    def write(self, message):
        if not message:
            return
        target = self._target
        with target.lock:
            if self.terminal:
                try:
                    self.terminal.write(message)
                except Exception:
                    pass
            if target.handle:
                target.handle.write(message)
                target.handle.flush()  # 保持实时落盘
                try:
                    target.approx_bytes += len(message.encode('utf-8', errors='replace'))
                except Exception:
                    pass
        if target.approx_bytes >= self.max_bytes:
            target.trimmer.notify()

    def flush(self):
        target = self._target
        with target.lock:
            if self.terminal:
                try:
                    self.terminal.flush()
                except Exception:
                    pass
            if target.handle:
                try:
                    target.handle.flush()
                except OSError:
                    pass

    def isatty(self):
        return getattr(self.terminal, "isatty", lambda: False)()

    def close(self):
        target = self._target
        with _targets_lock:
            target.users -= 1
            if target.users > 0:
                return
            _targets.pop(os.path.normcase(os.path.abspath(self.log_file)), None)
        target.trimmer.stop()
        with target.lock:
            target._close_handle()
