#!/usr/bin/env python
# -*- coding: UTF-8 -*-
import ast
import re
import threading
import traceback
from shutil import copy

import psutil
import win32con
from DrissionPage._configs.chromium_options import ChromiumOptions
from DrissionPage._pages.chromium_page import ChromiumPage
# import yaml
from bs4 import BeautifulSoup
import win32api, time, urllib3,os
import requests
from tqdm import tqdm
# from numpy import *
import logging
import cmd_on_color
import subprocess
from typing import Dict

import json
import base64
from urllib.parse import urlparse, parse_qs, unquote

import download_files
from merge_clash_yaml import merge_proxies
from notification_simulator import show_notification
from run_port_exe import run_exe
from upload_node import upload, get_clash7, download_file2
import yaml

today = time.strftime('%Y%m%d', time.localtime())
# today = '20250528'
#需要爬取网页的 soup BeautifulSoup
url1 = "https://www.cfmem.com/" #
#直接解码：如c3M6Ly9ZV1Z6TFRJMU5pMWpabUk2WVhkemNITXdOVEF4QDM0LjIxOS43Mi44
url2_list = [
             "https://ghfile.geekertao.top/https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/refs/heads/master/list.yml",# 不用解码  12小时

             ]#备用 可筛选可用的ss   镜像网站
url2_source_list = [
                    "https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/refs/heads/master/list.yml", #不用解码  12小时

                    ]#备用 可筛选可用的ss   原生网站

url1_list = [
                    "https://raw.githubusercontent.com/shifeiquan520/shifeiquan3/refs/heads/main/output/clash.yaml", #
                    "https://raw.githubusercontent.com/PuddinCat/BestClash/refs/heads/main/proxies.yaml", #
                    "https://raw.githubusercontent.com/VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy/refs/heads/main/combine/clash.config.yaml", #
                    "https://raw.githubusercontent.com/snakem982/proxypool/27cc980cfc0569b07b143ea169cc0e78f5a9d40b/source/clash-meta-2.yaml", #
                    "https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/refs/heads/master/list.yml", #
                    "https://raw.githubusercontent.com/sunmiao4458/free-proxy-airport/refs/heads/main/output/clash.yaml", #
                    "https://raw.githubusercontent.com/ermaozi01/free_clash_vpn/78b2482c49101d57efc01566258c52c032fd0cc3/subscribe/clash.yml", #
                    "https://raw.githubusercontent.com/SnapdragonLee/SystemProxy/489d52526250ec86dd7c86502ee3904f0e245580/dist/clash_config_extra.yaml", #
                    "https://raw.githubusercontent.com/cbusifabcap/daily_free_vpn/refs/heads/main/sub/Clash.yml", #

                    ]#备用 可筛选可用的ss   原生网站




'''
###订阅

https://betternode.githubrowcontent.com/2025/05/20250525.txt #更新不及时
https://oneclash.githubrowcontent.com/2025/05/20250525.txt #与上一个一样
https://onenode.githubrowcontent.com/2025/05/20250525.txt #与上一个一样
https://nodedog.githubrowcontent.com/2025/05/20250525.txt #与上一个一样
http://wanzhuanmi.cczzuu.top/node/20250525-clash.txt
https://raw.githubusercontent.com/ripaojiedian/freenode/main/sub  #8-9 小时更新一次
https://raw.dgithub.xyz/chengaopan/AutoMergePublicNodes/refs/heads/master/list.txt  最多！
https://raw.githubusercontent.com/aiboboxx/clashfree/main/v2  很多  #8-9 小时更新一次
https://proxy.v2gh.com/https://raw.githubusercontent.com/Pawdroid/Free-servers/main/sub    #较多  39 minutes 更新一次
https://raw.githubusercontent.com/hello-world-1989/cn-news/main/end-gfw-together  # 8分钟 1次
https://raw.githubusercontent.com/ermaozi/get_subscribe/main/subscribe/clash.txt   #不用解码  12小时
https://raw.githubusercontent.com/Huibq/TrojanLinks/refs/heads/master/links/vmess  # 1 hour ago  有点小多
#https://github.com/abshare3/abshare3.github.io  #公益流量有限  ss 需要爬取
#https://github.com/mksshare/mksshare.github.io  #公益流量有限  ss 需要爬取
# "https://jiang.netlify.app/",#不理想  有效节点极低
https://jichangtuijian.com/%E5%85%8D%E8%B4%B9ssr%E5%92%8Cclash%E6%9C%BA%E5%9C%BA.html  节点池
https://github.com/peasoft/NoMoreWalls/blob/master/list_raw.txt
https://node.freeclashx.com/uploads/2026/03/1-20260309.txt  
https://github.com/shabane/kamaji/blob/master/hub/vless.txt

'''


logging.captureWarnings(True)  # 强制取消证书验证警告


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
# exe_name = f"{type_}.exe"
# exe_name_path = fr"{object_name}\{exe_name}"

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

file_name_8899 = f'{type_}_configs_port8899.yaml'
file_name_88 = f'{type_}_configs_port88.yaml'



# 配置区域 ============================================
clash_CONFIG_PATH = r"config.yaml"  # clash 配置文件路径
clash_EXE_PATH = 'clash'  # clash 主程序路径
NODES = [
    {"name": "节点1", "ip": "114.132.40.118", "port": 30018, "id": "ffc75281-6c9a-4cd7-8af6-aaa12eb7496f"},
    {"name": "节点2", "ip": "195.154.40.247", "port": 39604, "id": "ade83fd4-5fe3-4862-8edf-be9eeb182435"},
]
# SPEED_TEST_URL = "https://example.com/100mb.bin"  # 测速文件URL
# SPEED_TEST_URL = "http://speedtest-sgp1.digitalocean.com/10mb.test"  # 测速文件URL
SPEED_TEST_URL = "https://i.pinimg.com/originals/cd/55/08/cd5508e5c2e50e38e4227ac630741f5d.gif"  # 测速文件URL


# ===================================================


import sys


import re
import yaml
from pathlib import Path
from collections import defaultdict
# "cycle" = 坏引用循环映射到真实节点; "drop" = 直接删除坏引用
REPLACE_MODE = "cycle"

# Clash 内置/合法引用，不算坏引用
BUILTIN_NAMES = {"DIRECT", "REJECT", "REJECT-DROP", "PASS", "COMPATIBLE"}


# ---------- 内部工具 ----------

def _load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.load(f, Loader=yaml.SafeLoader)


def _dump_yaml(data, path):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(
            data,
            f,
            allow_unicode=True,     # 保留中文/emoji
            sort_keys=False,        # 保持键顺序
            default_flow_style=False,
            width=1000000,
        )


def _default_output_path(url_yaml):
    """clash19.yaml -> clash19_fixed.yaml"""
    root, ext = os.path.splitext(url_yaml)
    return f"{root}_fixed{ext or '.yaml'}"


# ---------- 主函数 ----------

