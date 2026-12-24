#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""picktime 4.2 本地预览服务

用法：
    python 启动本地服务.py          # 默认 http://localhost:8080/
    python 启动本地服务.py 8090     # 指定端口

Web Bluetooth 要求页面处于 https 或 localhost，直接双击 file:// 打开时
「连接设备」不可用，所以本地使用请通过本脚本（或 python -m http.server）打开。
"""

import http.server
import socketserver
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        # 本地调试时避免旧页面缓存
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main() -> None:
    port = 8080
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("端口必须是数字，例如：python 启动本地服务.py 8090")
            raise SystemExit(1)

    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
    except OSError as e:
        print(f"端口 {port} 无法监听（{e}）。换一个端口：python 启动本地服务.py {port + 1}")
        raise SystemExit(1)

    index_url = f"http://localhost:{port}/index.html"
    console_url = f"http://localhost:{port}/picktime-4.2.html"
    print(f"picktime 4.2 本地服务已启动（目录：{ROOT}）")
    print(f"  介绍页：{index_url}")
    print(f"  控制台：{console_url}")
    print("按 Ctrl+C 结束")
    try:
        webbrowser.open(index_url)
    except Exception:
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()