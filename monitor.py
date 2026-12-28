import os
import sys
import time
import json
from collections import deque
from datetime import datetime
import subprocess

import psutil
try:
    import win32api
    import win32con
    import win32process   # GetExitCodeProcess 在 win32process 中，不在 win32api 中
    import win32event     # WaitForSingleObject 在 win32event 中，不在 win32api 中
except ImportError:  # 非 Windows 环境下降级，其余诊断仍可用
    win32api = None
    win32con = None
    win32process = None
    win32event = None

pid = os.getpid()  # 当前进程的PID
type_ = os.path.basename(__file__).replace('.py', '')

# 定义文件夹路径
folder_path = os.getcwd() + r'\python_name_pid'
try:
    os.mkdir(folder_path)  # 创建文件夹
    print(f"文件夹 '{folder_path}' 创建成功！")
except FileExistsError:
    print(f"文件夹 '{folder_path}' 已存在！")
except Exception as e:
    print(f"创建文件夹失败: {e}")
with open(fr'{folder_path}\{type_}=》{pid}.txt', 'w+', encoding='utf-8') as f:
    f.write(f'{type_}=>{pid}')


LOG_MAX_SIZE = 20 * 1024 * 1024  # 20MB
LOG_TRIM_LINES = 188

STILL_ACTIVE = 259
WAIT_OBJECT_0 = 0
WAIT_TIMEOUT = 258

# 常见 Windows 退出码含义（GetExitCodeProcess 返回 DWORD）
EXIT_CODE_HINTS = {
    0: "正常退出(exit 0)，不是崩溃；检查是否被代码/外部脚本正常结束",
    1: "一般异常退出；常见为未捕获的 Python 异常或 taskkill /F 终止",
    2: "命令行用法错误或 Python 启动失败",
    3: "Python 层以 exit(3)/sys.exit(3) 结束",
    259: "STILL_ACTIVE（句柄显示进程仍在运行，本次检测可能早于真正退出）",
    0xC0000005: "STATUS_ACCESS_VIOLATION（原生内存访问违规，Python 的 sys.excepthook 捕获不到）",
    0xC0000374: "STATUS_HEAP_CORRUPTION（堆损坏，原生层崩溃）",
    0xC0000409: "STATUS_STACK_BUFFER_OVERRUN / fail-fast（原生层快速失败）",
    0xC00000FD: "STATUS_STACK_OVERFLOW（栈溢出，常见于无限递归）",
    0xC000001D: "STATUS_ILLEGAL_INSTRUCTION（非法指令）",
    0xC0000135: "STATUS_DLL_NOT_FOUND（缺少依赖 DLL）",
    0xC0000142: "STATUS_DLL_INIT_FAILED（DLL 初始化失败）",
    0xC000013A: "STATUS_CONTROL_C_EXIT（被 Ctrl+C/Ctrl+Break 或 taskkill 终止）",
    0xC0000602: "STATUS_FAIL_FAST_EXCEPTION（原生 fail-fast 异常）",
    0x40010005: "DBG_CONTROL_C（调试器/外部注入的 Ctrl+C）",
    0x40010004: "DBG_TERMINATE_PROCESS（被外部强制终止）",
}

SNAPSHOT_ATTRS = [
    'pid', 'ppid', 'name', 'status', 'create_time', 'cwd', 'exe', 'cmdline',
    'username', 'num_threads', 'memory_info', 'memory_percent', 'cpu_times',
    'num_ctx_switches', 'io_counters', 'nice',
]


def trim_log_if_needed(log_file, max_size=LOG_MAX_SIZE, trim_lines=LOG_TRIM_LINES):
    """日志超过 max_size 时，删除最前面的 trim_lines 行。"""
    try:
        if not os.path.exists(log_file):
            return
        if os.path.getsize(log_file) <= max_size:
            return

        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        if len(lines) <= trim_lines:
            return

        remaining = lines[trim_lines:]
        with open(log_file, "w", encoding="utf-8") as f:
            f.writelines(remaining)
    except Exception:
        pass


def start_vbs(param):
    vbs_path = param
    try:
        result = subprocess.run(
            ['cscript', '//nologo', vbs_path],
            capture_output=True,
            text=True,
            check=True
        )
        print("脚本执行成功！")
        print("输出:", result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"脚本执行失败: {e}")
        print("错误信息:", e.stderr)


