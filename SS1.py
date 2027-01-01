#!/usr/bin/env python
# -*- coding: UTF-8 -*-
# import json
import json
import re
import subprocess
import threading
import urllib.parse
# import asyncio
import win32con
from DrissionPage._configs.chromium_options import ChromiumOptions
from DrissionPage._pages.chromium_page import ChromiumPage
from bs4 import BeautifulSoup
import base64
import os
import time
import traceback
import urllib3
import win32api
import psutil
import requests
import mirror_fallback
mirror_fallback.patch_requests()  # 镜像触发 Error 1027 限流时自动回退原始源地址
from tqdm import tqdm
import logging
import cmd_on_color
from log_trim_guard import AsyncFileLogger
from urllib.parse import unquote
# from SS2 import get_config_information as get_config_informationurl_SS2
from datetime import datetime
from collections import deque

from download_files import download_file
from notification_simulator import show_notification
from run_port_exe import run_exe
from upload_node import upload
# 需要排除的加密方式，在这里添加即可（精确匹配，忽略大小写）
# 注意：必须精确匹配，不能用子串匹配，否则 'chacha20'/'chacha20-poly1305'
# 会把 chacha20-ietf-poly1305、2022-blake3-chacha20-poly1305 等合法节点一并误杀
EXCLUDED_METHODS = {
    'blake3-aes-256-gcm',
    'xchacha20-ietf-poly1305',
    '2022-blake3-aes-128-gcm',
}

# 部分免费节点把加密方式写成旧别名，sslocal(shadowsocks-rust) 只认标准名，
# 这里统一映射为标准写法，避免被误判为“无法解析”
METHOD_ALIASES = {
    'chacha20-poly1305': 'chacha20-ietf-poly1305',
}


def normalize_method(method):
    """把加密方式统一成小写标准名（同时处理别名）。"""
    if not isinstance(method, str):
        return method
    normalized = method.strip().lower()
    return METHOD_ALIASES.get(normalized, normalized)


def is_method_excluded(method):
    """判断加密方式是否在排除列表中（精确匹配，忽略大小写和首尾空白）。"""
    if not isinstance(method, str):
        return False
    normalized = method.strip().lower()
    return normalized in {m.strip().lower() for m in EXCLUDED_METHODS}


def dedup_config_entries(config_entries, label="去重"):
    """
    最终节点去重：按 (server, server_port, method, password) 判定同一节点，
    备注不同、来源不同但实际是同一节点的条目只保留第一条，保持原有顺序。
    """
    seen = set()
    unique_entries = []
    removed = 0

    for entry in config_entries:
        key = None
        try:
            obj = json.loads(entry)
            if isinstance(obj, dict) and obj.get("server"):
                key = (
                    str(obj.get("server", "")).strip().lower(),
                    str(obj.get("server_port", "")).strip(),
                    str(obj.get("method", "")).strip().lower(),
                    str(obj.get("password", "")).strip(),
                )
        except Exception:
            key = None

        if key is None:
            # 非标准 JSON 条目退化为整段文本判重
            key = ("raw", str(entry).strip())

        if key in seen:
            removed += 1
            continue

        seen.add(key)
        unique_entries.append(entry)

    print(f"{label}: 原始 {len(config_entries)} 条，去重移除 {removed} 条，保留 {len(unique_entries)} 条")
    return unique_entries


# 2022-blake3 系列要求的密钥字节长度（sslocal 启动时会严格校验，不合法会导致整份配置加载失败）
SHADOWSOCKS_2022_KEY_LENGTHS = {
    '2022-blake3-aes-128-gcm': 16,
    '2022-blake3-aes-256-gcm': 32,
    '2022-blake3-chacha20-poly1305': 32,
}


def is_valid_2022_key(method, password):
    """校验 2022-blake3 密钥：必须是正确字节长度的 Base64；多用户形式为 server_key:user_key。"""
    if not isinstance(method, str):
        return True
    key_len = SHADOWSOCKS_2022_KEY_LENGTHS.get(method.strip().lower())
    if key_len is None:
        return True
    if not isinstance(password, str) or not password.strip():
        return False
    for part in password.strip().split(':'):
        part = part.strip()
        if not part:
            return False
        try:
            raw = base64.b64decode(part + '=' * (-len(part) % 4), validate=True)
        except Exception:
            return False
        if len(raw) != key_len:
            return False
    return True


def remove_invalid_2022_entries(config_entries, label="非法2022密钥清理"):
    """
    提前剔除密钥长度不合法的 2022-blake3 节点。
    这类节点会让 sslocal 直接报 invalid key length 并加载整份配置失败。
    """
    kept = []
    removed = []
    for entry in config_entries:
        try:
            obj = json.loads(entry)
        except Exception:
            kept.append(entry)
            continue
        method = str(obj.get("method", ""))
        password = str(obj.get("password", ""))
        if method.strip().lower() in SHADOWSOCKS_2022_KEY_LENGTHS and not is_valid_2022_key(method, password):
            removed.append(f"{obj.get('server')}:{obj.get('server_port')}({method})")
            continue
        kept.append(entry)
    if removed:
        print(f"{label}: 移除 {len(removed)} 条非法 2022-blake3 节点 -> " + "; ".join(removed))
    else:
        print(f"{label}: 未发现非法 2022-blake3 节点")
    return kept


def is_unspecified_address(server):
    """判断是否为 0.0.0.0 / :: 等未指定地址（sslocal 会报 config integrity check failed 并拒绝整份配置）。"""
    if not isinstance(server, str):
        return True
    host = server.strip()
    if not host:
        return True
    try:
        import ipaddress
        return ipaddress.ip_address(host).is_unspecified
    except ValueError:
        # "0"、"0.0"、":" 之类非标准全零写法同样视为未指定地址
        return bool(re.fullmatch(r'[0.:]+', host))


def diagnose_ss_failure(ss_url):
    """无法解析时给出具体原因，避免日志里只剩笼统的“无法解析URL”。"""
    try:
        text = str(ss_url).strip()
        if not text.lower().startswith("ss://"):
            return "不是 ss:// 链接"
        body = text[5:].strip()
        if "#" in body:
            body = body.split("#", 1)[0]
        if "?" in body:
            body = body.split("?", 1)[0]
        body = body.strip()
        if not body:
            return "链接内容为空"
        if "@" in body:
            _, endpoint = body.rsplit("@", 1)
            endpoint = endpoint.strip().strip("/")
            if not endpoint:
                return "缺少 server:port（@ 后为空）"
            host = endpoint.rsplit(":", 1)[0].strip("[]")
            if is_unspecified_address(host):
                return f"服务器地址 {host or '空'} 为未指定地址（0.0.0.0/::），sslocal 会拒绝加载"
            return "server/端口/加密方式/密码字段不合法"
        # 没有 @：尝试 Base64 解码，判断是不是其它协议 JSON 套了 ss:// 前缀
        decoded = ""
        try:
            padded = body + "=" * (-len(body) % 4)
            decoded = base64.b64decode(padded.encode("ascii"), validate=True).decode("utf-8", "replace").strip()
        except Exception:
            decoded = ""
        if decoded.startswith("{"):
            return "内容为 vmess/v2ray 等其它协议 JSON，非 Shadowsocks 节点"
        if decoded:
            return "Base64 内容缺少 @server:port"
        return "格式无法识别"
    except Exception:
        return "格式无法识别"
today = time.strftime('%Y%m%d', time.localtime(time.time()))
# from GoflywayTools import check_proxy_connection
# import yaml
logging.captureWarnings(True)  # 强制取消证书验证警告

# url1 = "https://www.cfmem.com/"  # ss
# url1 = "https://clashgithub.com/"  # ss



url1_list = ["https://ghfile.geekertao.top/https://raw.githubusercontent.com/ripaojiedian/freenode/refs/heads/main/sub",
            "https://ghfile.geekertao.top/https://raw.githubusercontent.com/hello-world-1989/v2-sub/refs/heads/main/end-gfw-together-ss",
             "https://ghfile.geekertao.top/https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/refs/heads/master/list_raw.txt",
             "https://ghfile.geekertao.top/https://raw.githubusercontent.com/MohammadBahemmat/V2ray-Collector/refs/heads/main/servers/ss_servers.txt",
             "https://ghfile.geekertao.top/https://raw.githubusercontent.com/nodesfree/clashnode/refs/heads/main/subscribe/v2ray.txt",
             "https://ghfile.geekertao.top/https://raw.githubusercontent.com/shabane/kamaji/refs/heads/master/hub/best.txt",

             ]#备用 可筛选可用的ss   镜像网站
url1_source_list = [
                    "https://raw.githubusercontent.com/ripaojiedian/freenode/refs/heads/main/sub",
                    "https://raw.githubusercontent.com/hello-world-1989/v2-sub/refs/heads/main/end-gfw-together-ss",
                    "https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/refs/heads/master/list_raw.txt",
                    "https://raw.githubusercontent.com/MohammadBahemmat/V2ray-Collector/refs/heads/main/servers/ss_servers.txt",
                    "https://raw.githubusercontent.com/nodesfree/clashnode/refs/heads/main/subscribe/v2ray.txt",
                    "https://raw.githubusercontent.com/shabane/kamaji/refs/heads/master/hub/best.txt",

                    ]#备用 可筛选可用的ss   原生网站