def fix_clash_config(url_yaml, output_yaml=None):
    """
    读取 url_yaml，修复 proxy-groups 中引用了不存在节点的项，
    写出到 output_yaml（缺省为 <原名>_fixed.yaml）。

    返回 dict:
        {
          "input":  输入路径,
          "output": 输出路径,
          "total_fixed": 替换的坏引用数量,
          "bad_groups": {组名: [坏引用列表...]},
        }
    """
    if output_yaml is None:
        output_yaml = _default_output_path(url_yaml)

    print(f"[*] 读取 {url_yaml}")
    data = _load_yaml(url_yaml)

    proxies = data.get("proxies") or []
    groups = data.get("proxy-groups") or []

    # 1) 真实节点名（保持顺序 + 去重）
    real_names = []
    seen = set()
    for p in proxies:
        name = p.get("name")
        if name and name not in seen:
            seen.add(name)
            real_names.append(name)

    if not real_names:
        raise ValueError("proxies 为空，无法修复")

    # 代理组名字本身也是合法引用
    group_names = {g.get("name") for g in groups if g.get("name")}
    legal_names = seen | BUILTIN_NAMES | group_names

    # 2) 统计坏引用（用于报告）
    bad_groups = {}
    for g in groups:
        gname = g.get("name", "<unnamed>")
        bad = [n for n in (g.get("proxies") or []) if n not in legal_names]
        if bad:
            bad_groups[gname] = bad

    if not bad_groups:
        print("[+] 未发现坏引用，配置已正确")
        _dump_yaml(data, output_yaml)
        return {
            "input": url_yaml,
            "output": output_yaml,
            "total_fixed": 0,
            "bad_groups": {},
        }

    # 3) 循环替换
    cursor = 0
    total_fixed = 0
    for g in groups:
        gtype = g.get("type")
        new_list = []
        for name in (g.get("proxies") or []):
            if name in legal_names:
                new_list.append(name)
            elif REPLACE_MODE == "cycle":
                new_list.append(real_names[cursor % len(real_names)])
                cursor += 1
                total_fixed += 1
            # REPLACE_MODE == "drop" 时什么都不加

        # 去重（保序）
        deduped, dseen = [], set()
        for n in new_list:
            if n not in dseen:
                dseen.add(n)
                deduped.append(n)

        # select/url-test 组不能为空，兜底放第一个真实节点
        if not deduped and gtype in ("select", "url-test", "fallback", "load-balance"):
            deduped = [real_names[0]]

        g["proxies"] = deduped

    # 4) 报告
    print(f"[+] {len(bad_groups)} 个代理组含坏引用，共替换 {total_fixed} 处：")
    for gname, bad in bad_groups.items():
        preview = ", ".join(bad[:3]) + (" ..." if len(bad) > 3 else "")
        print(f"    - {gname}: {len(bad)} 处（例: {preview}）")

    # 5) 写回
    print(f"[*] 写入 {output_yaml}")
    _dump_yaml(data, output_yaml)
    print("[+] 完成")

    return {
        "input": url_yaml,
        "output": output_yaml,
        "total_fixed": total_fixed,
        "bad_groups": bad_groups,
    }



BUILTIN_POLICIES = {
    "DIRECT",
    "REJECT",
    "REJECT-DROP",
    "PASS",
    "COMPATIBLE",
    "GLOBAL",
    "BLOCK",
}


def extract_node_keys(name):
    """提取节点名称中的国家代码和编号。"""

    if not isinstance(name, str):
        return set()

    pattern = r"(?<![A-Za-z])([A-Za-z]{2})[_\-\s]*0*(\d+)(?!\d)"

    return {
        f"{country.upper()}{int(number)}"
        for country, number in re.findall(pattern, name)
    }


def repair_clash_config(url_yaml, output_yaml=None):
    """
    修复 Clash YAML 配置。

    参数：
        url_yaml: 原始 YAML 文件路径
        output_yaml: 修复后文件路径，可选

    返回：
        修复成功返回输出文件路径；
        失败返回 None。
    """

    input_path = Path(url_yaml)

    if not input_path.exists():
        print(f"[错误] 找不到配置文件：{input_path}")
        return None

    if output_yaml is None:
        output_path = input_path.with_name(
            f"{input_path.stem}_fixed{input_path.suffix}"
        )
    else:
        output_path = Path(output_yaml)

    try:
        # ==================================================
        # 1. 读取 YAML
        # ==================================================

        with input_path.open("r", encoding="utf-8-sig") as f:
            config = yaml.safe_load(f)

        if not isinstance(config, dict):
            raise ValueError("YAML 根节点不是字典")

        proxies = config.get("proxies", [])
        proxy_groups = config.get("proxy-groups", [])

        if not isinstance(proxies, list):
            raise ValueError("proxies 格式错误")

        if not isinstance(proxy_groups, list):
            raise ValueError("proxy-groups 格式错误")

        # ==================================================
        # 2. 建立真实节点索引
        # ==================================================

        proxy_names = {
            p["name"]
            for p in proxies
            if isinstance(p, dict)
            and isinstance(p.get("name"), str)
        }

        group_names = {
            g["name"]
            for g in proxy_groups
            if isinstance(g, dict)
            and isinstance(g.get("name"), str)
        }

        valid_refs = (
            proxy_names
            | group_names
            | BUILTIN_POLICIES
        )

        node_index = defaultdict(list)

        for proxy in proxies:
            if not isinstance(proxy, dict):
                continue

            name = proxy.get("name")

            if not isinstance(name, str):
                continue

            for key in extract_node_keys(name):
                node_index[key].append(name)

        # ==================================================
        # 3. 修复代理组
        # ==================================================

        replaced = 0
        removed = 0
        unchanged = 0
        ambiguous = []

        for group in proxy_groups:

            if not isinstance(group, dict):
                continue

            members = group.get("proxies")

            if not isinstance(members, list):
                continue

            group_name = group.get("name", "未命名代理组")
            new_members = []

            for member in members:

                if not isinstance(member, str):
                    new_members.append(member)
                    continue

                # 已存在的节点、组引用、内置策略
                if member in valid_refs:
                    new_members.append(member)
                    unchanged += 1
                    continue

                # 国家代码 + 编号匹配
                candidates = set()

                for key in extract_node_keys(member):
                    candidates.update(node_index.get(key, []))

                if len(candidates) == 1:

                    real_name = next(iter(candidates))
                    new_members.append(real_name)
                    replaced += 1

                    print(f"[替换] {member} -> {real_name}")

                elif len(candidates) > 1:

                    ambiguous.append(
                        (group_name, member, sorted(candidates))
                    )

                    print(f"[歧义] {group_name}: {member}")
                    for candidate in sorted(candidates):
                        print(f"       候选：{candidate}")

                else:

                    removed += 1
                    print(f"[删除失效引用] {group_name}: {member}")

            # 保持顺序并去重
            group["proxies"] = list(dict.fromkeys(new_members))

        # ==================================================
        # 4. 修复 DNS 中不存在的 gfw 分类
        # ==================================================

        dns_removed = 0

        dns = config.get("dns")

        if isinstance(dns, dict):

            fallback_filter = dns.get("fallback-filter")

            if isinstance(fallback_filter, dict):

                geosite = fallback_filter.get("geosite")

                if isinstance(geosite, list):

                    new_geosite = [
                        item for item in geosite
                        if not (
                            isinstance(item, str)
                            and item.strip().lower() == "gfw"
                        )
                    ]

                    dns_removed = len(geosite) - len(new_geosite)

                    if dns_removed:

                        if new_geosite:
                            fallback_filter["geosite"] = new_geosite
                        else:
                            fallback_filter.pop("geosite", None)

                        print("[DNS] 已删除 fallback-filter 中的 gfw")

        # ==================================================
        # 5. 检查所有代理组引用
        # ==================================================

        errors = []

        for group in proxy_groups:

            if not isinstance(group, dict):
                continue

            group_name = group.get("name", "未命名代理组")

            for member in group.get("proxies", []):

                if isinstance(member, str) and member not in valid_refs:
                    errors.append((group_name, member))

        # 有歧义或无效引用时不输出
        if ambiguous or errors:

            print("[失败] 存在未解决的代理组引用，未生成文件")

            for group_name, member in errors:
                print(f"  {group_name}: {member}")

            return None

        # ==================================================
        # 6. 输出修复文件
        # ==================================================

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8", newline="\n") as f:

            yaml.safe_dump(
                config,
                f,
                allow_unicode=True,
                sort_keys=False,
                default_flow_style=False,
                width=120
            )

        # ==================================================
        # 7. 再次读取验证
        # ==================================================

        with output_path.open("r", encoding="utf-8") as f:
            check_config = yaml.safe_load(f)

        if not isinstance(check_config, dict):
            raise ValueError("输出文件验证失败")

        print("\n========== Clash 修复完成 ==========")
        print(f"输入文件：{input_path}")
        print(f"输出文件：{output_path}")
        print(f"代理节点：{len(proxies)}")
        print(f"代理组：{len(proxy_groups)}")
        print(f"成功替换：{replaced}")
        print(f"删除失效引用：{removed}")
        print(f"保留原有引用：{unchanged}")
        print(f"删除 DNS 无效分类：{dns_removed}")
        print("剩余无效引用：0")

        return str(output_path)

    except Exception as e:

        print(f"[修复失败] {e}")
        return None




