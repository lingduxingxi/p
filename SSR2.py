#!/usr/bin/env python
# -*- coding: UTF-8 -*-
# import json
import binascii
import re
import subprocess
import socket
import threading
import urllib.parse
from DrissionPage import ChromiumPage, ChromiumOptions
# import webbrowser
import win32con
import yaml
from bs4 import BeautifulSoup
import base64
import os
import time
import traceback
# import urllib3
import win32api
import psutil
import requests
from tqdm import tqdm
import logging
import cmd_on_color
from urllib.parse import unquote
# from SS2 import get_config_information as get_config_informationurl_SS2
from datetime import datetime
from urllib.parse import unquote, parse_qsl
from download_files import download_file
from notification_simulator import show_notification
from run_port_exe import run_exe
# from upload_node import upload

# from GoflywayTools import check_proxy_connection

logging.captureWarnings(True)  # 强制取消证书验证警告
# url2 = "https://github.com/Alvin9999/new-pac/wiki/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7"
# url1 = "https://dgithub.xyz/Alvin9999/new-pac/wiki/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7"
# url3 = "https://gitlab.com/zhifan999/fq/-/wikis/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7"
# # url3 = "https://s3.us-west-2.amazonaws.com/zhifan2/ss.html"#备用

url3 = "https://s3.dualstack.us-west-2.amazonaws.com/zhifan2/ss.html"
# url2 = "https://tr3.freeair888.club/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7/"
url1 = "https://alvin9999.com/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7/"  #github.com的镜像
url2 = "https://github.com/Alvin9999-max/fanqiang/wiki/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7"

# url1 = "https://github.com/Alvin9999-newpac/fanqiang/wiki/Goflyway%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7"
# url2 = "https://gitlab.com/zhifan999/fq/-/wikis/Goflyway%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7"
# url3 = "https://s3.us-west-2.amazonaws.com/zhifan2/goflyway.html"


url22_source = 'https://raw.githubusercontent.com/cbusifabcap/daily_free_vpn/refs/heads/main/Z.txt'  #综合
url22 = 'https://ghfile.geekertao.top/https://raw.githubusercontent.com/cbusifabcap/daily_free_vpn/refs/heads/main/Z.txt'

url33_source = 'https://raw.githubusercontent.com/MohammadBahemmat/V2ray-Collector/main/servers/ssr_servers.txt'  #综合
url33 = 'https://ghfile.geekertao.top/https://raw.githubusercontent.com/MohammadBahemmat/V2ray-Collector/main/servers/ssr_servers.txt'


type_ = os.path.basename(__file__).replace('.py', '')
# open_Shadowsocks1 = os.getcwd() + fr'\{type_}\Shadowsocks1.exe'
# print('open_Shadowsocks128',open_Shadowsocks1)
pid = os.getpid()  # 当前进程的PID
# object_name = fr'{os.getcwd()}\{type_}'
object_name = fr'{os.getcwd()}'
isExists = os.path.exists(object_name)
# 判断结果
if not isExists:
    # 如果不存在则创建目录
    os.makedirs(object_name)
    print(object_name + ' 目录创建成功')
object_name_output_log = os.path.join(object_name, f"{type_}_output_log")
os.makedirs(object_name_output_log, exist_ok=True)
exe_name = f"ssrlocal_clash_{type_}.exe"#ssrlocal_clash_SSR1
exe_name_path = fr"{object_name}\{exe_name}"

# 定义文件夹路径
folder_path = os.getcwd() + f'/python_name_pid'
try:
    os.mkdir(folder_path)  # 创建文件夹
    print(f"文件夹 '{folder_path}' 创建成功！")
except FileExistsError:
    print(f"文件夹 '{folder_path}' 已存在！")
except Exception as e:
    print(f"创建文件夹失败: {e}")
with open(fr'{folder_path}\{type_}=》{pid}.txt', 'w+', encoding='utf-8') as f:
    f.write(f'{type_}=>{pid}')
    # f.close()

import sys