def get_exe_pids(exe_name):
    """返回当前所有匹配 exe_name 的进程 PID 集合。"""
    result = set()
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if exe_name.lower() in (proc.info['name'] or '').lower():
                result.add(proc.info['pid'])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return result


# ========== 崩溃诊断相关工具 ==========

def open_process_handle(pid):
    """监视开始时就持有句柄：进程退出后仍能用 GetExitCodeProcess 读到退出码。"""
    if win32api is None:
        return None, "未加载 pywin32(win32api)，无法读取退出码"
    query_flag = getattr(win32con, 'PROCESS_QUERY_LIMITED_INFORMATION',
                         win32con.PROCESS_QUERY_INFORMATION)
    try:
        return win32api.OpenProcess(query_flag | win32con.SYNCHRONIZE, False, pid), None
    except Exception as e:
        return None, f"OpenProcess 失败: {e!r}"


def read_exit_code(handle):
    if handle is None or win32process is None:
        return None, "未持有进程句柄，退出码不可获取"
    try:
        return win32process.GetExitCodeProcess(handle) & 0xFFFFFFFF, None
    except Exception as e:
        return None, f"GetExitCodeProcess 失败: {e!r}"


def wait_state(handle):
    if handle is None or win32event is None:
        return "无句柄"
    try:
        r = win32event.WaitForSingleObject(handle, 0)
        if r == WAIT_OBJECT_0:
            return "WAIT_OBJECT_0(已终止，退出码有效)"
        if r == WAIT_TIMEOUT:
            return "WAIT_TIMEOUT(句柄显示仍在运行)"
        return f"WaitForSingleObject 返回 {r}"
    except Exception as e:
        return f"WaitForSingleObject 失败: {e!r}"


def exit_code_hint(code):
    if code is None:
        return "退出码不可获取，只能依靠下方日志尾部推断"
    if code in EXIT_CODE_HINTS:
        return EXIT_CODE_HINTS[code]
    if code >= 0xC0000000:
        return "NTSTATUS 原生异常码（非 Python 层异常，sys.excepthook 通常捕获不到）"
    return "非标准退出码，需结合下方 Python 异常日志与退出时刻判断"


def safe_snapshot(proc):
    """逐个属性采集，单个属性无权读取不影响其余字段。"""
    snap = {}
    for name in SNAPSHOT_ATTRS:
        try:
            attr = getattr(proc, name)
            val = attr() if callable(attr) else attr  # pid 等是属性，其余是方法
            if hasattr(val, '_asdict'):
                val = val._asdict()
            snap[name] = val
        except (psutil.NoSuchProcess, psutil.AccessDenied,
                psutil.ZombieProcess, NotImplementedError, OSError) as e:
            snap[name] = f"<不可读: {type(e).__name__}>"
        except Exception as e:
            snap[name] = f"<异常: {e!r}>"
    return snap


def snapshot_diff(prev, last):
    if not prev or not last:
        return ["  无上一轮快照可对比"]
    lines = []
    for k in ('status', 'num_threads', 'memory_info', 'memory_percent',
              'cpu_times', 'num_ctx_switches', 'io_counters'):
        a, b = prev.get(k), last.get(k)
        if a != b:
            lines.append(f"  {k}: {a} -> {b}")
    return lines or ["  关键指标无明显变化"]


def save_snapshot(state_file, snap, extra=None):
    """每轮落盘一份，monitor 自身重启也能拿到消失前的最后状态。"""
    try:
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump({'saved_at': time.ctime(), 'snapshot': snap, 'extra': extra or {}},
                      f, ensure_ascii=False, indent=2, default=str)
    except Exception:
        pass


def load_snapshot(state_file):
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get('snapshot'), data.get('extra', {})
    except Exception:
        return None, {}


def describe_listen_sockets(exe_pids):
    lines = []
    try:
        for c in psutil.net_connections(kind='tcp'):
            if c.status != psutil.CONN_LISTEN or not c.laddr:
                continue
            if c.pid and c.pid in exe_pids:
                lines.append(f"  LISTEN {c.laddr} pid={c.pid}")
    except Exception as e:
        lines.append(f"  监听连接查询失败: {e!r}")
    return lines or ["  未发现属于该 exe 的 TCP LISTEN 连接"]