def extract_base64_from_data(data):
    """
    递归遍历数据结构，提取符合特征的Base64编码字符串
    """
    base64_strings = []

    def recursive_search(item):
        # 如果是字符串，检查是否符合Base64特征且是节点链接的编码
        if isinstance(item, str):
            # 节点链接的Base64通常以 vmess://、vless://、ss:// 等开头，编码后有特征
            # 同时长度较长（过滤掉短字符串），且符合Base64字符集
            if len(item) > 100:  # 过滤短字符串
                try:
                    # 尝试解码，验证是否为有效的Base64
                    # 先处理可能的填充问题
                    padding = len(item) % 4
                    if padding != 0:
                        item += '=' * (4 - padding)
                    # 解码验证
                    base64.b64decode(item, validate=True)
                    # 检查解码后是否包含节点协议特征（可选，增强准确性）
                    decoded = base64.b64decode(item).decode('utf-8', errors='ignore')
                    if any(protocol in decoded for protocol in ['vmess://', 'vless://', 'ss://', 'trojan://']):
                        base64_strings.append(item)
                except (base64.binascii.Error, ValueError):
                    # 不是有效的Base64，跳过
                    pass

        # 如果是列表，递归遍历每个元素
        elif isinstance(item, list):
            for sub_item in item:
                recursive_search(sub_item)

        # 如果是字典，递归遍历每个值
        elif isinstance(item, dict):
            for value in item.values():
                recursive_search(value)

    # 开始递归搜索
    recursive_search(data)
    return base64_strings
# 全局异常捕获
def exception_hook(exctype, value, tb):
    from datetime import datetime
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


def run_command(cmd: str) -> str:
    """执行命令行并返回输出"""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()


def tcping(ip: str, port: int, count=3) -> float:
    """TCPing 测试延迟 (ms)"""
    cmd = f'tcping -n {count} {ip} {port}'
    output = run_command(cmd)

    # 解析平均延迟（示例输出："Average = 120ms"）
    for line in output.split('\n'):
        # print('line98',line)
        if "Average" in line:# Minimum = 38.560ms, Maximum = 64.959ms, Average = 52.615ms
            return float(line.split('=')[-1].strip().replace('ms', ''))
    return float('inf')  # 如果失败返回无限大


def speed_test(url: str, timeout=5) -> float:
    """CURL 下载测速 (MB/s)"""
    cmd = f'curl -o NUL -w "%{{speed_download}}" --max-time {timeout} {url}'
    print('cmd109',cmd)
    try:
        speed_bytes = float(run_command(cmd))
        return speed_bytes / (1024 * 1024)  # 转换为MB/s
    except:
        return 0


def evaluate_node(node: Dict) -> Dict:
    """评估节点质量（延迟 + 速度）"""
    print(f"正在测试节点 [{node['name']}]...")
    latency = tcping(node["ip"], node["port"])
    speed = speed_test(SPEED_TEST_URL)
    score = (1 / latency) * 0.7 + speed * 0.3  # 加权评分（延迟权重70%，速度30%）

    return {
        **node,
        "latency": latency,
        "speed": speed,
        "score": score
    }


def update_clash_config(best_node: Dict):
    """修改clash配置文件"""
    with open(clash_CONFIG_PATH, 'r', encoding='utf-8') as f:
        config = json.load(f)

    # 更新outbound配置
    for outbound in config["outbounds"]:
        if outbound["tag"] == "proxy":
            outbound["settings"]["vnext"][0]["address"] = best_node["ip"]
            outbound["settings"]["vnext"][0]["port"] = best_node["port"]
            outbound["settings"]["vnext"][0]["users"][0]["id"] = best_node["id"]

    with open(clash_CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)


def restart_clash():
    """重启clash服务"""
    run_command(f'taskkill /f /im clash.exe')
    time.sleep(2)
    subprocess.Popen([clash_EXE_PATH, '-config', clash_CONFIG_PATH], shell=True)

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


def get_ss(ss_url=f'https://clashse.com/fs/public/{today}/kdfbypk.txt'):
    # import requests
    proxies = {"http": "socks5h://127.0.0.1:" + '0', "https": "socks5h://127.0.0.1:" + '0'}
    # proxy_port_list = [0,88, 8100, 10801, 10802, 10805, 10806, 8899, 10999]
    proxy_port_list = [0,88, 8100, 10801, 10802, 10805, 10806, 8899, 10999]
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
    # print('nuxt_script306',nuxt_script)
    if not nuxt_script:
        print("未找到__NUXT_DATA__脚本标签")
    else:
        # 3. 提取脚本内的JSON数据
        nuxt_data_str = nuxt_script.string.strip()
        try:
            # 解析JSON数组（__NUXT_DATA__是数组格式）
            # nuxt_data = json.loads(nuxt_data_str)
            # nuxt_data = nuxt_data_str
            for i,nuxt_data in enumerate(json.loads(nuxt_data_str)):
                # print('nuxt_data315',nuxt_data)
                if "'url': 392" in str(nuxt_data):
                    base64_str = json.loads(nuxt_data_str)[i+1]
                    # print('base64_str362',base64_str)
                    return base64_str
        except Exception as e:
            print(f"JSON解析失败：{e}")

    # 备用方案：如果上述方法失效，直接用正则全局匹配Base64串
    def extract_base64_by_regex(html_str):
        # 匹配以dmxlc3M6Ly8开头的Base64串（长度很长）
        pattern = re.compile(r'dmxlc3M6Ly8[A-Za-z0-9+/=]+')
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



