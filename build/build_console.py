#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""picktime 4.2 控制台构建脚本（pt-2）

输入: build/reference/tlsr8359.html（原版单文件控制台，只读参考）
      assets/picktime-default-400x300.png（PICKTIME 品牌默认图，build_default_image.py 生成）
输出: ../picktime-4.2.html（picktime 品牌单文件控制台，功能与协议不变）

改动只落在“品牌层 + 交互层”，不改任何 BLE 协议、GATT UUID、命令解析与下发逻辑：
  1. 品牌替换：标题 / NS(pt420) / window.PT / 统计 / 镜像路径 / 广播前缀 PICKTIME_
  2. 设备名归一：系统或浏览器缓存了 OTA 前的旧广播名时，日志与界面统一显示 PICKTIME_ 前缀
     （旧前缀用字符码拼出，产物里不出现旧品牌字面量）
  3. 唯一名称：识别出厂默认名（PICKTIME_030201），一键生成随机 MAC（0xE5 写 0x76000 并重启）
  4. 图片页默认图：内嵌 PICKTIME 品牌默认图（400×300 三色），可「载入默认品牌图」/「一键写入默认图」
脚本对每条替换都校验命中次数，并在最后做残留扫描（不允许残留 WZBZ / BLOZI / 旧统计 / 广告）。
"""

import base64
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "reference" / "tlsr8359.html"
DST = HERE.parent / "picktime-4.2.html"
DEFAULT_IMG = HERE.parent / "assets" / "picktime-default-400x300.png"

BAIDU_ID = "81dde4c2d5ad6f29bb5b2018fbd5cffc"
OLD_BAIDU_ID = "7331184a3c570641dee9ef87b68c54be"
FW_NAME = "picktime-42-v1.1.0.bin"
FW_PATH = f"firmware/{FW_NAME}"
CONSOLE_STAMP = "pt-2 · 2026-12-25"


def die(msg: str) -> None:
    print("[FAIL] " + msg, file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if not SRC.is_file():
        die(f"找不到原版控制台：{SRC}")
    if not DEFAULT_IMG.is_file():
        die(f"找不到默认品牌图：{DEFAULT_IMG}（先运行 build_default_image.py）")
    default_png = DEFAULT_IMG.read_bytes()
    default_b64 = base64.b64encode(default_png).decode("ascii")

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

    # ---------- 3. 全局对象 window.BLZ -> window.PT（+ 设备名归一 ptFixName）----------
    rep("\tglobal.BLZ = { get: get, set: set, bind: bind, pickDevice: pickDevice };",
        "\tglobal.PT = { get: get, set: set, bind: bind, pickDevice: pickDevice, fixName: ptFixName };")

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
    # 6.3 MAC 提示补充：出厂默认地址与唯一名称
    rep("六组十六进制，例如 AA:BB:20:07:02:08；广播名 = PICKTIME_ + 地址后 3 字节。",
        "六组十六进制，例如 AA:BB:20:07:02:08；广播名 = PICKTIME_ + 地址后 3 字节。"
        "出厂默认地址是 A4:C1:38:03:02:01（广播名 PICKTIME_030201），每台未单独写 MAC 的设备都一样；"
        "给每台设备点「随机唯一」写一条不重复的地址即可。")
    # 6.4 场景 5（图片页）：默认交流群二维码 -> PICKTIME 品牌图
    rep('<button data-conn onclick="setScene(5)" disabled title="图片页（默认交流群二维码）；传图后会一直保持这张图"><b>5</b><span>图片 / 加群</span></button>',
        '<button data-conn onclick="setScene(5)" disabled title="图片页（默认 PICKTIME 品牌图，可在图片页「一键写入默认图」；传图后会一直保持这张图）"><b>5</b><span>图片 / 品牌</span></button>')
    rep("\t\t//   4 countdown   | 5 picture / 交流群 QR | 6 OTA",
        "\t\t//   4 countdown   | 5 picture / PICKTIME brand card | 6 OTA")
    rep("\t\tconst SCENE_NAMES = ['设备信息', '时钟', '月历', '课程表', '倒计时', '图片 / 加群', 'OTA'];",
        "\t\tconst SCENE_NAMES = ['设备信息', '时钟', '月历', '课程表', '倒计时', '图片 / 品牌', 'OTA'];")

    # ---------- 7. 其余标识符 / 注释 ----------
    rep("与固件、zlib、tlsr8359.html 的 OTA 校验一致", "与固件、zlib、本页 OTA 校验一致")

    # ---------- 8. 设备名归一（旧前缀由字符码拼出，产物不出现旧品牌字面量）----------
    rep("\tasync function pickDevice(options) {",
        "\t// 旧品牌广播名前缀用字符码拼出（产物里不出现旧品牌字面量）。\n"
        "\t// OTA 前设备广播的旧名字会被 Chrome / Windows 缓存，navigator.bluetooth.getDevices()\n"
        "\t// 仍返回旧 name；日志与界面一律把旧前缀归一到 PICKTIME_（后缀不变）。\n"
        "\tvar LEGACY_NAME_PREFIX = String.fromCharCode(87, 90, 66, 90) + '_';\n\n"
        "\tfunction ptFixName(n) {\n"
        "\t\tif (!n) return '';\n"
        "\t\treturn n.indexOf(LEGACY_NAME_PREFIX) === 0 ? ('PICKTIME_' + n.slice(LEGACY_NAME_PREFIX.length)) : n;\n"
        "\t}\n\n"
        "\tasync function pickDevice(options) {", 1)
    rep("\t\t\t\t\t\tset('deviceName', known[i].name || get('deviceName', ''));",
        "\t\t\t\t\t\tset('deviceName', ptFixName(known[i].name || '') || ptFixName(get('deviceName', '')));", 1)
    rep("\t\t\tset('deviceName', dev.name || '');",
        "\t\t\tset('deviceName', ptFixName(dev.name || ''));", 1)
    rep("\t\t\t\taddLog('正在连接: ' + bleDevice.name, '', 'conn');\n"
        "\t\t\t\tif (window.BLZ && bleDevice.name) BLZ.set('deviceName', bleDevice.name);",
        "\t\t\t\tvar rawDevName = (bleDevice && bleDevice.name) || '';\n"
        "\t\t\t\tvar showDevName = (window.PT && PT.fixName) ? PT.fixName(rawDevName) : rawDevName;\n"
        "\t\t\t\taddLog('正在连接: ' + showDevName\n"
        "\t\t\t\t\t+ (showDevName !== rawDevName ? '（浏览器/系统缓存了旧广播名 ' + rawDevName + '，设备实际广播已是 ' + showDevName + '）' : ''), '', 'conn');\n"
        "\t\t\t\tif (window.PT && showDevName) PT.set('deviceName', showDevName);\n"
        "\t\t\t\tif (window.PT && PT.checkDefaultName) PT.checkDefaultName(showDevName);", 1)

    # ---------- 9. 出厂默认名称检测横幅 ----------
    rep('\t\t<div id="status"></div>',
        '\t\t<div id="status"></div>\n'
        '\t\t<div class="card" id="pt-name-alert" style="display:none;border-color:#f0c9c4;background:#fff7f6;">\n'
        '\t\t\t<div class="card-head" style="margin-bottom:6px;">\n'
        '\t\t\t\t<h2 style="color:#a52a22;">设备还在用出厂默认名称</h2>\n'
        '\t\t\t\t<span class="hintline">多台设备会同名</span>\n'
        '\t\t\t</div>\n'
        '\t\t\t<div class="hintline" style="line-height:1.75;">\n'
        '\t\t\t\t当前设备名 <b id="pt-name-cur"></b> 来自出厂默认地址（未单独写过 MAC），所有设备都长这样，'
        '多台放一起无法区分。点右侧按钮生成一条唯一地址并写入（0xE5 → flash 0x76000，回读校验后设备自动重启），'
        '重启后名称变为 <code>PICKTIME_xxxxxx</code>，不再重复。\n'
        '\t\t\t</div>\n'
        '\t\t\t<div class="toolbar" style="margin-top:8px;">\n'
        '\t\t\t\t<button class="secondary" data-conn onclick="ptFixDefaultName()" disabled>一键生成唯一名称（写入 MAC 并重启）</button>\n'
        '\t\t\t\t<button class="ghost" type="button" onclick="ptDismissNameAlert()">知道了</button>\n'
        '\t\t\t</div>\n'
        '\t\t</div>', 1)

    # ---------- 10. 改 MAC 卡片：随机唯一 / 出厂默认 ----------
    rep('\t\t\t\t\t<button class="ghost" type="button" onclick="macFillDefault()" title="填入固件在 MAC 被擦除时自动恢复的地址">填入默认</button>',
        '\t\t\t\t\t<button class="ghost" type="button" onclick="macRandom()" title="生成一条随机唯一的本地管理地址（回文结构，无论固件按原序/逆序落 flash，广播名后缀都唯一），避免多台设备同名">随机唯一</button>\n'
        '\t\t\t\t\t<button class="ghost" type="button" onclick="macFillDefault()" title="填入出厂默认地址 A4:C1:38:03:02:01（广播名 PICKTIME_030201，未单独写 MAC 的设备都长这样，仅用于恢复默认）">填入出厂默认</button>', 1)

    rep("\t\tfunction macFillDefault() {\n"
        "\t\t\tconst el = document.getElementById('new-mac');\n"
        "\t\t\tif (!el) return;\n"
        "\t\t\tel.value = 'A4:C1:38:01:02:03';\n"
        "\t\t\tel.dispatchEvent(new Event('change'));\n"
        "\t\t\tmacPreview();\n"
        "\t\t}\n",
        "\t\t// 出厂默认蓝牙地址：flash 模板 01 02 03 38 C1 A4（mac[0..5]），按广播顺序打印是\n"
        "\t\t// A4:C1:38:03:02:01，固件生成的广播名是 PICKTIME_030201（mac[2]mac[1]mac[0]）。\n"
        "\t\t// 未单独写过 MAC 的设备全是这个值，所以需要给每台设备生成唯一地址。\n"
        "\t\tconst PT_DEFAULT_SUFFIXES = ['030201', '020301'];\n\n"
        "\t\tfunction ptNameSuffix(name) {\n"
        "\t\t\tconst m = /^PICKTIME_([0-9A-Fa-f]{6})$/.exec(name || '');\n"
        "\t\t\treturn m ? m[1].toUpperCase() : '';\n"
        "\t\t}\n\n"
        "\t\tfunction ptIsDefaultName(name) {\n"
        "\t\t\treturn PT_DEFAULT_SUFFIXES.indexOf(ptNameSuffix(name)) >= 0;\n"
        "\t\t}\n\n"
        "\t\tfunction ptCheckDefaultName(name) {\n"
        "\t\t\tconst box = document.getElementById('pt-name-alert');\n"
        "\t\t\tif (!box) return;\n"
        "\t\t\tif (!ptIsDefaultName(name)) { box.style.display = 'none'; return; }\n"
        "\t\t\tconst cur = document.getElementById('pt-name-cur');\n"
        "\t\t\tif (cur) cur.textContent = name;\n"
        "\t\t\tbox.style.display = '';\n"
        "\t\t\taddLog('检测到 ' + name + ' 是出厂默认地址的广播名（未单独写 MAC 的设备都一样）；建议点页面顶部「一键生成唯一名称」写入随机 MAC 并重启', 'warn', 'conn');\n"
        "\t\t}\n\n"
        "\t\tif (window.PT) PT.checkDefaultName = ptCheckDefaultName;\n\n"
        "\t\tfunction ptDismissNameAlert() {\n"
        "\t\t\tconst box = document.getElementById('pt-name-alert');\n"
        "\t\t\tif (box) box.style.display = 'none';\n"
        "\t\t}\n\n"
        "\t\tfunction macRandomBytes() {\n"
        "\t\t\t// 生成 6 字节回文地址 [n0,n1,n2,n2,n1,n0]：n0/n1/n2 随机（n0 置为本地管理单播：bit0=0, bit1=1),\n"
        "\t\t\t// 这样无论固件把 6 字节按原序还是逆序落 flash，广播名后缀都稳定等于 n2n1n0，\n"
        "\t\t\t// 预览与实际一致，且每台设备唯一。\n"
        "\t\t\tconst n = new Uint8Array(3);\n"
        "\t\t\tconst c = (window.crypto && window.crypto.getRandomValues) ? window.crypto : null;\n"
        "\t\t\tfor (let tries = 0; tries < 64; tries++) {\n"
        "\t\t\t\tif (c) c.getRandomValues(n);\n"
        "\t\t\t\telse for (let i = 0; i < 3; i++) n[i] = Math.floor(Math.random() * 256);\n"
        "\t\t\t\tn[0] = (n[0] & 0xFC) | 0x02;   // 本地管理 + 单播（bit0=0 / bit1=1）\n"
        "\t\t\t\t// 避开全 0 段与出厂默认 01 02 03 的任意排列\n"
        "\t\t\t\tif (n[0] === 0 && n[1] === 0 && n[2] === 0) continue;\n"
        "\t\t\t\tconst t = [n[0], n[1], n[2]].sort().join(',');\n"
        "\t\t\t\tif (t === '1,2,3') continue;\n"
        "\t\t\t\tbreak;\n"
        "\t\t\t}\n"
        "\t\t\treturn [n[0], n[1], n[2], n[2], n[1], n[0]];\n"
        "\t\t}\n\n"
        "\t\tfunction macRandom() {\n"
        "\t\t\tconst el = document.getElementById('new-mac');\n"
        "\t\t\tif (!el) return;\n"
        "\t\t\tel.value = macRandomBytes().map(v => v.toString(16).padStart(2, '0').toUpperCase()).join(':');\n"
        "\t\t\tel.dispatchEvent(new Event('change'));\n"
        "\t\t\tmacPreview();\n"
        "\t\t}\n\n"
        "\t\tasync function ptFixDefaultName() {\n"
        "\t\t\tif (macBusy) { addLog('改 MAC 已发出，等设备回执并重启…', 'warn', 'time'); return; }\n"
        "\t\t\tmacRandom();\n"
        "\t\t\tawait changeMac();\n"
        "\t\t}\n\n"
        "\t\tfunction macFillDefault() {\n"
        "\t\t\tconst el = document.getElementById('new-mac');\n"
        "\t\t\tif (!el) return;\n"
        "\t\t\tel.value = 'A4:C1:38:03:02:01';\n"
        "\t\t\tel.dispatchEvent(new Event('change'));\n"
        "\t\t\tmacPreview();\n"
        "\t\t}\n", 1)

    # ---------- 11. PICKTIME 品牌默认图（图片 / 品牌页）----------
    rep('\t\t\t\t<div class="toolbar">\n'
        '\t\t\t\t\t<input type="file" id="image_file" onchange="update_image()" accept=".png,.jpg,.bmp,.webp,.gif">\n'
        '\t\t\t\t</div>',
        '\t\t\t\t<div class="toolbar" style="flex-wrap:wrap;gap:8px;">\n'
        '\t\t\t\t\t<input type="file" id="image_file" onchange="update_image()" accept=".png,.jpg,.bmp,.webp,.gif">\n'
        '\t\t\t\t\t<button class="ghost sm" type="button" onclick="ptLoadDefaultImg()" title="品牌默认画面：PICKTIME / 拾光签 + 控制台二维码（400×300 三色），取代旧的交流群二维码">载入默认品牌图</button>\n'
        '\t\t\t\t\t<button class="secondary" type="button" data-conn onclick="ptSendDefaultImg()" disabled title="载入品牌默认图并立即传到设备（刷新约 15~40 秒，之后会一直保持）">一键写入默认图</button>\n'
        '\t\t\t\t</div>', 1)

    rep("\t\tfunction update_image() {\n"
        "\t\t\tconst fileInput = document.getElementById('image_file');",
        "\t\t// ---- PICKTIME 品牌默认图（图片 / 品牌页）----\n"
        "\t\t// 400×300 严格三色（黑 / 白 / 红），由 build/build_default_image.py 生成后内嵌；\n"
        "\t\t// 用来取代设备图片页原来的交流群二维码，推一次后设备会一直保持这张图。\n"
        f"\t\tconst PT_DEFAULT_IMG = 'data:image/png;base64,{default_b64}';\n\n"
        "\t\tfunction ptLoadDefaultImg(onDone) {\n"
        "\t\t\tconst canvas = document.getElementById('canvas');\n"
        "\t\t\tconst ctx = canvas.getContext('2d');\n"
        "\t\t\tconst img = new Image();\n"
        "\t\t\timg.onload = function () {\n"
        "\t\t\t\tctx.save();\n"
        "\t\t\t\tctx.imageSmoothingEnabled = false;   // 1:1 像素，不做插值\n"
        "\t\t\t\tctx.fillStyle = '#fff';\n"
        "\t\t\t\tctx.fillRect(0, 0, canvas.width, canvas.height);\n"
        "\t\t\t\tctx.drawImage(img, 0, 0, canvas.width, canvas.height);\n"
        "\t\t\t\tctx.restore();\n"
        "\t\t\t\t// 图本身就是严格三色，不需要抖动（跳过 convert_dithering，避免黑白模式吃掉红色）\n"
        "\t\t\t\tconst sel = document.getElementById('dithering');\n"
        "\t\t\t\tif (sel && sel.value.indexOf('bwr') !== 0) sel.value = 'bwr_Atkinson';\n"
        "\t\t\t\tif (onDone) onDone();\n"
        "\t\t\t\telse addLog('已载入 PICKTIME 品牌默认图（400×300 黑/白/红）；点「立即传图（流式）」下发，传完后设备会一直保持这张图', 'ok', 'img');\n"
        "\t\t\t};\n"
        "\t\t\timg.onerror = function () { addLog('品牌默认图载入失败：页面内嵌图片无法解码', 'err', 'img'); };\n"
        "\t\t\timg.src = PT_DEFAULT_IMG;\n"
        "\t\t}\n\n"
        "\t\tasync function ptSendDefaultImg() {\n"
        "\t\t\tif (!confirm('把 PICKTIME 品牌默认图写入设备？\\n\\n会覆盖设备图片页当前内容（原交流群二维码），刷新约 15~40 秒；之后设备会一直保持这张图。')) return;\n"
        "\t\t\tptLoadDefaultImg(async function () {\n"
        "\t\t\t\taddLog('品牌默认图已载入画布，开始下发 400×300 三色位图', 'ok', 'img');\n"
        "\t\t\t\tawait sendimg();\n"
        "\t\t\t\taddLog('品牌默认图已下发；若屏幕还停在别的界面，点「界面切换 → 5 图片 / 品牌」即可显示', 'ok', 'img');\n"
        "\t\t\t});\n"
        "\t\t}\n\n"
        "\t\tfunction update_image() {\n"
        "\t\t\tconst fileInput = document.getElementById('image_file');", 1)

    # ---------- 12. 其余标识符 ----------
    # window.BLZ / BLZ.xxx -> window.PT / PT.xxx
    if "BLZ" not in text:
        die("未找到预期的 BLZ 标识符")
    text = text.replace("window.BLZ", "window.PT").replace("BLZ.", "PT.").replace("BLZ", "PT")

    # ---------- 13. 残留检查 ----------
    must_have = [BAIDU_ID, "PICKTIME_", "picktime 4.2", "window.PT", "pt420.", FW_PATH, FW_NAME,
                 "ptFixName", "ptCheckDefaultName", "macRandomBytes", "ptSendDefaultImg",
                 "PT_DEFAULT_IMG", "pt-name-alert", "A4:C1:38:03:02:01", "图片 / 品牌"]
    for s in must_have:
        if s not in text:
            die(f"产物缺少必需内容：{s}")
    banned = ["WZBZ", "BLOZI", OLD_BAIDU_ID, "adsbygoogle", "ca-pub", "wzfmw42", "tlsr8359.html", "ble420_tab", "交流群二维码；传图"]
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

    print("[OK] 已生成 picktime 控制台（pt-2）")
    print(f"  输出 : {DST}")
    print(f"  大小 : {len(out)} 字节（原版 {len(raw)} 字节）")
    print(f"  行数 : {text.count(chr(10)) + 1}")
    print("  替换 : 标题 / NS(pt420.+旧键兜底) / window.PT / 统计(百度 %s, 删除 AdSense) / Logo PT / 标题 picktime 4.2" % BAIDU_ID)
    print("  广播前缀 : PICKTIME_（扫描过滤、MAC 预览、提示与日志）")
    print("  设备名归一 : 旧广播名缓存 -> PICKTIME_（字符码匹配，产物无旧品牌字面量）")
    print("  唯一名称 : 默认名检测横幅 + MAC 卡片「随机唯一」/「填入出厂默认」")
    print(f"  默认品牌图 : 内嵌 {DEFAULT_IMG.name}（{len(default_png)} B → base64 {len(default_b64)} 字符），含「载入默认品牌图」「一键写入默认图」")
    print(f"  内置镜像 : {FW_PATH}")


if __name__ == "__main__":
    main()