def describe_related_python_processes(program_name, self_pid):
    """判断是否被外部重启脚本重复拉起。"""
    key = f"{program_name}.py".lower()
    out = []
    for pr in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time']):
        try:
            cmd = ' '.join(pr.info.get('cmdline') or [])
            if key in cmd.lower() and pr.pid != self_pid:
                ct = pr.info.get('create_time')
                out.append(f"  PID:{pr.pid} name={pr.info.get('name')} "
                           f"cmdline={cmd} 创建={time.ctime(ct) if ct else '?'}")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        except Exception:
            pass
    return out or ["  未发现其他同名 Python 进程"]


def collect_recent_logs(log_dir, exclude_file, program_name, top=8, tail=40):
    """把目标程序自己写的关键日志尾部贴进崩溃日志，直接看到 traceback。"""
    exclude = os.path.abspath(exclude_file)
    candidates = []
    try:
        for fn in os.listdir(log_dir):
            p = os.path.join(log_dir, fn)
            if not os.path.isfile(p) or os.path.abspath(p) == exclude:
                continue
            if not (fn.endswith('.log') or fn.endswith('.txt')):
                continue
            try:
                candidates.append((os.path.getmtime(p), os.path.getsize(p), p))
            except OSError:
                pass
    except Exception as e:
        return [f"<日志目录列举失败: {e!r}>"]

    candidates.sort(reverse=True)
    keys = ('global_err', 'serious_error', 'coincide', 'error', 'err')
    priority = [c for c in candidates
                if any(k in os.path.basename(c[2]).lower() for k in keys)]
    chosen = (priority + [c for c in candidates if c not in priority])[:top]
    if not chosen:
        return [f"<{log_dir} 下没有可读取的 .log/.txt 日志>"]

    out = []
    for mt, sz, p in chosen:
        out.append(f"--- {os.path.basename(p)} "
                   f"(修改于 {time.ctime(mt)}, {sz} 字节) 末尾 {tail} 行 ---")
        try:
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                lines = list(deque(f, maxlen=tail))
            out.extend(x.rstrip('\r\n') for x in lines)
            if not lines:
                out.append("<空文件>")
        except Exception as e:
            out.append(f"<读取失败: {e!r}>")
    return out


def log_many(log_file, msgs):
    """报告中的多行内容一次性落盘，避免逐行 open/close 的开销。"""
    trim_log_if_needed(log_file)
    stamp = time.ctime()
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            for msg in msgs:
                f.write(f"[{stamp}] {msg}\n")
    except Exception:
        pass


def build_restart_command(ctx):
    """从最后一次快照还原目标 .py 的启动命令；拿不到则回退到默认命令。"""
    program_name = ctx.get('program_name', '')
    snap = ctx.get('last_snapshot')
    if not isinstance(snap, dict) or not snap:
        snap, _ = load_snapshot(ctx.get('state_file', ''))
    if not isinstance(snap, dict):
        snap = {}

    cwd = snap.get('cwd')
    if not isinstance(cwd, str) or not os.path.isdir(cwd):
        cwd = os.getcwd()

    cmdline = snap.get('cmdline')
    if isinstance(cmdline, (list, tuple)) and cmdline:
        cmd = [str(x) for x in cmdline]
        exe_base = os.path.basename(cmd[0]).lower()
        script_name = f"{program_name}.py".lower()
        if 'python' in exe_base and any(
            os.path.basename(str(x)).lower() == script_name for x in cmd[1:]
        ):
            return cmd, cwd

    fallback = os.path.join(cwd, f"{program_name}.py")
    if os.path.isfile(fallback):
        return [sys.executable, fallback], cwd
    return None, cwd


def spawn_crash_dialog(log, ctx):
    """立即以独立进程弹出崩溃提示窗（含【重启程序】按钮），不阻塞诊断报告。"""
    try:
        restart_cmd, cwd = build_restart_command(ctx)
        code, code_err = read_exit_code(ctx.get('handle'))
        if code_err:
            code_text = code_err
        else:
            code_text = f"{code} (0x{code & 0xFFFFFFFF:08X}) - {exit_code_hint(code)}"

        payload = {
            'program_name': ctx.get('program_name', ''),
            'pid': ctx.get('pid'),
            'reason': ctx.get('reason') or '进程已退出',
            'time': time.ctime(),
            'exit_code': code_text,
            'restart_cmd': restart_cmd,
            'cwd': cwd,
            'log_file': ctx.get('log_file', ''),
        }
        dialog_cmd = [
            sys.executable,
            os.path.abspath(__file__),
            '--crash-dialog',
            json.dumps(payload, ensure_ascii=False),
        ]
        creationflags = 0
        if os.name == 'nt':
            creationflags = (getattr(subprocess, 'DETACHED_PROCESS', 0)
                             | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))
        subprocess.Popen(dialog_cmd, creationflags=creationflags)
        log("已立即弹出崩溃提示窗（含【重启程序】按钮）")
    except Exception as e:
        log(f"崩溃提示窗启动失败: {e!r}")