yesterday = time.strftime('%Y/%m/%d', time.localtime(time.time() - 86400))
url2_list = [

             f"https://freenode.yoyapai.com/{yesterday}-yoyapai.com-ssrv2ray-vpnmianfeijiedian.txt",
             f"https://clashgithub.com/clashnode-{time.strftime('%Y%m%d', time.localtime(time.time()))}.html",
             ]#备用 可筛选可用的ss   镜像网站
url2_source_list = [

                    f"https://freenode.yoyapai.com/{yesterday}-yoyapai.com-ssrv2ray-vpnmianfeijiedian.txt",
                    f"https://clashgithub.com/clashnode-{time.strftime('%Y%m%d', time.localtime(time.time()))}.html",
                    ]#备用 可筛选可用的ss   原生网站



# url3 = "https://github.com/aiboboxx/v2rayfree"#备用  可用的ss
url3_source = f"https://raw.githubusercontent.com/free-nodes/v2rayfree/refs/heads/main/v{time.strftime('%Y%m%d', time.localtime(time.time()))}"
url3 = f"https://ghfile.geekertao.top/https://raw.githubusercontent.com/free-nodes/v2rayfree/refs/heads/main/v{time.strftime('%Y%m%d', time.localtime(time.time()))}"#备用  可用的ss 多  9小时更新


type_ = os.path.basename(__file__).replace('.py', '')
# open_Shadowsocks1 = os.getcwd() + fr'\{type_}\Shadowsocks1.exe'
# print('open_Shadowsocks128',open_Shadowsocks1)
pid = os.getpid()#当前进程的PID
# object_name = fr'{os.getcwd()}\{type_}'
object_name = fr'{os.getcwd()}'
isExists = os.path.exists(object_name)
# 判断结果
if not isExists:
    # 如果不存在则创建目录
    os.makedirs(object_name)
    print(object_name + ' 目录创建成功')


# 日志目录处理（使用快速路径操作）
object_name_output_log = os.path.join(object_name, f"{type_}_output_log")
os.makedirs(object_name_output_log, exist_ok=True)
exe_name = f"sslocal_{type_}.exe"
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
    f.close()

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
    print('下载图片的地址为：' + str(url))
    print('下载本地的路径为：' + str(file_path))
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


def kill_exe(exe_name = exe_name):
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
                if exe_name in p.name() :
                    not_kill_list.append('未杀死！')
                    #os.system("taskkill /PID " + str(p.pid))
                    #os.system('taskkill /pid ' + str(p.pid) + ' /f')
                else:
                    pass
            except:
                pass

        if len(not_kill_list) != 0:
            print(f'终止{exe_name}失败！准备开始重新终止！')
            try:
                #os.system("taskkill /PID " + str(p.pid))
                #os.system('taskkill /pid ' + str(p.pid) + ' /f')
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
def start_exe(local_port, run_type='单独', err_node_number=1,show_notification_state = True):
    global port88_err_num
    if run_type=='所有':
        exe_name = f"sslocal_all.exe"
    else:
        exe_name = f"sslocal_{type_}.exe"
    exe_name_path = fr"{object_name}\{exe_name}"
    print(f'开始启动{exe_name}')
    # if '表示子进程已经终止' in state:
    #     today_num = time.strftime('%Y%m%d%H%M%S', time.localtime(time.time()))
    #     cmd_on_color.printRed(f"{today_num} 程序被杀死，准备重启！105")
    #     state = start_exe(local_port,run_type)
    # print(f'开始启动{exe_name}')
    file_path = object_name + fr'\{type_}_configs_port{local_port}.json'  # 替换为实际文件路径
    state = f'不可以上网'
    if os.path.exists(file_path):
        if os.path.isfile(file_path):
            print(f"文件 '{file_path}' 存在")
            # cmd = f'"{exe_name_path}" -c "{object_name}\\{type_}_configs_port{local_port}.json" -vvv'
            cmd = f'"{exe_name_path}" -c "{object_name}\\{type_}_configs_port{local_port}.json"'
            state = str(run_exe(local_port, run_type,cmd,object_name_output_log,type_,exe_name,pid,exe_name_path,err_node_number,show_notification_state))
            if '表示子进程已经终止' in state or '端口冲突' in state:
                port88_err_num += 1
                print('port88_err_num200', port88_err_num)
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
    import datetime
    cmd_on_color.printCya(f"{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}||state222=={state}")
    return state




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







# ================= Base64 解码 =================

def safe_b64decode(data):

    if not data:
        return None

    data = data.strip()

    data = re.sub(r'[^A-Za-z0-9+/=_-]', '', data)

    data = data.replace('-', '+').replace('_', '/')

    padding = len(data) % 4

    if padding:
        data += '=' * (4 - padding)

    try:
        return base64.b64decode(data).decode('utf-8')
    except:
        try:
            return base64.b64decode(data).decode('latin1')
        except:
            return None

# ==================== 安全 Base64 解码 ====================

def safe_b64decode_bytes(data):
    if not data:
        return None

    cleaned = re.sub(r'[^A-Za-z0-9+/=_-]', '', data)
    cleaned = cleaned.replace('-', '+').replace('_', '/')

    missing = len(cleaned) % 4
    if missing:
        cleaned += '=' * (4 - missing)

    try:
        return base64.b64decode(cleaned)
    except:
        try:
            return base64.urlsafe_b64decode(cleaned)
        except:
            return None


def safe_b64decode_str(data):

    b = safe_b64decode_bytes(data)

    if b is None:
        return None

    for enc in ["utf-8", "gbk", "latin1"]:
        try:
            return b.decode(enc)
        except:
            pass

    return None

# ==================== 参数验证 ====================

def validate_params(method, password, server, port):

    try:
        port = int(port)
        if not (1 <= port <= 65535):
            return False
    except:
        return False

    if not password:
        return False

    if not server:
        return False

    return True
# ==================== 默认加密 ====================

DEFAULT_METHODS = [
    "chacha20-ietf-poly1305",
    "aes-256-gcm",
    "aes-256-cfb",
    "aes-128-gcm",
    "aes-128-cfb",
    "rc4-md5",
]


VALID_METHODS = {
    "aes-256-gcm",
    "aes-128-gcm",
    "chacha20-ietf-poly1305",
    "aes-256-cfb",
    "aes-128-cfb",
    "rc4-md5",
    "none",
}

# ================= 参数校验 =================

def validate(method, password, server, port):

    if not password:
        return False

    try:
        port = int(port)
        if not (1 <= port <= 65535):
            return False
    except:
        return False

    if not server:
        return False

    return True


# ================= server:port 解析 =================

def parse_server_port(server_part):

    if server_part.startswith("["):

        end = server_part.index("]")

        server = server_part[1:end]

        port = server_part[end + 2:]

    else:

        parts = server_part.rsplit(":", 1)

        if len(parts) != 2:
            return None, None

        server, port = parts

    return server, port


# ================= auth 解析 =================

def parse_auth(auth):

    method = None
    password = None

    if ":" in auth:

        method, password = auth.split(":", 1)

        if method not in VALID_METHODS:

            password = method + ":" + password
            method = None

    else:

        password = auth

    return method, password