def find_proxy_group(url_yaml):
    """
    自动识别真正走代理的 Clash/Mihomo 代理组。

    特点：
    1. 排除 DIRECT、REJECT 等直连或拦截选项。
    2. 支持递归检查嵌套代理组。
    3. 优先选择主代理选择组。
    4. 找不到安全代理组时直接报错，不使用 DIRECT。
    """

    with open(url_yaml, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    # 真正的代理节点
    proxy_names = {
        p["name"]
        for p in config.get("proxies", [])
        if isinstance(p, dict) and p.get("name")
    }

    # 所有代理组
    groups = {
        g["name"]: g
        for g in config.get("proxy-groups", [])
        if isinstance(g, dict) and g.get("name")
    }

    # 禁止出现的选项
    forbidden = {
        "DIRECT",
        "REJECT",
        "REJECT-DROP",
        "PASS",
        "COMPATIBLE",
        "GLOBAL"
    }

    # 递归判断一个组是否完全由代理节点组成
    def is_proxy_only(name, visited=None):

        if not isinstance(name, str) or name in forbidden:
            return False

        # 真正的代理节点
        if name in proxy_names:
            return True

        if name not in groups:
            return False

        if visited is None:
            visited = set()

        # 防止循环引用
        if name in visited:
            return False

        visited = visited | {name}

        members = groups[name].get("proxies", [])

        if not isinstance(members, list) or not members:
            return False

        # 必须所有成员都是安全代理
        return all(
            is_proxy_only(member, visited)
            for member in members
        )

    # 候选安全代理组
    candidates = []

    for name, group in groups.items():

        group_type = str(group.get("type", "")).lower()

        if group_type not in {
            "select",
            "url-test",
            "fallback",
            "load-balance"
        }:
            continue

        members = group.get("proxies", [])

        if not members:
            continue

        if all(is_proxy_only(member) for member in members):
            candidates.append((name, group_type))

    if not candidates:
        raise ValueError(
            "没有找到安全代理组！"
            "请检查 YAML 中的 proxies 和 proxy-groups。"
        )

    # 优先选择主代理组
    preferred_keywords = [
        "节点选择",
        "代理选择",
        "代理",
        "proxy"
    ]

    for keyword in preferred_keywords:
        for name, group_type in candidates:
            if keyword.lower() in name.lower():
                print(f"自动识别代理组：{name}")
                print(f"代理组类型：{group_type}")
                return name

    # 没有主代理组时，优先自动测速组
    priority = [
        "url-test",
        "fallback",
        "load-balance",
        "select"
    ]

    for group_type in priority:
        for name, current_type in candidates:
            if current_type == group_type:
                print(f"自动识别代理组：{name}")
                print(f"代理组类型：{current_type}")
                return name

    raise ValueError("没有找到可用的代理组！")

def is_valid_yaml_file(path):
    """检查文件是否为有效 Clash YAML，排除 Cloudflare/HTML 错误页。"""
    try:
        if not os.path.isfile(path):
            return False

        with open(path, "r", encoding="utf-8-sig", errors="ignore") as f:
            head = f.read(4096)

        if not head.strip():
            return False

        low = head.lstrip().lower()
        if (
            low.startswith("<!doctype")
            or low.startswith("<html")
            or "<title>" in low
            or "cloudflare" in low
            or "error 1027" in low
        ):
            print(f"[校验失败] {path} 是 HTML/错误页，不是 YAML")
            return False

        with open(path, "r", encoding="utf-8-sig") as f:
            data = yaml.safe_load(f)

        if not isinstance(data, dict):
            print(f"[校验失败] {path} 根节点不是字典")
            return False

        if "proxies" not in data and "proxy-groups" not in data:
            print(f"[校验失败] {path} 缺少 proxies/proxy-groups")
            return False

        return True

    except Exception as e:
        print(f"[校验失败] {path}: {e}")
        return False




def merge_proxies_old(template_file="clash7.yaml",
                  proxies_file="clash_proxies.yaml",
                  output_file="clash_proxies_full.yaml"):
    # 1. 读取完整模板
    with open(template_file, "r", encoding="utf-8") as f:
        template = f.read()

    # 2. 读取只有 proxies 的文件，提取 proxies 块的内容（不含 "proxies:" 这一行）
    with open(proxies_file, "r", encoding="utf-8") as f:
        proxies_text = f.read()

    # 提取 proxies: 之后的内容（去掉顶部的 "proxies:" 行）
    m = re.search(r'^\s*proxies:\s*\n(.*)', proxies_text, re.DOTALL | re.MULTILINE)
    if not m:
        raise ValueError("clash_proxies.yaml 中未找到 proxies: 段")
    new_proxies_body = m.group(1).rstrip() + "\n"

    # 3. 在模板里定位 proxies: 到下一个顶格 key 之间的内容，并替换
    pattern = re.compile(
        r'(^proxies:\s*\n)(.*?)(?=^\S+:)',   # 匹配 proxies: 块，直到下一个顶格 key
        re.DOTALL | re.MULTILINE
    )
    if not pattern.search(template):
        raise ValueError("clash7.yaml 中未找到 proxies: 段")

    merged = pattern.sub(lambda m: m.group(1) + new_proxies_body, template, count=1)

    # 4. 写出
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(merged)
    print(f"已生成: {output_file}")



def get_clash_link():
    url_yamls = []
    for i, url in enumerate(url1_list):

        if i == 3:
            url_yaml = f"{type_}1{len(url1_list)+1}.yaml"
        else:
            url_yaml = f"{type_}1{i+1}.yaml"

        if 'cbusifabcap' in url:
            proxy_file = "clash_proxies.yaml"

            # 1) 先尝试镜像
            try:
                download_file2('https://ghfile.geekertao.top/' + url, proxy_file)
            except Exception as e:
                print(f"[警告] 镜像下载异常: {e}")

            # 2) 校验镜像内容，失败则回退原始地址
            if not is_valid_yaml_file(proxy_file):
                print("[警告] 镜像返回无效内容，回退原始 GitHub 地址")
                if os.path.exists(proxy_file):
                    os.remove(proxy_file)
                download_files.download_file(url, proxy_file)

            # 3) 仍无效则跳过该源，避免整个程序崩溃
            if not is_valid_yaml_file(proxy_file):
                print(f"[跳过] {url} 无法获取有效 YAML，跳过此源")
                continue

            # 4) 下载完整配置并合并
            download_files.download_file(url, url_yaml)
            merge_proxies(output_file=url_yaml)
        else:
            download_file2('https://ghfile.geekertao.top/' + url, url_yaml)
            download_files.download_file(url, url_yaml)
        with open(url_yaml, "r", encoding="utf-8") as f:
            content = f.read()
        # proxy_group_name = find_proxy_group(url_yaml)
        # print()
        replacements = [
            # ("10801", "8899"),
            # ("10802", "8899"),
            # ("7890", "8899"),
            # ("7891", "8899"),
            # ("7892", "8899"),
            ("log-level: silent", "log-level: info"),
            ("global-client-fingerprint: chrome", ""),

            # ("rules:", f"rules:\n- DOMAIN,ipv4.download.thinkbroadband.com,🚀 {proxy_group_name}\n"),
            # ("rules :", f"rules :\n- DOMAIN,ipv4.download.thinkbroadband.com,🚀 {proxy_group_name}\n"),
        ]

        very_good_config = content

        for old, new in replacements:
            very_good_config = very_good_config.replace(old, new)

        # 解析 YAML，修复空 cipher
        config_data = yaml.safe_load(very_good_config)
        if config_data and 'proxies' in config_data:
            for proxy in config_data['proxies']:
                if proxy.get('type') == 'vmess' and proxy.get('cipher') == '':
                    proxy['cipher'] = 'auto'
        very_good_config = yaml.dump(config_data, allow_unicode=True, sort_keys=False)

        # 处理 mixed-port
        if 'mixed-port' in content:
            # 有 mixed-port 时替换
            very_good_config = very_good_config.replace("mixed-port: 7890", "mixed-port: 8899")
            very_good_config = very_good_config.replace("mixed-port:7890", "mixed-port: 8899")
        else:
            # 无 mixed-port 时在最前面添加
            very_good_config = "mixed-port: 8899\n" + very_good_config

        with open(url_yaml, "w", encoding="utf-8") as f:
            f.write(very_good_config)

        url_yamls.append(url_yaml)
    return url_yamls



def kill_all_proxy_cores():
    """停止本程序可能启动的两个核心，避免旧核心占用测速端口。"""
    # for name in (f"{type_}.exe"):
    try:
        kill_exe(f"{type_}.exe")
    except Exception:
        traceback.print_exc()



def get_config_informationurl(local_port):


    node_link_list = get_clash_link()
    # 解析所有节点
    backup_average_speed_list = []
    backup_valid_node_list = []
    valid_node_list = []
    average_speed_list = []
    link_err_list = []
    skipped_node_list = []

    # while True:
    for i,link in enumerate(node_link_list):

        cmd_on_color.printMag(f"++++++++++++++++++++++++++处理节点进度{i+1}/{len(node_link_list)}++++++++++++++++++++++++++")
        # cmd_on_color.printCya(f"开始处理的第{i+1}个节点b64全部信息为：{link}")

        print(fr"开始对{link}进行测速")  ## clash11.yaml
        kill_all_proxy_cores()

        exe_name = f"{type_}.exe"
        exe_name_path = os.path.join(object_name, exe_name)
        cmd = [exe_name_path, "-d", object_name,"-f", os.path.join(object_name, f"{link}")]
        #clash1.exe -d "D:\客户端集合代理" -f "D:\客户端集合代理\clash1.yaml"
        print("启动核心命令:", subprocess.list2cmdline(cmd))
        if not os.path.isfile(exe_name_path):
            message = f"缺少核心程序 {exe_name}，该yaml暂时跳过。请将核心放到程序目录：{exe_name_path}"
            cmd_on_color.printRed(message)
            link_err_list.append(link)
            continue
        process = subprocess.Popen(
            cmd,
            cwd=object_name,
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )

        # state, average_speed = download_files.download_file_state('https://i.pinimg.com/originals/cd/55/08/cd5508e5c2e50e38e4227ac630741f5d.gif', os.getcwd() + r"\test_speed.gif", local_port)
        average_speed = '-1.000'
        for i in range(8):
            average_speed = download_files.test_speed(url='https://i.pinimg.com/originals/cd/55/08/cd5508e5c2e50e38e4227ac630741f5d.gif',proxy_port=local_port)
            if average_speed == '-1.000':
                pass
            else:
                break
        kill_all_proxy_cores()
        # 第二层检测
        if average_speed == '-1.000':
            cmd_on_color.printRed(f"{link[:18]}该yaml不可以上网，准备换下一个yaml！252")
        elif float(average_speed) < 2.000:
            cmd_on_color.printBlu(f'{link[:18]}该yaml速度小于【2M】，不过【可以上网】，其平均速度为{average_speed}MB/s')
            backup_valid_node_list.append(link)
            backup_average_speed_list.append(average_speed)
        else:
            cmd_on_color.printGre(f'{link[:18]}该yaml可以上网，其平均速度为{average_speed}MB/s')
            valid_node_list.append(link)
            average_speed_list.append(average_speed)

    kill_all_proxy_cores()
    cmd_on_color.printRed(
        f"真正解析失败的yaml数目：{len(link_err_list)}个，具体如下：\n{link_err_list}"
    )
    cmd_on_color.printBlu(
        f"跳过的非yaml/暂不支持yaml数目：{len(skipped_node_list)}个"
    )
    cmd_on_color.printCya(f"总共需要处理的yaml数目：{len(node_link_list)}个,均可以上网的为{len(backup_valid_node_list)+len(valid_node_list)}个：{backup_valid_node_list+valid_node_list}")
    cmd_on_color.printMag(f'测速完成！{len(average_speed_list)}个有效yaml的速度(大于2M)列表：{average_speed_list}')
    if len(average_speed_list) == 0:#如果yaml为0个  就切换备用yaml
        average_speed_list = backup_average_speed_list
        valid_node_list = backup_valid_node_list  #[yaml]
        cmd_on_color.printMag(f'改用【小于2M】的备用yaml数目！{len(average_speed_list)}个【备用】有效yaml的速度列表：{average_speed_list}')
    # 步骤1: 生成带原始序号的元组列表
    indexed_data = list(enumerate(average_speed_list))  # [(0, '1.423'), (1, '1.213'), ...]

    # 步骤2: 按值排序（升序）
    valid_node_list_sorted_data = sorted(indexed_data, key=lambda x: float(x[1]), reverse=True)
    with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list_sorted_data.txt', 'w+', encoding='utf-8') as f:
        f.write(f'{valid_node_list_sorted_data}')
    with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'w+', encoding='utf-8') as f:
        f.write(f'{valid_node_list}') #[clash11.yaml]

    # 步骤3: 输出排序后的序号和对应值
    # print("排序后序号\t原始序号\t值")
    for new_idx, (old_idx, value) in enumerate(valid_node_list_sorted_data, start=1):
        if new_idx == 1:
            # print(f"{new_idx}\t\t{max_index}\t\t{max_value}")
            # max_index = average_speed_list.index(max_value)
            max_value = value
            max_index = old_idx
            very_good_node = valid_node_list[max_index]  ##[clash11.yaml]
            cmd_on_color.printBlu(f"速度最快的yaml: {very_good_node}, 其速度为: {max_value}MB/s，开始将其写入配置文件，并运行！")
            copy(very_good_node,'clash.yaml')
            upload('clash.yaml')
            return very_good_node


    # return very_good_config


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
            resp = requests.get(url, stream=True, timeout=8, headers=headers, proxies=proxies, verify=False)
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
        # if n > 0 :#test
            break
        time.sleep(2)
    return err