def run_crash_dialog(payload_json):
    """独立弹窗进程入口：显示崩溃信息，提供【重启程序】按钮。"""
    import tkinter as tk
    from tkinter import messagebox

    try:
        info = json.loads(payload_json)
    except Exception:
        return

    program_name = info.get('program_name', '') or '未知程序'
    restart_cmd = info.get('restart_cmd')
    cwd = info.get('cwd') or os.getcwd()

    root = tk.Tk()
    root.title(f"程序崩溃 - {program_name}.py")
    root.geometry("580x320")
    root.resizable(False, False)

    def bring_to_front():
        root.attributes('-topmost', True)
        root.lift()
        root.focus_force()

    root.after(100, bring_to_front)
    bring_to_front()

    tk.Label(
        root,
        text=f"{program_name}.py 已退出 / 崩溃",
        fg="#c00000",
        font=("Microsoft YaHei UI", 14, "bold")
    ).pack(anchor="w", padx=16, pady=(14, 6))

    details = (
        f"目标 PID: {info.get('pid')}\n"
        f"检测时刻: {info.get('time')}\n"
        f"触发原因: {info.get('reason')}\n"
        f"退出码: {info.get('exit_code')}\n"
        f"诊断日志: {info.get('log_file') or '无'}\n"
    )
    text = tk.Text(root, height=7, wrap="word", font=("Microsoft YaHei UI", 9))
    text.insert("1.0", details)
    text.configure(state="disabled")
    text.pack(fill="both", expand=True, padx=16, pady=(0, 8))

    btn_frame = tk.Frame(root)
    btn_frame.pack(fill="x", padx=16, pady=(0, 14))

    def on_restart():
        if not restart_cmd:
            messagebox.showerror(
                "无法重启",
                f"未找到 {program_name}.py 的启动命令，请手动启动。",
                parent=root
            )
            return
        try:
            creationflags = 0
            if os.name == 'nt':
                creationflags = (getattr(subprocess, 'DETACHED_PROCESS', 0)
                                 | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))
            proc = subprocess.Popen(restart_cmd, cwd=cwd, creationflags=creationflags)
            messagebox.showinfo(
                "已重启",
                f"已重新启动 {program_name}.py\n新 PID: {proc.pid}",
                parent=root
            )
            root.destroy()
        except Exception as e:
            messagebox.showerror("重启失败", repr(e), parent=root)

    tk.Button(
        btn_frame, text="重启程序", command=on_restart,
        font=("Microsoft YaHei UI", 10, "bold"),
        bg="#2e7d32", fg="white", activebackground="#388e3c",
        width=14, height=2
    ).pack(side="right", padx=(8, 0))
    tk.Button(
        btn_frame, text="关闭", command=root.destroy,
        font=("Microsoft YaHei UI", 10), width=10, height=2
    ).pack(side="right")

    root.mainloop()