def parse_ss_url(ss_url):
    """解析 Shadowsocks 链接。参数无效、格式错误或解析失败时返回 None。"""
    import base64
    import binascii
    import ipaddress
    import json
    import re
    from urllib.parse import unquote, parse_qs

    INVALID_VALUES = {"", "null", "none", "undefined", "nil"}

    def is_valid_value(value):
        """拒绝空字符串和明显的无效占位值。"""
        return (
            isinstance(value, str)
            and bool(value.strip())
            and value.strip().lower() not in INVALID_VALUES
        )

    def decode_b64(text):
        """解码 Base64 包装层，不对已经识别的密码再次解码。"""
        if not isinstance(text, str):
            return None

        text = unquote(text.strip())
        if not text:
            return None

        candidates = [
            text,
            text.replace("-", "+").replace("_", "/"),
        ]

        for candidate in dict.fromkeys(candidates):
            candidate = re.sub(r"\s+", "", candidate)

            if not candidate or len(candidate) % 4 == 1:
                continue

            candidate += "=" * (-len(candidate) % 4)

            try:
                raw = base64.b64decode(
                    candidate.encode("ascii"),
                    validate=True,
                )
                return raw.decode("utf-8")
            except (ValueError, UnicodeError, binascii.Error):
                continue

        return None

    def parse_host_port(endpoint):
        """解析域名、IPv4、[IPv6]:port，并检查端口范围。"""
        if not isinstance(endpoint, str):
            return None, None

        endpoint = endpoint.strip().split("/", 1)[0]
        if not endpoint:
            return None, None

        if endpoint.startswith("["):
            match = re.fullmatch(r"\[([^\]]+)\]:(\d+)", endpoint)
            if not match:
                return None, None

            host, port_text = match.groups()

            try:
                ipaddress.IPv6Address(host)
            except ValueError:
                return None, None
        else:
            if endpoint.count(":") != 1:
                return None, None

            host, port_text = endpoint.rsplit(":", 1)

        if not port_text.isdigit():
            return None, None

        port = int(port_text)
        if not 1 <= port <= 65535:
            return None, None

        host = host.strip()
        # 兼容源站把 IP 前段打码的写法（如 ****172.111.36.9），* 不是合法主机字符
        host = host.strip("*").strip()
        if not host or any(c.isspace() for c in host):
            return None, None

        try:
            ip_obj = ipaddress.ip_address(host)
            # 0.0.0.0 / :: 等未指定地址是无效占位节点，sslocal 会据此拒绝整份配置
            if ip_obj.is_unspecified:
                return None, None
            host = str(ip_obj)
        except ValueError:
            if any(c in host for c in "/?#@[]"):
                return None, None

            try:
                host = (
                    host.rstrip(".")
                    .encode("idna")
                    .decode("ascii")
                    .lower()
                )
            except UnicodeError:
                return None, None

            if not host or len(host) > 253:
                return None, None

            for label in host.split("."):
                if (
                    not label
                    or len(label) > 63
                    or label.startswith("-")
                    or label.endswith("-")
                    or not re.fullmatch(r"[A-Za-z0-9-]+", label)
                ):
                    return None, None

        return host, port

    def looks_like_non_ss(text):
        """拒绝误装在 SS 链接中的其他协议 JSON。"""
        if not isinstance(text, str):
            return True

        text = text.lstrip("\ufeff \t\r\n")

        if not text.startswith("{"):
            return False

        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                keys = {
                    "add", "id", "net", "tls", "v",
                    "ps", "scy", "sni", "alpn",
                }
                if keys.intersection(obj):
                    return True
        except (ValueError, TypeError):
            pass

        return bool(re.match(
            r'^\{\s*"(?:add|id|net|tls|v|ps|scy|sni|alpn)"\s*:',
            text,
            re.IGNORECASE,
        ))

    def valid_method(method):
        """只接受当前 Shadowsocks 客户端支持的加密方式。"""
        if not isinstance(method, str):
            return False

        method = method.strip().lower()

        supported_methods = {
            "plain", "none", "table",
            "rc4-md5", "rc4",

            "aes-128-ctr", "aes-192-ctr", "aes-256-ctr",

            "aes-128-cfb", "aes-128-cfb1",
            "aes-128-cfb8", "aes-128-cfb128",
            "aes-192-cfb", "aes-192-cfb1",
            "aes-192-cfb8", "aes-192-cfb128",
            "aes-256-cfb", "aes-256-cfb1",
            "aes-256-cfb8", "aes-256-cfb128",

            "aes-128-ofb", "aes-192-ofb", "aes-256-ofb",

            "camellia-128-ctr", "camellia-192-ctr",
            "camellia-256-ctr",

            "camellia-128-cfb", "camellia-128-cfb1",
            "camellia-128-cfb8", "camellia-128-cfb128",
            "camellia-192-cfb", "camellia-192-cfb1",
            "camellia-192-cfb8", "camellia-192-cfb128",
            "camellia-256-cfb", "camellia-256-cfb1",
            "camellia-256-cfb8", "camellia-256-cfb128",

            "camellia-128-ofb", "camellia-192-ofb",
            "camellia-256-ofb",

            "chacha20-ietf",

            "aes-128-gcm", "aes-256-gcm",
            "chacha20-ietf-poly1305",

            "2022-blake3-aes-128-gcm",
            "2022-blake3-aes-256-gcm",
            "2022-blake3-chacha20-poly1305",
            "xchacha20-ietf-poly1305",
        }

        return method in supported_methods

    def valid_password(password):
        """
        验证密码是否存在。
        不对密码做 Base64 解码，避免改变合法密码。
        """
        if not isinstance(password, str):
            return False

        password = password.strip()

        if not password or password.lower() in INVALID_VALUES:
            return False

        # 防止将其他协议链接或 JSON 当作密码。
        if password.startswith("{"):
            return False

        if password.lower().startswith((
            "ss://", "ssr://", "vless://",
            "vmess://", "trojan://",
        )):
            return False

        return True

    def parse_auth(auth, depth=0):
        """解析认证字段，优先保留已识别的原始密码。"""
        if not isinstance(auth, str) or depth > 4:
            return None, None

        auth = unquote(auth.strip())

        if not auth or looks_like_non_ss(auth):
            return None, None

        # 优先解析原始 method:password。
        # 一旦匹配成功，不再对 password 进行 Base64 解码。
        if ":" in auth:
            method, password = auth.split(":", 1)
            method = normalize_method(method)
            password = password.strip()

            if valid_method(method) and valid_password(password):
                return method, password

        # 原始认证字段不符合格式，才尝试解码其包装层。
        decoded = decode_b64(auth)
        if not decoded:
            return None, None

        decoded = decoded.strip()

        if looks_like_non_ss(decoded):
            return None, None

        # 解码结果是另一层 SS 链接时，继续识别嵌套格式。
        if decoded.lower().startswith("ss://"):
            inner = decoded[5:].strip()

            if "#" in inner:
                inner = inner.split("#", 1)[0]

            if "?" in inner:
                inner = inner.split("?", 1)[0]

            if "@" in inner:
                inner = inner.rsplit("@", 1)[0]

            return parse_auth(inner, depth + 1)

        # 认证字段解码后，若得到合法的 method:password，
        # 直接保留密码文本，不再对密码单独解码。
        if ":" in decoded:
            method, password = decoded.split(":", 1)
            method = normalize_method(method)
            password = password.strip()

            if valid_method(method) and valid_password(password):
                return method, password

        # 仍无法识别时，继续尝试有限层数的包装。
        if depth < 4:
            return parse_auth(decoded, depth + 1)

        return None, None

    def build_result(auth_part, endpoint, remark="", plugin=""):
        """统一校验所有必要字段，任何一项无效都返回 None。"""
        server, port = parse_host_port(endpoint)

        if not server or port is None:
            return None

        method, password = parse_auth(auth_part)

        if not valid_method(method) or not valid_password(password):
            return None

        return {
            "method": method,
            "password": password,
            "server": server,
            "port": port,
            "remark": remark,
            "plugin": plugin,
        }

    def parse_link(link, depth=0):
        """解析完整 SS URL，支持现代格式、旧格式及嵌套包装。"""
        if depth > 4 or not isinstance(link, str):
            return None

        link = link.strip()

        if not link.lower().startswith("ss://"):
            return None

        body = link[5:].strip()
        if not body:
            return None

        remark = ""

        if "#" in body:
            body, fragment = body.split("#", 1)
            remark = unquote(fragment)

        query = ""
        if "?" in body:
            body, query = body.split("?", 1)

        plugin = ""

        if query:
            try:
                params = parse_qs(query, keep_blank_values=True)
                plugin = params.get("plugin", [""])[0]
            except (ValueError, TypeError):
                return None

        body = body.strip()

        if not body:
            return None

        # SIP002 格式：认证字段 @ 服务器地址:端口
        if "@" in body:
            auth_part, endpoint = body.rsplit("@", 1)

            return build_result(
                auth_part,
                endpoint,
                remark,
                plugin,
            )

        # 旧式格式：整个认证字段和服务器地址一起 Base64 编码。
        decoded = decode_b64(body)

        if not decoded:
            return None

        decoded = decoded.strip()

        if looks_like_non_ss(decoded):
            return None

        # 如果整个解码结果仍是 SS URL，递归解析。
        if decoded.lower().startswith("ss://"):
            result = parse_link(decoded, depth + 1)

            if result is None:
                return None

            if remark:
                result["remark"] = remark

            if plugin:
                result["plugin"] = plugin

            return result

        if "@" not in decoded:
            return None

        auth_part, endpoint = decoded.rsplit("@", 1)

        return build_result(
            auth_part,
            endpoint,
            remark,
            plugin,
        )

    try:
        if not isinstance(ss_url, str):
            return None

        result = parse_link(ss_url)

        if result is None:
            return None

        # 最终安全检查，防止无效参数混入返回结果。
        if (
            not valid_method(result.get("method"))
            or not valid_password(result.get("password"))
            or not isinstance(result.get("server"), str)
            or not result["server"].strip()
            or result["server"].strip().lower() in INVALID_VALUES
            or not isinstance(result.get("port"), int)
            or isinstance(result.get("port"), bool)
            or not 1 <= result["port"] <= 65535
        ):
            return None

        return result

    except Exception:
        return None