def kill_clashN_Alvin10899_exe():
    print('开始终止clashN_Alvin10899.exe')
    n = 0
    p = 0
    while True:
        os.system("taskkill /F /IM clashN_Alvin10899.exe")
        not_kill_list = []
        pids = psutil.pids()
        for pid in pids:
            try:
                p = psutil.Process(pid)
                if 'clashN_Alvin10899' in p.name():
                    not_kill_list.append('未杀死！')
                    #os.system("taskkill /PID " + str(p.pid))
                    #os.system('taskkill /pid ' + str(p.pid) + ' /f')
                else:
                    pass
            except:
                pass
        
        if len(not_kill_list) != 0:
            print('终止clashN_Alvin10899失败！准备开始重新终止！')
            try:
                #os.system("taskkill /PID " + str(p.pid))
                #os.system('taskkill /pid ' + str(p.pid) + ' /f')
                os.system("taskkill /F /IM clashN_Alvin10899.exe")
            except:
                traceback.print_exc()
                pass
        else:
            print('终止clashN_Alvin10899成功！')
            break
        
        time.sleep(2)
        if n >= 2:
            break
        n += 1



def kill_exe(exe_name = f"{type_}.exe"):
    # exe_name = f"{type_}.exe"
    # exe_name_path = fr"{object_name}\{exe_name}"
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
            cmd_on_color.printRed(f'终止{exe_name}失败！准备开始重新终止！')
            try:
                # os.system("taskkill /PID " + str(p.pid))
                # os.system('taskkill /pid ' + str(p.pid) + ' /f')
                os.system(f"taskkill /F /IM {exe_name}")
            except:
                traceback.print_exc()
                pass
        else:
            print(f'终止{exe_name}成功！')
            break

        time.sleep(2)
        if n >= 2:
            break
        n += 1
port88_err_num = 1
def start_exe(local_port, run_type='单独', err_node_number=1,show_notification_state = True):
    global port88_err_num
    if run_type=='所有':
        exe_name = f"clash_all.exe"
    else:
        exe_name = f"{type_}.exe"
    exe_name_path = fr"{object_name}\{exe_name}"
    print(f'开始启动{exe_name}')
    # if '表示子进程已经终止' in state:
    #     today_num = time.strftime('%Y%m%d%H%M%S', time.localtime(time.time()))
    #     cmd_on_color.printRed(f"{today_num} 程序被杀死，准备重启！105")
    #     state = start_exe(local_port,run_type)
    # print(f'开始启动{exe_name}')
    file_path = object_name + fr'\{type_}_configs_port{local_port}.yaml'  # 替换为实际文件路径
    state = f'不可以上网'
    # node_int = 8
    try:
        with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
            valid_node_list = [x for x in eval(f.read()) if os.path.isfile(x)]
        node_int = len(valid_node_list)
    except:
        node_int = 0
    if os.path.exists(file_path):
        if os.path.isfile(file_path):
            print(f"文件 '{file_path}' 存在")
            for i in range(node_int):
                cmd = f'{exe_name_path} -d "{object_name}" -f "{file_path}"'  #clash1.exe -d "D:\客户端集合代理" -f "D:\客户端集合代理\clash1.yaml"
                state = str(run_exe(local_port, run_type, cmd, object_name_output_log, type_, exe_name, pid, exe_name_path,err_node_number,show_notification_state))
                if '表示子进程已经终止' in state or '端口冲突' in state:
                    port88_err_num+=1
                    print('port88_err_num565',port88_err_num)
                    if port88_err_num<8:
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
                if run_type=='单独':
                    break
                    pass
                else:#全部  所有  D:\客户端集合代理\AI_all_auto.py
                    if f'不可以上网' in state or f'不可知的异常' in state:
                        cmd_on_color.printRed(f'{exe_name}第{i+1}个节点无法上网，准备切换第{i+2}个节点')
                        if run_type == '所有':
                            exe_name = f"clash_all.exe"
                            kill_exe(exe_name)
                        else:
                            kill_exe(exe_name)
                        try:
                            with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list_sorted_data.txt', 'r+', encoding='utf-8') as f:
                                valid_node_list_sorted_data = eval(f.read())
                            with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
                                valid_node_list = eval(f.read())

                            for new_idx, (old_idx, value) in enumerate(valid_node_list_sorted_data, start=1):
                                if new_idx == i+2:
                                    # print(f"{new_idx}\t\t{max_index}\t\t{max_value}")
                                    # max_index = average_speed_list.index(max_value)
                                    max_value = value
                                    max_index = old_idx
                                    very_good_node = valid_node_list[max_index]
                                    cmd_on_color.printBlu(f"节点: {very_good_node}, 其速度为: {max_value}MB/s，开始将其写入配置文件，并运行！")
                                    very_good_config = very_good_node
                                    if very_good_config and very_good_config != -1:
                                        generate_2_config(very_good_config, file_name_8899, file_name_88)
                                        # time.sleep(2)
                                        # upload(fr'{type_}_configs_port{local_port}.yaml')
                                        # upload(fr'{type_}_configs_port88.yaml')
                                    print(f'开始杀死进程{exe_name}')
                                    kill_exe()  # exe_name, exe_name_path, object_name
                        except:
                            state = f'不可以上网，配置文件不存在'
        else:
            print(f"'{file_path}' 存在，但不是文件")
    else:
        print(f"文件 '{file_path}' 不存在")
        state = f'不可以上网，配置文件不存在'
    if f'不可以上网' in state or f'不可知的异常' in state:
        if run_type=='单独':
            pass
        else:
            cmd_on_color.printRed(f'{exe_name}前{node_int}个速度最快的都不能上网！准备更换端口！')
        # os.system(f"taskkill /F /IM {exe_name}")
        pass
    return state