def report_py_exit(log, ctx):
    """进程消失/异常时输出完整诊断报告（原有单行日志由此替代）。"""
    program_name = ctx['program_name']
    pid = ctx['pid']
    exe_name = ctx['exe_name']

    # 崩溃第一时刻立即弹窗，不等待下方诊断报告与确认观察结束。
    spawn_crash_dialog(log, ctx)

    log("=" * 72)
    log(f"===== {program_name}.py 进程退出/崩溃诊断报告 =====")
    log(f"检测时刻: {time.ctime()}")
    log(f"目标PID: {pid} | 检测触发原因: {ctx.get('reason') or '未注明'}")
    log(f"监视启动于: {time.ctime(ctx['monitor_start'])} | "
        f"已监视 {time.time() - ctx['monitor_start']:.0f} 秒")

    code, code_err = read_exit_code(ctx['handle'])
    if code_err:
        log(f"退出码: {code_err}")
    else:
        log(f"退出码: {code} (0x{code:08X})")
        log(f"退出码含义: {exit_code_hint(code)}")
    log(f"句柄等待状态: {wait_state(ctx['handle'])}")
    if ctx.get('handle_err'):
        log(f"句柄说明: {ctx['handle_err']}")

    snap = ctx.get('last_snapshot')
    src = "内存快照"
    if not snap:
        snap, extra = load_snapshot(ctx['state_file'])
        src = f"落盘快照 {os.path.basename(ctx['state_file'])}"
        if extra:
            log(f"落盘快照附加信息: {extra}")
    log(f"--- 消失前最后一次进程快照 (来源: {src if snap else '无'}) ---")
    if snap:
        log_many(ctx['log_file'],
                 json.dumps(snap, ensure_ascii=False, indent=2, default=str).splitlines())
        ct = snap.get('create_time')
        if isinstance(ct, (int, float)):
            log(f"进程创建于 {time.ctime(ct)}，至检测时约存活 {time.time() - ct:.0f} 秒")
    else:
        log("<无可用快照>")
    log("--- 与上一轮快照的差异 ---")
    log_many(ctx['log_file'], snapshot_diff(ctx.get('prev_snapshot'), snap))

    log("--- 崩溃时刻的关联状态 ---")
    pids = get_exe_pids(exe_name)
    related_py = describe_related_python_processes(program_name, os.getpid())
    log(f"{exe_name} 当前PIDs: {sorted(pids) or '无'}")
    log_many(ctx['log_file'], describe_listen_sockets(pids))
    vm = psutil.virtual_memory()
    log(f"系统内存: 总 {vm.total / 1024 / 1024:.0f}MB, 可用 "
        f"{vm.available / 1024 / 1024:.0f}MB, 使用率 {vm.percent}%")
    log_many(ctx['log_file'], related_py)

    log("--- 最近修改的相关日志尾部（traceback / 端口冲突 / 严重错误都在这里） ---")
    log_many(ctx['log_file'],
             collect_recent_logs(ctx['log_dir'], ctx['log_file'], program_name))

    log("--- 原因推断（仅依据以上证据，不做臆断） ---")
    if code_err:
        log("  退出码缺失，无法区分正常退出与崩溃；以下日志尾部是主要线索。")
    elif code == STILL_ACTIVE:
        log("  句柄仍显示存活，可能是短暂检查失败或 PID 复用，需结合上方快照判断。")
    elif code == 0:
        log("  退出码 0：正常结束，不是崩溃。检查主流程是否 break/return，或被外部脚本正常收尾。")
    elif code is not None and code >= 0xC0000000:
        log("  原生层崩溃/被强制终止：Python 的 sys.excepthook 收不到，故不会有 traceback。")
        log("  建议在被监视脚本开头加 faulthandler.enable() 并落盘，才能拿到原生堆栈。")
    else:
        log(f"  非 0 退出码 {code}：优先查看上方 *_global_err_*.log / "
            f"*_serious_error_log.txt 中的 Traceback。")
    if any('PID:' in x for x in related_py):
        log("  同时发现其他同名 Python 进程，疑似被外部重启/重复拉起或 taskkill 后重建。")

    log("--- 崩溃后确认观察 (3 轮, 每轮 2 秒) ---")
    for i in range(1, 4):
        time.sleep(2)
        now_pids = get_exe_pids(exe_name)
        log(f"确认 {i}/3: 目标PID仍存在={psutil.pid_exists(pid)}, "
            f"{exe_name} PIDs={sorted(now_pids) or '无'}")

    log("===== 诊断报告结束 =====")
    log("=" * 72)


