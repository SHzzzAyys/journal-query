#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
easyscholar-proxy.py — 给 JournalQuery 单页工具用的本地 CORS 代理。

为什么需要它：easyScholar 的开放接口不返回 CORS 响应头，浏览器里直接 fetch()
会被跨域策略拦截（无论你用 file:// 还是本地服务器都一样，因为这是对方服务器决定的）。
这个脚本在本机起一个小服务：
  - 由它去调用 easyScholar（服务端调用没有 CORS 问题）
  - 给响应补上 CORS 头，让网页能读到
  - 顺手做内存缓存，避免重复查询浪费每日额度
  - key 可以放在服务端环境变量里，不必暴露在前端给客户看到

用法：
  1) 设置你的 secret key（推荐，这样前端不用填 key）：
       Windows PowerShell:  $env:EASYSCHOLAR_KEY="你的key"; python easyscholar-proxy.py
       macOS / Linux:       EASYSCHOLAR_KEY=你的key python3 easyscholar-proxy.py
  2) 不设环境变量也行，前端在「设置」里填 key，会随请求带上 ?key=...
  3) 在网页「设置」里把「代理地址」填为：  http://127.0.0.1:8787/rank
  4) 打开网页，切到「实时」数据源，输入刊名查询。

仅依赖 Python 标准库，无需 pip 安装。
"""
import http.server
import socketserver
import urllib.parse
import urllib.request
import json
import os
import time

PORT = int(os.environ.get("PORT", "8787"))
SECRET = os.environ.get("EASYSCHOLAR_KEY", "").strip()
API = "https://www.easyscholar.cc/open/getPublicationRank"
CACHE_TTL = int(os.environ.get("CACHE_TTL", str(60 * 60 * 24)))  # 默认缓存 24h

_cache = {}  # name|key -> (timestamp, bytes)


class Handler(http.server.BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path not in ("/rank", "/"):
            self._json(404, {"code": 404, "msg": "not found, use /rank?name=..."})
            return
        if u.path == "/":
            self._json(200, {"code": 200, "msg": "easyscholar-proxy ok",
                             "usage": "/rank?name=Nature[&key=...]"})
            return

        q = urllib.parse.parse_qs(u.query)
        name = (q.get("name") or [""])[0].strip()
        key = SECRET or (q.get("key") or [""])[0].strip()

        if not name:
            self._json(400, {"code": 400, "msg": "缺少 name 参数（刊名）"})
            return
        if not key:
            self._json(400, {"code": 400, "msg": "缺少 secret key（设环境变量 EASYSCHOLAR_KEY 或前端传 ?key=）"})
            return

        ck = name.lower() + "|" + key[-6:]
        now = time.time()
        hit = _cache.get(ck)
        if hit and now - hit[0] < CACHE_TTL:
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("X-Cache", "HIT")
            self.send_header("Content-Length", str(len(hit[1])))
            self.end_headers()
            self.wfile.write(hit[1])
            return

        url = API + "?" + urllib.parse.urlencode(
            {"secretKey": key, "publicationName": name})
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "journalquery-proxy"})
            with urllib.request.urlopen(req, timeout=15) as r:
                body = r.read()
            _cache[ck] = (now, body)
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("X-Cache", "MISS")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:  # noqa: BLE001
            self._json(502, {"code": 502, "msg": "上游请求失败: " + str(e)})

    def log_message(self, fmt, *args):  # 静音默认访问日志
        return


def main():
    print("=" * 56)
    print(f" easyScholar 代理已启动:  http://127.0.0.1:{PORT}/rank")
    print(f" 测试:  http://127.0.0.1:{PORT}/rank?name=Nature")
    if SECRET:
        print(" key 来源: 环境变量 EASYSCHOLAR_KEY (前端无需填 key)")
    else:
        print(" 未检测到 EASYSCHOLAR_KEY —— 前端需在「设置」里填 key")
    print(" 在网页「设置 → 代理地址」填: http://127.0.0.1:8787/rank")
    print(" 按 Ctrl+C 停止")
    print("=" * 56)
    with socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler) as srv:
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("\n已停止。")


if __name__ == "__main__":
    main()