def generate_2_config(very_good_config,file_name_8899,file_name_88):
    if not very_good_config or very_good_config == -1:
        print(f"[跳过] very_good_config 无效: {very_good_config}")
        return False
    if not os.path.isfile(very_good_config):
        print(f"[错误] 配置文件不存在: {very_good_config}，跳过复制")
        return False
    print(f"复制文件{very_good_config}到{file_name_8899}")
    copy(very_good_config, file_name_8899)
    copy(very_good_config, "clash.yaml")
    with open(very_good_config, 'r+', encoding='utf-8') as f:
        very_good_config_r = f.read().replace('8899', '88')
    with open(file_name_88, 'w+', encoding='utf-8') as f:
        f.write(very_good_config_r)
    pass


def main_proxy(local_port=8899):

    download_files.download_file(fr"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{file_name_8899}",
                                 f"{file_name_8899}")
    download_files.download_file(fr"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{file_name_88}", f"{file_name_88}")

    time.sleep(2)

    # 启动监控进程
    subprocess.Popen([sys.executable, "monitor.py", str(pid), f"{type_}"])
    kill_exe()



    exe_name = f"{type_}.exe"
    exe_name_path = fr"{object_name}\{exe_name}"
    cmd_on_color.printCya(f'++++++++++++++++++++++++++++++++启动{type_}中，请耐心等待............++++++++++++++++++++++++++++++++')
    very_good_config = -1
    n=0

    try:
        with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
            valid_node_list = [x for x in eval(f.read()) if os.path.isfile(x)]
        node_index = len(valid_node_list)
    except:
        node_index = 0
    if node_index == 0:#无有效节点  需要更新
        very_good_config = get_config_informationurl(local_port)  #clash17.yaml
        if very_good_config and very_good_config != -1:
            if not generate_2_config(very_good_config, file_name_8899, file_name_88):
                # 文件缺失，重新获取
                very_good_config = get_config_informationurl(local_port)
                if very_good_config and very_good_config != -1:
                    generate_2_config(very_good_config, file_name_8899, file_name_88)

        print(f'575开始杀死进程{exe_name}')
        kill_exe()  # exe_name, exe_name_path, object_name
        try:
            with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
                valid_node_list = [x for x in eval(f.read()) if os.path.isfile(x)]
            node_index = len(valid_node_list)
        except:
            node_index = 0
    else:
        kill_exe()
        while True:
            try:
                with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list_sorted_data.txt', 'r+', encoding='utf-8') as f:
                    valid_node_list_sorted_data = eval(f.read())
                with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
                    valid_node_list = eval(f.read())
                break
            except:
                very_good_config = get_config_informationurl(local_port)
        for new_idx, (old_idx, value) in enumerate(valid_node_list_sorted_data, start=1):
            # if new_idx == i + 2:
                # print(f"{new_idx}\t\t{max_index}\t\t{max_value}")
                # max_index = average_speed_list.index(max_value)
                max_value = value
                max_index = old_idx
                very_good_node = valid_node_list[max_index]
                cmd_on_color.printBlu(f"节点: {very_good_node}, 其速度为: {max_value}MB/s，开始将其写入配置文件，并运行！")
                very_good_config = very_good_node

        if very_good_config and very_good_config != -1:
            generate_2_config(very_good_config, file_name_8899, file_name_88)
            # time.sleep(2)
            # # upload(fr'{type_}_configs_port{local_port}.yaml')
            # # upload(fr'{type_}_configs_port88.yaml')

    while True:
        try:
            # 新增修复代码
            try:
                with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
                    valid_node_list = [x for x in eval(f.read()) if os.path.isfile(x)]
                node_index = len(valid_node_list)
            except:
                node_index = 0
            cmd_on_color.printMag(fr'需要运行并【可以上网】的节点数目为：{node_index}个')
            for i in range(node_index):
                state_ = start_exe(local_port,err_node_number=n+1)
                print('state_412',state_)
                # time.sleep(188)
                # break
                if f'不可以上网' in state_ or f'不可知的异常' in state_:
                    if n <= 2:
                        show_notification(f"端口 {local_port} 链接错误！准备更新配置", f"{state_}【第{i+1}次检测)】", "error")
                    if '配置文件不存在' in state_ or '配置缺失' in state_:

                        print(f'代理错误，IP配置有错误？开始重新获取最新IP配置=={type_}')
                        very_good_config = get_config_informationurl(local_port)
                        # i-=1
                        # config = get_config_informationurl1()
                        # config = get_config_informationurl3()
                    else:##  只是 不可以上网
                        cmd_on_color.printRed(f'{exe_name}第{i + 1}个节点无法上网，准备切换第{i + 2}个节点')
                        kill_exe()
                        while True:
                            try:
                                with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list_sorted_data.txt', 'r+', encoding='utf-8') as f:
                                    valid_node_list_sorted_data = eval(f.read())
                                with open(fr'{os.getcwd()}/valid_node_list/{type_}_valid_node_list.txt', 'r+', encoding='utf-8') as f:
                                    valid_node_list = eval(f.read())
                                break
                            except:
                                very_good_config = get_config_informationurl(local_port)
                        for new_idx, (old_idx, value) in enumerate(valid_node_list_sorted_data, start=1):
                            if new_idx == i + 2:
                                # print(f"{new_idx}\t\t{max_index}\t\t{max_value}")
                                # max_index = average_speed_list.index(max_value)
                                max_value = value
                                max_index = old_idx
                                very_good_node = valid_node_list[max_index]
                                cmd_on_color.printBlu(f"节点: {very_good_node}, 其速度为: {max_value}MB/s，开始将其写入配置文件，并运行！")
                                very_good_config = very_good_node
                    # print('very_good_config596',very_good_config)
                    if very_good_config and very_good_config!=-1:
                        generate_2_config(very_good_config, file_name_8899, file_name_88)
                        # time.sleep(2)
                        # # upload(fr'{type_}_configs_port{local_port}.yaml')
                        # # upload(fr'{type_}_configs_port88.yaml')

                    print(f'开始杀死进程{exe_name}')
                    kill_exe()  # exe_name, exe_name_path, object_name
                if state_ == f'有一个在运行，不能同时运行2个':
                    def popup():
                        win32api.MessageBox(None, f'有一个在运行，不能同时运行2个{type_}', '来自FSO的警告', win32con.MB_ICONWARNING + win32con.MB_SERVICE_NOTIFICATION)

                    threading.Thread(target=popup).start()

                    break
            cmd_on_color.printRed(f'{exe_name}前{node_index}个速度最快的都不能上网！准备重新获取最新IP配置！')
            very_good_config = get_config_informationurl(local_port)
            if very_good_config and very_good_config != -1:
                generate_2_config(very_good_config, file_name_8899, file_name_88)
                # time.sleep(2)
                # upload(fr'{type_}_configs_port{local_port}.yaml')
                # upload(fr'{type_}_configs_port88.yaml')
            print(f'开始杀死进程{exe_name}')
            kill_exe()  # exe_name, exe_name_path, object_name
            if n>18:
                n = 0
                download_files.download_file(fr"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port{local_port}.yaml",
                                             f"{type_}_configs_port{local_port}.yaml")
                download_files.download_file(fr"https://nvst-video-tio.oss-cn-chengdu.aliyuncs.com/20260909/9/9/{type_}_configs_port88.yaml", f"{type_}_configs_port88.yaml")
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