def monitor_process(pid, program_name, exe_name=None):
    object_name = os.getcwd()
    log_dir = os.path.join(object_name, f"{program_name}_output_log")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(
        log_dir,
        f"pid_err_{program_name}_crash_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )
    if not exe_name:
        exe_name = f"ssrlocal_clash_{program_name}.exe"

    def log(msg):
        trim_log_if_needed(log_file)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{time.ctime()}] {msg}\n")

    log(f"开始监视: {program_name}.py (PID:{pid}) 和 {exe_name}")

    handle, handle_err = open_process_handle(pid)
    log(f"进程句柄: {'已获取(可用于读取退出码)' if handle else handle_err}")
    state_file = os.path.join(log_dir, f"{program_name}_last_state.json")
    monitor_start = time.time()
    first_create_time = None
    prev_snapshot = None
    last_snapshot = None

    def make_ctx(reason=''):
        return dict(pid=pid, program_name=program_name, exe_name=exe_name,
                    log_dir=log_dir, log_file=log_file, state_file=state_file,
                    handle=handle, handle_err=handle_err,
                    last_snapshot=last_snapshot, prev_snapshot=prev_snapshot,
                    monitor_start=monitor_start, reason=reason)

    last_exe_pids = set()
    py_dead_reported = False
    exe_dead_reported = False
    exe_dead_since = None

    try:
        while True:
            if not psutil.pid_exists(pid):
                if not py_dead_reported:
                    log(f"{program_name}.py (PID:{pid}) 已退出/崩溃，开始采集详细诊断")
                    report_py_exit(log, make_ctx('psutil.pid_exists(pid)=False'))
                    py_dead_reported = True
                break

            try:
                p = psutil.Process(pid)
                if p.status() == psutil.STATUS_ZOMBIE:
                    log(f"{program_name}.py (PID:{pid}) 处于僵尸状态，开始采集详细诊断")
                    report_py_exit(log, make_ctx('进程处于 STATUS_ZOMBIE'))
                    py_dead_reported = True
                    break
                mem = p.memory_info().rss / 1024 / 1024
                log(
                    f"{program_name}.py 存活, 内存={mem:.1f}MB, "
                    f"线程={p.num_threads()}, CPU={p.cpu_percent(interval=None):.1f}%"
                )
                snap = safe_snapshot(p)
                if snap:
                    prev_snapshot, last_snapshot = last_snapshot, snap
                    save_snapshot(state_file, snap,
                                  {'program_name': program_name, 'pid': pid,
                                   'exe_name': exe_name, 'saved_at_epoch': time.time()})
                    ct = snap.get('create_time')
                    if isinstance(ct, (int, float)):
                        if first_create_time is None:
                            first_create_time = ct
                        elif abs(ct - first_create_time) > 1:
                            log(f"警告: PID {pid} 已被复用(创建时间变化)，停止监视")
                            report_py_exit(log, make_ctx('PID 被复用，创建时间不一致'))
                            break
            except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                log(f"{program_name}.py 检查失败: {e!r}，开始采集详细诊断")
                report_py_exit(log, make_ctx(f'psutil 检查异常: {e!r}'))
                break

            current_exe_pids = get_exe_pids(exe_name)

            if not current_exe_pids:
                if not exe_dead_reported:
                    log(f"{exe_name} 未在运行（可能被杀或崩溃）")
                    exe_dead_reported = True
                    exe_dead_since = time.time()
                else:
                    dead_seconds = time.time() - exe_dead_since
                    log(f"{exe_name} 已持续不可见 {dead_seconds:.0f} 秒")
            else:
                if exe_dead_reported:
                    log(f"{exe_name} 重新出现: PIDs={sorted(current_exe_pids)}")
                    exe_dead_reported = False
                    exe_dead_since = None
                new_pids = current_exe_pids - last_exe_pids
                if new_pids:
                    log(f"{exe_name} 新进程: {sorted(new_pids)}")
                last_exe_pids = current_exe_pids

                for ep in current_exe_pids:
                    try:
                        eproc = psutil.Process(ep)
                        emem = eproc.memory_info().rss / 1024 / 1024
                        log(
                            f"{exe_name} PID:{ep} 存活, 内存={emem:.1f}MB, "
                            f"线程={eproc.num_threads()}"
                        )
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

            time.sleep(5)
    finally:
        if handle is not None and win32api is not None:
            try:
                win32api.CloseHandle(handle)
            except Exception:
                pass


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == '--crash-dialog':
        run_crash_dialog(sys.argv[2])
        sys.exit(0)

    if len(sys.argv) < 3:
        print("Usage: python monitor.py <PID> <ProgramName> [exe_name]")
        sys.exit(1)

    target_pid = int(sys.argv[1])
    program_name = sys.argv[2]
    exe_name = sys.argv[3] if len(sys.argv) > 3 else f"ssrlocal_clash_{program_name}.exe"
    monitor_process(target_pid, program_name, exe_name)