# 全局异常捕获
def exception_hook(exctype, value, tb):
    error_msg = "".join(traceback.format_exception(exctype, value, tb))
    print(f"全局异常捕获:\n{error_msg}")
    log_filename = os.path.join(
        object_name_output_log,
        f"{type_}_global_err_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )
    with open(log_filename, "a") as f:
        f.write(error_msg + "\n")
    # sys.exit(1)


sys.excepthook = exception_hook


def download_file_state(file_path, url, proxy_port):
    print('测试下载图片的地址为：' + str(url))
    print('测试下载本地的路径为：' + str(file_path))
    n = 0

    while True:
        err = ''
        try:
            # 用流stream的方式获取url的数据
            proxy_port = str(proxy_port)
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edg/107.0.1418.26"}
            print('走代理下载中……端口：' + proxy_port)
            proxies = {"http": "socks5h://127.0.0.1:" + str(proxy_port), "https": "socks5h://127.0.0.1:" + str(proxy_port)}
            resp = requests.get(url, stream=True, timeout=29, headers=headers, proxies=proxies, verify=False)
            # 拿到文件的长度，并把total初始化为0
            total = int(resp.headers.get('content-length', 0))
            # 打开当前目录的fname文件(名字你来传入)
            # 初始化tqdm，传入总数，文件名等数据，接着就是写入，更新等操作了
            with open(file_path, 'wb') as file, tqdm(
                    desc=file_path,
                    total=total,
                    unit='iB',
                    unit_scale=True,
                    unit_divisor=1024,
            ) as bar:
                for i, data in enumerate(resp.iter_content(chunk_size=1024)):  # chunk_size=8192#chunk_size=1024
                    size = file.write(data)
                    bar.update(size)
            break
        except Exception as e:
            print(e)  # timed out  #port=443
            # traceback.print_exc()
            err = '下载错误'
            print('下载错误！2秒后重试！')
            n += 1
            pass
        if n >= 2:
            # if n > 1 :#test
            break
        time.sleep(2)
    return err

def _port_debug_log(message):
    print(f"[PORT-DEBUG {datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}] {message}")


def _get_port_owners(local_port):
    owners = []
    try:
        for conn in psutil.net_connections(kind="tcp"):
            if conn.laddr and conn.laddr.port == int(local_port) and conn.status == psutil.CONN_LISTEN:
                item = {"pid": conn.pid, "local": str(conn.laddr), "status": conn.status}
                if conn.pid:
                    try:
                        p = psutil.Process(conn.pid)
                        item.update(name=p.name(), exe=p.exe(), cmdline=p.cmdline())
                    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                        item["process_info_error"] = str(e)
                owners.append(item)
    except Exception as e:
        _port_debug_log(f"端口进程查询失败: {e!r}")
    return owners


def _log_port_state(local_port, stage):
    owners = _get_port_owners(local_port)
    _port_debug_log(f"{stage}: port={local_port}, owners={owners}")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", int(local_port)))
        _port_debug_log(f"{stage}: bind_test=成功")
    except OSError as e:
        _port_debug_log(f"{stage}: bind_test=失败, winerror={getattr(e, 'winerror', None)}, errno={e.errno}, error={e}")
    finally:
        sock.close()


def _sanitize_clash_ports(config_path, local_port):
    # 本程序只使用 SOCKS5 入口，删除与 socks-port 重复的 mixed-port。
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    mixed = cfg.get("mixed-port")
    _port_debug_log(f"配置检查: path={os.path.abspath(config_path)}, mixed-port={mixed!r}, socks-port={cfg.get('socks-port')!r}, target={local_port}")
    cfg["socks-port"] = int(local_port)
    if mixed is not None and int(mixed) == int(local_port):
        cfg.pop("mixed-port", None)
        _port_debug_log(f"已修复同端口冲突：移除 mixed-port={mixed}，保留 socks-port={local_port}")
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
    _port_debug_log(f"配置修复后: mixed-port={cfg.get('mixed-port')!r}, socks-port={cfg.get('socks-port')!r}")
    return cfg


def kill_exe(exe_name=exe_name, local_port=None):
    _port_debug_log(f"kill_exe 开始: exe={exe_name}, port={local_port}, caller_pid={os.getpid()}")
    targets = []
    for p in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        try:
            if (p.info.get('name') or '').lower() == exe_name.lower():
                _port_debug_log(f"终止目标进程: pid={p.pid}, info={p.info}")
                p.kill()
                targets.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            _port_debug_log(f"终止进程跳过: {e}")
    if targets:
        gone, alive = psutil.wait_procs(targets, timeout=5)
        _port_debug_log(f"进程终止结果: gone={[p.pid for p in gone]}, alive={[p.pid for p in alive]}")
    else:
        _port_debug_log(f"未找到进程名完全匹配 {exe_name} 的进程")
    if local_port is None:
        return True
    for attempt in range(1, 6):
        _log_port_state(local_port, f"kill_exe 后检查 {attempt}/5")
        if not _get_port_owners(local_port):
            _port_debug_log(f"端口 {local_port} 已释放")
            return True
        time.sleep(1)
    _port_debug_log(f"端口 {local_port} 仍被占用，未知进程不会被自动结束")
    return False

def kill_exe_old(exe_name = exe_name):
    print(f'开始终止{exe_name}')
    n = 0
    p = ''
    while True:
        os.system(f"taskkill /F /IM {exe_name}")
        not_kill_list = []
        pids = psutil.pids()
        for pid in pids:
            try:
                p = psutil.Process(pid)
                if exe_name in p.name():
                    not_kill_list.append('未杀死！')
                    # os.system("taskkill /PID " + str(p.pid))
                    # os.system('taskkill /pid ' + str(p.pid) + ' /f')
                else:
                    pass
            except:
                pass

        if len(not_kill_list) != 0:
            print(f'终止{exe_name}失败！准备开始重新终止！')
            try:
                # os.system("taskkill /PID " + str(p.pid))
                # os.system('taskkill /pid ' + str(p.pid) + ' /f')
                os.system(f"taskkill /F /IM {exe_name}")
            except:
                traceback.print_exc()
                pass
        else:
            cmd_on_color.printGre(f'终止{exe_name}成功！')
            break

        time.sleep(2)
        if n >= 2:
            break
        n += 1

port88_err_num = 1
def start_exe(local_port, run_type='单独', err_node_number=None,show_notification_state = True):
    global port88_err_num
    if run_type=='所有':
        exe_name = f"ssrlocal_clash_all.exe"
    else:
        exe_name = f"ssrlocal_clash_{type_}.exe"
    exe_name_path = fr"{object_name}\{exe_name}"
    print(f'开始启动{exe_name}')
    file_path = f'{type_}_clash_config_port{local_port}.yaml'  # 替换为实际文件路径
    state = f'不可以上网'
    if os.path.exists(file_path):
        if os.path.isfile(file_path):
            print(f"文件 '{file_path}' 存在")
            # state = run_exe(local_port, run_type)
            config_path = os.path.abspath(file_path)
            _sanitize_clash_ports(config_path, local_port)
            _log_port_state(local_port, "启动核心程序前")
            _port_debug_log(f"启动参数: caller_pid={os.getpid()}, exe={exe_name_path}, config={config_path}, run_type={run_type}, attempt={err_node_number}")
            cmd = fr'{exe_name_path} -f {config_path}'
            # f'{type_}_clash_config_port10805.yaml'
            state = str(run_exe(local_port, run_type,cmd,object_name_output_log,type_,exe_name,pid,exe_name_path,err_node_number,show_notification_state))
            _port_debug_log(f"run_exe 返回: state={state!r}")
            _log_port_state(local_port, "run_exe 返回后")
            _port_debug_log(f"run_exe 返回: state={state!r}")
            _log_port_state(local_port, "run_exe 返回后")
            if '表示子进程已经终止' in state or '端口冲突' in state:
                port88_err_num += 1
                print('port88_err_num190', port88_err_num)
                if port88_err_num < 8:
                    today_num = time.strftime('%Y%m%d%H%M%S', time.localtime(time.time()))
                    if '表示子进程已经终止' in state:
                        cmd_on_color.printRed(f"{today_num} 程序{exe_name}被杀死，准备重启！")
                    if '端口冲突' in state:
                        kill_exe(exe_name)
                        cmd_on_color.printRed(f"{today_num} 端口{local_port}冲突，准备重启！")
                    state = start_exe(local_port, run_type, err_node_number)
                else:
                    state = f'不可以上网，似乎{type_}程序在进行测速'
                    port88_err_num = 1
        else:
            print(f"'{file_path}' 存在，但不是文件")
    else:
        print(f"文件 '{file_path}' 不存在")
        state = f'不可以上网，配置文件不存在'
    if f'不可以上网' in state or f'不可知的异常' in state:
        # os.system(f"taskkill /F /IM {exe_name}")
        pass
    return state


def parse_ss_url_old(ss_url):
    """
    解析Shadowsocks的ss://链接，支持标准格式和变种格式
    返回包含连接信息的字典，解析失败返回None
    """
    ss_url = ss_url.strip("'\" ")  # 清理两端的空白和引号

    try:
        # 分离基本部分和备注
        parts = ss_url.split('#', 1)
        url_part = parts[0]
        remark = unquote(parts[1]) if len(parts) > 1 else ""

        # 处理插件参数
        plugin = ""
        if '?plugin=' in url_part:
            url_part, plugin_part = url_part.split('?plugin=', 1)
            plugin = f'?plugin={plugin_part}'

        # 提取认证信息部分
        if url_part.startswith('ss://'):
            url_part = url_part[5:]

        # 处理两种不同编码格式
        if '@' in url_part:
            # 标准格式: base64(method:password)@host:port
            auth_server = url_part.split('@', 1)
            auth_part = auth_server[0]
            server_part = auth_server[1]
        else:
            # 变种格式: base64(method:password@host:port)
            decoded = base64.urlsafe_b64decode(url_part + '=' * (4 - len(url_part) % 4)).decode()
            if '@' not in decoded:
                raise ValueError("Invalid encoded format")
            auth_part, server_part = decoded.split('@', 1)
            # 重新编码为标准格式用于后续处理
            auth_part = base64.urlsafe_b64encode(auth_part.encode()).decode().rstrip('=')

        # 解析服务器地址和端口
        server_info = server_part.split('/')[0]  # 去除路径
        server_info = server_info.split('?')[0]  # 去除查询参数

        # 处理IPv6地址格式
        if server_info.startswith('['):
            end = server_info.index(']')
            ip = server_info[1:end]
            port = server_info[end + 2:]
        else:
            ip_port = server_info.rsplit(':', 1)  # 从右边分割处理可能包含冒号的IPv4
            if len(ip_port) != 2:
                raise ValueError("Invalid server format")
            ip, port = ip_port

        # 解码认证信息
        auth_decoded = base64.urlsafe_b64decode(auth_part + '=' * (4 - len(auth_part) % 4)).decode()
        method, password = auth_decoded.split(':', 1)

        # 处理备注信息
        remark_info = {}
        if '|' in remark:
            parts = remark.split('|')
            remark_info.update({
                'prefix': parts[0].strip(),
                'location': parts[1].strip() if len(parts) > 1 else '',
                'bandwidth': parts[2].strip() if len(parts) > 2 else ''
            })
        else:
            remark_info['full_remark'] = remark

        return {
            'method': method,
            'password': password,
            'server': ip,
            'port': port,
            'remark': remark,
            'remark_info': remark_info,
            'plugin': plugin or None
        }

    except Exception as e:
        print(f"解析失败: {str(e)}")
        traceback.print_exc()
        return None


def parse_plugin(plugin_str):
    """
    解析Shadowsocks插件参数
    输入示例:
      "v2ray-plugin;mode=websocket;mux=8;path=/utvbnrzejpmt;host=hkkh11v1.xpmc.cc;tls"
      "obfs-local;obfs=http;obfs-host=download.microsoft.com"
    返回: {
        'plugin_name': 'v2ray-plugin',
        'params': {
            'mode': 'websocket',
            'mux': '8',
            'path': '/utvbnrzejpmt',
            'host': 'hkkh11v1.xpmc.cc',
            'tls': True
        }
    }
    """
    if not plugin_str:
        return None

    # 解码URL编码字符（%3B转分号，%3D转等号）
    decoded = unquote(plugin_str)

    # 分割插件名称和参数
    parts = decoded.split(';')
    plugin_name = parts[0]
    params = {}

    # 解析参数
    for param in parts[1:]:
        if '=' in param:
            key, value = param.split('=', 1)
            # 处理布尔型参数（如tls）
            if value.lower() in ('true', 'false'):
                value = value.lower() == 'true'
            params[key] = value
        else:
            # 无值的参数视为布尔True（如tls）
            params[param] = True

    return {
        'plugin_name': plugin_name,
        'params': params
    }


def parse_ss_url_with_plugin(ss_url):
    """
    完整解析带插件的SS链接
    """
    # 提取插件部分
    plugin_match = re.search(r'\?plugin=([^#]+)', ss_url)
    if not plugin_match:
        return None

    plugin_str = plugin_match.group(1)
    plugin_info = parse_plugin(plugin_str)

    # 示例输出
    print(f"插件名称: {plugin_info['plugin_name']}")
    print("插件参数:")
    for k, v in plugin_info['params'].items():
        print(f"  {k}: {v}")

    return plugin_info





def decode_base64_old(data):
    # 补齐 base64 字符串
    data += '=' * (-len(data) % 4)
    return base64.urlsafe_b64decode(data.encode('utf-8')).decode('utf-8')


def decode_base64(data: str) -> str:
    data = data.strip().replace('-', '+').replace('_', '/')
    missing_padding = len(data) % 4
    if missing_padding:
        data += '=' * (4 - missing_padding)
    return base64.b64decode(data).decode('utf-8', errors='ignore')




def parse_ssr(ssr_url):
    """
    解析 SSR 分享链接，转换为代理配置字典。

    支持：
    - 标准 Base64 / URL-safe Base64
    - 自动补齐 Base64 末尾填充符
    - password 字段的独立 Base64 解码
    - obfsparam、protoparam、remarks、group 参数解析
    - rc4、rc4-md5 等方法保留原值（仅在白名单允许时通过）
    - 过滤 Mihomo SSR 不支持的 cipher
    - 单个节点解析失败时返回 error，不影响其他节点
    """
    if not isinstance(ssr_url, str):
        return {
            "error": "SSR 链接必须是字符串",
            "original": str(ssr_url)
        }

    ssr_url = ssr_url.strip()

    if not ssr_url.lower().startswith("ssr://"):
        return {
            "error": "不是有效的 ssr:// 链接",
            "original": ssr_url
        }

    def b64_decode_bytes(value):
        """严格解码 Base64 字节，兼容 URL-safe 格式和缺失的填充符。"""
        if isinstance(value, bytes):
            raw_value = value
        else:
            raw_value = str(value).strip()
            raw_value = re.sub(r"\s+", "", raw_value)

            if not raw_value:
                return b""

            # 兼容 URL-safe Base64
            raw_value = raw_value.replace("-", "+").replace("_", "/")

            # 长度余数为 1 时，不能通过补齐 = 修复
            remainder = len(raw_value) % 4
            if remainder == 1:
                raise ValueError("Base64 字符串长度无效，长度余数为 1")

            if remainder:
                raw_value += "=" * (4 - remainder)

            raw_value = raw_value.encode("ascii")

        return base64.b64decode(raw_value, validate=True)

    def b64_decode_text(value):
        """Base64 解码为 UTF-8 文本。"""
        return b64_decode_bytes(value).decode("utf-8-sig")

    def decode_password(value):
        """解码 SSR 密码字段。"""
        value = value.strip()

        if not value:
            return ""

        return b64_decode_text(value).strip()

    def decode_parameter(value):
        """
        解析 SSR 查询参数。
        兼容 URL 编码和部分订阅源使用的 Base64 参数。
        """
        if value is None:
            return ""

        value = unquote(str(value)).strip()

        if not value:
            return ""

        # 含中文、空格或其他非 Base64 字符时，按普通文本保留
        if not re.fullmatch(r"[A-Za-z0-9+/=_-]+", value):
            return value

        try:
            decoded = b64_decode_text(value)

            # 只接受可打印文本，避免误解码普通参数
            if decoded and all(
                ch.isprintable() or ch in "\r\n\t"
                for ch in decoded
            ):
                return decoded

        except (
            ValueError,
            UnicodeDecodeError,
            binascii.Error
        ):
            pass

        return value

    try:
        # 1. 解码外层 SSR Base64
        encoded = ssr_url[6:].strip()
        encoded = re.sub(r"\s+", "", encoded)

        decoded = b64_decode_text(encoded).strip()

        if not decoded:
            raise ValueError("外层 Base64 解码结果为空")

        # 2. 分离主体和查询参数
        if "/?" in decoded:
            server_part, query_part = decoded.split("/?", 1)
        else:
            server_part, query_part = decoded, ""

        server_part = server_part.strip()

        # SSR 标准格式：
        # server:port:protocol:method:obfs:password
        fields = server_part.split(":")

        if len(fields) < 6:
            raise ValueError(
                f"SSR 主体字段不足：预期至少 6 段，实际得到 {len(fields)} 段"
            )

        server = fields[0].strip()
        port_text = fields[1].strip()
        protocol = fields[2].strip()
        method = fields[3].strip()
        obfs = fields[4].strip()

        # 合并剩余字段，避免额外冒号导致内容被丢弃
        password_encoded = ":".join(fields[5:]).strip()

        if not server:
            raise ValueError("服务器地址为空")

        if not port_text.isdigit():
            raise ValueError(f"端口号无效：{port_text!r}")

        port = int(port_text)

        if not 1 <= port <= 65535:
            raise ValueError(f"端口号超出有效范围：{port}")

        if not protocol:
            raise ValueError("SSR protocol 字段为空")

        if not method:
            raise ValueError("SSR method 字段为空")

        if not obfs:
            raise ValueError("SSR obfs 字段为空")

        # 3. 解码密码
        password = decode_password(password_encoded)

        # 4. 解析查询参数
        raw_params = {}

        if query_part:
            for key, value in parse_qsl(
                query_part,
                keep_blank_values=True
            ):
                raw_params[key.strip().lower()] = value

        def get_param(*names):
            """按多个兼容名称获取参数。"""
            for name in names:
                key = name.lower()

                if key in raw_params:
                    return decode_parameter(raw_params[key])

            return ""

        obfs_param = get_param(
            "obfsparam",
            "obfs-param",
            "obfs_param"
        )

        protocol_param = get_param(
            "protoparam",
            "protocol-param",
            "protocol_param"
        )

        remarks = get_param(
            "remarks",
            "remark",
            "name"
        )

        group = get_param("group")

        # 5. 过滤 Mihomo SSR 不支持的 cipher
        # 注意：这是 SSR 专用白名单，不是普通 SS 的 cipher 列表。
        supported_ssr_ciphers = {
            "none",
            "aes-128-cfb",
            "aes-192-cfb",
            "aes-256-cfb",
            "rc4-md5",
            "chacha20-ietf",
            "xchacha20",
        }

        # 不区分算法名称大小写进行匹配，但保留原始 method
        if method.lower() not in supported_ssr_ciphers:
            return {
                "error": f"SSR 不支持的 cipher: {method}",
                "cipher": method,
                "server": server,
                "port": port,
                "original": ssr_url,
            }

        # 6. 构造代理配置
        result = {
            "name": f"{server}:{port}",
            "type": "ssr",
            "server": server,
            "port": port,
            "password": password,
            "cipher": method,
            "obfs": obfs,
            "protocol": protocol,
            "obfs-param": obfs_param,
            "protocol-param": protocol_param,
        }

        if remarks:
            result["remarks"] = remarks

        if group:
            result["group"] = group

        return result

    except Exception as e:
        return {
            "error": f"{type(e).__name__}: {e}",
            "original": ssr_url
        }




def parse_ssr_old(ssr_url):
    if not ssr_url.startswith('ssr://'):
        return None
    try:
        decoded = decode_base64(ssr_url[6:])
        parts = decoded.split('/?')
        server_info = parts[0].split(':')
        params = {}
        if len(parts) > 1:
            query = parts[1]
            for pair in query.split('&'):
                if '=' in pair:
                    key, val = pair.split('=', 1)
                    params[key] = unquote(decode_base64(val)) if val else ''
        server = server_info[0].rstrip()

        # 处理端口号可能包含非数字字符的情况
        port_str = server_info[1].rstrip()
        try:
            port = int(port_str)
        except ValueError:
            # 如果端口不是纯数字，尝试将其视为Base64编码
            try:
                port = int(decode_base64(port_str))
            except:
                # 如果仍然无法转换，使用默认端口或抛出异常
                port = 0  # 或者可以使用一个默认端口

        protocol = server_info[2].rstrip()
        method = server_info[3].rstrip()
        obfs = server_info[4].rstrip()
        password = decode_base64(server_info[5]).rstrip()

        if method == 'rc4':
            return {'error': str(method), 'original': ssr_url}
        else:
            return {
                "name": f"{server}:{port}",
                "type": "ssr",
                "server": server,
                "port": port,
                "password": password,
                "cipher": method,
                "obfs": obfs,
                "protocol": protocol,
                "obfs-param": params.get('obfsparam', ''),
                "protocol-param": params.get('protoparam', ''),
                "remarks": params.get('remarks', '')
            }
    except Exception as e:
        return {'error': str(e), 'original': ssr_url}

def parse_ssr_old(ssr_url):
    if not ssr_url.startswith('ssr://'):
        return None
    try:
        decoded = decode_base64(ssr_url[6:])
        parts = decoded.split('/?')
        server_info = parts[0].split(':')
        params = {}
        if len(parts) > 1:
            query = parts[1]
            for pair in query.split('&'):
                if '=' in pair:
                    key, val = pair.split('=', 1)
                    params[key] = unquote(decode_base64(val)) if val else ''
        server = server_info[0].rstrip()
        port = server_info[1].rstrip()
        protocol = server_info[2].rstrip()
        method = server_info[3].rstrip()
        obfs = server_info[4].rstrip()
        password = decode_base64(server_info[5]).rstrip()
        if method == 'rc4':
            return {'error': str(method), 'original': ssr_url}
        else:
            return {
                "name": f"{server}:{port}",
                "type": "ssr",
                "server": server,
                "port": int(port),
                "password": password,
                "cipher": method,
                "obfs": obfs,
                "protocol": protocol,
                "obfs-param": params.get('obfsparam', ''),
                "protocol-param": params.get('protoparam', ''),
                "remarks": params.get('remarks', '')
            }
    except Exception as e:
        return {'error': str(e), 'original': ssr_url}


def parse_ssr_old(ssr_url):
    if not ssr_url.startswith('ssr://'):
        return None
    try:
        decoded = decode_base64(ssr_url[6:])
        parts = decoded.split('/?')
        server_info = parts[0].split(':')
        params = {}
        if len(parts) > 1:
            query = parts[1]
            for pair in query.split('&'):
                if '=' in pair:
                    key, val = pair.split('=', 1)
                    params[key] = unquote(decode_base64(val)) if val else ''

        # return {
        #     'server': server_info[0],
        #     'port': server_info[1],
        #     'protocol': server_info[2],
        #     'method': server_info[3],
        #     'obfs': server_info[4],
        #     'password': decode_base64(server_info[5]),
        #     'params': params
        # }
        server = server_info[0].rstrip()
        port =  server_info[1].rstrip()
        protocol =  server_info[2].rstrip()
        method = server_info[3].rstrip()
        obfs = server_info[4].rstrip()
        password = decode_base64(server_info[5]).rstrip()
        params = params
        if method == 'rc4':
            return {'error': str(method), 'original': ssr_url}
        else:
            return {
                "name": f"{server}:{port}",
                "type": "ssr",
                "server": server,
                "port": int(port),
                "password": password,
                "cipher": method,
                "obfs": obfs,
                "protocol": protocol,
                "obfs-param": params.get('obfsparam', ''),
                "protocol-param": params.get('protoparam', '')
            }
    except Exception as e:
        return {'error': str(e), 'original': ssr_url}


def base64_decoded_str(encoded_str):
    # 解码Base64字符串
    decoded_bytes = base64.urlsafe_b64decode(encoded_str)
    decoded_str = decoded_bytes.decode('utf-8', errors='replace')

    # 替换字符
    replacement_char = ''
    modified_str = decoded_str.replace('/', replacement_char)
    return modified_str



def Drission_get_Page(url='https://scitechdaily.com/news/space/', max_retries=3):
    """获取页面内容，带重试机制"""

    for attempt in range(max_retries):
        page = None
        try:
            print(f"尝试获取页面 {attempt + 1}/{max_retries}: {url}")

            co = ChromiumOptions()
            # 关键参数
            co.set_argument('--app=data:,')
            co.set_argument('--disable-blink-features=AutomationControlled')
            co.set_argument('--window-position=-32000,-32000')

            # 添加更多稳定性参数
            co.set_argument('--disable-background-timer-throttling')
            co.set_argument('--disable-backgrounding-occluded-windows')
            co.set_argument('--disable-renderer-backgrounding')

            # 伪装 webdriver
            co.set_user_agent(
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/122.0.0.0 Safari/537.36'
            )

            # 可选：关闭图片加载（更快）
            co.set_argument('--disable-images')

            page = ChromiumPage(co)

            # 访问页面
            page.get(url)

            # 正确的等待方法
            time.sleep(3)  # 基础等待
            page.wait.doc_loaded()  # 等待文档加载完成

            # 等待页面稳定（检查是否有内容）
            for _ in range(5):  # 最多等待5秒
                time.sleep(1)
                if page.html and len(page.html) > 500:
                    break

            # 获取HTML
            html = page.html

            # 验证HTML内容
            if html and len(html) > 100:
                print(f"成功获取页面，长度: {len(html)} 字符")
                return html
            else:
                print(f"获取的HTML内容过短: {len(html) if html else 0}")
                raise Exception("HTML内容无效")

        except Exception as e:
            print(f"尝试 {attempt + 1} 失败: {e}")
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 2
                print(f"{wait_time}秒后重试...")
                time.sleep(wait_time)
            else:
                print("所有重试均失败")
                raise
        finally:
            if page:
                try:
                    page.quit()
                except:
                    pass

    return None


def clean_ssr_link(ssr_url: str) -> str:
    """去掉 ssr:// 后面的非 Base64 尾巴（含 ---- 分隔符和中文）。"""
    if not ssr_url.startswith('ssr://'):
        return ssr_url

    body = ssr_url[6:]

    # 标准 Base64 字符集：A-Z a-z 0-9 + / =
    # 遇到第一个非这些字符（包括 - 和中文）就截断
    match = re.match(r'[A-Za-z0-9+/=]+', body)
    clean_body = match.group(0) if match else ''

    return 'ssr://' + clean_body


def get_config_informationurl(local_port):
    # http = urllib3.PoolManager()

    config = ''
    not_ip = ''
    data = ''
    rsp = ''
    res_list = []
    webpage = ''
    link_url1_successful = ''
    link_url2_successful = ''
    link_url3_successful = ''
    n = 0
    headers = {"accept": "text/fragment+html", "accept-encoding": "gzip, deflate", "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6", "cache-control": "no-cache",
               "cookie": "_octo=GH1.1.1758989851.1648175506; logged_in=no; _device_id=b40a09d7ac237ca5865586e568e48c37; _gh_sess=PEtZgdLYYIZ%2FLPlo9ttBoDAonIJ%2B1rR3OdNKLczOAEFCTmiVXUm7dwJl6PtLuDGNWGD572PnqCw%2BN7mr3IMKNh79dnMVnjRoW6%2BBXEJHAHLNT4d7bAJ6TixdZqzi7DPIEQvZbkTd8NcXQ4zwWt62IcXBzPIoZjQvF4lwkRaTR5bL3khjZsiJWWMAqo5yg93b%2BPvWUvbpk2G1u8HcBATJoG8J2yQChArcPy42g6RZjWcz6y6fxnE%2Fo7LqOnhRPcibtRMdzbqjPF%2BozCglBof3cg%3D%3D--jrVlTPQrlvBbGQNx--76eLAMtsJL8KZIqufSYcuQ%3D%3D; tz=Asia%2FShanghai",
               "pragma": "no-cache", "referer": "https://github.com/Alvin9999/new-pac/wiki/Goflyway%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7",
               "sec-ch-ua": "\" Not A;Brand\";v=\"99\", \"Chromium\";v=\"101\", \"Microsoft Edge\";v=\"101\"", "sec-ch-ua-mobile": "?0", "sec-ch-ua-platform": "\"Windows\"", "sec-fetch-dest": "empty",
               "sec-fetch-mode": "cors", "sec-fetch-site": "same-origin",
               "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.4951.54 Safari/537.36 Edg/101.0.1210.39", "x-requested-with": "XMLHttpRequest"}
    # for proxy_ports in proxy_port_list:
    #     # if int(proxy_port) == proxy_ports :#指定代理
    #     # print('走代理,IP:', proxy_ports)
    #     proxies = {"http": "socks5h://127.0.0.1:" + str(proxy_ports), "https": "socks5h://127.0.0.1:" + str(proxy_ports)}
    #     np2 = 0
    #     np3 = 0
    while True:
        print(f'1012使用连接1:{url1}进行更新！')
        try:
            # req = urllib.request.Request(url1)
            # webpage = urllib.request.urlopen(req)
            # proxies = None
            if n > 8:
                print('1018使用AI_all_auto代理88')
                proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                webpage = requests.get(url1, headers=headers, timeout=8, proxies=proxies)
            else:
                print(f'1022不使用代理__________{n}')
                webpage = requests.get(url1, headers=headers, timeout=8)
            print('状态码:', webpage.status_code)
            print('Content-Type:', webpage.headers.get('Content-Type'))
            print('Content-Encoding:', webpage.headers.get('Content-Encoding'))
            print('原始字节前 100:', webpage.content[:100])
            html = webpage.text
            with open(os.getcwd() + fr'\url1_{type_}_{local_port}.html', 'w', encoding='utf-8') as f:
                f.write(f'{html}')
            # print('1027html',html)
            # html = Drission_get_Page(url1)
            if html:
                code = BeautifulSoup(html, 'html.parser')
                # p_list = code.find_all('p')
                p_list = code.find_all('pre')

                err = ''
                # with open(os.getcwd() + r'\ssr.txt', 'w', encoding='utf-8') as f:
                #     f.write('')
                for p in p_list:

                    if 'ssr://' in str(p):
                        # print(p)
                        # with open(os.getcwd() + r'\ssr.txt', 'a', encoding='utf-8') as f:
                        #     f.write('\n' + p.text)
                        # f.close()
                        ssr = p.text
                        res_list.append(ssr)
                        print('ssr489', ssr)
                        link_url1_successful = '连接1成功！'
                        break
                if link_url1_successful == '连接1成功！':
                    cmd_on_color.printGre(link_url1_successful)
                    break

        except Exception as err:
            print(err)
            print('连接1错误，2秒后重试！')
            time.sleep(2)
        # print(n)
        if n >= 18:
            break
        n += 1
    if link_url1_successful != '连接1成功！':
        n2 = 0
        cmd_on_color.printMag(f'连接1:{url1}失败，开始使用连接2:{url2}更新！')
        while True:
            try:
                # req = urllib.request.Request(url2)
                if n > 8:
                    print('使用AI_all_auto代理88')
                    proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                    webpage = requests.get(url2, headers=headers, timeout=8, proxies=proxies)
                else:
                    print('不使用代理')
                    webpage = requests.get(url2, headers=headers, timeout=8)

                link_url2_successful = '连接2成功！'
                print('1066link_url2_successful',link_url2_successful)
                # print(webpage)
                # 读取页面内容
                # html = webpage.read()
                html = webpage.content
                with open(os.getcwd() + fr'\url2_{type_}_{local_port}.html', 'w', encoding='utf-8') as f:
                    f.write(f'{html}')
                # print(html)
                # 解析成文档对象
                print('解析成文档对象508')
                # soup = BeautifulSoup(html, 'html.parser')  # 文档对象
                code = BeautifulSoup(html, 'html.parser')
                # p_list = code.find_all('p')
                p_list = code.find_all('pre')

                err = ''

                for p in p_list:

                    if 'ssr://' in str(p):
                        # print(p)
                        # with open(os.getcwd() + r'\ssr.txt', 'a', encoding='utf-8') as f:
                        #     f.write('\n' + p.text)
                        # f.close()
                        ssr = p.text
                        res_list.append(ssr)
                        print('ssr489', ssr)
                break

            except Exception as err:
                print(f'连接2{url2}错误，2秒后重试！==>>{err}')
                time.sleep(2)
            if n2 >= 18:
                break
            n2 += 1
        if link_url2_successful != '连接2成功！':
            n3 = 0
            cmd_on_color.printMag(f'连接12都失败，开始使用连接3{url3}更新！')
            while True:
                try:
                    # req = urllib.request.Request(url3)
                    if n3 > 8:
                        print('使用AI_all_auto代理88')
                        proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                        webpage = requests.get(url3, headers=headers, timeout=8, proxies=proxies)
                    else:
                        print('不使用代理')
                        webpage = requests.get(url3, headers=headers, timeout=8)

                    link_url3_successful = '连接3成功！'
                    print('1131link_url3_successful',link_url3_successful)
                    # print(webpage)
                    # 读取页面内容
                    # html = webpage.read()
                    html = webpage.content
                    with open(os.getcwd() + fr'\url3_{type_}_{local_port}.html', 'w', encoding='utf-8') as f:
                        f.write(f'{html}')
                    # print(html)
                    # 解析成文档对象
                    print('解析成文档对象508')
                    # soup = BeautifulSoup(html, 'html.parser')  # 文档对象
                    code = BeautifulSoup(html, 'html.parser')
                    # p_list = code.find_all('p')
                    p_list = code.find_all('pre')

                    err = ''
                    # with open(os.getcwd() + r'\ssr.txt', 'w', encoding='utf-8') as f:
                    #     f.write('')
                    for p in p_list:

                        if 'ssr://' in str(p):
                            # print(p)
                            # with open(os.getcwd() + r'\ssr.txt', 'a', encoding='utf-8') as f:
                            #     f.write('\n' + p.text)
                            # f.close()
                            ssr = p.text
                            res_list.append(ssr)
                            print('ssr489', ssr)
                    break

                except Exception as err:
                    print('连接3错误，2秒后重试！')
                    time.sleep(2)
                if n3 >= 18:
                    break
                n3 += 1
            if link_url3_successful != '连接3成功！':
                print('连接123都失败，请使用其它代理！')
            else:
                print('连接3成功，准备更新！')
        else:
            print('连接2成功，准备更新！')
    else:
        print('连接1成功，准备更新！')
    res_list = list(dict.fromkeys(res_list))
    ssr_links = res_list
    # time.sleep(188)
    congfig_list = []
    congfig_err_list = []
    password = method = remarks = ''
    # with open(os.getcwd() + r'\ssr.txt', 'w', encoding='utf-8') as f:
    #     f.write('')
    # 解析所有节点

    # 批量处理
    # nodes = []
    # for link in res_list:
    #     if node := decode_ssr(link):
    #         nodes.append(node)
    #     else:
    #         print(f"无法解析链接: {link[:50]}...")
    #
    # print(f"\n成功解析 {len(nodes)}/{len(res_list)} 个节点")

    # 解析所有 SSR 链接
    congfig_list = [parse_ssr(link) for link in ssr_links]


    print('get_config_informationurl_ssr_links629节点', len(congfig_list))
    if len(congfig_list)!=0:
        unique_proxies = []
        seen = set()

        for proxy in congfig_list:
            # 将字典转换为可哈希的元组表示
            proxy_tuple = tuple(sorted(proxy.items()))
            if proxy_tuple not in seen:
                seen.add(proxy_tuple)
                if not str(proxy['cipher']).isdigit():
                    unique_proxies.append(proxy)

        proxies = unique_proxies
        print('proxies651',proxies)
        clash_config = {
            "mixed-port": 7898,
            "socks-port": local_port,  # 固定 SOCKS5 端口
            "allow-lan": False,
            "mode": "rule",
            "log-level": "info",
            "proxies": proxies,
            "proxy-groups": [
                {
                    "name": "自动选最优",
                    "type": "url-test",
                    "url": "http://www.gstatic.com/generate_204",
                    "interval": 300,
                    "tolerance": 50,
                    "proxies": [p["name"] for p in proxies]  # 所有节点参与测速
                },
                {
                    "name": "负载均衡",
                    "type": "load-balance",
                    "strategy": "consistent-hashing",
                    "proxies": [p["name"] for p in proxies]
                }
            ],
            "rules": [
                "DOMAIN-SUFFIX,cn,DIRECT",
                "IP-CIDR,127.0.0.0/8,DIRECT",
                "IP-CIDR,192.168.0.0/16,DIRECT",
                "MATCH,自动选最优"  # 默认使用最快节点
            ]
        }
        return clash_config


def get_config_informationurl2(local_port):
    reg_list = []

    n = 0
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edg/107.0.1418.26"}
    while True:
        print('使用连接2进行更新！')
        try:
            # req = urllib.request.Request(url2)
            # webpage = urllib.request.urlopen(req)

            if n >= 2:
                print('使用AI_all_auto代理88')
                proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                try:
                    reg = requests.get(url22_source, headers=headers,proxies=proxies, timeout=8).text
                except:
                    reg = requests.get(url22, headers=headers,proxies=proxies, timeout=8).text
            else:
                print('不使用代理')
                try:
                    reg = requests.get(url22, headers=headers, timeout=8).text
                except:
                    reg = requests.get(url22_source, headers=headers, timeout=8).text
            # print(reg)
            # soup = BeautifulSoup(reg, 'html.parser')
            # reg_list.append(reg)
            if 'DOCTYPE html' in reg:
                pass
            else:
                reg_list = reg.split()
                link_url2_successful = '连接2成功！'
                print('1261link_url2_successful',link_url2_successful)
                break

        except Exception as err:
            print(err)
            print('连接2错误，2秒后重试！')
            time.sleep(2)
        # print(n)
        if n >= 8:
            break
        n += 1
    res_list = []
    # print('1273reg_list',reg_list)
    for reg in reg_list:
            # print(sss[0:3])
            # if 'ssr:' in sss[0:3] :
        if 'ssr://' in reg:
            print('767ssr',reg)
            res_list.append(reg)
    ssr_links = list(dict.fromkeys(res_list))
    # time.sleep(188)
    congfig_list = []
    congfig_err_list = []
    password = method = remarks = ''
    # with open(os.getcwd() + r'\ssr.txt', 'w', encoding='utf-8') as f:
    #     f.write('')
    # 解析所有节点

    # 批量处理
    # nodes = []
    # for link in res_list:
    #     if node := decode_ssr(link):
    #         nodes.append(node)
    #     else:
    #         print(f"无法解析链接: {link[:50]}...")
    #
    # print(f"\n成功解析 {len(nodes)}/{len(res_list)} 个节点")

    # 解析所有 SSR 链接
    # proxies = [parse_ssr(link) for link in ssr_links]
    proxies = []
    failed_proxies = []

    for link in ssr_links:
        result = parse_ssr(link)

        if "error" in result:
            failed_proxies.append(result)
            print(f"跳过节点：{result['error']}")
        else:
            proxies.append(result)

    print(f"有效 SSR 节点：{len(proxies)} 个")
    print(f"已过滤节点：{len(failed_proxies)} 个")

    print('get_config_informationurl2_ssr_links802节点', len(proxies))
    #get_config_informationurl2_ssr_links626节点 20
    # cmd_on_color.printGre("配置文件已生成：clash_config_{type_}.yaml")
    return proxies

    pass


def get_config_informationurl3(local_port):
    reg_list = []

    n = 0
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edg/107.0.1418.26"}
    while True:
        print('使用连接3进行更新！')
        try:


            if n >= 2:
                print('使用AI_all_auto代理88')
                proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                try:
                    reg = requests.get(url33_source, headers=headers,proxies=proxies, timeout=8).text
                except:
                    reg = requests.get(url33, headers=headers,proxies=proxies, timeout=8).text
            else:
                print('不使用代理')
                try:
                    reg = requests.get(url33, headers=headers, timeout=8).text
                except:
                    reg = requests.get(url33_source, headers=headers, timeout=8).text
            # print(reg)
            # soup = BeautifulSoup(reg, 'html.parser')
            # reg_list.append(reg)
            if 'DOCTYPE html' in reg:
                pass
            else:
                reg_list = reg.split()
                link_url2_successful = '连接2成功！'
                print(link_url2_successful)
                break

        except Exception as err:
            print(err)
            print('连接3错误，2秒后重试！')
            time.sleep(2)
        # print(n)
        if n >= 8:
            break
        n += 1
    res_list = []
    # print('1367reg_list',reg_list)
    for reg in reg_list:
            # print(sss[0:3])
            # if 'ssr:' in sss[0:3] :
        if 'ssr://' in reg:
            # print('767ssr',reg)
            res_list.append(clean_ssr_link(reg))
    ssr_links = list(dict.fromkeys(res_list))
    # time.sleep(188)
    congfig_list = []
    congfig_err_list = []
    password = method = remarks = ''
    # with open(os.getcwd() + r'\ssr.txt', 'w', encoding='utf-8') as f:
    #     f.write('')
    # 解析所有节点

    # 批量处理
    # nodes = []
    # for link in res_list:
    #     if node := decode_ssr(link):
    #         nodes.append(node)
    #     else:
    #         print(f"无法解析链接: {link[:50]}...")
    #
    # print(f"\n成功解析 {len(nodes)}/{len(res_list)} 个节点")

    # 解析所有 SSR 链接
    # proxies = [parse_ssr(link) for link in ssr_links]
    proxies = []
    failed_proxies = []
    print('1413ssr_links',ssr_links)
    for link in ssr_links:
        result = parse_ssr(link)

        if "error" in result:
            failed_proxies.append(result)
            print(f"跳过节点：{result['error']}")
        else:
            proxies.append(result)

    print(f"有效 SSR 节点：{len(proxies)} 个")
    print(f"已过滤节点：{len(failed_proxies)} 个")

    print('1322get_config_informationurl3_ssr_links节点', len(proxies))
    #get_config_informationurl2_ssr_links626节点 20
    # cmd_on_color.printGre("配置文件已生成：clash_config_{type_}.yaml")
    return proxies

    pass


def get_config_informationurls(local_port):
    congfig_list1 = []
    congfig_list2 = []
    congfig_list3 = []
    try:
        # congfig_list1 = get_config_informationurl1(local_port)
        pass
    except:
        traceback.print_exc()
    try:
        congfig_list2 = get_config_informationurl2(local_port)
        pass
    except:
        traceback.print_exc()
    try:
        congfig_list3 = get_config_informationurl3(local_port)
        pass
    except:
        traceback.print_exc()

    # config, congfig_list_SS2 = get_config_informationurl_SS2()
    # congfig_list_SS2 = []
    # print(type(congfig_list1))
    # print(type(congfig_list2))
    # print(type(congfig_list3))
    # proxies = list(set(congfig_list1 + congfig_list2 + congfig_list3))
    # congfig_list = congfig_list1
    # configs = ','.join(congfig_list)
    # # print('configs722',configs)
    # config = get_config(configs, local_port)
    # congfig_list = {**congfig_list1, **congfig_list2,**congfig_list3}
    # 将字典转换为元组（键值对的元组），再进行去重
    unique_proxies = []
    seen = set()
    # print('\n'.join(list(congfig_list1) + list(congfig_list2) + list(congfig_list3)))
    def dedup_configs(configs, key_fields=(
            'name', 'type', 'server', 'port', 'password', 'cipher',
            # 'obfs', 'protocol',
    )):
        seen = set()
        out = []
        for cfg in configs:
            # 用 get 防止个别条目缺字段；缺失时补 None
            k = tuple(cfg.get(f) for f in key_fields)
            if k not in seen:
                seen.add(k)
                out.append(cfg)
        return out

    congfig_list = dedup_configs(congfig_list1 + congfig_list2 + congfig_list3)
    # with open(fr'ssr1_congfig_list.txt', 'w+', encoding='utf-8') as f:
    #     f.write(f"{congfig_list}")
    if len(congfig_list) != 0:
        for proxy in congfig_list:
            # 将字典转换为可哈希的元组表示
            proxy_tuple = tuple(sorted(proxy.items()))
            if proxy_tuple not in seen:
                seen.add(proxy_tuple)
                unique_proxies.append(proxy)

        proxies = unique_proxies
        # for p in proxies:
        #     print('1266p',p)
            # name_p = p["name"]

        # print('1265unique_proxies',unique_proxies)
        clash_config = {
            "socks-port": local_port,  # 仅使用 SOCKS5 入口
            "allow-lan": False,
            "mode": "rule",
            "log-level": "info",
            "proxies": proxies,
            "proxy-groups": [
                {
                    "name": "自动选最优",
                    "type": "url-test",
                    "url": "http://www.gstatic.com/generate_204",
                    "interval": 300,
                    "tolerance": 50,
                    "proxies": [p["name"] for p in proxies]  # 所有节点参与测速
                },
                {
                    "name": "负载均衡",
                    "type": "load-balance",
                    "strategy": "consistent-hashing",
                    "proxies": [p["name"] for p in proxies]
                }
            ],
            "rules": [
                "DOMAIN-SUFFIX,cn,DIRECT",
                "IP-CIDR,127.0.0.0/8,DIRECT",
                "IP-CIDR,192.168.0.0/16,DIRECT",
                "MATCH,自动选最优"  # 默认使用最快节点
            ]
        }
        return clash_config


def get_config_informationurl_old(local_port):
    congfig_list1 = []
    congfig_list2 = []
    congfig_list3 = []
    # try:
    #     congfig_list1 = get_config_informationurl1(local_port)
    # except:
    #     traceback.print_exc()
    # try:
    #     congfig_list2 = get_config_informationurl2(local_port)
    # except:
    #     traceback.print_exc()
    # try:
    #     congfig_list3 = get_config_informationurl3(local_port)
    # except:
    #     traceback.print_exc()

    # config, congfig_list_SS2 = get_config_informationurl_SS2()
    # congfig_list_SS2 = []
    # print(type(congfig_list1))
    # print(type(congfig_list2))
    # print(type(congfig_list3))
    # proxies = list(set(congfig_list1 + congfig_list2 + congfig_list3))
    # congfig_list = congfig_list1
    # configs = ','.join(congfig_list)
    # # print('configs722',configs)
    # config = get_config(configs, local_port)
    # congfig_list = {**congfig_list1, **congfig_list2,**congfig_list3}
    # 将字典转换为元组（键值对的元组），再进行去重
    unique_proxies = []
    seen = set()

    for proxy in congfig_list1 + congfig_list2 + congfig_list3:
        # 将字典转换为可哈希的元组表示
        proxy_tuple = tuple(sorted(proxy.items()))
        if proxy_tuple not in seen:
            seen.add(proxy_tuple)
            unique_proxies.append(proxy)

    proxies = unique_proxies
    clash_config = {
        "socks-port": local_port,  # 仅使用 SOCKS5 入口
        "allow-lan": False,
        "mode": "rule",
        "log-level": "info",
        "proxies": proxies,
        "proxy-groups": [
            {
                "name": "自动选最优",
                "type": "url-test",
                "url": "http://www.gstatic.com/generate_204",
                "interval": 300,
                "tolerance": 50,
                "proxies": [p["name"] for p in proxies]  # 所有节点参与测速
            },
            {
                "name": "负载均衡",
                "type": "load-balance",
                "strategy": "consistent-hashing",
                "proxies": [p["name"] for p in proxies]
            }
        ],
        "rules": [
            "DOMAIN-SUFFIX,cn,DIRECT",
            "IP-CIDR,127.0.0.0/8,DIRECT",
            "IP-CIDR,192.168.0.0/16,DIRECT",
            "MATCH,自动选最优"  # 默认使用最快节点
        ]
    }
    return clash_config

def get_config(server, server_port, password, method, protocol, obfs,obfsparam,remarks_base64):
    config1 = '''
{
    "configs" : [
        {'''
    config2 = '''
            "remarks" : "UFO2",
            "id" : "C5AF045C075A312EE4E03443D46BF272",
            "server" : "{0}",
            "server_port" : {1},
            "server_udp_port" : 0,
            "password" : "{2}",
            "method" : "{3}",
            "protocol" : "{4}",
            "protocolparam" : "",
            "obfs" : "{5}",
            "obfsparam" : "{6}",
            "remarks_base64" : "{7}",
            "group" : "https://git.io/v9999",
            "enable" : true,
            "udp_over_tcp" : false'''.format(server, server_port, password, method, protocol, obfs,obfsparam,remarks_base64)
    config3 = '''
        }
    ],
    "index" : 0,
    "random" : true,
    "sysProxyMode" : 1,
    "shareOverLan" : false,
    "localPort" : 10806,
    "localAuthPassword" : "GAvbtagMG82jE9n_eeXK",
    "dnsServer" : "",
    "reconnectTimes" : 2,
    "randomAlgorithm" : 3,
    "randomInGroup" : false,
    "TTL" : 0,
    "connectTimeout" : 5,
    "proxyRuleMode" : 2,
    "proxyEnable" : false,
    "pacDirectGoProxy" : false,
    "proxyType" : 0,
    "proxyHost" : "",
    "proxyPort" : 0,
    "proxyAuthUser" : "",
    "proxyAuthPass" : "",
    "proxyUserAgent" : "",
    "authUser" : "",
    "authPass" : "",
    "autoBan" : false,
    "sameHostForSameTarget" : false,
    "keepVisitTime" : 180,
    "isHideTips" : false,
    "nodeFeedAutoUpdate" : true,
    "serverSubscribes" : [

    ],
    "token" : {

    },
    "portMap" : {

    }
}'''
    list_data = ''
    config = config1 + config2 + config3
    return config


def get_config_old(configs, local_port=10806):
    config1 = '''
{
  "version": "4.1.10.0",
  "configs": [
    '''
    config2 = configs
    config3 = '''

  ],
  "strategy": "com.shadowsocks.strategy.balancing",
  "index": -1,
  "global": false,
  "enabled": false,
  "shareOverLan": false,
  "isDefault": false,
  "isIPv6Enabled": false,
  "localPort": 10806,
  "portableMode": true,
  "showPluginOutput": false,
  "pacUrl": null,
  "gfwListUrl": null,
  "useOnlinePac": false,
  "secureLocalPac": true,
  "availabilityStatistics": false,
  "autoCheckUpdate": false,
  "checkPreRelease": false,
  "isVerboseLogging": false,
  "logViewer": {
    "topMost": false,
    "wrapText": false,
    "toolbarShown": false,
    "Font": "Consolas, 8pt",
    "BackgroundColor": "Black",
    "TextColor": "White"
  },
  "proxy": {
    "useProxy": false,
    "proxyType": 0,
    "proxyServer": "",
    "proxyPort": 0,
    "proxyTimeout": 3,
    "useAuth": false,
    "authUser": "",
    "authPwd": ""
  },
  "hotkey": {
    "SwitchSystemProxy": "",
    "SwitchSystemProxyMode": "",
    "SwitchAllowLan": "",
    "ShowLogs": "",
    "ServerMoveUp": "",
    "ServerMoveDown": "",
    "RegHotkeysAtStartup": false
  }
}
'''
    config = config1 + config2 + config3
    return config


def main_proxy(local_port=10806):
    download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_clash_config_port{local_port}.yaml", f"{type_}_clash_config_port{local_port}.yaml")
    download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_clash_config_port88.yaml", f"{type_}_clash_config_port88.yaml")
    time.sleep(2)

    # 启动监控进程
    subprocess.Popen([sys.executable, "monitor.py", str(pid), f"{type_}"])
    kill_exe(exe_name, local_port)



    cmd_on_color.printCya(f'++++++++++++++++++++++++++++++++启动{type_}中，请耐心等待............++++++++++++++++++++++++++++++++')
    n=0
    while True:
        try:
            state_ = start_exe(local_port,err_node_number=n+1)
            print('state_1032',state_)
            # time.sleep(188)
            # break
            if f'不可以上网' in state_ or f'不可知的异常' in state_:
                if n <= 2:
                    show_notification(f"端口 {local_port} 链接错误！准备更新配置", f"不可以上网！【第{n+1}次检测)】", "error")
                print(f'{n}=======代理错误，疑似代理或IP配置有错误？开始重新获取最新IP配置=={type_}')

                if n < 8:
                # if n >= 8:#测试
                    clash_config = get_config_informationurl(local_port)
                else:
                    clash_config = get_config_informationurls(local_port)
                    # config = get_config_informationurl1()
                    # config = get_config_informationurl3()
                if clash_config:
                    # 保存配置文件
                    with open(f'{type_}_clash_config_port{local_port}.yaml', 'w', encoding='utf-8') as f:
                        clash_config["socks-port"] = local_port
                        yaml.dump(clash_config, f, allow_unicode=True)
                    with open(f'{type_}_clash_config_port88.yaml', 'w', encoding='utf-8') as f:
                        clash_config["socks-port"] = 88
                        yaml.dump(clash_config, f, allow_unicode=True)
                    # time.sleep(2)
                    # upload(f'{type_}_clash_config_port{local_port}.yaml')
                    # upload(f'{type_}_clash_config_port88.yaml')
                print(f'开始杀死进程{exe_name}')
                kill_exe(exe_name, local_port)  # exe_name, exe_name_path, object_name
            if state_ == f'有一个在运行，不能同时运行2个':
                def popup():
                    win32api.MessageBox(None, f'有一个在运行，不能同时运行2个{type_}', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)

                threading.Thread(target=popup).start()

                break

            if n>18:
                n = 0
                download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_clash_config_port{local_port}.yaml", f"{type_}_clash_config_port{local_port}.yaml")
                download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port88.yaml", f"{type_}_clash_config_port88.yaml")
                time.sleep(2)

                pass
                # time.sleep(88)
                # def popup():
                #     win32api.MessageBox(None, f'端口{local_port}最终不能上网，请更换其它端口', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)
                # threading.Thread(target=popup).start()
                # break
        except Exception as err:
            traceback.print_exc()
            # 获取堆栈跟踪信息的字符串
            error_msg = traceback.format_exc()

            # 将错误信息写入文件
            with open(f'{object_name_output_log}/{type_}_serious_error_log.txt', 'w', encoding='utf-8') as f:
                f.write(error_msg)
            if "can't encode character" in error_msg:
                pass
            else:
                win32api.MessageBox(None, f'严重错误:{err}，程序:{type_}', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)
        n += 1





def extract_and_decode_plugin_params(url_param):
    plugin_params_decoded = urllib.parse.unquote(url_param)
    plugin_name = plugin_params_decoded.split(';')[0].split('=')[-1]
    plugin_params = ';'.join(plugin_params_decoded.split(';')[1:])
    # print(plugin_name,plugin_params)
    return plugin_name, plugin_params

def main_proxy_log():
    # 确保目录存在
    os.makedirs(object_name_output_log, exist_ok=True)

    # 构建文件路径
    log_file = f"{object_name_output_log}/{type_}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_output_log.txt"

    class Logger:
        def __init__(self, log_file, terminal):
            self.terminal = terminal
            self.log = open(log_file, "a", encoding="utf-8", buffering=1)

        def write(self, message):
            if not message:
                return
            try:
                self.terminal.write(message)
                self.terminal.flush()
            except Exception:
                pass
            self.log.write(message)
            self.log.flush()

        def flush(self):
            try:
                self.terminal.flush()
            except Exception:
                pass
            self.log.flush()

        def isatty(self):
            return getattr(self.terminal, "isatty", lambda: False)()

    # 使用示例
    # if __name__ == "__main__":
    # 重定向输出到控制台和日志文件
    original_stdout, original_stderr = sys.stdout, sys.stderr
    sys.stdout = Logger(log_file, original_stdout)
    sys.stderr = Logger(log_file, original_stderr)
    print(f"[PORT-DEBUG] 日志文件: {os.path.abspath(log_file)}")
    print(f"[PORT-DEBUG] 程序身份: type={type_}, python_pid={os.getpid()}, exe={exe_name_path}, cwd={os.getcwd()}")
    main_proxy()

    # 可选：恢复标准输出
    # sys.stdout = sys.__stdout__


if __name__ == "__main__":
    # main_proxy()
    main_proxy_log()
    # get_config_informationurl(10806)
    # get_config_informationurl3(10806)
    # print(parse_ssr('ssr://MjAwMTpiYzg6MTIwMzoxMDY6OjMwMTo2MDA2NjphdXRoX2NoYWluX2E6Y2hhY2hhMjAtaWV0Zjp0bHMxLjJfdGlja2V0X2F1dGg6Wkc5dVozUmhhWGRoYm1jdVkyOXQvP29iZnNwYXJhbT0mcmVtYXJrcz1VMU5TNklxQzU0SzVMV2x3ZGpZ'))