def parse_ss_url_old2(ss_url):

    try:

        ss_url = ss_url.strip().strip("'\"")

        if not ss_url.startswith("ss://"):
            return None

        ss_url = ss_url[5:]

        # ---------- remark ----------

        remark = ""

        if "#" in ss_url:

            ss_url, remark = ss_url.split("#", 1)

            remark = unquote(remark)

        # ---------- plugin ----------

        plugin = None

        if "?plugin=" in ss_url:

            ss_url, plugin = ss_url.split("?plugin=", 1)

            plugin = unquote(plugin)

        # ---------- Base64整段 ----------

        if "@" not in ss_url:

            decoded = safe_b64decode_str(ss_url)

            if not decoded:
                return None

            ss_url = decoded

        # ---------- 拆分 auth 和 server ----------

        if "@" not in ss_url:
            return None

        auth_part, server_part = ss_url.split("@", 1)

        # ⭐⭐⭐ 新增逻辑：Base64 auth 自动识别 ⭐⭐⭐

        if ":" not in auth_part:

            decoded = safe_b64decode_str(auth_part)

            if decoded and ":" in decoded:

                auth_part = decoded

        # ---------- 解析 auth ----------

        if ":" in auth_part:

            method, password = auth_part.split(":", 1)

            if method not in VALID_METHODS:

                password = method + ":" + password
                method = None

        else:

            method = None
            password = auth_part

        # ---------- server ----------

        server_part = server_part.split("/")[0]

        if server_part.startswith("["):

            end = server_part.index("]")

            server = server_part[1:end]

            port = server_part[end + 2:]

        else:

            parts = server_part.rsplit(":", 1)

            if len(parts) != 2:
                return None

            server, port = parts

        # ---------- 自动 method ----------

        if method is None:

            for m in DEFAULT_METHODS:

                if validate_params(m, password, server, port):

                    method = m
                    break

        # ---------- 最终验证 ----------

        if not validate_params(method, password, server, port):
            return None

        return {
            "method": method,
            "password": password,
            "server": server,
            "port": port,
            "remark": remark,
            "plugin": plugin
        }

    except Exception as e:

        print("解析错误:", e)
        traceback.print_exc()

        return None





def Drission_get_Page(url):
    co = ChromiumOptions()
    # 关键参数
    co.set_argument('--app=data:,')
    co.set_argument('--disable-blink-features=AutomationControlled')
    co.set_argument('--window-position=-32000,-32000')
    # 伪装 webdriver
    co.set_user_agent(
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/122.0.0.0 Safari/537.36'
    )
    # 可选：关闭图片加载（更快）
    co.set_argument('--disable-images')
    page = ChromiumPage(co)
    page.get(url)
    page.wait.doc_loaded()
    html = page.html
    page.quit()
    return html


def get_ss(ss_url=f'https://v2rayse.com/fs/public/{today}/kdfbypk.txt'):
    # import requests
    proxies = {"http": "socks5h://127.0.0.1:" + '0', "https": "socks5h://127.0.0.1:" + '0'}
    # proxy_port_list = [0,88, 8100, 10801, 10802, 10805, 10806, 10822, 10999]
    proxy_port_list = [0,88, 8100, 10801, 10802, 10805, 10806, 10822, 10999]
    response = -1
    for proxy_ports in proxy_port_list:
        # if int(proxy_port) == proxy_ports :#指定代理
        # print('走代理,IP:', proxy_ports)
        proxies = {"http": "socks5h://127.0.0.1:" + str(proxy_ports), "https": "socks5h://127.0.0.1:" + str(proxy_ports)}
        np1 = 0
        np2 = 0
        np3 = 0
        while True:
            try:
                cookies = {
                    'nuxt-session': 'Fe26.2**f0e406bcc05cd71e99ec81ddefadb9b36aca2a692b0ac40279855f7f3bb3ab28*3sTC-ndjR7s2GmXHvlvQuA*ppcRjzv0u8IUwz7Xe17jx32rMhDuukkI3CnjJ8vhlz8gOuWKz594k4Av2XetOGlahFAJTJx6ti-7UC1ae4ghaX11BKTVJKcT9mFTugYhCsk1RPPj4KrM47Rv9zPOkbZc**158aeafd34f349434362cf1b5ed2b97ce7889eebfd5756f3350533a00ad5ed78*Hs7XLDDcITZgZp2wUCSBE6djD0YvYTHp8v20j31nKkA',
                    'i18n_redirected': 'zh',
                    'FCCDCF': '%5Bnull%2Cnull%2Cnull%2C%5B%22CQfQQUAQfQQUAEsACBZHCRFoAP_gAEPgAARoK1IB_C7EbCFCiDJ3IKMEMAhHABBAYsAwAAYBAwAADBIQIAQCgkEYBASAFCACCAAAKASBAAAgCAAAAUAAIAAFAABAAAwAIBAIIAAAgAAAAEAIAAAACIAAEQCAAAAEAEAAkAgAAAIASAAAAAAAAACBAAAAAAAAAAAAAAAABAEAAQAAQAAAAAAAiAAAAAAAABAIAAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAABAAAAAAAQWEQD-F2I2EKFEGCuQUYIYBCuACAAxYBgAAwCBgAAGCQgQAgFJIIkCAEAIEAAEAAAQAgCAABQEBAAAIAAAAAqAACAABgAQCAQAIABAAAAgIAAAAAAEQAAIgEAAAAIAIABABAAAAQAkAAAAAAAAAECAAAAAAAAAAAAAAAAAAIAAEABgAAAAAABEAAAAAAAACAQIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAA.ILCIB_C7EbCFCiDJ3IKMEMAhXABBAYsAwAAYBAwAADBIQIAQCkkEaBASAFCACCAAAKASBAAAoCAgAAUAAIAAVAABAAAwAIBAIIEAAgAAAQEAIAAAACIAAEQCAAAAEAEAAkAgAAAIASAAAAAAAAACBAAAAAAAAAAAAAAAABAEAASAAwAAAAAAAiAAAAAAAABAIEAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAABAAAAAAAQAAAE%22%2C%222~61.89.122.161.184.196.230.314.442.445.494.550.576.827.1029.1033.1046.1047.1051.1097.1126.1166.1301.1342.1415.1725.1765.1942.1958.1987.2068.2072.2074.2107.2213.2219.2223.2224.2328.2331.2387.2416.2501.2567.2568.2575.2657.2686.2778.2869.2878.2908.2920.2963.3005.3023.3126.3234.3235.3253.3309.3731.6931.8931.13731.15731.33931~dv.%22%2C%22E7C28E42-3C5E-41AB-AB30-A6C940FA6C14%22%5D%2Cnull%2Cnull%2C%5B%5B32%2C%22%5B%5C%227f8eb31e-b441-48af-9070-edef29f0ab1d%5C%22%2C%5B1770472636%2C212000000%5D%5D%22%5D%5D%5D',
                    '__gads': 'ID=0d42cc2cf63f9a23:T=1770472630:RT=1770512247:S=ALNI_MbE_vddkiRnECnMkWaXJ_Sfzl4mqg',
                    '__gpi': 'UID=0000131254a85703:T=1770472630:RT=1770512247:S=ALNI_MZA9g7pgKD2A3dynTJcMrnY6ezvFw',
                    '__eoi': 'ID=0e5d93d4c8fd02ee:T=1770472630:RT=1770512247:S=AA-AfjZGthmJ_H6IJzJls1GJZZxv',
                    'FCNEC': '%5B%5B%22AKsRol_dpbs00AvkTPvr6tEXMXhCVyJ0HQleflrK4qfTRCQICnzFFsKyImXXUA0ow_nleHHJopiM0WnWNcv1PZtNegu5-IPU6FCpQrYY3-l9tcOuCeuzQZl-DXFAkJwyN7X8lv77nBi3ghFUmZ-472Qi93v1Pt8K8g%3D%3D%22%5D%5D',
                }

                headers = {
                    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                    'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
                    'cache-control': 'max-age=0',
                    'priority': 'u=0, i',
                    'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Microsoft Edge";v="144"',
                    'sec-ch-ua-mobile': '?0',
                    'sec-ch-ua-platform': '"Windows"',
                    'sec-fetch-dest': 'document',
                    'sec-fetch-mode': 'navigate',
                    'sec-fetch-site': 'same-origin',
                    'sec-fetch-user': '?1',
                    'upgrade-insecure-requests': '1',
                    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36 Edg/144.0.0.0',
                    # 'cookie': 'nuxt-session=Fe26.2**f0e406bcc05cd71e99ec81ddefadb9b36aca2a692b0ac40279855f7f3bb3ab28*3sTC-ndjR7s2GmXHvlvQuA*ppcRjzv0u8IUwz7Xe17jx32rMhDuukkI3CnjJ8vhlz8gOuWKz594k4Av2XetOGlahFAJTJx6ti-7UC1ae4ghaX11BKTVJKcT9mFTugYhCsk1RPPj4KrM47Rv9zPOkbZc**158aeafd34f349434362cf1b5ed2b97ce7889eebfd5756f3350533a00ad5ed78*Hs7XLDDcITZgZp2wUCSBE6djD0YvYTHp8v20j31nKkA; i18n_redirected=zh; FCCDCF=%5Bnull%2Cnull%2Cnull%2C%5B%22CQfQQUAQfQQUAEsACBZHCRFoAP_gAEPgAARoK1IB_C7EbCFCiDJ3IKMEMAhHABBAYsAwAAYBAwAADBIQIAQCgkEYBASAFCACCAAAKASBAAAgCAAAAUAAIAAFAABAAAwAIBAIIAAAgAAAAEAIAAAACIAAEQCAAAAEAEAAkAgAAAIASAAAAAAAAACBAAAAAAAAAAAAAAAABAEAAQAAQAAAAAAAiAAAAAAAABAIAAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAABAAAAAAAQWEQD-F2I2EKFEGCuQUYIYBCuACAAxYBgAAwCBgAAGCQgQAgFJIIkCAEAIEAAEAAAQAgCAABQEBAAAIAAAAAqAACAABgAQCAQAIABAAAAgIAAAAAAEQAAIgEAAAAIAIABABAAAAQAkAAAAAAAAAECAAAAAAAAAAAAAAAAAAIAAEABgAAAAAABEAAAAAAAACAQIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAA.ILCIB_C7EbCFCiDJ3IKMEMAhXABBAYsAwAAYBAwAADBIQIAQCkkEaBASAFCACCAAAKASBAAAoCAgAAUAAIAAVAABAAAwAIBAIIEAAgAAAQEAIAAAACIAAEQCAAAAEAEAAkAgAAAIASAAAAAAAAACBAAAAAAAAAAAAAAAABAEAASAAwAAAAAAAiAAAAAAAABAIEAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAABAAAAAAAQAAAE%22%2C%222~61.89.122.161.184.196.230.314.442.445.494.550.576.827.1029.1033.1046.1047.1051.1097.1126.1166.1301.1342.1415.1725.1765.1942.1958.1987.2068.2072.2074.2107.2213.2219.2223.2224.2328.2331.2387.2416.2501.2567.2568.2575.2657.2686.2778.2869.2878.2908.2920.2963.3005.3023.3126.3234.3235.3253.3309.3731.6931.8931.13731.15731.33931~dv.%22%2C%22E7C28E42-3C5E-41AB-AB30-A6C940FA6C14%22%5D%2Cnull%2Cnull%2C%5B%5B32%2C%22%5B%5C%227f8eb31e-b441-48af-9070-edef29f0ab1d%5C%22%2C%5B1770472636%2C212000000%5D%5D%22%5D%5D%5D; __gads=ID=0d42cc2cf63f9a23:T=1770472630:RT=1770512247:S=ALNI_MbE_vddkiRnECnMkWaXJ_Sfzl4mqg; __gpi=UID=0000131254a85703:T=1770472630:RT=1770512247:S=ALNI_MZA9g7pgKD2A3dynTJcMrnY6ezvFw; __eoi=ID=0e5d93d4c8fd02ee:T=1770472630:RT=1770512247:S=AA-AfjZGthmJ_H6IJzJls1GJZZxv; FCNEC=%5B%5B%22AKsRol_dpbs00AvkTPvr6tEXMXhCVyJ0HQleflrK4qfTRCQICnzFFsKyImXXUA0ow_nleHHJopiM0WnWNcv1PZtNegu5-IPU6FCpQrYY3-l9tcOuCeuzQZl-DXFAkJwyN7X8lv77nBi3ghFUmZ-472Qi93v1Pt8K8g%3D%3D%22%5D%5D',
                }

                # response = requests.get(ss_url, cookies=cookies, headers=headers,timeout=8)
                if proxy_ports==0:
                    response = requests.get(ss_url, headers=headers,timeout=(18,18)).text
                else:
                    response = requests.get(ss_url, headers=headers,proxies=proxies,timeout=(18,18),verify=False).text
                # print(response)
                if 'Just a moment' in response:
                    # response = Drission_get_Page(ss_url)
                    pass
                break
            except Exception as err:
                # traceback.print_exc()
                cmd_on_color.printRed(f"获取网站{ss_url}源代码出错，具体原因为：{err}")
                pass
            if np1 > 18:
                cmd_on_color.printRed(f'获取网站{ss_url}源代码最终出错，请检测！')
                # win32api.MessageBox(None, f'获取网站{url}源代码最终出错，请检测！', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)
                break
            np1 += 1
            time.sleep(8)
        if response != -1:
            break
    soup = BeautifulSoup(str(response), 'html.parser')  # 文档对象
    # print(soup)
    # 2. 定位__NUXT_DATA__脚本标签（目标Base64串在这个标签里）
    nuxt_script = soup.find('script', id='__NUXT_DATA__')
    if not nuxt_script:
        print("未找到__NUXT_DATA__脚本标签")
    else:
        # 3. 提取脚本内的JSON数据
        nuxt_data_str = nuxt_script.string.strip()
        try:
            # 解析JSON数组（__NUXT_DATA__是数组格式）
            # nuxt_datas = json.loads(nuxt_data_str)
            for i,nuxt_data in enumerate(json.loads(nuxt_data_str)):
                # print('nuxt_data315',nuxt_data)
                if "'url': 392" in str(nuxt_data):
                    base64_str = json.loads(nuxt_data_str)[i+1]
                    return base64_str
            else:
                print("未找到目标Base64串")

        except json.JSONDecodeError as e:
            print(f"JSON解析失败：{e}")

    # 备用方案：如果上述方法失效，直接用正则全局匹配Base64串
    def extract_base64_by_regex(html_str):
        # 匹配以dmxlc3M6Ly8开头的Base64串（长度很长）
        pattern = re.compile(r'dmxlc[A-Za-z0-9+/=]+')
        matches = pattern.findall(html_str)
        if matches:
            return matches[0]  # 返回第一个匹配的长Base64串
        return None

    # 调用备用方案（可选）
    base64_backup = extract_base64_by_regex(str(response))
    if base64_backup:
        print("\n=== 备用方案提取的Base64串 ===")
        # print(base64_backup)
        return base64_backup