def parse_vmess(vmess_link):
    """解析 VMess 链接（带错误处理）"""
    try:
        # 提取 Base64 部分并解码
        vmess_json = base64.b64decode(vmess_link[8:] + '=' * (-len(vmess_link[8:]) % 4)).decode('utf-8')
        vmess = json.loads(vmess_json)

        # 处理非法 alterId
        alter_id = 0
        if "aid" in vmess:
            try:
                alter_id = int(vmess["aid"])
            except (ValueError, TypeError):
                alter_id = 0  # 默认值

        # 构建有效配置
        return {
            "protocol": "vmess",
            "settings": {
                "vnext": [{
                    "address": vmess["add"],
                    "port": int(vmess["port"]),
                    "users": [{
                        "id": vmess["id"],
                        "alterId": alter_id,
                        "security": vmess.get("scy", "auto")
                    }]
                }]
            },
            "streamSettings": {
                "network": vmess.get("net", "tcp"),
                "security": vmess.get("tls", ""),
                "tcpSettings": {
                    "header": {
                        "type": vmess.get("type", "none")
                    }
                } if vmess.get("net") == "tcp" else None,
                "wsSettings": {
                    "path": vmess.get("path", ""),
                    "headers": {"Host": vmess.get("host", "")}
                } if vmess.get("net") == "ws" else None
            },
            "tag": unquote(vmess.get("ps", "vmess_node"))
        }
    except Exception as e:
        print(f"VMess 解析失败: {str(e)}")
        return None

def parse_trojan(trojan_link):
    """解析 Trojan 链接"""
    parsed = urlparse(trojan_link)
    query = parse_qs(parsed.query)

    stream_settings = {
        "network": query.get("type", ["tcp"])[0],
        "security": query.get("security", ["tls"])[0],
        "tlsSettings": {
            "serverName": query.get("sni", [""])[0],
            "allowInsecure": query.get("allowInsecure", ["0"])[0] == "1"
        },
        "wsSettings": {
            "path": query.get("path", [""])[0],
            "headers": {"Host": query.get("host", [query.get("sni", [""])[0]])[0]}
        } if query.get("type", [""])[0] == "ws" else None
    }

    # 清理空值
    stream_settings = {k: v for k, v in stream_settings.items() if v is not None}

    return {
        "protocol": "trojan",
        "settings": {
            "servers": [{
                "address": parsed.hostname,
                "port": parsed.port,
                "password": parsed.username,
                # "flow": query.get("flow", [""])[0],
                "level": 0
            }]
        },
        "streamSettings": stream_settings,
        "tag": unquote(parsed.fragment or "trojan_node")
    }


def parse_vless(vless_link):
    """解析 VLESS 链接"""
    parsed = urlparse(vless_link)
    query = parse_qs(parsed.query)

    stream_settings = {
        "network": query.get("type", ["tcp"])[0],
        "security": query.get("security", ["none"])[0],
        "tlsSettings": {
            "serverName": query.get("sni", [""])[0],
            "fingerprint": query.get("fp", [""])[0],
            "allowInsecure": query.get("allowInsecure", ["0"])[0] == "1"
        },
        "wsSettings": {
            "path": query.get("path", [""])[0],
            "headers": {"Host": query.get("host", [""])[0]}
        } if query.get("type", [""])[0] == "ws" else None,
        "grpcSettings": {
            "serviceName": query.get("serviceName", [""])[0]
        } if query.get("type", [""])[0] == "grpc" else None
    }

    # 清理空值
    stream_settings = {k: v for k, v in stream_settings.items() if v is not None}

    return {
        "protocol": "vless",
        "settings": {
            "vnext": [{
                "address": parsed.hostname,
                "port": parsed.port,
                "users": [{
                    "id": parsed.username,
                    # "flow": query.get("flow", [""])[0],
                    "encryption": "none"
                }]
            }]
        },
        "streamSettings": stream_settings,
        "tag": unquote(parsed.fragment or "vless_node")
    }

def parse_hysteria(hysteria_link):
    """解析 hysteria 链接"""
    parsed = urlparse(hysteria_link)
    query = parse_qs(parsed.query)

    # 提取基础信息
    auth_part = parsed.netloc.split('@')
    if len(auth_part) == 2:
        password = auth_part[0]
        server_info = auth_part[1]
    else:
        password = ""
        server_info = auth_part[0]

    server_parts = server_info.split(':')
    address = server_parts[0]
    port = int(server_parts[1]) if len(server_parts) > 1 else 443

    return {
        "protocol": "hysteria",
        "settings": {
            "servers": [
                {
                    "address": address,
                    "port": port,
                    "password": password,
                    "insecure": query.get("insecure", ["0"])[0] == "1",
                    "sni": query.get("sni", [""])[0]
                }
            ]
        },
        "streamSettings": {
            "network": "udp",
            "security": "tls",
            "tlsSettings": {
                "serverName": query.get("sni", [""])[0],
                "allowInsecure": query.get("insecure", ["0"])[0] == "1"
            }
        },
        "tag": unquote(parsed.fragment or "hysteria_node")
    }


def parse_hysteria2(hysteria2_link):
    """解析 Hysteria2 链接"""
    parsed = urlparse(hysteria2_link)
    query = parse_qs(parsed.query)

    # 提取基础信息
    auth_part = parsed.netloc.split('@')
    if len(auth_part) == 2:
        password = auth_part[0]
        server_info = auth_part[1]
    else:
        password = ""
        server_info = auth_part[0]

    server_parts = server_info.split(':')
    address = server_parts[0]
    port = int(server_parts[1]) if len(server_parts) > 1 else 443

    return {
        "protocol": "hysteria2",
        "settings": {
            "servers": [
                {
                    "address": address,
                    "port": port,
                    "password": password,
                    "insecure": query.get("insecure", ["0"])[0] == "1",
                    "sni": query.get("sni", [""])[0]
                }
            ]
        },
        "streamSettings": {
            "network": "udp",
            "security": "tls",
            "tlsSettings": {
                "serverName": query.get("sni", [""])[0],
                "allowInsecure": query.get("insecure", ["0"])[0] == "1"
            }
        },
        "tag": unquote(parsed.fragment or "hysteria2_node")
    }


def parse_shadowsocks(ss_link):
    """解析 Shadowsocks (SS) 链接"""
    if not ss_link.startswith('ss://'):
        return None

    # 处理 SS 格式：ss://method:password@host:port#name
    try:
        # 提取 base64 部分（去掉 ss:// 前缀）
        b64_part = ss_link[5:].split('#')[0]
        # 补齐 base64 填充
        b64_part += '=' * (-len(b64_part) % 4)
        decoded = base64.b64decode(b64_part).decode('utf-8')

        # 分割 method:password 和 host:port
        auth, server = decoded.split('@')
        method, password = auth.split(':')
        host, port = server.split(':')

        return {
            "protocol": "shadowsocks",
            "settings": {
                "servers": [{
                    "address": host,
                    "port": int(port),
                    "method": method,
                    "password": password,
                    "level": 0
                }]
            },
            "tag": unquote(ss_link.split('#')[1]) if '#' in ss_link else "ss_node"
        }
    except Exception as e:
        print(f"SS 解析失败: {str(e)}")
        return None


