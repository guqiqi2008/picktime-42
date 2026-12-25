#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""picktime 4.2 品牌默认图（图片 / 品牌页）生成脚本

输出: ../assets/picktime-default-400x300.png
  400×300 三色（黑 #000000 / 白 #FFFFFF / 红 #FF0000），与 SSD1683 黑白红面板
  及控制台 canvas2bytes420() 的取模约定一致：只用这三种纯色，不依赖抖动。

内容: PICKTIME / 拾光签 品牌名 + 主口号「拾一页光，写自己的字」+ 控制台二维码
      （https://pt42.picktime.cc.cd/），用来取代原固件里默认的交流群二维码。
用法: python build_default_image.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "picktime-default-400x300.png"

W, H = 400, 300
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)

URL = "https://pt42.picktime.cc.cd/"
SLOGAN_1 = "拾一页光"
SLOGAN_2 = "写自己的字"

FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, s, f):
    box = draw.textbbox((0, 0), s, font=f)
    return box[2] - box[0], box[3] - box[1]


def main() -> None:
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    # ---------- 右上：控制台二维码 ----------
    import qrcode

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=1,
        border=0,
    )
    qr.add_data(URL)
    qr.make(fit=True)
    m = qr.get_matrix()
    n = len(m)
    MOD = 4                    # 每模块 4 px（1px≈0.24mm，模块≈0.96mm）
    QUIET = 4                  # 静区 4 模块（QR 规范要求）
    total = (n + 2 * QUIET) * MOD
    qx = W - 22 - total
    qy = 38
    for r in range(n):
        for c in range(n):
            if m[r][c]:
                x = qx + (c + QUIET) * MOD
                y = qy + (r + QUIET) * MOD
                d.rectangle([x, y, x + MOD - 1, y + MOD - 1], fill=BLACK)

    # ---------- 左上：品牌字标 ----------
    f_word = font(FONT_BOLD, 26)
    d.text((26, 22), "PICKTIME", font=f_word, fill=BLACK)
    ww, _ = text_w(d, "PICKTIME", f_word)
    f_tag = font(FONT_REG, 15)
    d.rectangle([26 + ww + 9, 29, 26 + ww + 10, 44], fill=RED)
    d.text((26 + ww + 17, 27), "拾光签", font=f_tag, fill=RED)

    # ---------- 主口号（两行大字） ----------
    f_slogan = font(FONT_BOLD, 34)
    d.text((26, 64), SLOGAN_1, font=f_slogan, fill=BLACK)
    d.text((26, 108), SLOGAN_2, font=f_slogan, fill=BLACK)

    # ---------- 红色分隔线 ----------
    d.rectangle([26, 157, 196, 159], fill=RED)

    # ---------- 说明小字 ----------
    f_small = font(FONT_REG, 14)
    f_small_b = font(FONT_BOLD, 14)
    d.text((26, 170), "4.2 寸三色墨水屏 · 离线常显", font=f_small, fill=BLACK)
    d.text((26, 194), "扫码打开控制台", font=f_small_b, fill=BLACK)
    d.text((26, 216), "传图 · 课表 · 对时 · 界面", font=f_small, fill=BLACK)

    # ---------- 二维码下方域名 ----------
    f_url = font(FONT_BOLD, 13)
    uw, _ = text_w(d, "pt42.picktime.cc.cd", f_url)
    cx = qx + total // 2
    d.text((cx - uw // 2, qy + total + 8), "pt42.picktime.cc.cd", font=f_url, fill=BLACK)

    # ---------- 底栏 ----------
    d.rectangle([26, 250, 374, 252], fill=BLACK)
    f_foot = font(FONT_REG, 13)
    foot = "拾光签 · 一页自己写的墨水屏签"
    fw, _ = text_w(d, foot, f_foot)
    d.text(((W - fw) // 2, 262), foot, font=f_foot, fill=BLACK)

    # ---------- 量化为严格三色（无灰阶，边缘不依赖抖动） ----------
    px = img.load()
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            if r > 140 and g < 110 and b < 110:
                px[x, y] = RED
            elif (r * 299 + g * 587 + b * 114) // 1000 < 128:
                px[x, y] = BLACK
            else:
                px[x, y] = WHITE

    # 存成 3 色调色板 PNG（体积小、颜色精确）
    pal = Image.new("P", (W, H))
    pal.putpalette([
        0, 0, 0,
        255, 255, 255,
        255, 0, 0,
    ] + [0, 0, 0] * 253)
    colors = {BLACK: 0, WHITE: 1, RED: 2}
    pal.putdata([colors[px[x, y]] for y in range(H) for x in range(W)])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pal.save(OUT, optimize=True)

    # 校验
    chk = Image.open(OUT).convert("RGB")
    seen = [c for _, c in chk.getcolors(maxcolors=16)]
    assert set(seen) <= {BLACK, WHITE, RED}, f"出现非三色像素: {seen}"
    print(f"[OK] 已生成 {OUT}  {OUT.stat().st_size} 字节  二维码版本矩阵 {n}×{n}  "
          f"颜色 {sorted(seen)}")

    # 2 倍预览图（仅供肉眼检查，写到系统临时目录，不入库）
    import tempfile
    preview = Path(tempfile.gettempdir()) / "pt42_default_preview.png"
    chk.resize((W * 2, H * 2), Image.NEAREST).save(preview)
    print(f"[OK] 预览: {preview}")


if __name__ == "__main__":
    main()