def get_config_informationurl1(timeout=2):
    http = urllib3.PoolManager()
    webpage = ''
    yaml_vpn_url = ''
    code_vpn = ''
    ss = ''
    n = 0
    congfig_list = []
    res_list = []
    proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edg/107.0.1418.26"}
    for i,url1 in enumerate(url1_list):# url1_source_list
        try:
            while True:
                today = time.strftime('%Y%m%d', time.localtime(time.time()))
                yesterday = time.strftime('%Y%m%d', time.localtime(time.time() - 86400))
                print('1197使用连接1进行更新！')
                try:
                    if n > 8:
                        print('1198使用AI_all_auto代理88')

                        webpage = requests.get(url1_source_list[i], headers=headers, timeout=8, proxies=proxies)


                    else:
                        print('959不使用代理')
                        webpage = requests.get(url1, headers=headers, timeout=8)

                    if webpage.status_code == 200:
                        cmd_on_color.printGre(f'{url1}连接成功！1230')
                        if 'ripaojiedian' in url1:
                            ss = webpage.text
                            # print('1250ss',ss)
                            b = bytes(ss, encoding='utf-8')
                            res_list += base64.b64decode(b).decode().split('\n')
                        else:
                            res_list += webpage.text.split('\n')
                        break
                    else:
                        cmd_on_color.printRed(f'{url1}连接失败！1232')


                except Exception as err:
                    print(err)
                    print(f'1238连接{url1}错误，8秒后重试！')
                    time.sleep(8)
                # print(n)
                if n >= 18:
                    # os.system('python SS1_ip2.py')
                    break
                n += 1
        except:
            traceback.print_exc()
            cmd_on_color.printRed(f"网址{url1}出错，换下一个1247")


    res_list = list(dict.fromkeys(res_list))
    with open(fr'{type_}_result.txt', 'w+', encoding='utf-8') as f:
        f.write("")
    for vpn_config in res_list:
        if vpn_config[:3] == 'ss:':
            result = parse_ss_url(vpn_config)
            with open(fr'{type_}_result.txt', 'a+', encoding='utf-8') as f:
                f.write(f"{vpn_config}\n{result}\n--------------------------------------------------\n\n\n")
            if result and not is_method_excluded(result['method']):
                method = result['method'].rstrip()
                password = result['password'].rstrip()
                server = result['server'].rstrip()
                server_port = result['port']
                remarks = result['remark'].rstrip()

                # print("1146加密方法:", result['method'])
                # print("密码:", result['password'])
                # print("服务器:", result['server'])
                # print("端口:", result['port'])
                # print("备注:", result['remark'])
                if 'remark_info' in result:
                    print("\n备注解析:")
                    if 'prefix' in result['remark_info']:
                        print("前缀:", result['remark_info']['prefix'])
                    if 'location' in result['remark_info']:
                        print("位置:", result['remark_info']['location'])
                    if 'bandwidth' in result['remark_info']:
                        print("带宽:", result['remark_info']['bandwidth'])
                    if 'full_remark' in result['remark_info']:
                        print("完整备注:", result['remark_info']['full_remark'])

                if result['plugin']:
                    plugin = result['plugin']
                    print("\n插件信息:", result['plugin'])
                    plugin_name, plugin_params = extract_and_decode_plugin_params(plugin)
                    plugin = f''',
                          "plugin": "{plugin_name}",
                          "plugin_opts": "{plugin_params}",
                '''
                else:
                    plugin = ''
                # print("-" * 50)
            else:
                method = ''
                password = ''
                server = ''
                server_port = ''
                remarks = ''
                if result:
                    print(f"1311跳过（加密方式 {result['method']} 在排除列表中）: {vpn_config}")
                else:
                    print(f"1311跳过（{diagnose_ss_failure(vpn_config)}）: {vpn_config}")
                print("-" * 50)
            # print(server, server_port, password, method,remarks)
            if server != '':
                congfig_ = '''
            "server": "{0}",
            "server_port": {1},
            "password": "{2}",
            "method": "{3}",
            "remarks": "{4}",
            "timeout": {5}
            '''.format(server, server_port, password, method, remarks, timeout)
                congfig_list.append('{' + congfig_ + '}')
    print('1329get_config_informationurl1函数获得的节点SS数目为：', len(congfig_list))
    return congfig_list