def parse_shadowsocksr(ssr_link):
    """解析 ShadowsocksR (SSR) 链接"""
    if not ssr_link.startswith('ssr://'):
        return None

    try:
        # 处理 SSR 的 base64 编码
        b64_part = ssr_link[6:].split('/')[0]
        b64_part += '=' * (-len(b64_part) % 4)
        decoded = base64.b64decode(b64_part).decode('utf-8')

        # SSR 格式：server:port:protocol:method:obfs:password_base64/?params
        parts = decoded.split(':')
        if len(parts) < 6:
            return None

        server = parts[0]
        port = parts[1]
        protocol = parts[2]
        method = parts[3]
        obfs = parts[4]
        password = base64.b64decode(parts[5] + '=' * (-len(parts[5]) % 4)).decode('utf-8')

        return {
            "protocol": "shadowsocksr",
            "settings": {
                "servers": [{
                    "address": server,
                    "port": int(port),
                    "method": method,
                    "password": password,
                    "protocol": protocol,
                    "protocol_param": "",
                    "obfs": obfs,
                    "obfs_param": ""
                }]
            },
            "tag": "ssr_node"
        }
    except Exception as e:
        print(f"SSR 解析失败: {str(e)}")
        return None


def parse_socks(socks_link):
    """解析 SOCKS 链接"""
    parsed = urlparse(socks_link)
    if not parsed.scheme.startswith('socks'):
        return None

    # socks4://user:pass@host:port
    # socks5://user:pass@host:port
    auth = parsed.netloc.split('@')[0] if '@' in parsed.netloc else None
    server = parsed.netloc.split('@')[-1]

    username = None
    password = None
    if auth and ':' in auth:
        username, password = auth.split(':', 1)

    host, port = server.split(':')

    return {
        "protocol": "socks",
        "settings": {
            "servers": [{
                "address": host,
                "port": int(port),
                "users": [{
                    "user": username or "",
                    "pass": password or "",
                    "level": 0
                }] if username else []
            }]
        },
        "tag": unquote(parsed.fragment) if parsed.fragment else "socks_node"
    }


def parse_http(http_link):
    """解析 HTTP/HTTPS 代理链接"""
    parsed = urlparse(http_link)
    if parsed.scheme not in ('http', 'https'):
        return None

    auth = parsed.netloc.split('@')[0] if '@' in parsed.netloc else None
    server = parsed.netloc.split('@')[-1]

    username = None
    password = None
    if auth and ':' in auth:
        username, password = auth.split(':', 1)

    host, port = server.split(':')

    return {
        "protocol": "http",
        "settings": {
            "servers": [{
                "address": host,
                "port": int(port),
                "users": [{
                    "user": username or "",
                    "pass": password or "",
                }] if username else []
            }]
        },
        "tag": unquote(parsed.fragment) if parsed.fragment else "http_node"
    }


def parse_mtproto(mtproto_link):
    """解析 MTProto 链接 (Telegram)"""
    if not mtproto_link.startswith('tg://'):
        return None

    # tg://proxy?server=host&port=443&secret=ee...
    query = parse_qs(urlparse(mtproto_link).query)

    return {
        "protocol": "mtproto",
        "settings": {
            "servers": [{
                "address": query.get('server', [''])[0],
                "port": int(query.get('port', ['443'])[0]),
                "secret": query.get('secret', [''])[0]
            }]
        },
        "tag": "mtproto_node"
    }


def parse_node(link):
    """自动识别并解析节点链接"""
    try:
        if link.startswith('vmess://'):
            return parse_vmess(link)
        elif link.startswith('trojan://'):
            return parse_trojan(link)
        elif link.startswith('vless://'):
            return parse_vless(link)
        elif link.startswith('hysteria://'):
            return parse_hysteria(link)
        elif link.startswith('hysteria2://'):
            return parse_hysteria2(link)
        elif link.startswith('ss://'):
            return parse_shadowsocks(link)
        elif link.startswith('ssr://'):
            return parse_shadowsocksr(link)
        elif link.startswith('socks'):
            return parse_socks(link)
        elif link.startswith(('http://', 'https://')):
            return parse_http(link)
        elif link.startswith('tg://'):
            return parse_mtproto(link)

        else:
            print(f"不支持的链接类型: {link[:20]}...")
            return None
    except Exception as e:
        print(f"解析链接失败 [{link[:20]}...]: {str(e)}")
        return None

def generate_config(nodes, local_port,template=None):
    """生成完整 config.yaml"""
    if template is None:
        template = {
            "log": {
                "loglevel": "warning"
            },
            "inbounds": [
                {
                    "port": local_port,
                    "listen": "127.0.0.1",
                    "protocol": "socks",
                    "settings": {
                        "auth": "noauth",
                        # "udp": False,
                        "udp": True,
                        "ip": "127.0.0.1"
                    },
                    "sniffing": {
                        "enabled": True,
                        "destOverride": ["http", "tls"]
                    },
                    "tag": "socks-inbound"
                }
            ],
            "dns": {
                "hosts": {
                    "domain:v2fly.org": "www.vicemc.net",
                    "domain:github.io": "pages.github.com",
                    "domain:wikipedia.org": "www.wikimedia.org",
                    "domain:shadowsocks.org": "electronicsrealm.com"
                },
                "servers": [
                    "1.1.1.1",
                    {
                        "address": "114.114.114.114",
                        "port": 53,
                        "domains": ["geosite:cn"]
                    },
                    "8.8.8.8",
                    "localhost"
                ]
            },
            "policy": {
                "levels": {
                    "0": {
                        "uplinkOnly": 0,
                        "downlinkOnly": 0
                    }
                },
                "system": {
                    "statsInboundUplink": False,
                    "statsInboundDownlink": False,
                    "statsOutboundUplink": False,
                    "statsOutboundDownlink": False
                }
            }
        }

    # 添加节点出站配置
    template["outbounds"] = nodes + [
        {
            "protocol": "freedom",
            "settings": {},
            "tag": "direct"
        },
        {
            "protocol": "blackhole",
            "settings": {},
            "tag": "blocked"
        }
    ]

    # 添加路由规则
    template["routing"] = {
        "domainStrategy": "IPOnDemand",
        "rules": [
            {
                "type": "field",
                "ip": ["geoip:private"],
                "outboundTag": "blocked"
            },
            {
                "type": "field",
                "domain": ["geosite:category-ads"],
                "outboundTag": "blocked"
            }
        ]
    }

    return template


def url22_get_clash1_list(headers,url22,url22_source):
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
                print('不使用代理')
                soup = requests.get(url22, headers=headers, timeout=8).text.rstrip()
            link_url1_succeclash1ful = f'连接{url22}成功！'
            print(link_url1_succeclash1ful)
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
    clash1_list = soup.split('\n')
    # print('clash1_list1361',clash1_list)
    # time.sleep(188)
    url_clash1_list = []
    for not_ss in clash1_list:
        if 'ss:' not in str(not_ss)[0:3] and str(not_ss) != '' and 'ssr://' not in str(not_ss):
            url_clash1_list.append(not_ss)
    return url_clash1_list


def main_proxy_log():
    # 确保目录存在
    os.makedirs(object_name_output_log, exist_ok=True)
    from datetime import datetime
    # 构建文件路径
    log_file = f"{object_name_output_log}/{type_}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_output_log.txt"

    class Logger:
        def __init__(self, log_file):
            self.terminal = sys.stdout
            self.log = open(log_file, "a", encoding="utf-8")

        def write(self, message):
            self.terminal.write(message)
            self.log.write(message)
            self.log.flush()  # 确保实时写入文件

        def flush(self):
            # 必须实现flush方法
            pass

    # 使用示例
    # if __name__ == "__main__":
    # 重定向输出到控制台和日志文件
    sys.stdout = Logger(log_file)
    main_proxy()

    # 可选：恢复标准输出
    # sys.stdout = sys.__stdout__



if __name__ == "__main__":
    # main_proxy()

    main_proxy_log()
    # get_config_informationurl(8899)

    # url = 'https://raw.githubusercontent.com/cbusifabcap/daily_free_vpn/refs/heads/main/sub/Clash.yml'
    # url_yaml = 'clash19.yaml'
    # download_file2('https://ghfile.geekertao.top/' + url, "clash_proxies.yaml")
    # download_files.download_file(url, url_yaml)
    # merge_proxies(output_file=url_yaml)