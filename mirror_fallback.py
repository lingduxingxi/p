#!/usr/bin/env python
# -*- coding: UTF-8 -*-
"""ghfile.geekertao.top 镜像触发 Cloudflare Error 1027 时自动回退原始源地址。

镜像限流时会返回 "Please check back later / Error 1027" 页面，
如果直接把该页面当作订阅内容解析，得到的节点数目会是 0。
本模块在检测到该页面后，自动去掉镜像前缀，用原始 URL 重新请求。
"""
import requests

MIRROR_PREFIX = 'https://ghfile.geekertao.top/'
ERROR_MARKERS = ('Error 1027', 'Please check back later')

_ORIGINAL_GET = requests.get


def strip_mirror(url):
    """把镜像地址还原为原始源地址；非镜像地址返回 None。"""
    if isinstance(url, str) and url.startswith(MIRROR_PREFIX):
        return url[len(MIRROR_PREFIX):]
    return None


def is_rate_limited(resp):
    """判断响应是否为镜像的 Cloudflare 1027 限流页面。"""
    if resp is None:
        return False
    try:
        if getattr(resp, 'stream', False):
            # stream=True 时不要读取 resp.text（会把整个响应体下载完），
            # 只用 peek 预读开头一小段判断是否限流，不消耗后续迭代内容。
            raw = getattr(resp, 'raw', None)
            peek = getattr(raw, 'peek', None)
            text = peek(1024).decode('utf-8', errors='ignore') if peek else ''
        else:
            text = resp.text
    except Exception:
        return False
    return any(marker in text for marker in ERROR_MARKERS)


def get(url, **kwargs):
    """带镜像限流回退能力的 requests.get，返回 Response 对象。"""
    resp = _ORIGINAL_GET(url, **kwargs)
    source_url = strip_mirror(url)
    if source_url and is_rate_limited(resp):
        print(f'镜像返回 Error 1027 限流，自动回退源地址：{source_url}')
        try:
            resp.close()
        except Exception:
            pass
        resp = _ORIGINAL_GET(source_url, **kwargs)
    return resp


def patch_requests():
    """把 requests.get 替换为带回退能力的版本（重复调用无副作用）。"""
    if requests.get is not get:
        requests.get = get