def get_config_informationurl2(timeout=2,day="[2026-10-22]"):
    # http = urllib3.PoolManager()
    reg = ''
    soup = ''
    n = 1
    headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    # "Accept-Encoding": "gzip, deflate, br",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Connection": "keep-alive"  # 保持长连接，避免频繁断开
}
    congfig_list = []
    res_list = []
    proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
    for i,url2 in enumerate(url2_list):
        try:
            # if 'he' in url2 or 'ka' in url2 or 'yo' in url2:
            #     res_list+= url22_get_ss_list(headers,url2,url2_source_list[i],day)
            # else:
                while True:
                    print(f'1375使用连接2:{url2}进行更新！')
                    try:
                        if n > 8:
                            print('1378使用AI_all_auto代理88')

                            try:
                                reg = requests.get(url2_source_list[i], headers=headers, timeout=8, proxies=proxies).text
                            except:
                                traceback.print_exc()
                                reg = requests.get(url2, headers=headers, timeout=8, proxies=proxies).text

                        else:
                            print('1391不使用代理')
                            try:
                                reg = requests.get(url2, headers=headers, timeout=8).text
                            except:
                                traceback.print_exc()
                                reg = requests.get(url2_source_list[i], headers=headers, timeout=8).text
                        if 'DOCTYPE html' in reg:
                            pass
                        else:
                            link_url2_successful = '连接2成功！'
                            print(link_url2_successful)
                            # print(soup)
                            break
                    except Exception as err:
                        print(err)
                        print('1402连接2错误，2秒后重试！')
                        time.sleep(2)
                    # print(n)
                    if n >= 18:
                        # os.system('python SS1_ip2.py')
                        break
                    n += 1
                # print('reg631',reg)
                soup = BeautifulSoup(reg, 'html.parser')
                # print('soup639',soup)

                # print('soup672',soup)
                if 'clashgithub' in url2:
                    try:
                        for all_node in soup.find('pre').text.split('\n'):
                            if 'ss:' in str(all_node)[0:3]:
                                # print('1392all_node',all_node)
                                res_list.append(all_node)
                    except:
                        res_list = []
                    pass
                elif 'yoyapai' in url2:
                    try:
                        # print('1399soup',soup)
                        for all_node in soup.text.split('\n'):
                            if 'ss:' in str(all_node)[0:3]:
                                # print('1402all_node',all_node)
                                res_list.append(all_node)
                    except:
                        res_list = []
                else:
                    if '<!DOCTYPE html>' in str(soup):
                        codes = soup.find_all('code')
                        for ii, code_ in enumerate(codes):
                            if ii == 1:
                                b64_https_ = code_.text.rstrip()
                                print('soup_646', b64_https_)
                                n2 = 0
                                while True:
                                    print(f'使用连接{b64_https_}进行解析！')
                                    try:
                                        if n2 > 8:
                                            print('1431使用AI_all_auto代理88')
                                            proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                                            soup = requests.get(b64_https_, headers=headers, timeout=8, proxies=proxies).text
                                        else:
                                            print('1435不使用代理')
                                            soup = requests.get(b64_https_, headers=headers, timeout=8).text
                                        link_url1_successful = f'连接{b64_https_}成功！'
                                        print(link_url1_successful)
                                        break

                                    except Exception as err:
                                        print(err)
                                        print(f'1443连接{b64_https_}错误，2秒后重试！')
                                        time.sleep(2)
                                    # print(n)
                                    if n2 >= 18:
                                        break
                                    n2 += 1
                    # print('soup898',soup)
                    else:
                        for all_str in soup.text.split('\n'):
                            if 'absslk' in all_str:
                                url2_sub = all_str
                                try:
                                    soup = requests.get(url2_sub, headers=headers, timeout=8).text
                                except:
                                    traceback.print_exc()
                                    soup = requests.get(url2_sub, headers=headers, timeout=8, proxies=proxies).text
                                break
                            if 'mcsslk' in all_str:
                                url2_sub = all_str
                                try:
                                    soup = requests.get(url2_sub, headers=headers, timeout=8).text
                                except:
                                    traceback.print_exc()
                                    soup = requests.get(url2_sub, headers=headers, timeout=8, proxies=proxies).text
                                break

                    try:
                        # print('1211soup', soup)
                        text = str(soup).strip()

                        # 1) 明显是 Cloudflare / HTML 错误页，直接跳过，不尝试 Base64 解码
                        if ('<!DOCTYPE html>' in text
                                or '<html' in text.lower()
                                or 'cloudflare' in text.lower()
                                or 'Access denied' in text):
                            cmd_on_color.printRed('订阅返回的是 HTML 错误页（可能被 Cloudflare 拦截），跳过此源')
                            res_list += []  # 不追加任何东西
                        else:
                            # 2) 清理 Base64 中的空白字符，再严格解码
                            b64_text = re.sub(r'\s+', '', text)

                            # 3) 严格校验字符集，不是合法 Base64 就跳过
                            if not re.match(r'^[A-Za-z0-9+/=_-]+$', b64_text):
                                cmd_on_color.printRed('返回内容不是合法 Base64，跳过')
                            else:
                                try:
                                    decoded_bytes = base64.b64decode(b64_text + '=' * (-len(b64_text) % 4))
                                    # 关键：用 errors='replace' 或先尝试 utf-8，再 latin1
                                    try:
                                        decoded = decoded_bytes.decode('utf-8')
                                    except UnicodeDecodeError:
                                        decoded = decoded_bytes.decode('latin1')

                                    for sss in decoded.split('\n'):
                                        if sss[:3] == 'ss:':
                                            res_list.append(sss)
                                except Exception as e:
                                    cmd_on_color.printRed(f'Base64 解码失败，跳过：{e}')
                    except Exception:
                        traceback.print_exc()
        except:
            traceback.print_exc()
            cmd_on_color.printRed(f"网址{url2}出错，换下一个")
    res_list = list(dict.fromkeys(res_list))
    for vpn_config in res_list :
        # server = vpn_config.split('#')[0].split('@')[-1].split(':')[0].rstrip() #nn.auozzjs.lol
        # server_port = vpn_config.split('#')[0].split('@')[-1].split(':')[1].rstrip() #40724
        # if '?' in server_port :
        #     server_port = server_port.split('?')[0].rstrip()
        # ss_s = vpn_config.split('ss://')[-1].split('@')[0] + '=='#YWVzLTI1Ni1jZmI6YW1hem9uc2tyMDU
        # # print(server, server_port, password, method, remarks)
        # b = bytes(ss_s, encoding='utf-8')
        # b64 = base64.b64decode(b).decode()
        # password = b64.split(':')[-1].rstrip()
        # method = b64.split(':')[0].rstrip()
        # remarks = vpn_config.split('#')[1].rstrip()
        # # print(server, server_port, password, method,remarks)
        # print('vpn_config1137',vpn_config)
        result = parse_ss_url(vpn_config)
        if result and not is_method_excluded(result['method']):
            method = result['method'].rstrip()
            password = result['password'].rstrip()
            server = result['server'].rstrip()
            server_port = result['port']
            remarks = result['remark'].rstrip()

            # print("1146加密方法:", result['method'])
            # print("密码:", result['password'])
            # print("服务器:", result['server'])
            # print("端口:", result['port'])
            # print("备注:", result['remark'])
            if 'remark_info' in result:
                print("\n备注解析:")
                if 'prefix' in result['remark_info']:
                    print("前缀:", result['remark_info']['prefix'])
                if 'location' in result['remark_info']:
                    print("位置:", result['remark_info']['location'])
                if 'bandwidth' in result['remark_info']:
                    print("带宽:", result['remark_info']['bandwidth'])
                if 'full_remark' in result['remark_info']:
                    print("完整备注:", result['remark_info']['full_remark'])

            if result['plugin']:
                plugin = result['plugin']
                print("\n插件信息:", result['plugin'])
                plugin_name, plugin_params = extract_and_decode_plugin_params(plugin)
                plugin = f''',
                  "plugin": "{plugin_name}",
                  "plugin_opts": "{plugin_params}",
        '''
            else:
                plugin = ''
            # print("-" * 50)
        else:
            method = ''
            password = ''
            server = ''
            server_port = ''
            remarks = ''
            if result:
                print(f"1552跳过（加密方式 {result['method']} 在排除列表中）: {vpn_config}")
            else:
                print(f"1552跳过（{diagnose_ss_failure(vpn_config)}）: {vpn_config}")
            print("-" * 50)
        # print(server, server_port, password, method,remarks)
        if server != '':
            congfig_ = '''
    "server": "{0}",
    "server_port": {1},
    "password": "{2}",
    "method": "{3}",
    "remarks": "{4}",
    "timeout": {5}
    '''.format(server, server_port, password, method,remarks,timeout)
            congfig_list.append('{' + congfig_ + '}')
    print('get_config_informationurl2函数获得的节点SS数目为：', len(congfig_list))
    return congfig_list


