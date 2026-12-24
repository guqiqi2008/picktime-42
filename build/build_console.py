#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""picktime 4.2 控制台构建脚本

输入: build/reference/tlsr8359.html（原版单文件控制台，只读参考）
输出: ../picktime-4.2.html（picktime 品牌单文件控制台，功能与协议不变）

只做品牌层替换 / 统计脚本替换，不改任何 BLE 协议、GATT UUID、命令解析与业务逻辑。
脚本对每条替换都校验命中次数，并在最后做残留扫描（不允许残留 WZBZ / BLOZI / 旧统计 / 广告）。
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "reference" / "tlsr8359.html"
DST = HERE.parent / "picktime-4.2.html"

BAIDU_ID = "81dde4c2d5ad6f29bb5b2018fbd5cffc"
OLD_BAIDU_ID = "7331184a3c570641dee9ef87b68c54be"
FW_NAME = "picktime-42-v1.1.0.bin"
FW_PATH = f"firmware/{FW_NAME}"
CONSOLE_STAMP = "pt-1 · 2026-12-24"


def die(msg: str) -> None:
    print("[FAIL] " + msg, file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if not SRC.is_file():
        die(f"找不到原版控制台：{SRC}")
    raw = SRC.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(old: str, new: str, count: int = 1) -> None:
        nonlocal text
        n = text.count(old)
        if n != count:
            die(f"期望命中 {count} 次，实际 {n} 次：{old[:90]!r}")
        text = text.replace(old, new)

    # ---------- 1. 页面标题 ----------
    rep("<title>TLSR8359 三色屏控制台（传图 / 对时 / 界面 / OTA / 串口烧录）</title>",
        "<title>picktime 4.2 三色屏控制台（传图 / 对时 / 界面 / OTA / 串口烧录）</title>")

    # ---------- 2. 本地存储命名空间 blz420 -> pt420（保留旧键只读兜底）----------
    rep("\tvar NS = 'blz420.';\n\n\tfunction get(key, fallback) {\n\t\ttry {\n\t\t\tvar v = localStorage.getItem(NS + key);\n\t\t\treturn v === null ? fallback : v;",
        "\tvar NS = 'pt420.';\n\tvar LEGACY_NS = 'blz420.';   // 旧版命名空间：只读兜底，写入一律走 pt420.\n\n\tfunction get(key, fallback) {\n\t\ttry {\n\t\t\tvar v = localStorage.getItem(NS + key);\n\t\t\tif (v === null) v = localStorage.getItem(LEGACY_NS + key);\n\t\t\treturn v === null ? fallback : v;")
    rep("localStorage.setItem('ble420_tab', name)", "localStorage.setItem('pt420_tab', name)")
    rep("localStorage.getItem('ble420_tab')", "localStorage.getItem('pt420_tab') || localStorage.getItem('ble420_tab')")

    # ---------- 3. 全局对象 window.BLZ -> window.PT ----------
    rep("\tglobal.BLZ = { get: get, set: set, bind: bind, pickDevice: pickDevice };",
        "\tglobal.PT = { get: get, set: set, bind: bind, pickDevice: pickDevice };")

    # ---------- 4. 移除 AdSense，百度统计换成 picktime 站点 ----------
    rep('    <script data-ad-client="ca-pub-5414095334113187" async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"></script>\n'
        f'    <script>var _hmt = _hmt || [];(function() {{var hm = document.createElement("script");hm.src = "https://hm.baidu.com/hm.js?{OLD_BAIDU_ID}";var s = document.getElementsByTagName("script")[0]; s.parentNode.insertBefore(hm, s);}})();</script>\n',
        f'    <script>var _hmt = _hmt || []; (function() {{ var hm = document.createElement("script"); hm.src = "https://hm.baidu.com/hm.js?{BAIDU_ID}"; var s = document.getElementsByTagName("script")[0]; s.parentNode.insertBefore(hm, s); }})(); </script>\n')

    # ---------- 5. 顶栏品牌 ----------
    rep('\t\t<div class="logo">B4</div>', '\t\t<div class="logo">PT</div>')
    rep('\t\t\t<h1>BLOZI 4.2</h1>', '\t\t\t<h1>picktime 4.2</h1>')
    rep('>v7 · 2026-12-06</span>', f'>{CONSOLE_STAMP}</span>')
    rep('<a class="back" href="wzfmw42.html">← 返回下载介绍页</a>',
        '<a class="back" href="index.html">← 返回下载介绍页</a>')

    # ---------- 6. 广播名前缀 / 文案 / 内置镜像 ----------
    # 6.1 内置镜像按钮与路径（先换长串，再换裸文件名）
    rep("const r = await fetch('../Firmware/WZBZ.bin', { cache: 'no-store' });",
        f"const r = await fetch('{FW_PATH}', {{ cache: 'no-store' }});", 2)
    rep("Firmware/WZBZ.bin", FW_PATH, 5)  # 2 处 setImage 标签 + 2 处报错文案 + 1 处注释
    rep('<button class="sm" onclick="otaLoadBuilt()">读取 WZBZ.bin</button>',
        '<button class="sm" onclick="otaLoadBuilt()" title="读取页面同目录下的 ' + FW_NAME + '">读取 picktime 镜像</button>')
    rep('<button class="sm" onclick="swsLoadBuilt()">读取 WZBZ.bin</button>',
        '<button class="sm" onclick="swsLoadBuilt()" title="读取页面同目录下的 ' + FW_NAME + '">读取 picktime 镜像</button>')
    # 6.2 广播名前缀（界面提示、MAC 预览、扫描过滤、日志）
    rep("广播名 = WZBZ_ + 地址后 3 字节，如 AA:BB:20:07:02:08 → WZBZ_070208。",
        "广播名 = PICKTIME_ + 地址后 3 字节，如 AA:BB:20:07:02:08 → PICKTIME_070208。")
    rep("广播名 = WZBZ_ + 地址后 3 字节", "广播名 = PICKTIME_ + 地址后 3 字节", 1)
    rep("搜索仍按 WZBZ_ 前缀", "搜索仍按 PICKTIME_ 前缀")
    rep("const name = 'WZBZ_' + bytes.slice(3)", "const name = 'PICKTIME_' + bytes.slice(3)")
    rep("固件广播名 = WZBZ_ + MAC 后 6 位", "固件广播名 = PICKTIME_ + MAC 后 6 位")
    rep("opts.filters = [{ namePrefix: 'WZBZ_' }];", "opts.filters = [{ namePrefix: 'PICKTIME_' }];")
    rep("默认只列出广播名以 WZBZ_ 开头的设备", "默认只列出广播名以 PICKTIME_ 开头的设备")
    rep("只列出广播名以 WZBZ_ 开头的设备", "只列出广播名以 PICKTIME_ 开头的设备")

    # ---------- 7. 其余标识符 / 注释 ----------
    rep("与固件、zlib、tlsr8359.html 的 OTA 校验一致", "与固件、zlib、本页 OTA 校验一致")
    # window.BLZ / BLZ.xxx -> window.PT / PT.xxx
    if "BLZ" not in text:
        die("未找到预期的 BLZ 标识符")
    text = text.replace("window.BLZ", "window.PT").replace("BLZ.", "PT.").replace("BLZ", "PT")

    # ---------- 8. 残留检查 ----------
    must_have = [BAIDU_ID, "PICKTIME_", "picktime 4.2", "window.PT", "pt420.", FW_PATH, FW_NAME]
    for s in must_have:
        if s not in text:
            die(f"产物缺少必需内容：{s}")
    banned = ["WZBZ", "BLOZI", OLD_BAIDU_ID, "adsbygoogle", "ca-pub", "wzfmw42", "tlsr8359.html", "ble420_tab"]
    for s in banned:
        if s == "ble420_tab":
            n = text.count(s)
            # 只允许出现在 tab 兜底读取一处
            if n != 1:
                die(f"ble420_tab 残留 {n} 次（应仅 1 处兜底读取）")
            continue
        if s in text:
            die(f"产物中仍残留旧内容：{s}")
    # 旧命名空间只允许出现在 LEGACY_NS 常量那一行
    legacy_lines = [ln for ln in text.split("\n") if "blz420" in ln]
    if len(legacy_lines) != 1 or "LEGACY_NS" not in legacy_lines[0]:
        die(f"blz420 出现位置异常：{legacy_lines}")
    if text.count("BLZ") != 0:
        die("仍有 BLZ 标识符")

    out = text.replace("\n", "\r\n").encode("utf-8")
    DST.write_bytes(out)

    print("[OK] 已生成 picktime 控制台")
    print(f"  输出 : {DST}")
    print(f"  大小 : {len(out)} 字节（原版 {len(raw)} 字节）")
    print(f"  行数 : {text.count(chr(10)) + 1}")
    print("  替换 : 标题 / NS(pt420.+旧键兜底) / window.PT / 统计(百度 %s, 删除 AdSense) / Logo PT / 标题 picktime 4.2" % BAIDU_ID)
    print(f"  广播前缀 : PICKTIME_（扫描过滤、MAC 预览、提示与日志）")
    print(f"  内置镜像 : {FW_PATH}")


if __name__ == "__main__":
    main()