def get_config_informationurl3(timeout=2):
    http = urllib3.PoolManager()
    html = ''
    soup = ''
    n = 0
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edg/107.0.1418.26"}
    while True:
        print('使用连接3进行更新！')
        try:
            # html = http.request('GET', url3, timeout=29, headers=headers)
            # link_url1_successful = '连接3成功！'
            # print(link_url1_successful)
            # break
            proxy_port = '88'
            # proxy_port = '10802'
            # url3 = 'https://github.com/Alvin9999/new-pac/wiki/ss%E5%85%8D%E8%B4%B9%E8%B4%A6%E5%8F%B7'

            # rsp = http.request('GET', url3, timeout=28, headers=headers, proxies=proxies)
            if 2< n <=6:
                print('1598不走代理')
                reg = requests.get(url3, headers=headers, timeout=8).text
            elif 6<n<=18:
                print('走代理……端口：' + proxy_port)
                proxies = {"http": "socks5h://127.0.0.1:" + str(proxy_port), "https": "socks5h://127.0.0.1:" + str(proxy_port)}
                reg = requests.get(url3_source, headers=headers, timeout=8, proxies=proxies).text
            else:
                print(f'1605不走代理{n}')
                reg = requests.get(url3, headers=headers, timeout=8).text
            soup = BeautifulSoup(reg, 'html.parser')
            link_url3_successful = '连接3成功！'
            print(link_url3_successful)
            # print(soup)
            break
        except Exception as err:
            print(err)
            print('连接3错误，2秒后重试！')
            time.sleep(2)
        # print(n)
        if n > 18:
            # os.system('python SS1_ip2.py')
            break
        n += 1

    # data = html.data.decode()
    # code = BeautifulSoup(data, 'html.parser')
    # print(data)
    # time.sleep(99)
    print('soup479',str(soup)[0:18])
    res_list = []
    if '<!DOCTYPE html>' in str(soup):#9
        codes = soup.find_all('code')

        for code in codes:
            print('code482', code)
            if 'ss:' in str(code)[0:3] :
            # if 'ss:' in code.text.strip()[0:3]:
                # print('code489',code)
                res_list = code.text.strip().split('\n')
                # print('res_list716',res_list)
                break

    else:
        b = bytes(str(soup), encoding='utf-8')
        b64 = base64.b64decode(b).decode().split('\n')
        # print('1643b64',b64)
        for all_node in b64:
            if 'ss:' in str(all_node)[0:3]:
                res_list.append(all_node)
    # time.sleep(188)



    congfig_list = []
    password = method = remarks = ''
    # print('res_list518',res_list)
    vpn_config_list = []
    plugin = ''
    res_list = list(dict.fromkeys(res_list))
    for i,vpn_config in enumerate(res_list):
        # print('vpn_config518', i,vpn_config)
        # if 'ss://' in str(vpn_config) and 'vless://' not in vpn_config and 'vmess://' not in vpn_config:
        if 'ss:' in str(vpn_config)[0:3] :
            # print('vpn_config520',vpn_config)
            vpn_config_list.append(vpn_config)
            result = parse_ss_url(vpn_config)
            # print('result522',result)
            if result and not is_method_excluded(result['method']):
                method = result['method'].rstrip()
                password = result['password'].rstrip()
                server = result['server'].rstrip()
                server_port = result['port']
                remarks = result['remark'].rstrip()
                # print("加密方法:", result['method'])
                # print("密码:", result['password'])
                # print("服务器:", result['server'])
                # print("端口:", result['port'])
                # print("备注:", result['remark'])
                if 'remark_info' in result:
                    print("\n备注解析:")
                    if 'prefix' in result['remark_info']:
                        print("前缀:", result['remark_info']['prefix'])
                    if 'location' in result['remark_info']:
                        print("位置:", result['remark_info']['location'])
                    if 'bandwidth' in result['remark_info']:
                        print("带宽:", result['remark_info']['bandwidth'])
                    if 'full_remark' in result['remark_info']:
                        print("完整备注:", result['remark_info']['full_remark'])

                if result['plugin']:
                    plugin = result['plugin']
                    print("\n插件信息:", result['plugin'])
                    plugin_name, plugin_params = extract_and_decode_plugin_params(plugin)
                    plugin = f''',
                              "plugin": "{plugin_name}",
                              "plugin_opts": "{plugin_params}",
                    '''
                else:
                    plugin = ''
                # print("-" * 50)
            else:
                method = ''
                password = ''
                server = ''
                server_port = ''
                remarks = ''
                if result:
                    print(f"1697跳过（加密方式 {result['method']} 在排除列表中）: {vpn_config}")
                else:
                    print(f"1697跳过（{diagnose_ss_failure(vpn_config)}）: {vpn_config}")
                print("-" * 50)
            # # ss://Y2hhY2hhMjAtaWV0Zi1wb2x5MTMwNTo2NzMyYzRiNC0yZTAwLTQyOGQtYWZjZi1jMzRhODM5NGUxMTY@nn.auozzjs.lol:40724#%E5%89%A9%E4%BD%99%E6%B5%81%E9%87%8F%EF%BC%9A63.68%20GB
            # # if 'type: ss' in vpn_config :
            # #     print(vpn_config)
            # server = vpn_config.split('#')[0].split('@')[-1].split(':')[0]  # nn.auozzjs.lol
            # server_port = vpn_config.split('#')[0].split('@')[-1].split(':')[1]  # 40724
            # if '?' in server_port:
            #     server_port = server_port.split('?')[0]
            # ss_s = vpn_config.split('ss://')[-1].split('@')[0] + '=='  # YWVzLTI1Ni1jZmI6YW1hem9uc2tyMDU
            # # print(server, server_port, password, method, remarks)
            # b = bytes(ss_s, encoding='utf-8')
            # b64 = base64.b64decode(b).decode()
            # password = b64.split(':')[-1]
            # method = b64.split(':')[0]
            # remarks = vpn_config.split('#')[1]
            # print(server, server_port, password, method,remarks)
            if server != '':
                congfig_ = '''
    "server": "{0}",
    "server_port": {1},
    "password": "{2}",
    "method": "{3}",
    "remarks": "{4}",
    "timeout": {5}
        '''.format(server, server_port, password, method, remarks,timeout,plugin)
                congfig_list.append('{' + congfig_ + '}')
            # congfig_list.append(congfig_)
        # configs = ','.join(congfig_list)
        # config = get_config(configs)
        # print(congfig_list)
    # print('vpn_config_list578',vpn_config_list)
    print('get_config_informationurl3函数获得的节点SS数目为：', len(congfig_list))
    return congfig_list




def get_config_informationurl(local_port=10801,day=None):
    congfig_list1 = []
    congfig_list2 = []
    congfig_list3 = []
    try:

        congfig_list1 = get_config_informationurl1()
        pass
    except:
        traceback.print_exc()
    try:
        congfig_list2 = get_config_informationurl2(day=day)
        pass
    except:
        traceback.print_exc()
    try:
        congfig_list3 = get_config_informationurl3()
    except:
        traceback.print_exc()

    # config, congfig_list_SS2 = get_config_informationurl_SS2()
    congfig_list_SS2 = []

    congfig_list = congfig_list1 + congfig_list2 + congfig_list3 + congfig_list_SS2
    print(f'{type_}总共的列表数目为：{len(congfig_list)}')
    congfig_list = dedup_config_entries(congfig_list, f'{type_}最终去重')
    congfig_list = remove_invalid_2022_entries(congfig_list, f'{type_}非法2022密钥清理')
    print(f'{type_}去重后最终节点数目为：{len(congfig_list)}')
    if len(congfig_list) != 0:
        configs = ','.join(congfig_list)
        # print('configs722',configs)
        config = get_config(configs,local_port)
        return config



def get_config(configs,local_port=10801):
    config_head = '''
{
    "servers": [
'''

    config_core = f'''

    {configs}

'''
    config_tail = '''
    ],
    "local_port": 88,
    "local_address": "127.0.0.1"
}    
'''
    config = config_head + config_core + config_tail.replace('88',str(local_port))
    # 规范化：按字段去重、剔除非法 2022-blake3 密钥和非法 IPv4，避免 sslocal 加载整份配置失败
    try:
        cfg = json.loads(config)
        raw_servers = cfg.get("servers", [])
        seen = set()
        cleaned = []
        for s in raw_servers:
            server = str(s.get("server", "")).strip()
            if not server:
                continue
            # 0.0.0.0 / :: 等未指定地址会被 sslocal 拒绝（config integrity check failed）
            if is_unspecified_address(server):
                continue
            # 纯数字点分地址按 IPv4 校验，每段必须在 0-255；域名保持原样
            if re.fullmatch(r'\d+(?:\.\d+){3}', server):
                if any(int(part) > 255 for part in server.split('.')):
                    continue
            # 2022-blake3 密钥长度非法会让 sslocal 加载整份配置失败，提前剔除
            method = str(s.get("method", ""))
            password = str(s.get("password", ""))
            if method.strip().lower() in SHADOWSOCKS_2022_KEY_LENGTHS and not is_valid_2022_key(method, password):
                continue
            key = (server.lower(), str(s.get("server_port", "")).strip(), method.strip().lower(), password.strip())
            if key in seen:
                continue
            seen.add(key)
            cleaned.append(s)
        removed = len(raw_servers) - len(cleaned)
        cfg["servers"] = cleaned
        cfg["local_port"] = int(local_port)
        print(f'get_config: 去重/过滤非法节点移除 {removed} 条，保留 {len(cleaned)} 条')
        return json.dumps(cfg, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f'get_config 规范化失败，回退原始配置: {e}')
        return config

def get_config_old(configs,local_port=10801):
    config1 = '''
{
  "version": "4.1.10.0",
  "configs": [
    '''
    config2 = configs
    config3= '''
    
  ],
  "strategy": "com.shadowsocks.strategy.balancing",
  "index": -1,
  "global": false,
  "enabled": false,
  "shareOverLan": false,
  "isDefault": false,
  "isIPv6Enabled": false,
  "localPort": 10801,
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


def main_proxy(local_port=10801):
    download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port{local_port}.json", f"{type_}_configs_port{local_port}.json")
    download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port88.json", f"{type_}_configs_port88.json")
    time.sleep(2)

    # 启动监控进程
    subprocess.Popen([sys.executable, "monitor.py", str(pid), f"{type_}"])
    kill_exe()
    cmd_on_color.printCya(f'++++++++++++++++++++++++++++++++启动{type_}中，请耐心等待............++++++++++++++++++++++++++++++++')
    n=0
    while True:
        try:
            state_ = start_exe(local_port,err_node_number=n+1)
            print('state_1573',state_,n)
            # time.sleep(188)
            # break
            if f'不可以上网' in state_ or f'不可知的异常' in state_:
                if n<=2:
                    show_notification(f"端口 {local_port} 链接错误！准备更新配置", f"不可以上网！【第{n+1}次检测)】", "error")
                print(f'代理错误，疑似代理或IP配置有错误？开始重新获取最新IP配置=={type_}')
                from datetime import date, timedelta

                today = date.today()
                yesterday = today - timedelta(days=1)
                day = today.strftime("[%Y-%m-%d]")
                if n==0:
                    day = today.strftime("[%Y-%m-%d]")
                if n==1:
                    day = yesterday.strftime("[%Y-%m-%d]")
                config = get_config_informationurl(day=day)
                if config:
                    # 只改 local_port 字段，禁止整份 JSON 全局替换 '88'（会把 IP/端口/密码里的 88 一起改坏）
                    try:
                        cfg = json.loads(config)
                        cfg["local_port"] = int(local_port)
                        with open(object_name + fr'\{type_}_configs_port{local_port}.json', 'w+', encoding='utf-8') as f:
                            json.dump(cfg, f, ensure_ascii=False, indent=2)
                        cfg["local_port"] = 88
                        with open(object_name + fr'\{type_}_configs_port88.json', 'w+', encoding='utf-8') as f:
                            json.dump(cfg, f, ensure_ascii=False, indent=2)
                    except Exception as e:
                        print(f'写入{type_}配置失败，回退原方式: {e}')
                        with open(object_name + fr'\{type_}_configs_port{local_port}.json', 'w+', encoding='utf-8') as f:
                            f.write(config)
                        with open(object_name + fr'\{type_}_configs_port88.json', 'w+', encoding='utf-8') as f:
                            f.write(re.sub(r'"local_port"\s*:\s*\d+', '"local_port": 88', config))
                    # time.sleep(2)
                    # upload(f"{type_}_configs_port{local_port}.json")
                    # upload(f"{type_}_configs_port88.json")
                print(f'开始杀死进程{exe_name}')
                kill_exe()#exe_name, exe_name_path, object_name
            if state_ == f'有一个在运行，不能同时运行2个':
                def popup():
                    win32api.MessageBox(None, f'有一个在运行，不能同时运行2个{type_}', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)

                threading.Thread(target=popup).start()

                break
            print('1599n============',n)
            if n>18:
                n = 0
                download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port{local_port}.json", f"{type_}_configs_port{local_port}.json")
                download_file(f"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port88.json", f"{type_}_configs_port88.json")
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
                win32api.MessageBox(None, f'1622严重错误:{err}，程序:{type_}', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)
        n += 1
def SS1_old():
    cmd_on_color.printCya(f'++++++++++++++++++++++++++++++++更新{type_}中，请耐心等待............++++++++++++++++++++++++++++++++')

    print(f'开始检查进程{exe_name}是否正常打开？')
    pids = psutil.pids()
    p_name_list = []
    p = ''
    for pid in pids:
        try:
            p = psutil.Process(pid)
        except :
            # traceback.print_exc()
            pass
        # print(p.name())
        p_name_list.append(p.name())
        # print('pid-%s,pname-%s' % (pid, p.name()))
    p_name_all = ','.join(p_name_list)
    if f'sslocal_{type_}.exe' in p_name_all:
        print(f'进程sslocal_{type_}.exe，已经启动！无需再次启动！')
    else:
        print(f'进程sslocal_{type_}.exe，未启动！再次开始启动！')
        # state = start_exe()
        # if success == f'启动{exe_name}成功':
        #     cmd_on_color.printGre(f'success642==>>{success}')
        # time.sleep(2)
    print('开始检查代理是否可以上网')
    n = 0
    while True:
        # print(n)
        import download_files
        state,average_speed = download_files.download_file_state('https://i.pinimg.com/originals/cd/55/08/cd5508e5c2e50e38e4227ac630741f5d.gif', os.getcwd() + r"\test_speed.gif", '10801')
        if state == '下载失败':
            print('代理错误，疑似代理或IP配置有错误？开始重新获取最新IP配置')
            # config = get_config_informationurl()
            # config = get_config_informationurl1()
            # config = get_config_informationurl3()
            # with open(object_name + '\gui-config.json', 'w+', encoding='utf-8') as f:
            # with open(object_name + f'\{type_}_configs_port10801.json', 'w+', encoding='utf-8') as f:
            #     f.write(config.replace('88','10801'))
            # with open(object_name + f'\{type_}_configs_port88.json', 'w+', encoding='utf-8') as f:
            #     f.write(config.replace('10801','88'))
            print(f'开始杀死进程{exe_name}')
            kill_exe()#exe_name, exe_name_path, object_name
            print(f'开始启动进程{exe_name}')
            # state = start_exe()#exe_name,exe_name_path,object_name
            # if success == f'启动{exe_name}成功':
            #     cmd_on_color.printGre(f'success642==>>{success}')
        else:
            status = '可以上网'
            # with open(os.getcwd() + r'\ss1.txt', 'r+', encoding='utf-8') as f:
            #     old_data = f.read()
            # with open(os.getcwd() + r'\ss.txt', 'w+', encoding='utf-8') as f:
            #     f.write(old_data)
            # f.close()
            status = cmd_on_color.printGre(status)
            cmd_on_color.printGre('此代理可以上网！端口为===============》》》》》》》》》》》》》》》》》》》：10801【Shadowsocks1】')
            break
        if n >= 2:
            status = '不可以上网'
            status = cmd_on_color.printRed(status)
            cmd_on_color.printRed('10801【Shadowsocks1】此代理最终不可以上网！请更换下一个代理！')
            break
        n += 1
    return status,average_speed



def extract_and_decode_plugin_params(url_param):
    plugin_params_decoded = urllib.parse.unquote(url_param)
    plugin_name = plugin_params_decoded.split(';')[0].split('=')[-1]
    plugin_params = ';'.join(plugin_params_decoded.split(';')[1:])
    # print(plugin_name,plugin_params)
    return plugin_name,plugin_params

def url22_get_ss_list(headers,url22,url22_source,day):
    soup = ''
    n22 = 0
    while True:
        print(f'使用连接{url22}进行解析！')
        try:
            if n22 > 2:
                print('使用AI_all_auto代理88')
                proxies = {"http": "socks5h://127.0.0.1:" + str(88), "https": "socks5h://127.0.0.1:" + str(88)}
                soup = requests.get(url22_source, headers=headers, timeout=8, proxies=proxies).text.rstrip()
            else:
                print('2563不使用代理')
                soup = requests.get(url22, headers=headers, timeout=8).text.rstrip()
            if 'DOCTYPE html' in  soup:
                pass
            else:
                link_url1_successful = f'连接{url22}成功！'
                print(link_url1_successful)
                break

        except Exception as err:
            print(err)
            print(f'连接{url22}错误，2秒后重试！')
            time.sleep(2)
        # print(n)
        if n22 >= 8:
            break
        n22 += 1
    # print('soup1361',soup)
    ss_list = []
    if 'kamaji' in url22:

        for ss in soup.split('\n'):
            if 'ss:' in ss[0:3] :
                # if yesterday.strftime("[%Y-%m-%d]") in ss or today.strftime("[%Y-%m-%d]") in ss:
                if day in ss:
                    # print('ss2173',ss)
                    ss_list.append(ss)
    else:
        for ss in soup.split('\n'):
            if 'ss:' in ss[0:3] :
                # print('ss2173',ss)
                ss_list.append(ss)
    # print('ss_list1361',ss_list)
    return ss_list

def main_proxy_log():
    # 确保目录存在
    os.makedirs(object_name_output_log, exist_ok=True)

    # 构建文件路径
    log_file = f"{object_name_output_log}/{type_}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_output_log.txt"

    # 使用示例
    # if __name__ == "__main__":
    # 重定向输出到控制台和日志文件（>8MB 时后台线程异步删除前 188 行）
    sys.stdout = AsyncFileLogger(log_file)
    main_proxy()

    # 可选：恢复标准输出
    # sys.stdout = sys.__stdout__


if __name__ == "__main__":
    # os.system("taskkill /F /IM sslocal.exe")
    # main_proxy()

    main_proxy_log()

    # get_config_informationurl1()
    # get_config_informationurl2()
    # get_config_informationurl3()
    # get_config_informationurl()

    pass