#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""picktime 4.2 控制台构建脚本（pt-6）

输入: build/reference/tlsr8359.html（原版单文件控制台，只读参考）
      assets/picktime-default-400x300.png（PICKTIME 品牌默认图，build_default_image.py 生成）
      fonts/bz*.woff2（七款中文字体子集，从 2.13 控制台 fonts/ 原样拷入）
输出: ../picktime-4.2.html（picktime 品牌单文件控制台，功能与协议不变）

改动只落在“品牌层 + 交互层”，不改任何 BLE 协议、GATT UUID、命令解析与下发逻辑：
  1. 品牌替换：标题 / NS(pt420) / window.PT / 统计 / 镜像路径 / 广播名格式 PICKT+6位（pt-5)
  2. 设备名归一：系统或浏览器缓存了旧的广播名（旧品牌 WZBZ_xxxxxx、上一版 picktime 固件
     PICKTIME_xxxxxx）时，日志与界面统一显示 PICKTxxxxxx（旧品牌前缀用字符码拼出）
  3. 唯一名称：识别出厂默认名（PICKT030201），一键生成随机 MAC（0xE5 写 0x76000 并重启）
  4. 图片页默认图：内嵌 PICKTIME 品牌默认图（400×300 三色），可「载入默认品牌图」/「一键写入默认图」
  4c. 自定义传图（pt-6）：把 2.13 控制台 build35「自定义图片上传」移植到 4.2（400×300）：
     导航 / 页面「传图」改名「自定义传图」；同一工作区完成 裁切（铺满裁剪 / 完整显示留白 / 拉伸填满）·
     旋转 90° · 缩放 10~300% · 拖动定位 · 居中重置 · 抖动算法（黑白红·纯色吸附 bwr_solid + 边缘平滑
     2×/3×/4× 超采样 / 黑白红 Floyd-Steinberg / Atkinson / 黑白 Bayer / 二值化）· 阈值 · 画笔 / 输入文字
     微调并吸附严格三色 · 保存 PNG · 场景 5 检查后走既有 sendimg()；2.13 的壁纸库不移植。
  4b. 场景 5 进入守护（pt-4）：固件只在 epd_buffer 还留着主机位图（0x0B 的 pic_ready=1）时
     显示主机图，否则切到场景 5 会画它内置的交流群二维码页。点「5 图片 / 品牌」时先读 0x0B：
     pic_ready=1 直接切页保留上次的图；pic_ready=0 则先写入 PICKTIME 品牌默认图再停在场景 5
  5. 文字模式（pt-3）：复刻 2.13 控制台的【文字模式】——浏览器把标题 / 正文 / 底文渲染成
     400×300 三色位图（6 款版式、7 款外部字体 + 系统兜底、本地导入字体、保存 PNG、草稿），
     写入既有 #canvas 后走既有 sendimg() 下发；下发前先读 0x0B 确认屏幕在场景 5。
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
CONSOLE_STAMP = "pt-6 · 2026-12-26"

# ---------- 文字模式（第 14 段）素材：参考 2.13 控制台【文字模式】，适配 400×300 横屏 ----------
FONT_DIR = HERE.parent / "fonts"
FONT_FILES = [
    ("BZHei", "bzhei.woff2"),
    ("BZSong", "bzsong.woff2"),
    ("BZHarmony", "bzharmony.woff2"),
    ("BZHarmonyB", "bzharmonyb.woff2"),
    ("BZMiSans", "bzmisans.woff2"),
    ("BZWenKai", "bzwenkai.woff2"),
    ("BZSmiley", "bzsmiley.woff2"),
]


# ---------- 第 14 段注入内容（CSS / 导航 / 面板 / 独立脚本）----------
TXT_CSS = r"""
		/* ================= 文字模式（pt-3，参考 2.13 控制台） ================= */
		/* 七款外部字体：GB2312 一级 3903 字子集、自定义族名，@font-face 用相对路径按需加载（选中才下载） */
""" + "".join(
    f'\t\t@font-face{{font-family:"{fam}";src:url("fonts/{fn}") format("woff2");font-display:swap;font-weight:400}}\n'
    for fam, fn in FONT_FILES
) + r"""		.pttxt-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 10px 0; }
		.pttxt-row .pttxt-grow { flex: 1 1 220px; }
		.pttxt-row .pttxt-grow input { flex: 1 1 auto; min-width: 120px; }
		#ptTxt_body {
			flex: 1 1 100%; width: 100%; min-height: 68px; resize: vertical;
			font: inherit; font-size: 13px; line-height: 1.65; color: var(--ink);
			padding: 8px 10px; border: 1px solid var(--line); border-radius: 8px; background: #fff;
		}
		#ptTxt_body:hover { border-color: var(--line-2); }
		#ptTxt_body:focus { outline: none; border-color: #b9cdf3; box-shadow: 0 0 0 3px #eaf1fd; }
		.pttxt-seg {
			flex-wrap: wrap; gap: 8px 14px; align-items: center;
			padding: 7px 10px; border: 1px solid var(--line); border-radius: 10px; background: #fafbfd;
		}
		.pttxt-seg-name { display: inline-block; min-width: 34px; font-size: 12px; font-weight: 700; color: var(--ink-2); }
		.pttxt-seg label { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--ink-2); }
		.pttxt-seg select { max-width: 190px; }
		.pttxt-seg input[type=range] { width: 110px; vertical-align: middle; accent-color: var(--accent); }
		.pttxt-seg output {
			display: inline-block; min-width: 24px; text-align: right;
			font: 12px var(--mono); color: var(--ink-2); font-variant-numeric: tabular-nums;
		}
		.pttxt-canvas-wrap {
			margin-top: 4px; padding: 14px; border-radius: 12px; border: 1px solid var(--line);
			background: linear-gradient(135deg, #f8fafd, #edf1f7);
			display: flex; justify-content: center; position: relative;
		}
		.pttxt-canvas-wrap::after {
			content: "400 × 300"; position: absolute; right: 18px; bottom: 12px;
			font: 10.5px var(--mono); color: #a7b1c2; letter-spacing: .04em;
		}
		.pttxt-canvas-wrap canvas {
			display: block; width: 100%; max-width: 400px; height: auto;
			border: 1px solid #c8cfdb; border-radius: 6px; background: #fff;
			image-rendering: pixelated; cursor: default; touch-action: auto;
			box-shadow: 0 6px 18px -10px rgba(16, 24, 40, .5);
		}
		.pttxt-note { margin-top: 10px; font-size: 12px; color: var(--ink-3); line-height: 1.7; }
		.pttxt-note b { color: var(--ink-2); font-weight: 600; }
		button.primary-lg.pttxt-send { width: auto; flex: 1 1 240px; padding: 10px 18px; }

"""

TXT_NAV = '''\t\t\t<button class="navitem" data-tab="text" onclick="showTab('text')">
\t\t\t\t<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
\t\t\t\t\t<path d="M5 6h14M12 6v13M9 19h6"></path>
\t\t\t\t</svg>
\t\t\t\t<span><b>文字模式</b><i>标题 / 正文 / 底文 · 6 版式</i></span>
\t\t\t</button>
'''

TXT_PANEL = '''\t\t<!-- ---------- 文字模式 ---------- -->
\t\t<section class="panel" data-panel="text" hidden>
\t\t<header class="page-head">
\t\t\t<div class="ph-text"><h1>文字模式</h1><p>把标题、正文、底文渲染成 400×300 三色位图下发常显；屏幕不需要字库，固件零改动</p></div>
\t\t\t<div class="ph-chips"><span>400 × 300</span><span>三色</span><span>0x05 / 0x08</span></div>
\t\t</header>
\t\t\t<div class="group-head"><span>01</span><b>内容与版式</b><i>三段式 / 单段式 · 6 款版式</i></div>
\t\t\t<div class="card">
\t\t\t\t<div class="card-head">
\t\t\t\t\t<h2>文字内容</h2>
\t\t\t\t\t<span class="hintline">预览即所见 · 改字自动重绘并保存草稿</span>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row">
\t\t\t\t\t<label>版式
\t\t\t\t\t\t<select id="ptTxt_tpl" onchange="ptTxtTplChange()">
\t\t\t\t\t\t\t<option value="notice">公告卡 · 红色标题栏</option>
\t\t\t\t\t\t\t<option value="quote">文字卡 · 简洁留白</option>
\t\t\t\t\t\t\t<option value="price">价签卡 · 大号数字</option>
\t\t\t\t\t\t\t<option value="quote_h">金句横排（单段）</option>
\t\t\t\t\t\t\t<option value="vertical">竖排古籍（单段）</option>
\t\t\t\t\t\t\t<option value="big">大字单句（单段）</option>
\t\t\t\t\t\t</select>
\t\t\t\t\t</label>
\t\t\t\t\t<span class="muted">切换版式会套用该版式推荐的字号 / 颜色 / 对齐（字体保持你选的）</span>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row">
\t\t\t\t\t<label class="pttxt-grow">标题 <input type="text" id="ptTxt_title" maxlength="40" value="拾一页光" placeholder="标题（三段式顶部）" oninput="ptTxtRenderSoon()"></label>
\t\t\t\t\t<label class="pttxt-grow">底文 / 落款 <input type="text" id="ptTxt_caption" maxlength="65" value="拾光签 · 写自己的字" placeholder="底文（三段式底部细线下方）" oninput="ptTxtRenderSoon()"></label>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row">
\t\t\t\t\t<textarea id="ptTxt_body" rows="3" maxlength="240" placeholder="正文（支持换行）…" oninput="ptTxtRenderSoon()">最快的脚步不是冲刺，而是坚持。</textarea>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row pttxt-seg"><b class="pttxt-seg-name">标题</b>
\t\t\t\t\t<label>字体 <select id="ptTxt_t_font" onchange="ptTxtRender()"></select></label>
\t\t\t\t\t<label>字号 <input type="range" id="ptTxt_t_size" min="12" max="72" value="32" oninput="ptTxtRenderSoon()" onchange="ptTxtRender()"><output id="ptTxt_t_size_v">32</output> px</label>
\t\t\t\t\t<label>颜色 <select id="ptTxt_t_color" onchange="ptTxtRender()"><option value="white">白</option><option value="black">黑</option><option value="red">朱红</option></select></label>
\t\t\t\t\t<label>对齐 <select id="ptTxt_t_align" onchange="ptTxtRender()"><option value="center">居中</option><option value="left">靠左</option><option value="right">靠右</option></select></label>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row pttxt-seg"><b class="pttxt-seg-name">正文</b>
\t\t\t\t\t<label>字体 <select id="ptTxt_b_font" onchange="ptTxtRender()"></select></label>
\t\t\t\t\t<label>字号 <input type="range" id="ptTxt_b_size" min="12" max="120" value="26" oninput="ptTxtRenderSoon()" onchange="ptTxtRender()"><output id="ptTxt_b_size_v">26</output> px</label>
\t\t\t\t\t<label>颜色 <select id="ptTxt_b_color" onchange="ptTxtRender()"><option value="black">黑</option><option value="red">朱红</option><option value="white">白</option></select></label>
\t\t\t\t\t<label>对齐 <select id="ptTxt_b_align" onchange="ptTxtRender()"><option value="left">靠左</option><option value="center">居中</option><option value="right">靠右</option></select></label>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row pttxt-seg"><b class="pttxt-seg-name">底文</b>
\t\t\t\t\t<label>字体 <select id="ptTxt_c_font" onchange="ptTxtRender()"></select></label>
\t\t\t\t\t<label>字号 <input type="range" id="ptTxt_c_size" min="8" max="36" value="15" oninput="ptTxtRenderSoon()" onchange="ptTxtRender()"><output id="ptTxt_c_size_v">15</output> px</label>
\t\t\t\t\t<label>颜色 <select id="ptTxt_c_color" onchange="ptTxtRender()"><option value="black">黑</option><option value="red">朱红</option><option value="white">白</option></select></label>
\t\t\t\t\t<label>对齐 <select id="ptTxt_c_align" onchange="ptTxtRender()"><option value="right">靠右</option><option value="left">靠左</option><option value="center">居中</option></select></label>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-row">
\t\t\t\t\t<label>导入本地字体 <input type="file" id="ptTxt_fontfile" accept=".ttf,.otf,.woff,.woff2" onchange="ptTxtFontImport()"></label>
\t\t\t\t\t<button class="ghost sm" type="button" onclick="ptTxtRender()">重新渲染</button>
\t\t\t\t\t<button class="ghost sm" type="button" onclick="ptTxtReset()" title="把文字和参数恢复为默认示例">恢复默认示例</button>
\t\t\t\t</div>
\t\t\t</div>

\t\t\t<div class="group-head"><span>02</span><b>预览与下发</b><i>三色预览 · 场景 5「图片 / 品牌」</i></div>
\t\t\t<div class="card">
\t\t\t\t<div class="card-head">
\t\t\t\t\t<h2>三色预览</h2>
\t\t\t\t\t<span class="hintline" id="ptTxt_preview_label">三色预览（400×300，所见即所发）</span>
\t\t\t\t</div>
\t\t\t\t<div class="pttxt-canvas-wrap">
\t\t\t\t\t<canvas id="ptTxt_preview" width="400" height="300"></canvas>
\t\t\t\t</div>
\t\t\t\t<div class="legend">
\t\t\t\t\t<span><i class="color-dot" style="background:#000"></i>黑</span>
\t\t\t\t\t<span><i class="color-dot" style="background:#ff0000"></i>朱红</span>
\t\t\t\t\t<span><i class="color-dot" style="background:#fff"></i>白</span>
\t\t\t\t\t<span>· 像素只有这三色，与设备上看到的一致</span>
\t\t\t\t</div>
\t\t\t\t<div class="toolbar" style="margin-top:12px">
\t\t\t\t\t<button class="primary-lg pttxt-send" id="ptTxt_send_btn" data-conn onclick="ptTxtSend()" disabled title="先确认屏幕在场景 5，再通过既有传图管线下发（刷新约 15~40 秒）">下发文字到屏幕</button>
\t\t\t\t\t<button class="secondary" type="button" onclick="ptTxtSavePng()" title="把预览导出为 400×300 三色 PNG（浏览器端，不需要连接设备）">保存 PNG</button>
\t\t\t\t</div>
\t\t\t\t<p class="pttxt-note" id="ptTxt_font_note">外部字体按需加载（仅选中才下载）；缺字回退系统字体；导入的本地字体仅在本浏览器生效、不上传。<b>预览即所见</b>。</p>
\t\t\t\t<details class="hint">
\t\t\t\t\t<summary></summary>
\t\t\t\t\t<div>
\t\t\t\t\t\t· 前三款（公告卡 / 文字卡 / 价签卡）是「标题 + 正文 + 底文」三段式，三段各自独立设置字体、字号、颜色、对齐；后三款（金句横排 / 竖排古籍 / 大字单句）是单段式，只用正文框与其控件（正文为空时退回用标题）。<br>
\t\t\t\t\t\t· 价签卡把正文框当大号数字（如 ¥ 39.9），96px 加粗居中，换行会转成空格；竖排古籍从右向左逐列排，超出列数 / 列高会用省略号截断。<br>
\t\t\t\t\t\t· 字体：七款子集统一收录 GB2312 一级 3903 字 —— 现代黑体 / 古典宋体（Noto CJK，OFL）、鸿蒙黑体 / 粗黑（HarmonyOS Sans SC，华为免费商用）、小米黑体（MiSans，小米免费商用）、手写楷体（霞鹜文楷，OFL）、海报斜黑（得意黑，OFL）；另备系统字体兜底。<br>
\t\t\t\t\t\t· 下发先读 0x0B 确认屏幕在场景 5「图片 / 品牌」：不在会先询问再切页（整刷约 20 秒）→ 传图刷新约 15~40 秒；下发内容同样写入「传图」页的画布，那里也能直接「只刷新 0x08」。<br>
\t\t\t\t\t\t· 草稿自动保存在本浏览器（刷新后还原），换电脑不同步；要长期保存请点「保存 PNG」。
\t\t\t\t\t</div>
\t\t\t\t</details>
\t\t\t</div>
\t\t</section>

'''

TXT_JS = r'''	<script>
	  // ==================== 文字模式（pt-3，参考 2.13 控制台）====================
	  // 浏览器把「标题 + 正文 + 底文」渲染成 400×300 三色位图，写入既有 #canvas 后走既有 sendimg()
	  // 下发；屏幕不需要字库、固件零改动。七款外部字体是 GB2312 一级 3903 字子集（fonts/*.woff2），
	  // @font-face 用相对路径按需加载；file:// 离线打开取不到时会回退系统字体 + 支持本地导入。
	  (function () {
	    var W = 400, H = 300;
	    var PT_TXT_TPL = ['notice', 'quote', 'price', 'quote_h', 'vertical', 'big'];
	    var FONTS = [
	      ['BZHei', '现代黑体 · Noto Sans CJK'],
	      ['BZSong', '古典宋体 · Noto Serif CJK'],
	      ['BZHarmony', '鸿蒙黑体 · HarmonyOS Sans'],
	      ['BZHarmonyB', '鸿蒙粗黑 · HarmonyOS Sans Bold'],
	      ['BZMiSans', '小米黑体 · MiSans'],
	      ['BZWenKai', '手写楷体 · 霞鹜文楷'],
	      ['BZSmiley', '海报斜黑 · 得意黑'],
	      ['system', '系统字体兜底']
	    ];
	    var COLOR = { black: '#000000', white: '#ffffff', red: '#d60000' };
	    var SINGLE = { quote_h: 1, big: 1, vertical: 1 };
	    // 版式 = 预设的绘制参数（400×300 口径）：切版式时套用该版式推荐的字号 / 颜色 / 对齐
	    var PRESET = {
	      notice: { t: { size: 32, color: 'white', align: 'center' }, b: { size: 26, color: 'black', align: 'left' }, c: { size: 15, color: 'black', align: 'right' } },
	      quote: { t: { size: 32, color: 'black', align: 'left' }, b: { size: 26, color: 'black', align: 'left' }, c: { size: 15, color: 'black', align: 'right' } },
	      price: { t: { size: 28, color: 'black', align: 'left' }, b: { size: 96, color: 'red', align: 'center' }, c: { size: 15, color: 'black', align: 'right' } },
	      quote_h: { b: { size: 36, color: 'black', align: 'center' } },
	      vertical: { b: { size: 28, color: 'black', align: 'right' } },
	      big: { b: { size: 64, color: 'black', align: 'center' } }
	    };
	    var DEFAULT_TEXT = { tpl: 'notice', title: '拾一页光', body: '最快的脚步不是冲刺，而是坚持。', caption: '拾光签 · 写自己的字' };
	    var SEG_RANGE = { t: [12, 72], b: [12, 120], c: [8, 36] };
	    var DRAFT_KEY = 'textDraft';
	    var FONT_DEGRADED = false;
	    var FAILED = {};
	    var renderTimer = 0;

	    function $(id) { return document.getElementById(id); }
	    function externalFont(f) { return !!f && f !== 'system' && f.indexOf('PTLocal_') !== 0; }
	    function fontFamily(f) { return f === 'system' ? 'sans-serif' : ('"' + f + '", sans-serif'); }
	    function clamp(v, lo, hi) { v = Math.round(v); return v < lo ? lo : (v > hi ? hi : v); }
	    function fontCSS(f, size, bold) {
	      var fam = f;
	      if (externalFont(fam) && (!document.fonts || !document.fonts.check(size + 'px "' + fam + '"'))) fam = 'system';
	      return (bold ? 'bold ' : '') + size + 'px ' + fontFamily(fam);
	    }

	    function fillFontSelects() {
	      FONTS.forEach(function (e) {
	        ['ptTxt_t_font', 'ptTxt_b_font', 'ptTxt_c_font'].forEach(function (id) {
	          var sel = $(id); if (!sel) return;
	          var o = document.createElement('option'); o.value = e[0]; o.textContent = e[1];
	          sel.appendChild(o);
	        });
	      });
	      var t = $('ptTxt_t_font'), b = $('ptTxt_b_font'), c = $('ptTxt_c_font');
	      if (t) t.value = 'BZHarmonyB';
	      if (b) b.value = 'BZHei';
	      if (c) c.value = 'BZWenKai';
	    }

	    function seg(id) {
	      var g = function (p) { return $('ptTxt_' + id + '_' + p); };
	      var r = SEG_RANGE[id] || [6, 120];
	      return {
	        font: g('font').value,
	        size: clamp(parseInt(g('size').value, 10) || r[0], r[0], r[1]),
	        color: g('color').value,
	        align: g('align').value,
	        bold: false
	      };
	    }
	    function config() {
	      return {
	        tpl: $('ptTxt_tpl').value,
	        title: $('ptTxt_title').value.trim(),
	        body: $('ptTxt_body').value.trim(),
	        caption: $('ptTxt_caption').value.trim(),
	        t: seg('t'), b: seg('b'), c: seg('c')
	      };
	    }
	    function hasText(cfg) { return SINGLE[cfg.tpl] ? !!(cfg.body || cfg.title) : !!(cfg.title || cfg.body || cfg.caption); }

	    // 逐字测宽换行（与 2.13 文字模式同一算法）
	    function wrapText(ctx, text, maxW) {
	      var lines = [];
	      text.split('\n').forEach(function (para) {
	        var line = '';
	        for (var i = 0; i < para.length; i++) {
	          var ch = para[i];
	          if (line && ctx.measureText(line + ch).width > maxW) { lines.push(line); line = ch; }
	          else line += ch;
	        }
	        lines.push(line);
	      });
	      return lines;
	    }

	    // 在归一化框 {x,y,w,h}（0~1）内画一段文字；返回是否因超出可用空间被截断
	    function drawSeg(ctx, text, box, sc, CW, CH) {
	      if (!text) return false;
	      var x = box.x * CW, y = box.y * CH, w = box.w * CW, h = box.h * CH;
	      var size = clamp(sc.size, 6, 120);
	      ctx.save();
	      ctx.font = fontCSS(sc.font, size, sc.bold);
	      ctx.fillStyle = COLOR[sc.color] || '#000000';
	      ctx.textBaseline = 'middle';
	      ctx.textAlign = sc.align === 'left' ? 'left' : (sc.align === 'right' ? 'right' : 'center');
	      var tx = sc.align === 'left' ? x : (sc.align === 'right' ? x + w : x + w / 2);
	      var lines = wrapText(ctx, text, w);
	      var lh = size * 1.25, maxLines = Math.max(1, Math.floor(h / lh));
	      var clipped = lines.length > maxLines;
	      var shown = lines.slice(0, maxLines);
	      if (clipped && shown.length) {
	        var last = shown[shown.length - 1] || '';
	        while (last && ctx.measureText(last + '…').width > w) last = last.slice(0, -1);
	        shown[shown.length - 1] = last + '…';
	      }
	      var y0 = y + (h - (shown.length - 1) * lh) / 2;
	      shown.forEach(function (l, i) { ctx.fillText(l, tx, y0 + i * lh); });
	      ctx.restore();
	      return clipped;
	    }
	    function footer(ctx, cfg, CW, CH) {
	      ctx.save();
	      ctx.fillStyle = '#000000';
	      ctx.fillRect(CW * 0.08, CH * 0.82, CW * 0.84, Math.max(1, CH * 0.008));
	      ctx.restore();
	      return drawSeg(ctx, cfg.caption, { x: 0.08, y: 0.845, w: 0.84, h: 0.13 }, cfg.c, CW, CH);
	    }

	    // 六款版式（归一化坐标，400×300 下即像素值）：前三款三段式，后三款单段式
	    var TPL = {
	      // 公告卡：红底标题栏（H*0.25）+ 标题 / 正文 / 底文
	      notice: function (ctx, cfg, CW, CH) {
	        ctx.fillStyle = '#d60000'; ctx.fillRect(0, 0, CW, CH * 0.25);
	        var a = drawSeg(ctx, cfg.title, { x: 0.06, y: 0.02, w: 0.88, h: 0.21 }, cfg.t, CW, CH);
	        var b = drawSeg(ctx, cfg.body, { x: 0.08, y: 0.30, w: 0.84, h: 0.48 }, cfg.b, CW, CH);
	        var c = footer(ctx, cfg, CW, CH);
	        return a || b || c;
	      },
	      // 文字卡：左侧红竖条（x0.07 / y0.10 / w max(5, W*0.022) / h H*0.18）+ 标题 / 正文 / 底文
	      quote: function (ctx, cfg, CW, CH) {
	        ctx.fillStyle = '#d60000'; ctx.fillRect(CW * 0.07, CH * 0.10, Math.max(5, CW * 0.022), CH * 0.18);
	        var a = drawSeg(ctx, cfg.title, { x: 0.13, y: 0.10, w: 0.80, h: 0.20 }, cfg.t, CW, CH);
	        var b = drawSeg(ctx, cfg.body, { x: 0.08, y: 0.34, w: 0.84, h: 0.44 }, cfg.b, CW, CH);
	        var c = footer(ctx, cfg, CW, CH);
	        return a || b || c;
	      },
	      // 价签卡：标题 + 大号加粗数字（正文框，换行转空格）+ 底文
	      price: function (ctx, cfg, CW, CH) {
	        var a = drawSeg(ctx, cfg.title, { x: 0.08, y: 0.06, w: 0.84, h: 0.28 }, cfg.t, CW, CH);
	        var big = { font: cfg.b.font, size: cfg.b.size, color: cfg.b.color, align: cfg.b.align, bold: true };
	        var b = drawSeg(ctx, cfg.body.replace(/\n/g, ' '), { x: 0.08, y: 0.38, w: 0.84, h: 0.42 }, big, CW, CH);
	        var c = footer(ctx, cfg, CW, CH);
	        return a || b || c;
	      },
	      // 金句横排（单段，居中）
	      quote_h: function (ctx, cfg, CW, CH) {
	        var s = { font: cfg.b.font, size: cfg.b.size, color: cfg.b.color, align: 'center', bold: false };
	        return drawSeg(ctx, cfg.body || cfg.title, { x: 0.06, y: 0.10, w: 0.88, h: 0.80 }, s, CW, CH);
	      },
	      // 大字单句（单段，加粗居中）
	      big: function (ctx, cfg, CW, CH) {
	        var s = { font: cfg.b.font, size: cfg.b.size, color: cfg.b.color, align: 'center', bold: true };
	        return drawSeg(ctx, (cfg.body || cfg.title).replace(/\n/g, ''), { x: 0.04, y: 0.08, w: 0.92, h: 0.84 }, s, CW, CH);
	      },
	      // 竖排古籍（单段，从右向左逐列；左对齐时改从左向右）
	      vertical: function (ctx, cfg, CW, CH) {
	        var text = (cfg.body || cfg.title).replace(/\s/g, '');
	        if (!text) return false;
	        var size = Math.min(cfg.b.size, Math.round(CW / 8));
	        ctx.save();
	        ctx.font = fontCSS(cfg.b.font, size, false);
	        ctx.fillStyle = COLOR[cfg.b.color] || '#000000';
	        ctx.textBaseline = 'middle'; ctx.textAlign = 'center';
	        var cols = Math.max(1, Math.floor((CW - 8) / (size + 4)));
	        var perCol = Math.max(1, Math.floor((CH - 8) / (size + 2)));
	        var chars = text.slice(0, cols * perCol);
	        for (var c = 0; c < cols; c++) {
	          var x = cfg.b.align === 'left' ? (8 + c * (size + 4) + size / 2) : (CW - 8 - c * (size + 4) - size / 2);
	          for (var r = 0; r < perCol; r++) {
	            var idx = c * perCol + r;
	            if (idx < chars.length) ctx.fillText(chars[idx], x, 8 + r * (size + 2) + size / 2);
	          }
	        }
	        ctx.restore();
	        return chars.length < text.length;
	      }
	    };

	    // 4× 超采样：4 倍逻辑尺寸排版绘制 → 双线性缩回 400×300 → 逐像素按「红覆盖率 + 亮度」量化。
	    // 笔画边缘由 1× 硬切改为面积平均后再判定，细笔画不粘连、不断线；输出严格黑 / 白 / 朱红三色，
	    // 与默认品牌图、canvas2bytes420 口径一致（不需要再抖动）。
	    function draw(cfg) {
	      var cv = $('ptTxt_preview');
	      if (!cv) return;
	      var SS = 4;
	      var hi = document.createElement('canvas'); hi.width = W * SS; hi.height = H * SS;
	      var hc = hi.getContext('2d');
	      hc.fillStyle = '#ffffff'; hc.fillRect(0, 0, hi.width, hi.height);
	      hc.save(); hc.scale(SS, SS);
	      var clipped = (TPL[cfg.tpl] || TPL.notice)(hc, cfg, W, H);
	      hc.restore();
	      var off = document.createElement('canvas'); off.width = W; off.height = H;
	      var oc = off.getContext('2d');
	      oc.imageSmoothingEnabled = true; oc.imageSmoothingQuality = 'high';
	      oc.drawImage(hi, 0, 0, W, H);
	      var img = oc.getImageData(0, 0, W, H), d = img.data;
	      for (var i = 0; i < d.length; i += 4) {
	        var r = d[i], g = d[i + 1], b = d[i + 2];
	        var isRed = (r > 70) && ((r - Math.max(g, b)) > 90);
	        if (isRed) { d[i] = 255; d[i + 1] = 0; d[i + 2] = 0; }
	        else { var lum = 0.299 * r + 0.587 * g + 0.114 * b; var w2 = lum >= 125; d[i] = d[i + 1] = d[i + 2] = w2 ? 255 : 0; }
	        d[i + 3] = 255;
	      }
	      oc.putImageData(img, 0, 0);
	      var p = cv.getContext('2d');
	      p.imageSmoothingEnabled = false;
	      p.drawImage(off, 0, 0);
	      var lab = $('ptTxt_preview_label');
	      if (lab) lab.textContent = '三色预览（400×300，所见即所发）';
	      var note = $('ptTxt_font_note');
	      if (note && !FONT_DEGRADED) {
	        note.innerHTML = clipped
	          ? '<b>部分文字超出可用空间</b>，预览末尾已用省略号截断，请缩短文字或调小字号。'
	          : '外部字体按需加载（仅选中才下载）；缺字回退系统字体；导入的本地字体仅在本浏览器生效、不上传。<b>预览即所见</b>。';
	      }
	    }

	    // 异步按需加载当前三段用到的外部字体；加载完成后重绘一次（首次先用系统字体，不空白）
	    async function ensureFonts(cfg) {
	      if (!document.fonts || !document.fonts.load) return;
	      var fams = [cfg.t.font, cfg.b.font, cfg.c.font], changed = false, failed = false;
	      for (var i = 0; i < fams.length; i++) {
	        var f = fams[i];
	        if (!externalFont(f) || FAILED[f]) continue;
	        try {
	          if (document.fonts.check('24px "' + f + '"')) continue;
	        } catch (e) { }
	        try {
	          var got = await document.fonts.load('24px "' + f + '"', '中文Aa测试');
	          var ok = !!(got && got.length);
	          if (ok) { try { ok = document.fonts.check('24px "' + f + '"'); } catch (e2) { ok = true; } }
	          if (ok) changed = true; else { failed = true; FAILED[f] = 1; }
	        } catch (e) { failed = true; FAILED[f] = 1; }
	      }
	      if (changed) draw(config());
	      if (failed) {
	        FONT_DEGRADED = true;
	        var n = $('ptTxt_font_note');
	        if (n) n.innerHTML = '外部字体未加载（<b>用 file:// 本地打开时正常</b>），已回退系统字体；可改用线上地址打开，或点「导入本地字体」补齐。';
	      }
	    }

	    function saveDraft() {
	      if (!window.PT) return;
	      try {
	        PT.set(DRAFT_KEY, JSON.stringify({
	          tpl: $('ptTxt_tpl').value,
	          title: $('ptTxt_title').value,
	          body: $('ptTxt_body').value,
	          caption: $('ptTxt_caption').value,
	          t: seg('t'), b: seg('b'), c: seg('c')
	        }));
	      } catch (e) { }
	    }
	    function loadDraft() {
	      if (!window.PT) return false;
	      var raw = '';
	      try { raw = PT.get(DRAFT_KEY, ''); } catch (e) { raw = ''; }
	      if (!raw) return false;
	      var d = null;
	      try { d = JSON.parse(raw); } catch (e) { d = null; }
	      if (!d || typeof d !== 'object') return false;
	      var tplSel = $('ptTxt_tpl');
	      if (typeof d.tpl === 'string' && TPL[d.tpl] && tplSel) tplSel.value = d.tpl;
	      if (typeof d.title === 'string') $('ptTxt_title').value = d.title;
	      if (typeof d.body === 'string') $('ptTxt_body').value = d.body;
	      if (typeof d.caption === 'string') $('ptTxt_caption').value = d.caption;
	      ['t', 'b', 'c'].forEach(function (k) {
	        var s = d[k]; if (!s || typeof s !== 'object') return;
	        var r = SEG_RANGE[k];
	        var fsel = $('ptTxt_' + k + '_font');
	        if (typeof s.font === 'string' && fsel) {
	          for (var i = 0; i < fsel.options.length; i++) {
	            if (fsel.options[i].value === s.font) { fsel.value = s.font; break; }
	          }
	        }
	        if (s.size !== undefined) $('ptTxt_' + k + '_size').value = clamp(parseInt(s.size, 10) || r[0], r[0], r[1]);
	        if (typeof s.color === 'string' && COLOR[s.color]) $('ptTxt_' + k + '_color').value = s.color;
	        if (typeof s.align === 'string' && /^(left|center|right)$/.test(s.align)) $('ptTxt_' + k + '_align').value = s.align;
	      });
	      return true;
	    }

	    function render() {
	      ['t', 'b', 'c'].forEach(function (k) {
	        var o = $('ptTxt_' + k + '_size_v'), r = $('ptTxt_' + k + '_size');
	        if (o && r) o.textContent = r.value;
	      });
	      var cfg = config();
	      draw(cfg);
	      saveDraft();
	      return ensureFonts(cfg);
	    }
	    function renderSoon() {
	      if (renderTimer) clearTimeout(renderTimer);
	      renderTimer = setTimeout(function () { renderTimer = 0; render(); }, 60);
	    }
	    function applyPreset() {
	      var p = PRESET[$('ptTxt_tpl').value];
	      if (!p) return;
	      ['t', 'b', 'c'].forEach(function (k) {
	        if (!p[k]) return;
	        Object.keys(p[k]).forEach(function (a) {
	          var e = $('ptTxt_' + k + '_' + a);
	          if (e) e.value = p[k][a];
	        });
	      });
	    }
	    function tplChange() { applyPreset(); render(); }
	    function reset() {
	      $('ptTxt_tpl').value = DEFAULT_TEXT.tpl;
	      $('ptTxt_title').value = DEFAULT_TEXT.title;
	      $('ptTxt_body').value = DEFAULT_TEXT.body;
	      $('ptTxt_caption').value = DEFAULT_TEXT.caption;
	      $('ptTxt_t_font').value = 'BZHarmonyB';
	      $('ptTxt_b_font').value = 'BZHei';
	      $('ptTxt_c_font').value = 'BZWenKai';
	      applyPreset();
	      render();
	    }

	    // 本地字体导入（FontFace + blob，仅本浏览器生效、不上传）
	    function fontImport() {
	      var f = $('ptTxt_fontfile');
	      if (!f.files || !f.files.length) return;
	      var file = f.files[0], name = 'PTLocal_' + Date.now(), url = URL.createObjectURL(file);
	      var ff = new FontFace(name, 'url(' + url + ')');
	      ff.load().then(function (loaded) {
	        document.fonts.add(loaded);
	        ['ptTxt_t_font', 'ptTxt_b_font', 'ptTxt_c_font'].forEach(function (id) {
	          var sel = $(id), o = document.createElement('option');
	          o.value = name; o.textContent = '本地导入：' + file.name; sel.appendChild(o);
	        });
	        var t = $('ptTxt_t_font'); if (t) t.value = name;
	        render();
	        addLog('本地字体已载入：' + file.name + '（仅本浏览器生效，不上传）', 'ok', 'img');
	      }).catch(function (e) {
	        addLog('本地字体载入失败：' + (e && e.message ? e.message : e), 'err', 'img');
	      }).then(function () {
	        setTimeout(function () { URL.revokeObjectURL(url); }, 30000);
	      });
	    }

	    // 保存 PNG（400×300 三色位图，浏览器端下载）
	    function savePng() {
	      var c = $('ptTxt_preview');
	      if (!c) return;
	      c.toBlob(function (blob) {
	        if (!blob) { addLog('PNG 导出失败', 'err', 'img'); return; }
	        var url = URL.createObjectURL(blob);
	        var a = document.createElement('a');
	        a.href = url;
	        a.download = 'picktime-text-400x300-' + Date.now() + '.png';
	        document.body.appendChild(a); a.click(); document.body.removeChild(a);
	        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
	        addLog('已保存 PNG：picktime-text-400x300 三色位图', 'ok', 'img');
	      }, 'image/png');
	    }

	    // 场景检查：读 0x0B 确认屏幕在场景 5「图片 / 品牌」；不在则询问后先切页再下发
	    async function ensureScene() {
	      var st = null;
	      try { st = await readStatusOnce(8000, true); } catch (e) { st = lastStatus || null; }
	      if (st && st.scene === 5) return true;
	      var known = !!(st && typeof st.scene === 'number' && SCENE_NAMES[st.scene]);
	      var cur = known
	        ? ('在「' + SCENE_NAMES[st.scene] + '」页')
	        : '不在「图片 / 品牌」页（刚没读到状态，可能正在刷新）';
	      var ok = confirm('当前屏幕' + cur + '，不是场景 5「图片 / 品牌」。\n\n'
	        + '文字图要显示在屏幕上，需要先把设备切到场景 5（切页整刷约 20 秒），再传图刷新约 15~40 秒。\n\n'
	        + '现在切换并继续下发？');
	      if (!ok) return false;
addLog('文字模式：先切到场景 5「图片 / 品牌」…（走 setSceneDirect，只切页不触发品牌默认图，切完立刻下发文字图）', 'up', 'img');
      await setSceneDirect(5);
      return true;
	    }

	    async function send() {
	      if (!epdCharacteristic) { addLog('请先连接设备', 'warn', 'img'); return; }
	      var cfg = config();
	      if (!hasText(cfg)) { addLog('请先输入文字', 'warn', 'img'); return; }
	      await render();
	      if (!(await ensureScene())) { addLog('已取消下发：场景检查未通过', 'warn', 'img'); return; }
	      var src = $('ptTxt_preview'), dst = $('canvas');
	      var dctx = dst.getContext('2d');
	      dctx.save();
	      dctx.imageSmoothingEnabled = false;
	      dctx.fillStyle = '#ffffff';
	      dctx.fillRect(0, 0, dst.width, dst.height);
	      dctx.drawImage(src, 0, 0);
	      dctx.restore();
	      addLog('文字模式：已写入画布（400×300 三色），开始下发', 'ok', 'img');
	      await sendimg();
	      addLog('文字已下发；若屏幕还停在别的界面，点顶部「界面切换 → 5 图片 / 品牌」', 'ok', 'img');
	    }

	    function init() {
	      fillFontSelects();
	      if (!loadDraft()) {
	        $('ptTxt_title').value = DEFAULT_TEXT.title;
	        $('ptTxt_body').value = DEFAULT_TEXT.body;
	        $('ptTxt_caption').value = DEFAULT_TEXT.caption;
	        applyPreset();
	      }
	      render();
	    }

	    window.PT_TXT_TPL = PT_TXT_TPL;
	    window.ptTxtFonts = FONTS;
	    window.ptTxtConfig = config;
	    window.ptTxtDraw = draw;
	    window.ptTxtRender = render;
	    window.ptTxtRenderSoon = renderSoon;
	    window.ptTxtTplChange = tplChange;
	    window.ptTxtReset = reset;
	    window.ptTxtFontImport = fontImport;
	    window.ptTxtSavePng = savePng;
	    window.ptTxtEnsureScene = ensureScene;
	    window.ptTxtSend = send;
	    init();
	  })();
	</script>
'''


# ---------- 第 15 段（pt-6）：自定义传图素材（移植 2.13 控制台 build35 自定义图片上传，适配 400×300）----------
# 2.13 的在线壁纸库（build33 / presets）明确不移植。
PT6_CSS = r"""				/* ================= 自定义传图（pt-6，移植自 2.13 控制台 build35 自定义图片上传）================= */
				.pt6-pick { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 10px 12px; margin-top: 4px;
					border: 1px dashed #d5cfc2; border-radius: 10px; background: #faf9f6; }
				.pt6-pick .pt6-ico { width: 30px; height: 30px; border-radius: 8px; background: var(--ink); color: #fff;
					display: grid; place-items: center; flex: none; }
				.pt6-pick input[type=file] { font-size: 12.5px; }
				.pt6-file { margin-left: auto; font-size: 12px; color: var(--ink-3); max-width: 100%; overflow: hidden;
					text-overflow: ellipsis; white-space: nowrap; }
				.pt6-file.on { color: var(--ink); font-weight: 600; }
				.pt6-panel { margin-top: 10px; padding: 12px 14px 10px; border: 1px solid var(--line); border-top: 3px solid var(--accent);
					border-radius: 10px; background: #fff; }
				.pt6-head { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-bottom: 10px; font-size: 11.5px;
					color: var(--ink-3); line-height: 1.6; }
				.pt6-head b { font-size: 13px; color: var(--ink); letter-spacing: .2px; }
				.pt6-tag { display: inline-block; padding: 1px 8px; border-radius: 99px; font-size: 10.5px; font-weight: 700; letter-spacing: .4px;
					background: var(--accent-soft); color: var(--accent); border: 1px solid #f3c9c4; }
				.pt6-empty { margin: 2px 0 10px; padding: 8px 10px; border: 1px dashed var(--line); border-radius: 8px;
					background: #faf9f6; font-size: 12px; color: var(--ink-3); line-height: 1.6; }
				.pt6-sec { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 0 0 8px; padding: 8px 10px;
					border: 1px solid #ece8df; border-radius: 8px; background: #fbfaf7; }
				.pt6-sec-title { flex: none; min-width: 34px; font-size: 11.5px; font-weight: 700; color: var(--ink); letter-spacing: .3px; }
				.pt6-sec .pt6-field, .pt6-tools .pt6-field { display: inline-flex; align-items: center; gap: 5px; font-size: 12.5px; color: var(--ink-2); }
				.pt6-sec button, .pt6-tools button { padding: 5px 11px; font-size: 12.5px; }
				.pt6-flow { display: flex; flex-wrap: wrap; align-items: flex-start; gap: 16px; margin-top: 10px; }
				.pt6-stagewrap { flex: 1 1 420px; min-width: 300px; max-width: 520px; }
				.pt6-stage { position: relative; width: 100%; max-width: 520px; border: 1px solid #333; border-radius: 3px;
					overflow: hidden; background: #fff; cursor: grab; }
				.pt6-stage:active { cursor: grabbing; }
				.pt6-stage canvas { display: block; width: 100%; height: auto; max-width: 520px; image-rendering: auto;
					border: 0; border-radius: 0; box-shadow: none; cursor: grab; touch-action: none; }
				.pt6-stage-hint { position: absolute; left: 6px; bottom: 6px; font-size: 11px; color: #666;
					background: rgba(255,255,255,.75); padding: 2px 6px; border-radius: 4px; pointer-events: none; }
				.pt6-tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 10px; }
				.pt6-side { flex: 0 0 auto; display: flex; flex-direction: column; gap: 6px; }
				.pt6-preview-wrap { display: flex; flex-direction: column; gap: 6px; width: 400px; max-width: 100%; }
				.pt6-preview-label { font-size: 12px; color: var(--ink-3); }
				.pt6-side #canvas { display: block; width: 400px; max-width: 100%; height: auto; cursor: crosshair; }
				.pt6-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 12px; padding-top: 10px;
					border-top: 1px dashed var(--line); }
				.pt6-actions .pt6-actions-tag { margin-right: auto; font-size: 11.5px; color: var(--ink-3); }
				.pt6-actions button.primary-lg { width: auto; flex: 0 1 auto; padding: 9px 18px; }
				@media (max-width: 1100px) { .pt6-side { flex: 1 1 100%; } .pt6-preview-wrap { width: 100%; max-width: 400px; } }
"""

PT6_DITHER_JS = r"""// ==================== 自定义传图 dither 算法（pt-6，移植自 2.13 js/dithering.js）====================

// 黑白红·纯色吸附（不抖动）
// 不做误差扩散：偏红像素一律输出 #FF0000，其余按亮度归黑/白。
// 任意深红/暗红图片都能得到纯红字，不会像 Atkinson 那样把亮度差抖成黑点。
function ditheringCanvasSolid(canvas, threshold) {
  const t = (typeof threshold === 'number' && !isNaN(threshold)) ? threshold : 128;
  const ctx = canvas.getContext('2d');
  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const d = imageData.data;
  for (let i = 0; i < d.length; i += 4) {
    const r = d[i], g = d[i+1], b = d[i+2];
    const isRed = (r > 70) && ((r - Math.max(g, b)) > 90);
    if (isRed) {
      d[i] = 255; d[i+1] = 0; d[i+2] = 0;
    } else {
      const lum = 0.299*r + 0.587*g + 0.114*b;
      const white = lum >= t;
      d[i] = white ? 255 : 0;
      d[i+1] = white ? 255 : 0;
      d[i+2] = white ? 255 : 0;
    }
    d[i+3] = 255;
  }
  ctx.putImageData(imageData, 0, 0);
}

// 高质量缩放：白底 + 保持比例居中（拉伸会让字形变形、边缘更粗糙）
function drawFitted(ctx, image, W, H, fit) {
  if (fit === 'stretch') {
    ctx.drawImage(image, 0, 0, image.width, image.height, 0, 0, W, H);
    return;
  }
  const s = Math.min(W / image.width, H / image.height);
  const dw = Math.max(1, Math.round(image.width * s));
  const dh = Math.max(1, Math.round(image.height * s));
  const dx = Math.floor((W - dw) / 2), dy = Math.floor((H - dh) / 2);
  ctx.drawImage(image, 0, 0, image.width, image.height, dx, dy, dw, dh);
}

// 纯色吸附 + 超采样区域抗锯齿：
// 1) 在 ss 倍源图上算每个目标像素的红色覆盖率 cov 与平均亮度 lum
// 2) cov 做 3×3 均值平滑后阈值化，消除阶梯
// 3) 孤立点清理（去掉孤立红点、补上红区孤立白洞）
// 4) 非红区域按亮度归黑/白。输出严格只有黑 / 白 / 纯红三色。
function ditheringCanvasSolidAA(srcCanvas, dstCanvas, threshold, ss) {
  const t = (typeof threshold === 'number' && !isNaN(threshold)) ? threshold : 128;
  const sdata = srcCanvas.getContext('2d').getImageData(0, 0, srcCanvas.width, srcCanvas.height).data;
  const W = dstCanvas.width, H = dstCanvas.height, sw = srcCanvas.width, sh = srcCanvas.height;
  const N = W * H;
  const cov = new Float32Array(N), lum = new Float32Array(N);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      let red = 0, lumSum = 0, cnt = 0;
      for (let j = 0; j < ss; j++) {
        const sy = y*ss + j; if (sy >= sh) continue;
        for (let i = 0; i < ss; i++) {
          const sx = x*ss + i; if (sx >= sw) continue;
          const p = (sy*sw + sx) * 4;
          const r = sdata[p], g = sdata[p+1], b = sdata[p+2];
          if ((r > 70) && (r - Math.max(g, b) > 90)) { red++; lumSum += 255; }
          else lumSum += 0.299*r + 0.587*g + 0.114*b;
          // 红色子像素按「白」计亮度：深红本身亮度很低，
          // 否则覆盖率不足的边缘块会被误判成黑点；真正的黑色内容仍按原亮度判黑
          cnt++;
        }
      }
      const k = y*W + x;
      cov[k] = cnt ? red/cnt : 0;
      lum[k] = cnt ? lumSum/cnt : 255;
    }
  }
  const sm = new Float32Array(N), mask = new Uint8Array(N);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      let s = 0;
      for (let dy = -1; dy <= 1; dy++) {
        const yy = Math.min(H-1, Math.max(0, y+dy));
        for (let dx = -1; dx <= 1; dx++) {
          const xx = Math.min(W-1, Math.max(0, x+dx));
          s += cov[yy*W + xx];
        }
      }
      sm[y*W + x] = s / 9;
    }
  }
  for (let k = 0; k < N; k++) mask[k] = sm[k] >= 0.5 ? 1 : 0;
  const nb = new Uint8Array(N);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const k = y*W + x;
      nb[k] = (y>0 ? mask[k-W] : 0) + (y<H-1 ? mask[k+W] : 0)
            + (x>0 ? mask[k-1] : 0) + (x<W-1 ? mask[k+1] : 0);
    }
  }
  for (let k = 0; k < N; k++) {
    if (mask[k] === 1 && nb[k] === 0) mask[k] = 0;
    else if (mask[k] === 0 && nb[k] === 4) mask[k] = 1;
  }
  const dctx = dstCanvas.getContext('2d');
  const out = dctx.createImageData(W, H);
  const d = out.data;
  for (let k = 0; k < N; k++) {
    const o = k*4;
    if (mask[k]) { d[o] = 255; d[o+1] = 0; d[o+2] = 0; }
    else { const v = lum[k] >= t ? 255 : 0; d[o] = d[o+1] = d[o+2] = v; }
    d[o+3] = 255;
  }
  dctx.putImageData(out, 0, 0);
}
"""

PT6_IMG_PANEL = r'''		<!-- ---------- 自定义传图 ---------- -->
		<section class="panel" data-panel="image">
		<header class="page-head">
			<div class="ph-text"><h1>自定义传图</h1><p>选图后在同一个工作区完成 裁切 · 旋转 · 缩放 · 抖动算法 · 画笔/文字微调，右侧 400×300 三色预览所见即所发，再流式下发到屏幕</p></div>
			<div class="ph-chips"><span>400 × 300</span><span>三色</span><span>0x05 / 0x08</span></div>
		</header>
			<div class="group-head"><span>01</span><b>自定义传图</b><i>选图 / 裁切 / 旋转 / 缩放 / 抖动 / 微调</i></div>
			<div class="card" id="pt6_card">
				<div class="card-head">
					<h2>自定义图片上传</h2>
					<span class="hintline">裁切 · 旋转 · 缩放 · 抖动算法 → 屏幕</span>
				</div>
				<div class="pt6-pick">
					<span class="pt6-ico" title="选择图片"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4"/><path d="M7 9l5-5 5 5"/><path d="M4 16v3a2 2 0 002 2h12a2 2 0 002-2v-3"/></svg></span>
					<input type="file" id="image_file" onchange="update_image()" accept=".png,.jpg,.jpeg,.bmp,.webp,.gif">
					<span class="pt6-file" id="pt6_file">未选择图片</span>
				</div>
				<div class="toolbar" style="flex-wrap:wrap;gap:8px;margin-top:10px;">
					<button class="ghost sm" type="button" onclick="ptLoadDefaultImg()" title="品牌默认画面：PICKTIME / 拾光签 + 控制台二维码（400×300 三色），取代旧的交流群二维码">载入默认品牌图</button>
					<button class="secondary" type="button" data-conn onclick="ptSendDefaultImg()" disabled title="载入品牌默认图并立即传到设备（刷新约 15~40 秒）；图片页缓冲区没有主机位图时，点顶部「5 图片 / 品牌」也会自动写入">一键写入默认图</button>
				</div>

				<div class="pt6-panel" id="pt6_panel">
					<div class="pt6-head"><span class="pt6-tag">统一工作区</span><b>裁切 · 旋转 · 缩放 · 抖动算法 → 屏幕</b><span>先拖动定位，再调算法与画笔，右侧三色预览所见即所发</span></div>
					<div class="pt6-empty" id="pt6_empty">还没有可用图片：在上方选择图片后，这里会出现可拖动的裁切舞台与三色预览；也可以直接载入默认品牌图，或在右侧预览上直接画笔 / 输入文字。</div>

					<div class="pt6-sec">
						<span class="pt6-sec-title">构图</span>
						<span class="pt6-field">缩放 <input type="range" id="crop_zoom" min="10" max="300" value="100" step="5" oninput="pt6CropZoom()" style="width:130px"> <b id="crop_zoom_val">100%</b></span>
						<span class="pt6-field">适配
							<select id="crop_fit" onchange="convert_dithering()">
								<option value="cover" selected>铺满裁剪（推荐）</option>
								<option value="contain">完整显示留白</option>
								<option value="stretch">拉伸填满</option>
							</select>
						</span>
						<button type="button" onclick="pt6CropRotate()">旋转 90°</button>
						<button type="button" onclick="pt6CropCenter()">居中重置</button>
					</div>

					<div class="pt6-sec">
						<span class="pt6-sec-title">算法</span>
						<span class="pt6-field">抖动算法
							<select id="dithering" data-remember="dithering" title="抖动算法" onchange="convert_dithering()">
								<optgroup label="黑白红多色">
									<option value="bwr_solid" selected>黑白红·纯色吸附（不出黑点，推荐）</option>
									<option value="bwr_floydsteinberg">黑白红 Floyd-Steinberg</option>
									<option value="bwr_Atkinson">黑白红 Atkinson</option>
								</optgroup>
								<optgroup label="黑白">
									<option value="none">二值化</option>
									<option value="bayer">Bayer</option>
									<option value="floydsteinberg">Floyd-Steinberg</option>
									<option value="Atkinson">Atkinson</option>
								</optgroup>
							</select>
						</span>
						<span class="pt6-field">阈值 <input type="number" max="255" min="0" value="125" id="threshold" data-remember="threshold" oninput="pt6DitherSoon()" onchange="convert_dithering()" style="width:64px"></span>
						<span class="pt6-field">边缘平滑
							<select id="solid_ss" title="超采样倍数，仅对「黑白红·纯色吸附」生效" onchange="convert_dithering()">
								<option value="4">4× 超采样</option>
								<option value="3">3×</option>
								<option value="2">2×</option>
								<option value="1" selected>关（硬边缘）</option>
							</select>
						</span>
						<button class="ghost sm" type="button" onclick="reload_dither()" title="用当前源图与算法重新生成右侧预览">重新取模</button>
					</div>

					<div class="pt6-flow">
						<div class="pt6-stagewrap">
							<div class="pt6-stage" id="crop_stage" title="拖动画面定位">
								<canvas id="crop_stage_canvas" width="800" height="600"></canvas>
								<div class="pt6-stage-hint">在画面上拖动以定位</div>
							</div>
							<div id="tool-box" class="pt6-tools">
								<span class="pt6-field">微调
									<select id="canvas-mode">
										<option value="paint">画笔</option>
										<option value="font" title="输入完成后 点击：保存文本框">输入文字</option>
									</select>
								</span>
								<span class="pt6-field">大小 <input type="number" max="20" min="1" step="1" value="3" id="paint-size" data-remember="paintSize" style="width:56px"></span>
								<span class="pt6-field">颜色
									<select id="paint-color" data-remember="paintColor">
										<option value="black">黑色</option>
										<option value="red">红色</option>
										<option value="white">白色（擦除）</option>
									</select>
								</span>
								<span class="pt6-field"><select id="font" title="字体" style="display: none;">
									<option value="微软雅黑">微软雅黑</option>
									<option value="黑体" selected>黑体</option>
									<option value="仿宋">仿宋</option>
									<option value="宋体">宋体</option>
									<option value="楷体_GB2312">楷体_GB2312</option>
									<option value="华文行楷">华文行楷</option>
								</select></span>
								<button type="button" id="update-text" style="display: none">保存文本框</button>
								<button type="button" onclick="clear_canvas()">清空画布</button>
							</div>
							<input id="edit-font" style="max-width: 296px; position: fixed; border: black solid 1px; background-color: rgba(0,0,0,0); display: none; overflow: auto" />
						</div>
						<div class="pt6-side">
							<div class="pt6-preview-wrap">
								<div class="pt6-preview-label">三色预览（400×300，所见即所发 · 可直接用画笔 / 输入文字微调）</div>
								<canvas id="canvas" width="400" height="300" title="拖动画笔微调（先在左侧选择画笔 / 输入文字）"></canvas>
							</div>
							<div class="legend">
								<span><i class="color-dot" style="background:#000"></i>黑</span>
								<span><i class="color-dot" style="background:#ff0000"></i>红</span>
								<span><i class="color-dot" style="background:#fff"></i>白</span>
								<span>· 像素只有这三色，与设备上看到的一致</span>
							</div>
						</div>
					</div>

					<div class="pt6-actions">
						<span class="pt6-actions-tag">确认无误后：统一下发到屏幕（流式），或保存成 400×300 三色 PNG</span>
						<button class="primary-lg" id="sendimgbutton" data-conn onclick="pt6Upload()" disabled>立即传图（流式）</button>
						<button class="secondary" type="button" onclick="pt6SavePng()" title="把右侧 400×300 三色预览导出为 PNG（浏览器端，不需要连接设备）">保存 PNG</button>
					</div>
					<details class="hint" style="margin-top:10px">
						<summary></summary>
						<div>
							· 选图后右侧预览即按当前算法从源图重新生成：裁切 / 旋转 / 缩放只改构图，抖动算法 / 阈值 / 边缘平滑只改取模方式，都不会破坏源图，可以反复调整。<br>
							· 抖动算法：「黑白红·纯色吸附」不做误差扩散，偏红像素一律纯红、其余按亮度归黑 / 白，深红 / 暗红图片也能得到干净的红字；「边缘平滑」只对它生效（4×/3×/2× 超采样后做区域抗锯齿 + 孤立点清理，输出仍严格只有黑 / 白 / 纯红）。<br>
							· 微调：在右侧三色预览上直接用「画笔」画，或切「输入文字」后点击画面输入再点「保存文本框」；每次落笔 / 写完后自动吸附回黑 / 白 / 纯红三色。调整构图或算法会按源图重绘预览，手动微调会被覆盖，建议先构图与抖动、再微调。<br>
							· 「清空画布」会把画布填白并释放裁切源图；「重新取模」按源图（没有源图时按当前画布）重新生成；没有源图时（品牌默认图 / 文字模式写入的图）切算法会直接对当前画布取模。<br>
							· 2.13 控制台的在线壁纸库（预制图片库 / 配色预设）暂不移植；「保存 PNG」导出 picktime-image-400x300-&lt;时间戳&gt;.png；下发走既有 0x05/0x24/0x26/0x08 流式通道，下发前先读 0x0B 确认屏幕在场景 5（不在则询问后切页，走 setSceneDirect 不触发品牌默认图）。
						</div>
					</details>
				</div>
			</div>

			<div class="group-head"><span>02</span><b>下发与刷新</b><i>双平面流式传输</i></div>
			<div class="card">
				<div class="card-head">
					<h2>传送到屏幕</h2>
					<span class="hintline">流式传输 · 243 B/包</span>
				</div>
				<div class="toolbar" style="margin-top:4px">
					<button id="refreshbutton" data-conn onclick="refreshOnly()" disabled>只刷新 0x08</button>
					<button id="statusbutton" data-conn onclick="readStatus()" disabled>读状态 0x0B</button>
					<button id="versionbutton" data-conn onclick="readVersion()" disabled>读版本 0xFE</button>
					<button class="secondary" id="selftestbutton" data-conn onclick="selftest()" disabled>全屏黑自检 0x0C</button>
				</div>
				<details class="hint">
					<summary></summary>
					<div>0x05 起流 → 0x06/0x07 分两遍传黑、红面 → 0x08 异步刷新。bit=0 为有色；日志收满 30000 字节才算传完，数据够但没刷出来就点「只刷新」。</div>
				</details>
			</div>
		</section>'''

PT6_WORK_JS = r"""		// ==================== 自定义传图（pt-6，移植自 2.13 控制台 build35 自定义图片上传）====================
		// 一次选图 → 同一工作区完成 裁切 / 旋转 90° / 缩放 / 适配 / 抖动算法（含黑白红·纯色吸附 + 超采样边缘平滑）
		// → 右侧 #canvas（400×300 三色预览，所见即所发）→ 画笔 / 输入文字微调吸附三色 → sendimg() 流式下发 / 保存 PNG。
		// 2.13 的在线壁纸库（build33 / presets）不移植；坐标基准始终是 400×300（舞台 800×600 = 2×）。
		const PT6_W = 400, PT6_H = 300, PT6_STAGE = 2, PT6_MAXW = 1600, PT6_MAXH = 1200;
		const pt6Crop = { img: null, name: '', zoom: 1, panX: 0, panY: 0, rot: 0, raf: 0 };
		let pt6Hi = null;
		let pt6DitherTimer = 0;

		function pt6Dither() {
			const canvas = document.getElementById('canvas');
			if (!canvas) return;
			const ctx = canvas.getContext('2d');
			const sel = document.getElementById('dithering');
			const mode = sel ? sel.value : 'bwr_solid';
			const thEl = document.getElementById('threshold');
			const t = thEl ? parseInt(thEl.value, 10) : 125;
			const th = isNaN(t) ? 125 : t;
			if (!pt6Crop.img) {
				// 没有裁切源图（品牌默认图 / 文字模式写入 / 手绘）：直接对当前画布取模，兼容旧「重新取模」用法
				if (mode === 'bwr_solid') ditheringCanvasSolid(canvas, th);
				else if (mode.indexOf('bwr') === 0) ditheringCanvasByPalette(canvas, bwrPalette, mode);
				else dithering(ctx, canvas.width, canvas.height, th, mode);
				return;
			}
			if (mode === 'bwr_solid') {
				const ssEl = document.getElementById('solid_ss');
				const ss = ssEl ? (parseInt(ssEl.value, 10) || 1) : 1;
				if (ss > 1) {
					// 超采样：按同一裁切构图在 ss 倍高分画布上重绘原图，再交给 ditheringCanvasSolidAA
					const hi = pt6Hi || document.createElement('canvas');
					if (hi.width !== canvas.width * ss || hi.height !== canvas.height * ss) {
						hi.width = canvas.width * ss; hi.height = canvas.height * ss;
					}
					pt6Hi = hi;
					pt6CropDrawTo(hi.getContext('2d'), hi.width, hi.height, ss);
					ditheringCanvasSolidAA(hi, canvas, th, ss);
				} else {
					pt6CropDrawTo(ctx, canvas.width, canvas.height, 1);
					ditheringCanvasSolid(canvas, th);
				}
			} else if (mode.indexOf('bwr') === 0) {
				pt6CropDrawTo(ctx, canvas.width, canvas.height, 1);
				ditheringCanvasByPalette(canvas, bwrPalette, mode);
			} else {
				pt6CropDrawTo(ctx, canvas.width, canvas.height, 1);
				dithering(ctx, canvas.width, canvas.height, th, mode);
			}
		}

		function convert_dithering() { pt6Dither(); }

		function pt6DitherSoon() {
			if (pt6DitherTimer) clearTimeout(pt6DitherTimer);
			pt6DitherTimer = setTimeout(function () { pt6DitherTimer = 0; pt6Dither(); }, 120);
		}

		function reload_dither() {
			// 重新取模：有裁切源图时按源图重算，没有时对当前画布取模
			pt6Dither();
			addLog('已重新取模', 'ok', 'img');
		}

		function clear_canvas() {
			if (confirm('确认清空画布？')) {
				const canvas = document.getElementById('canvas');
				const ctx = canvas.getContext('2d');
				ctx.fillStyle = '#fff';
				ctx.fillRect(0, 0, canvas.width, canvas.height);
				pt6ClearSource();   // 同时释放裁切源图，避免之后调缩放 / 算法又把图重新画回来
				addLog('画布已清空（裁切源图已释放）', 'ok', 'img');
			}
		}

		// 画笔 / 文字微调后把抗锯齿杂色吸附回黑 / 白 / 纯红三色（下发位图必须严格三色）
		function pt6Snap(canvas) {
			const c = canvas || document.getElementById('canvas');
			if (!c) return;
			const ctx = c.getContext('2d');
			const img = ctx.getImageData(0, 0, c.width, c.height);
			const d = img.data;
			for (let i = 0; i < d.length; i += 4) {
				const r = d[i], g = d[i+1], b = d[i+2];
				if ((r === 255 && g === 255 && b === 255) || (r === 0 && g === 0 && b === 0) || (r === 255 && g === 0 && b === 0)) continue;
				const dw = (255 - r) * (255 - r) + (255 - g) * (255 - g) + (255 - b) * (255 - b);
				const dk = r * r + g * g + b * b;
				const dr = (255 - r) * (255 - r) + g * g + b * b;
				if (dr <= dw && dr <= dk && dr < 60000) { d[i] = 255; d[i+1] = 0; d[i+2] = 0; }
				else if (dk <= dw) { d[i] = 0; d[i+1] = 0; d[i+2] = 0; }
				else { d[i] = 255; d[i+1] = 255; d[i+2] = 255; }
				d[i+3] = 255;
			}
			ctx.putImageData(img, 0, 0);
		}

		// 把文字写进三色预览（font 为字体族名，size 与画笔「大小」同口径：像素 = size × 10）
		function pt6DrawText(text, x, y, size, color, font) {
			if (!text) return;
			const canvas = document.getElementById('canvas');
			if (!canvas) return;
			const ctx = canvas.getContext('2d');
			const px = Math.max(1, parseInt(size, 10) || 3) * 10;
			ctx.save();
			ctx.font = 'bold ' + px + 'px ' + (font || '黑体');
			ctx.fillStyle = color || 'black';
			ctx.textBaseline = 'alphabetic';
			ctx.fillText(String(text), x, y);
			ctx.restore();
			pt6Snap(canvas);
		}

		function pt6CropLoad(file) {
			const lab = document.getElementById('pt6_file');
			if (lab) { lab.textContent = '已选择：' + file.name; lab.classList.add('on'); }
			const url = URL.createObjectURL(file);
			const img = new Image();
			img.onload = function () {
				URL.revokeObjectURL(url);
				let w = img.naturalWidth, h = img.naturalHeight;
				if (w > PT6_MAXW || h > PT6_MAXH) {
					// 大图先降采样（保持比例、最长边不超过 1600×1200），拖动与超采样更流畅
					const s = Math.min(PT6_MAXW / w, PT6_MAXH / h);
					const c = document.createElement('canvas');
					c.width = Math.max(1, Math.round(w * s)); c.height = Math.max(1, Math.round(h * s));
					c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
					pt6Crop.img = c;
				} else {
					pt6Crop.img = img;
				}
				pt6Crop.name = file.name;
				pt6Crop.zoom = 1; pt6Crop.panX = 0; pt6Crop.panY = 0; pt6Crop.rot = 0;
				const z = document.getElementById('crop_zoom'); if (z) z.value = 100;
				const zv = document.getElementById('crop_zoom_val'); if (zv) zv.textContent = '100%';
				const emp = document.getElementById('pt6_empty'); if (emp) emp.style.display = 'none';
				pt6CropRender();
				addLog('图片已加载并取模：' + file.name + '（可拖动作裁切 / 旋转 90° / 缩放 / 调抖动算法，右侧三色预览所见即所发）', 'ok', 'img');
			};
			img.onerror = function () { URL.revokeObjectURL(url); addLog('图片解码失败：' + file.name, 'err', 'img'); };
			img.src = url;
		}

		// 把当前裁切构图（适配方式 / 缩放 / 旋转 / 拖动偏移）画到任意画布：W×H 为画布像素，scale 为相对目标 400×300 的倍率
		function pt6CropDrawTo(ctx, W, H, scale) {
			ctx.fillStyle = '#ffffff';
			ctx.fillRect(0, 0, W, H);
			const img = pt6Crop.img; if (!img) return;
			const sw = img.width || img.naturalWidth, sh = img.height || img.naturalHeight;
			const swap = (pt6Crop.rot % 2) === 1;
			const ew = swap ? sh : sw, eh = swap ? sw : sh;
			const fitEl = document.getElementById('crop_fit');
			const fit = fitEl ? fitEl.value : 'cover';
			let sx, sy;
			if (fit === 'stretch') {
				sx = (W / ew) * pt6Crop.zoom; sy = (H / eh) * pt6Crop.zoom;
			} else {
				const base = (fit === 'cover') ? Math.max(W / ew, H / eh) : Math.min(W / ew, H / eh);
				sx = sy = base * pt6Crop.zoom;
			}
			ctx.save();
			ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
			ctx.translate(W / 2 + pt6Crop.panX * scale, H / 2 + pt6Crop.panY * scale);
			ctx.rotate(pt6Crop.rot * Math.PI / 2);
			ctx.scale(sx, sy);
			ctx.drawImage(img, -sw / 2, -sh / 2, sw, sh);
			ctx.restore();
		}

		function pt6CropRenderLight() {
			// 轻量预览：拖动 / 缩放只重画舞台，再用 rAF 合并重算三色预览
			const st = document.getElementById('crop_stage_canvas');
			if (st) {
				const ctx = st.getContext('2d');
				ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
				pt6CropDrawTo(ctx, st.width, st.height, PT6_STAGE);
			}
			if (pt6Crop.raf) cancelAnimationFrame(pt6Crop.raf);
			pt6Crop.raf = requestAnimationFrame(function () { pt6Crop.raf = 0; pt6Dither(); });
		}

		function pt6CropRender() {
			const st = document.getElementById('crop_stage_canvas');
			if (st) {
				const ctx = st.getContext('2d');
				ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
				pt6CropDrawTo(ctx, st.width, st.height, PT6_STAGE);
			}
			pt6Dither();
		}

		function pt6CropZoom() {
			const z = document.getElementById('crop_zoom');
			if (!z) return;
			pt6Crop.zoom = (parseInt(z.value, 10) || 100) / 100;
			const zv = document.getElementById('crop_zoom_val');
			if (zv) zv.textContent = z.value + '%';
			pt6CropRenderLight();
		}

		function pt6CropRotate() {
			pt6Crop.rot = (pt6Crop.rot + 1) % 4;
			pt6CropRender();
		}

		function pt6CropCenter() {
			pt6Crop.panX = 0; pt6Crop.panY = 0; pt6Crop.zoom = 1;
			const z = document.getElementById('crop_zoom'); if (z) z.value = 100;
			const zv = document.getElementById('crop_zoom_val'); if (zv) zv.textContent = '100%';
			pt6CropRender();
		}

		// 释放裁切源图（品牌默认图写入 / 清空画布 / 一键写入默认图时）：舞台回到空白，源文件选择可重新触发
		function pt6ClearSource() {
			pt6Crop.img = null; pt6Crop.name = '';
			pt6Crop.zoom = 1; pt6Crop.panX = 0; pt6Crop.panY = 0; pt6Crop.rot = 0;
			if (pt6Crop.raf) { cancelAnimationFrame(pt6Crop.raf); pt6Crop.raf = 0; }
			const z = document.getElementById('crop_zoom'); if (z) z.value = 100;
			const zv = document.getElementById('crop_zoom_val'); if (zv) zv.textContent = '100%';
			const st = document.getElementById('crop_stage_canvas');
			if (st) { const c = st.getContext('2d'); c.fillStyle = '#ffffff'; c.fillRect(0, 0, st.width, st.height); }
			const emp = document.getElementById('pt6_empty'); if (emp) emp.style.display = '';
			const lab = document.getElementById('pt6_file'); if (lab) { lab.textContent = '未选择图片'; lab.classList.remove('on'); }
			const fi = document.getElementById('image_file'); if (fi) { try { fi.value = ''; } catch (e) { } }
		}

		// 还原裁切构图状态（场景 5 自动写品牌默认图后由 ptRestoreCanvas 调用；只画舞台，画布像素由调用方还原）
		function pt6ApplyCropState(st) {
			if (!st) return;
			pt6Crop.img = st.img || null; pt6Crop.name = st.name || '';
			pt6Crop.zoom = st.zoom || 1; pt6Crop.panX = st.panX || 0; pt6Crop.panY = st.panY || 0; pt6Crop.rot = st.rot || 0;
			const z = document.getElementById('crop_zoom'); if (z) z.value = Math.round(pt6Crop.zoom * 100);
			const zv = document.getElementById('crop_zoom_val'); if (zv) zv.textContent = Math.round(pt6Crop.zoom * 100) + '%';
			const fit = document.getElementById('crop_fit'); if (fit && st.fit) fit.value = st.fit;
			const ss = document.getElementById('solid_ss'); if (ss && st.ss) ss.value = st.ss;
			const emp = document.getElementById('pt6_empty'); if (emp) emp.style.display = pt6Crop.img ? 'none' : '';
			const lab = document.getElementById('pt6_file');
			if (lab) {
				lab.textContent = pt6Crop.name ? ('已选择：' + pt6Crop.name) : '未选择图片';
				if (pt6Crop.name) lab.classList.add('on'); else lab.classList.remove('on');
			}
			const stc = document.getElementById('crop_stage_canvas');
			if (stc) {
				const c = stc.getContext('2d');
				c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
				pt6CropDrawTo(c, stc.width, stc.height, PT6_STAGE);
			}
		}

		// 保存 PNG：400×300 三色位图（浏览器端下载，不需要连接设备）
		function pt6SavePng() {
			const c = document.getElementById('canvas');
			if (!c) return;
			c.toBlob(function (blob) {
				if (!blob) { addLog('PNG 导出失败', 'err', 'img'); return; }
				const url = URL.createObjectURL(blob);
				const a = document.createElement('a');
				a.href = url;
				a.download = 'picktime-image-400x300-' + Date.now() + '.png';
				document.body.appendChild(a); a.click(); document.body.removeChild(a);
				setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
				addLog('已保存 PNG：picktime-image-400x300 三色位图', 'ok', 'img');
			}, 'image/png');
		}

		// 统一上传入口：先读 0x0B 确认屏幕在场景 5（不在则询问后用 setSceneDirect 切页，不触发品牌默认图覆盖），再走既有 sendimg()
		async function pt6Upload() {
			if (!epdCharacteristic) { addLog('请先连接设备', 'warn', 'img'); return; }
			let st = null;
			try { st = await readStatusOnce(8000, true); } catch (e) { st = lastStatus || null; }
			if (!(st && st.scene === 5)) {
				const known = !!(st && typeof st.scene === 'number' && SCENE_NAMES[st.scene]);
				const cur = known ? ('在「' + SCENE_NAMES[st.scene] + '」页') : '不在「图片 / 品牌」页（刚没读到状态，可能正在刷新）';
				const ok = confirm('当前屏幕' + cur + '，不是场景 5「图片 / 品牌」。\n\n自定义图要显示在屏幕上，需要先把设备切到场景 5（切页整刷约 20 秒），再传图刷新约 15~40 秒。\n\n现在切换并继续下发？');
				if (!ok) { addLog('已取消下发：场景检查未通过', 'warn', 'img'); return; }
				addLog('自定义传图：先切到场景 5「图片 / 品牌」…（走 setSceneDirect，只切页不触发品牌默认图，切完立刻下发当前画布）', 'up', 'img');
				await setSceneDirect(5);
			}
			await sendimg();
		}
"""

PT6_UPDATE_JS = r"""		// 自定义传图：选图入口（pt-6）。与 2.13 build35 的「自定义图片上传」一致：
		// 先载入为裁切源图并重置构图，再由 pt6CropRender → pt6Dither 统一生成 400×300 三色预览。
		function update_image() {
			const fileInput = document.getElementById('image_file');
			if (!fileInput || !fileInput.files || fileInput.files.length === 0) return;
			pt6CropLoad(fileInput.files[0]);
		}
"""

PT6_DRAW_JS = r"""		// ---- 画布微调（pt-6，移植自 2.13 build35）：画笔 / 输入文字两种模式 ----
		// 画笔：在右侧 400×300 三色预览上按住拖动；输入文字：点击画面定位文本框，输入后点「保存文本框」写入。
		// 每次落笔结束 / 写入文字后调用 pt6Snap()，把抗锯齿杂色吸附回黑 / 白 / 纯红三色。
		function setupDrawing() {
			const canvas = document.getElementById('canvas');
			if (!canvas) return;
			const ctx = canvas.getContext('2d');
			const modeSel = document.getElementById('canvas-mode');
			const sizeEl = document.getElementById('paint-size');
			const colorEl = document.getElementById('paint-color');
			const fontSel = document.getElementById('font');
			const editor = document.getElementById('edit-font');
			const updateBtn = document.getElementById('update-text');
			let drawing = false, lastX = 0, lastY = 0, editorMoving = false;

			function getPos(clientX, clientY) {
				const rect = canvas.getBoundingClientRect();
				return {
					x: (clientX - rect.left) * (canvas.width / (rect.width || canvas.width)),
					y: (clientY - rect.top) * (canvas.height / (rect.height || canvas.height))
				};
			}
			function curMode() { return modeSel ? modeSel.value : 'paint'; }
			function curColor() { return colorEl ? colorEl.value : 'black'; }
			function curSize() {
				const n = sizeEl ? parseInt(sizeEl.value, 10) : 3;
				return isNaN(n) || n < 1 ? 1 : n;
			}
			function styleEditor() {
				if (!editor) return;
				editor.style.fontSize = (curSize() * 10) + 'px';
				editor.style.color = curColor();
				if (fontSel) editor.style.fontFamily = fontSel.value;
				editor.style.fontWeight = 'bold';
			}
			function openEditor(clientX, clientY) {
				if (!editor) return;
				editor.style.display = 'block';
				editor.style.left = Math.round(clientX) + 'px';
				editor.style.top = Math.round(clientY) + 'px';
				styleEditor();
				try { editor.focus(); } catch (e) { }
			}
			function syncMode() {
				const isFont = curMode() === 'font';
				if (updateBtn) updateBtn.style.display = isFont ? 'inline-block' : 'none';
				if (fontSel) fontSel.style.display = isFont ? 'inline-block' : 'none';
				if (!editor) return;
				if (isFont) {
					editor.style.display = 'block';
					if (!editor.style.left || editor.style.left === 'auto') {
						const r = canvas.getBoundingClientRect();
						editor.style.left = Math.round(r.left + 8) + 'px';
						editor.style.top = Math.round(r.top + 8) + 'px';
					}
					styleEditor();
				} else {
					editor.style.display = 'none';
				}
			}

			function dab(pos) {
				ctx.fillStyle = curColor();
				ctx.beginPath();
				ctx.arc(pos.x, pos.y, Math.max(0.5, curSize() / 2), 0, Math.PI * 2);
				ctx.fill();
			}
			function stroke(from, to) {
				ctx.strokeStyle = curColor();
				ctx.lineWidth = curSize();
				ctx.lineCap = 'round'; ctx.lineJoin = 'round';
				ctx.beginPath();
				ctx.moveTo(from.x, from.y);
				ctx.lineTo(to.x, to.y);
				ctx.stroke();
			}
			function down(clientX, clientY) {
				if (curMode() === 'font') { openEditor(clientX, clientY); return; }
				const pos = getPos(clientX, clientY);
				drawing = true; lastX = pos.x; lastY = pos.y;
				dab(pos);
			}
			function moveTo(clientX, clientY) {
				if (!drawing || curMode() !== 'paint') return;
				const pos = getPos(clientX, clientY);
				stroke({ x: lastX, y: lastY }, pos);
				lastX = pos.x; lastY = pos.y;
			}
			function up() {
				if (!drawing) return;
				drawing = false;
				pt6Snap(canvas);
			}

			canvas.addEventListener('mousedown', function (e) { e.preventDefault(); down(e.clientX, e.clientY); });
			canvas.addEventListener('mousemove', function (e) { if (drawing) moveTo(e.clientX, e.clientY); });
			window.addEventListener('mouseup', up);
			canvas.addEventListener('mouseleave', function () { if (drawing) up(); });
			canvas.addEventListener('touchstart', function (e) { e.preventDefault(); if (e.touches[0]) down(e.touches[0].clientX, e.touches[0].clientY); }, { passive: false });
			canvas.addEventListener('touchmove', function (e) { e.preventDefault(); if (e.touches[0]) moveTo(e.touches[0].clientX, e.touches[0].clientY); }, { passive: false });
			canvas.addEventListener('touchend', function () { up(); });

			if (updateBtn) updateBtn.onclick = function () {
				if (!editor || !editor.value.length) { alert('请先输入文字'); return; }
				editor.style.display = 'none';
				const x0 = parseInt(editor.style.left, 10) || 0;
				const y0 = parseInt(editor.style.top, 10) || 0;
				const pos = getPos(x0, y0 + curSize() * 10);
				pt6DrawText(editor.value, pos.x, pos.y, curSize(), curColor(), fontSel ? fontSel.value : '黑体');
				editor.value = '';
				addLog('文字已写入三色预览并吸附黑 / 白 / 纯红（点「立即传图（流式）」下发，或继续微调）', 'ok', 'img');
			};
			if (modeSel) modeSel.addEventListener('change', syncMode);
			if (sizeEl) sizeEl.addEventListener('change', styleEditor);
			if (colorEl) colorEl.addEventListener('change', styleEditor);
			if (fontSel) fontSel.addEventListener('change', styleEditor);
			if (editor) {
				editor.addEventListener('mousedown', function () { editorMoving = true; });
				editor.addEventListener('mousemove', function (e) {
					styleEditor();
					if (editorMoving) {
						editor.style.left = Math.round(e.clientX - 20) + 'px';
						editor.style.top = Math.round(e.clientY - 20) + 'px';
					}
				});
				editor.addEventListener('mouseup', function () { editorMoving = false; });
			}
			window.addEventListener('mouseup', function () { editorMoving = false; });

			// 默认值（与 2.13 build35 一致：画笔模式 / 黑体）
			if (modeSel) modeSel.value = 'paint';
			if (fontSel) fontSel.value = '黑体';
			syncMode();

			// ---- 裁切舞台拖动（按 CSS 实际宽度换算到 400×300 目标像素） ----
			const stage = document.getElementById('crop_stage');
			const stc = document.getElementById('crop_stage_canvas');
			let stDrag = false, slx = 0, sly = 0;
			function sdown(x, y) { if (!pt6Crop.img) return; stDrag = true; slx = x; sly = y; }
			function smove(x, y) {
				if (!stDrag || !pt6Crop.img) return;
				const rect = stc ? stc.getBoundingClientRect() : null;
				const k = (rect && rect.width) ? (PT6_W / rect.width) : 1;
				pt6Crop.panX += (x - slx) * k;
				pt6Crop.panY += (y - sly) * k;
				slx = x; sly = y;
				pt6CropRenderLight();
			}
			function sup() { if (stDrag) { stDrag = false; pt6Dither(); } }
			if (stage && stc) {
				stage.addEventListener('mousedown', function (e) { sdown(e.clientX, e.clientY); });
				window.addEventListener('mousemove', function (e) { if (stDrag) smove(e.clientX, e.clientY); });
				window.addEventListener('mouseup', sup);
				stage.addEventListener('touchstart', function (e) { if (e.touches[0]) sdown(e.touches[0].clientX, e.touches[0].clientY); }, { passive: true });
				stage.addEventListener('touchmove', function (e) {
					if (e.touches[0]) { smove(e.touches[0].clientX, e.touches[0].clientY); if (e.cancelable) e.preventDefault(); }
				}, { passive: false });
				stage.addEventListener('touchend', sup);
			}

			// 初始状态：没有源图时显示空提示，舞台空白
			if (!pt6Crop.img) {
				const emp = document.getElementById('pt6_empty'); if (emp) emp.style.display = '';
			}
		}
"""

PT6_SNAPSHOT_JS = r"""		function ptCanvasSnapshot() {
			// 自动写默认图会临时借用 #canvas 生成位图；先存一份用户画布（pt-6 起连同裁切构图状态），写完还回去。
			try {
				const c = document.getElementById('canvas');
				const sel = document.getElementById('dithering');
				const fit = document.getElementById('crop_fit');
				const ss = document.getElementById('solid_ss');
				return {
					url: c.toDataURL('image/png'),
					dither: sel ? sel.value : null,
					crop: {
						img: pt6Crop.img, name: pt6Crop.name, zoom: pt6Crop.zoom,
						panX: pt6Crop.panX, panY: pt6Crop.panY, rot: pt6Crop.rot,
						fit: fit ? fit.value : 'cover', ss: ss ? ss.value : '1'
					}
				};
			} catch (e) { return null; }
		}

		async function ptRestoreCanvas(snap) {
			if (!snap) return;
			try {
				await new Promise(function (resolve) {
					const img = new Image();
					img.onload = img.onerror = function () {
						const c = document.getElementById('canvas');
						const ctx = c.getContext('2d');
						ctx.save();
						ctx.imageSmoothingEnabled = false;
						ctx.fillStyle = '#fff';
						ctx.fillRect(0, 0, c.width, c.height);
						ctx.drawImage(img, 0, 0, c.width, c.height);
						ctx.restore();
						const sel = document.getElementById('dithering');
						if (sel && snap.dither) sel.value = snap.dither;
						if (snap.crop && typeof pt6ApplyCropState === 'function') pt6ApplyCropState(snap.crop);
						resolve();
					};
					img.src = snap.url;
				});
			} catch (e) { /* 还原失败不影响设备 */ }
		}
"""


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

    # 文字模式的 7 个字体文件必须齐全（从 2.13 控制台 fonts/ 原样拷入本目录 fonts/）
    font_bytes = 0
    for fam, fn in FONT_FILES:
        fp = FONT_DIR / fn
        if not fp.is_file():
            die(f"找不到字体文件：{fp}（把 2.13 控制台 fonts/{fn} 拷到 picktime-4.2/fonts/）")
        font_bytes += fp.stat().st_size

    raw = SRC.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(old: str, new: str, count: int = 1) -> None:
        nonlocal text
        n = text.count(old)
        if n != count:
            die(f"期望命中 {count} 次，实际 {n} 次：{old[:90]!r}")
        text = text.replace(old, new)

    def rep_block(start: str, end: str, new: str, label: str = "") -> None:
        """把 text 中从 start 开始到 end 结束（含）的唯一片段替换为 new。"""
        nonlocal text
        i0 = text.find(start)
        if i0 < 0:
            die(f"找不到片段起点（{label}）：{start[:70]!r}")
        i1 = text.find(end, i0)
        if i1 < 0:
            die(f"找不到片段终点（{label}）：{end[:70]!r}")
        rep(text[i0:i1 + len(end)], new, 1)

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
    # 6.2 广播名格式（pt-5）：PICKT + MAC 后 3 字节（6 位十六进制，无下划线），例 PICKT030201。
    #     筛选 namePrefix 用 'PICKT'：既匹配新格式 PICKT030201，也兼容上一版固件的 PICKTIME_030201。
    rep("广播名 = WZBZ_ + 地址后 3 字节，如 AA:BB:20:07:02:08 → WZBZ_070208。",
        "广播名 = PICKT + 地址后 3 字节（6 位十六进制），如 AA:BB:20:07:02:08 → PICKT070208；出厂默认地址对应 PICKT030201。")
    rep("搜索仍按 WZBZ_ 前缀", "搜索仍按 PICKT 前缀")
    rep("const name = 'WZBZ_' + bytes.slice(3)", "const name = 'PICKT' + bytes.slice(3)")
    rep("固件广播名 = WZBZ_ + MAC 后 6 位", "固件广播名 = PICKT + MAC 后 6 位")
    rep("opts.filters = [{ namePrefix: 'WZBZ_' }];", "opts.filters = [{ namePrefix: 'PICKT' }];")
    rep("默认只列出广播名以 WZBZ_ 开头的设备", "默认只列出广播名以 PICKT 开头的设备（新格式 PICKT030201，也兼容旧固件 PICKTIME_030201）")
    rep("只列出广播名以 WZBZ_ 开头的设备", "只列出广播名以 PICKT 开头的设备")
    # 6.3 MAC 提示补充：出厂默认地址与唯一名称
    rep("六组十六进制，例如 AA:BB:20:07:02:08；广播名 = WZBZ_ + 地址后 3 字节。",
        "六组十六进制，例如 AA:BB:20:07:02:08；广播名 = PICKT + 地址后 3 字节（6 位十六进制）。"
        "出厂默认地址是 A4:C1:38:03:02:01（广播名 PICKT030201），每台未单独写 MAC 的设备都一样；"
        "给每台设备点「随机唯一」写一条不重复的地址即可。")
    # 6.4 场景 5（图片页）：默认交流群二维码 -> PICKTIME 品牌图
    rep('<button data-conn onclick="setScene(5)" disabled title="图片页（默认交流群二维码）；传图后会一直保持这张图"><b>5</b><span>图片 / 加群</span></button>',
        '<button data-conn onclick="setScene(5)" disabled title="图片页：缓冲区已有主机位图（pic_ready=1）时直接显示上次的图；没有则自动写入 PICKTIME 品牌默认图（不会再显示固件内置交流群页）"><b>5</b><span>图片 / 品牌</span></button>')
    rep("\t\t//   4 countdown   | 5 picture / 交流群 QR | 6 OTA",
        "\t\t//   4 countdown   | 5 picture / PICKTIME brand card | 6 OTA")
    rep("\t\tconst SCENE_NAMES = ['设备信息', '时钟', '月历', '课程表', '倒计时', '图片 / 加群', 'OTA'];",
        "\t\tconst SCENE_NAMES = ['设备信息', '时钟', '月历', '课程表', '倒计时', '图片 / 品牌', 'OTA'];")

    # ---------- 7. 其余标识符 / 注释 ----------
    rep("与固件、zlib、tlsr8359.html 的 OTA 校验一致", "与固件、zlib、本页 OTA 校验一致")

    # ---------- 8. 设备名归一（旧前缀由字符码拼出，产物不出现旧品牌字面量）----------
    rep("\tasync function pickDevice(options) {",
        "\t// 当前广播名格式：PICKT + MAC 后 3 字节（6 位十六进制），例 PICKT030201。\n"
        "\t// 旧品牌广播名前缀用字符码拼出（产物里不出现旧品牌字面量）。\n"
        "\t// 旧广播名会被 Chrome / Windows 缓存（旧品牌前缀 + xxxxxx、上一版 picktime 固件 PICKTIME_xxxxxx），\n"
        "\t// navigator.bluetooth.getDevices() 仍返回旧 name；日志与本地记录统一归一为 PICKTxxxxxx（后缀不变）。\n"
        "\tvar LEGACY_NAME_PREFIX = String.fromCharCode(87, 90, 66, 90) + '_';\n"
        "\tvar OLD_PICKTIME_PREFIX = 'PICKTIME_';\n\n"
        "\tfunction ptFixName(n) {\n"
        "\t\tif (!n) return '';\n"
        "\t\tif (n.indexOf(LEGACY_NAME_PREFIX) === 0) return 'PICKT' + n.slice(LEGACY_NAME_PREFIX.length);\n"
        "\t\tif (n.indexOf(OLD_PICKTIME_PREFIX) === 0) return 'PICKT' + n.slice(OLD_PICKTIME_PREFIX.length);\n"
        "\t\treturn n;\n"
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
        '重启后名称变为 <code>PICKTxxxxxx</code>（例 <code>PICKT3A5C7E</code>），不再重复。\n'
        '\t\t\t</div>\n'
        '\t\t\t<div class="toolbar" style="margin-top:8px;">\n'
        '\t\t\t\t<button class="secondary" data-conn onclick="ptFixDefaultName()" disabled>一键生成唯一名称（写入 MAC 并重启）</button>\n'
        '\t\t\t\t<button class="ghost" type="button" onclick="ptDismissNameAlert()">知道了</button>\n'
        '\t\t\t</div>\n'
        '\t\t</div>', 1)

    # ---------- 10. 改 MAC 卡片：随机唯一 / 出厂默认 ----------
    rep('\t\t\t\t\t<button class="ghost" type="button" onclick="macFillDefault()" title="填入固件在 MAC 被擦除时自动恢复的地址">填入默认</button>',
        '\t\t\t\t\t<button class="ghost" type="button" onclick="macRandom()" title="生成一条随机唯一的本地管理地址（回文结构，无论固件按原序/逆序落 flash，广播名后缀都唯一），避免多台设备同名">随机唯一</button>\n'
        '\t\t\t\t\t<button class="ghost" type="button" onclick="macFillDefault()" title="填入出厂默认地址 A4:C1:38:03:02:01（广播名 PICKT030201，未单独写 MAC 的设备都长这样，仅用于恢复默认）">填入出厂默认</button>', 1)

    rep("\t\tfunction macFillDefault() {\n"
        "\t\t\tconst el = document.getElementById('new-mac');\n"
        "\t\t\tif (!el) return;\n"
        "\t\t\tel.value = 'A4:C1:38:01:02:03';\n"
        "\t\t\tel.dispatchEvent(new Event('change'));\n"
        "\t\t\tmacPreview();\n"
        "\t\t}\n",
        "\t\t// 出厂默认蓝牙地址：flash 模板 01 02 03 38 C1 A4（mac[0..5]），按广播顺序打印是\n"
        "\t\t// A4:C1:38:03:02:01，固件生成的广播名是 PICKT030201（mac[2]mac[1]mac[0]）。\n"
        "\t\t// 未单独写过 MAC 的设备全是这个值，所以需要给每台设备生成唯一地址。\n"
        "\t\tconst PT_DEFAULT_SUFFIXES = ['030201', '020301'];\n\n"
        "\t\tfunction ptNameSuffix(name) {\n"
        "\t\t\t// 新格式 PICKT030201；兼容旧固件广播的 PICKTIME_030201\n"
        "\t\t\tconst m = /^(?:PICKTIME_|PICKT)([0-9A-Fa-f]{6})$/.exec(name || '');\n"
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
        '\t\t\t\t\t<button class="secondary" type="button" data-conn onclick="ptSendDefaultImg()" disabled title="载入品牌默认图并立即传到设备（刷新约 15~40 秒）；图片页缓冲区没有主机位图时，点顶部「5 图片 / 品牌」也会自动写入">一键写入默认图</button>\n'
        '\t\t\t\t</div>', 1)

    rep("\t\tfunction update_image() {\n"
        "\t\t\tconst fileInput = document.getElementById('image_file');",
        "\t\t// ---- PICKTIME 品牌默认图（图片 / 品牌页）----\n"
        "\t\t// 400×300 严格三色（黑 / 白 / 红），由 build/build_default_image.py 生成后内嵌；\n"
        "\t\t// 用来取代设备图片页原来的交流群二维码页。固件只在 epd_buffer 还留着主机位图\n"
        "\t\t// （0x0B 的 pic_ready=1）时显示主机图，否则画内置页，所以 pt-4 在进入场景 5 时\n"
        "\t\t// 会先读 0x0B：无主机位图就自动写入本图（见 ptEnsureScene5）。\n"
        f"\t\tconst PT_DEFAULT_IMG = 'data:image/png;base64,{default_b64}';\n\n"
        "\t\tfunction ptLoadDefaultImg(onDone, onErr) {\n"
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
        "\t\t\timg.onerror = function () { addLog('品牌默认图载入失败：页面内嵌图片无法解码', 'err', 'img'); if (onErr) onErr(); };\n"
        "\t\t\timg.src = PT_DEFAULT_IMG;\n"
        "\t\t}\n\n"
        "\t\tasync function ptSendDefaultImg() {\n"
        "\t\t\tif (!confirm('把 PICKTIME 品牌默认图写入设备？\\n\\n会覆盖设备图片页当前内容（原交流群二维码页），刷新约 15~40 秒。\\n离开图片页或重启后缓冲区若已没有主机位图，点「5 图片 / 品牌」会自动重新写入本图。')) return;\n"
        "\t\t\tptLoadDefaultImg(async function () {\n"
        "\t\t\t\taddLog('品牌默认图已载入画布，开始下发 400×300 三色位图', 'ok', 'img');\n"
        "\t\t\t\tawait sendimg();\n"
        "\t\t\t\taddLog('品牌默认图已下发；若屏幕还停在别的界面，点「界面切换 → 5 图片 / 品牌」即可显示（此时已有主机位图，直接切页）', 'ok', 'img');\n"
        "\t\t\t});\n"
        "\t\t}\n\n"
        "\t\t// ---- 场景 5「图片 / 品牌」进入守护（pt-4）----\n"
        "\t\t// 现象：点「5 图片 / 品牌」却显示固件内置的交流群二维码页。原因：固件的图片页只在\n"
        "\t\t// epd_buffer 里还留着主机位图（0x0B 的 pic_ready=1）时显示主机图；没有主机位图时\n"
        "\t\t// （刚连上 / 刚从别的场景切过来 / 重启后）它自己画内置加群页。\n"
        "\t\t// 处理：进入 5 之前先读 0x0B ——\n"
        "\t\t//   pic_ready=1 → 直接切页（保留用户上次推的照片 / 文字图）；\n"
        "\t\t//   pic_ready=0 → 先把 PICKTIME 品牌默认图写入设备并刷新，再确认屏幕停在场景 5。\n"
        "\t\tlet ptScene5Busy = false;\n\n"
        "\t\tfunction ptCanvasSnapshot() {\n"
        "\t\t\t// 自动写默认图会临时借用 #canvas 生成位图；先存一份用户画布，写完还回去。\n"
        "\t\t\ttry {\n"
        "\t\t\t\tconst c = document.getElementById('canvas');\n"
        "\t\t\t\tconst sel = document.getElementById('dithering');\n"
        "\t\t\t\treturn { url: c.toDataURL('image/png'), dither: sel ? sel.value : null };\n"
        "\t\t\t} catch (e) { return null; }\n"
        "\t\t}\n\n"
        "\t\tasync function ptRestoreCanvas(snap) {\n"
        "\t\t\tif (!snap) return;\n"
        "\t\t\ttry {\n"
        "\t\t\t\tawait new Promise(function (resolve) {\n"
        "\t\t\t\t\tconst img = new Image();\n"
        "\t\t\t\t\timg.onload = img.onerror = function () {\n"
        "\t\t\t\t\t\tconst c = document.getElementById('canvas');\n"
        "\t\t\t\t\t\tconst ctx = c.getContext('2d');\n"
        "\t\t\t\t\t\tctx.save();\n"
        "\t\t\t\t\t\tctx.imageSmoothingEnabled = false;\n"
        "\t\t\t\t\t\tctx.fillStyle = '#fff';\n"
        "\t\t\t\t\t\tctx.fillRect(0, 0, c.width, c.height);\n"
        "\t\t\t\t\t\tctx.drawImage(img, 0, 0, c.width, c.height);\n"
        "\t\t\t\t\t\tctx.restore();\n"
        "\t\t\t\t\t\tconst sel = document.getElementById('dithering');\n"
        "\t\t\t\t\t\tif (sel && snap.dither) sel.value = snap.dither;\n"
        "\t\t\t\t\t\tresolve();\n"
        "\t\t\t\t\t};\n"
        "\t\t\t\t\timg.src = snap.url;\n"
        "\t\t\t\t});\n"
        "\t\t\t} catch (e) { /* 还原失败不影响设备 */ }\n"
        "\t\t}\n\n"
        "\t\tasync function ptAutoSendDefaultImg() {\n"
        "\t\t\tconst snap = ptCanvasSnapshot();\n"
        "\t\t\tawait new Promise(function (resolve, reject) {\n"
        "\t\t\t\tptLoadDefaultImg(async function () {\n"
        "\t\t\t\t\taddLog('已载入 PICKTIME 品牌默认图（400×300 三色），开始写入设备（约 15~40 秒）…', 'ok', 'img');\n"
        "\t\t\t\t\tawait sendimg();\n"
        "\t\t\t\t\tresolve();\n"
        "\t\t\t\t}, function () { reject(new Error('品牌默认图解码失败')); });\n"
        "\t\t\t});\n"
        "\t\t\tawait ptRestoreCanvas(snap);\n"
        "\t\t}\n\n"
        "\t\t// 返回值：'busy' 正在写入 | 'done' 已写入并停在场景 5 | 'abort' 写入后状态异常、不切页\n"
        "\t\t//         false 无需自动写入（已有主机位图或读不到状态），继续普通 setSceneDirect\n"
        "\t\tasync function ptEnsureScene5() {\n"
        "\t\t\tif (ptScene5Busy) {\n"
        "\t\t\t\taddLog('图片页处理中（正在写入品牌默认图），请稍候…', 'warn', 'img');\n"
        "\t\t\t\treturn 'busy';\n"
        "\t\t\t}\n"
        "\t\t\tptScene5Busy = true;\n"
        "\t\t\ttry {\n"
        "\t\t\t\tlet st = null;\n"
        "\t\t\t\ttry { st = await readStatusOnce(8000, true); } catch (e) { st = null; }\n"
        "\t\t\t\tif (!st || typeof st.picReady === 'undefined') {\n"
        "\t\t\t\t\taddLog('读不到 0x0B 状态（pic_ready 未知）：按普通切页处理；若屏幕出现固件内置交流群页，请到「自定义传图」点「一键写入默认图」覆盖', 'warn', 'img');\n"
        "\t\t\t\t\treturn false;\n"
        "\t\t\t\t}\n"
        "\t\t\t\tif (st.picReady === 1) {\n"
        "\t\t\t\t\taddLog(`图片缓冲区里已有主机位图（pic_ready=1，当前场景 ${st.scene}）：直接切到场景 5，显示上次写入的图`, 'ok', 'img');\n"
        "\t\t\t\t\treturn false;\n"
        "\t\t\t\t}\n"
        "\t\t\t\t// pic_ready=0：不能先发 0xE1 05（那会画出固件内置的交流群二维码页），先写品牌默认图。\n"
        "\t\t\t\taddLog('图片缓冲区里没有主机位图（pic_ready=0）：固件会画它内置的交流群二维码页，改为自动写入 PICKTIME 品牌默认图…', 'ok', 'img');\n"
        "\t\t\t\tawait ptAutoSendDefaultImg();\n"
        "\t\t\t\tlet st2 = null;\n"
        "\t\t\t\ttry { st2 = await readStatusOnce(8000, true); } catch (e) { st2 = null; }\n"
        "\t\t\t\tif (st2 && st2.picReady === 0) {\n"
        "\t\t\t\t\taddLog('品牌默认图写入后 pic_ready 仍为 0（传图未完成），已放弃切页以免显示固件内置交流群页；请检查连接后在「自定义传图」重新「一键写入默认图」', 'err', 'img');\n"
        "\t\t\t\t\treturn 'abort';\n"
        "\t\t\t\t}\n"
        "\t\t\t\tif (st2 && st2.scene === 5) {\n"
        "\t\t\t\t\taddLog('品牌默认图已写入，屏幕已在场景 5「图片 / 品牌」并显示 PICKTIME 品牌页', 'ok', 'img');\n"
        "\t\t\t\t\treturn 'done';\n"
        "\t\t\t\t}\n"
        "\t\t\t\t// 传图后屏幕还停在别的场景：补发 0xE1 05（此时有主机位图，固件显示主机图而不再画内置页）\n"
        "\t\t\t\taddLog(`传图后设备场景为 ${st2 ? st2.scene : '未知'}，补发 0xE1 0x05 切到「图片 / 品牌」…`, 'up', 'time');\n"
        "\t\t\t\tif (await bleWrite(0xE1, [5])) {\n"
        "\t\t\t\t\tawait waitRepaint('切到「图片 / 品牌」', 22);\n"
        "\t\t\t\t\taddLog('已切到场景 5「图片 / 品牌」：显示 PICKTIME 品牌默认图', 'ok', 'img');\n"
        "\t\t\t\t}\n"
        "\t\t\t\treturn 'done';\n"
        "\t\t\t} finally {\n"
        "\t\t\t\tptScene5Busy = false;\n"
        "\t\t\t}\n"
        "\t\t}\n\n"
        "\t\tfunction update_image() {\n"
        "\t\t\tconst fileInput = document.getElementById('image_file');", 1)

    # ---------- 11b. 场景 5 进入守护（pt-4）：setScene(5) 先查 pic_ready，无主机位图则写品牌默认图 ----------
    rep("\t\tasync function setScene(n) {\n"
        "\t\t\taddLog(`切界面 0xE1 0x0${n} → ${SCENE_NAMES[n]}`, 'up', 'time');\n"
        "\t\t\tif (!(await bleWrite(0xE1, [n]))) return;\n",
        "\t\t// 切页入口：场景 5「图片 / 品牌」特殊处理（pt-4）——\n"
        "\t\t// 固件只在 epd_buffer 还留着主机位图（0x0B 的 pic_ready=1）时显示主机图；\n"
        "\t\t// 没有主机位图时切到 5 会画它内置的交流群二维码页（这就是「点了 5 还是出现\n"
        "\t\t// 加群页」的原因）。所以这里先问 0x0B：有图直接切，没图先写 PICKTIME 品牌默认图。\n"
        "\t\tasync function setScene(n) {\n"
        "\t\t\tif (n === 5) {\n"
        "\t\t\t\tlet r = false;\n"
        "\t\t\t\ttry { r = await ptEnsureScene5(); }\n"
        "\t\t\t\tcatch (e) {\n"
        "\t\t\t\t\taddLog(`图片页自动写入品牌默认图失败：${(e && e.message) || e}；已中止切页（避免显示固件内置交流群页）。可到「自定义传图」点「一键写入默认图」重试`, 'err', 'img');\n"
        "\t\t\t\t\treturn;\n"
        "\t\t\t\t}\n"
        "\t\t\t\tif (r === 'busy' || r === 'done' || r === 'abort') return;\n"
        "\t\t\t}\n"
        "\t\t\tawait setSceneDirect(n);\n"
        "\t\t}\n\n"
        "\t\t// 普通切页（原 setScene 实现）：只发 0xE1 <scene>。\n"
        "\t\t// 文字模式下发前的切页直接调它，不触发品牌默认图写入（切完马上会推文字图）。\n"
        "\t\tasync function setSceneDirect(n) {\n"
        "\t\t\taddLog(`切界面 0xE1 0x0${n} → ${SCENE_NAMES[n]}`, 'up', 'time');\n"
        "\t\t\tif (!(await bleWrite(0xE1, [n]))) return;\n", 1)

    # ---------- 12. 其余标识符 ----------
    # window.BLZ / BLZ.xxx -> window.PT / PT.xxx
    if "BLZ" not in text:
        die("未找到预期的 BLZ 标识符")
    text = text.replace("window.BLZ", "window.PT").replace("BLZ.", "PT.").replace("BLZ", "PT")

    # ---------- 14. 文字模式（pt-3）：@font-face/CSS + 导航 + 面板 + TABS + 独立脚本 ----------
    # 14.1 @font-face（7 款 woff2，相对路径 fonts/）+ 文字模式样式，插在唯一的 </style> 前
    rep("\t</style>", TXT_CSS + "\t</style>", 1)
    # 14.2 导航项：「日常操作」下「传图」之后、屏幕内容分组之前
    rep('\t\t\t<div class="nav-label">屏幕内容</div>',
        TXT_NAV + '\t\t\t<div class="nav-label">屏幕内容</div>', 1)
    # 14.3 面板：插在「传图」面板与「时间」面板之间
    rep("\t\t<!-- ---------- 时间 ---------- -->", TXT_PANEL + "\t\t<!-- ---------- 时间 ---------- -->", 1)
    # 14.4 TABS 增加 text（hash #text / 本地记忆 / 切页全部沿用既有逻辑）
    rep("\t\tconst TABS = ['time', 'image', 'timetable', 'ota', 'sws'];",
        "\t\tconst TABS = ['time', 'image', 'text', 'timetable', 'ota', 'sws'];", 1)
    # 14.5 独立 <script> 插在 </body> 前（与串口烧录页同样的独立脚本块，不动 main-script）
    rep("\t</script>\n</body>", "\t</script>\n" + TXT_JS + "</body>", 1)

    # ---------- 15. 自定义传图（pt-6）：移植 2.13 控制台 build35「自定义图片上传」，适配 400×300 ----------
    # 15.1 自定义传图样式（追加在 </style> 前）
    rep("\t</style>", PT6_CSS + "\t</style>", 1)
    # 15.2 页面标题 / 导航 / 日志筛选与标签 / 文字模式说明里的「传图」统一改名「自定义传图」
    rep("<title>picktime 4.2 三色屏控制台（传图 / 对时 / 界面 / OTA / 串口烧录）</title>",
        "<title>picktime 4.2 三色屏控制台（自定义传图 / 对时 / 界面 / OTA / 串口烧录）</title>", 1)
    rep("<span><b>传图</b><i>图片 / 画布 / 刷新</i></span>",
        "<span><b>自定义传图</b><i>裁切 / 旋转 / 缩放 / 抖动</i></span>", 1)
    rep("<button class=\"chip\" data-filter=\"img\" onclick=\"setLogFilter('img')\">传图</button>",
        "<button class=\"chip\" data-filter=\"img\" onclick=\"setLogFilter('img')\">自定义传图</button>", 1)
    rep("\t\tconst TAG_NAME = { img: '传图', tt: '课程', evt: '节日', time: '对时', ota: 'OTA', flash: '烧录', conn: '连接', sys: '系统' };",
        "\t\tconst TAG_NAME = { img: '自定义传图', tt: '课程', evt: '节日', time: '对时', ota: 'OTA', flash: '烧录', conn: '连接', sys: '系统' };", 1)
    rep("下发内容同样写入「传图」页的画布，那里也能直接「只刷新 0x08」。",
        "下发内容同样写入「自定义传图」页的画布，那里也能直接「只刷新 0x08」。", 1)
    # 15.3 新图片面板：整段替换模板的「传图」面板为「自定义传图」统一工作区
    #      （选图 / 默认品牌图 / 构图 / 算法 / 800×600 舞台 + 400×300 三色预览 / 微调 / 保存 PNG / 下发与刷新）
    rep_block("\t\t<!-- ---------- 传图 ---------- -->", "\t\t</section>", PT6_IMG_PANEL, "传图面板")
    # 15.4 抖动算法（黑白红·纯色吸附 + 超采样边缘平滑），移植自 2.13 js/dithering.js，注入早期 dither 脚本
    rep("\t</script>\n<script>\n\nfunction hexToBytes(hex) {",
        PT6_DITHER_JS + "\t</script>\n<script>\n\nfunction hexToBytes(hex) {", 1)
    # 15.5 统一管线（裁切构图 → 抖动算法 → #canvas）：替换 convert_dithering / reload_dither / clear_canvas
    rep_block("\t\tfunction convert_dithering() {",
              "\t\t\t\taddLog('画布已清空', 'ok', 'img');\n\t\t\t}\n\t\t}",
              PT6_WORK_JS.strip("\n"), "图片取模管线")
    # 15.6 选图入口：update_image 改为载入裁切源图并重置构图
    rep_block("\t\tfunction update_image() {",
              "\t\t\timg.src = URL.createObjectURL(file);\n\t\t}",
              PT6_UPDATE_JS.strip("\n"), "update_image")
    # 15.7 画笔 / 输入文字微调（替换 setupDrawing，加裁切舞台拖动与三色吸附）
    rep_block("\t\tfunction setupDrawing() {",
              "\t\t\t\tctx.fill();\n\t\t\t}\n\t\t}",
              PT6_DRAW_JS.strip("\n"), "setupDrawing")
    # 15.8 品牌默认图：不是裁切源图 → 清掉裁切源，并保证抖动算法为三色模式（bwr_solid）
    rep("\t\t\t\t// 图本身就是严格三色，不需要抖动（跳过 convert_dithering，避免黑白模式吃掉红色）\n"
        "\t\t\t\tconst sel = document.getElementById('dithering');\n"
        "\t\t\t\tif (sel && sel.value.indexOf('bwr') !== 0) sel.value = 'bwr_Atkinson';\n",
        "\t\t\t\t// 图本身就是严格三色，不需要抖动（跳过 convert_dithering，避免黑白模式吃掉红色）\n"
        "\t\t\t\t// pt-6：品牌默认图不是裁切源图，清掉裁切源（否则之后调缩放 / 算法会把默认图覆盖）\n"
        "\t\t\t\tif (typeof pt6ClearSource === 'function') pt6ClearSource();\n"
        "\t\t\t\tconst sel = document.getElementById('dithering');\n"
        "\t\t\t\tif (sel && sel.value.indexOf('bwr') !== 0) sel.value = 'bwr_solid';\n", 1)
    # 15.9 画布快照 / 还原：连同裁切构图状态一起保存与还原（pt-4 场景 5 自动写默认图时用）
    rep_block("\t\tfunction ptCanvasSnapshot() {",
              "\t\t\t\t\timg.src = snap.url;\n\t\t\t\t});\n\t\t\t} catch (e) { /* 还原失败不影响设备 */ }\n\t\t}",
              PT6_SNAPSHOT_JS.strip("\n"), "画布快照/还原")

    # ---------- 13. 残留检查 ----------
    must_have = [BAIDU_ID, "PICKT030201", "PICKT070208", "namePrefix: 'PICKT'", "广播名 = PICKT + 地址后 3 字节",
                 "OLD_PICKTIME_PREFIX", "picktime 4.2", "window.PT", "pt420.", FW_PATH, FW_NAME,
                 "ptFixName", "ptCheckDefaultName", "macRandomBytes", "ptSendDefaultImg",
                 "ptEnsureScene5", "ptAutoSendDefaultImg", "ptScene5Busy", "setSceneDirect",
                 "PT_DEFAULT_IMG", "pt-name-alert", "A4:C1:38:03:02:01", "图片 / 品牌",
                 "ptTxtDraw", "ptTxtSend", "ptTxtEnsureScene", "ptTxtSavePng", "PT_TXT_TPL",
                 'data-panel="text"', "ptTxt_preview", "fonts/bzwenkai.woff2", "价签卡",
                 "picktime-text-400x300-",
                 # pt-6 自定义传图
                 "pt-6 · 2026-12-26", "自定义传图", "自定义图片上传", "裁切 · 旋转 · 缩放 · 抖动算法",
                 "pt6Dither", "pt6CropDrawTo", "pt6Snap", "pt6DrawText", "pt6SavePng", "pt6Upload",
                 "pt6ClearSource", "pt6ApplyCropState", "pt6CropRotate", "pt6CropCenter", "pt6CropZoom",
                 "ditheringCanvasSolid", "ditheringCanvasSolidAA", "drawFitted", "bwr_solid", "solid_ss",
                 "crop_stage_canvas", "crop_zoom", "crop_fit", "edit-font", "update-text", "canvas-mode",
                 "picktime-image-400x300-", "黑白红·纯色吸附", "超采样"]
    for s in must_have:
        if s not in text:
            die(f"产物缺少必需内容：{s}")
    banned = ["WZBZ", "BLOZI", OLD_BAIDU_ID, "adsbygoogle", "ca-pub", "wzfmw42", "tlsr8359.html", "ble420_tab",
              "交流群二维码；传图", "B32_", "view-text", "250×122", "BZLocal_", "b32Text",
              # pt-6：壁纸库未移植（不得带入 2.13 的 presets / build33 相关标识）
              "b33_", "preset_preview", "image-pre-preset"]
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

    print("[OK] 已生成 picktime 控制台（pt-6）")
    print(f"  输出 : {DST}")
    print(f"  大小 : {len(out)} 字节（原版 {len(raw)} 字节）")
    print(f"  行数 : {text.count(chr(10)) + 1}")
    print("  替换 : 标题 / NS(pt420.+旧键兜底) / window.PT / 统计(百度 %s, 删除 AdSense) / Logo PT / 标题 picktime 4.2" % BAIDU_ID)
    print("  广播名格式 : PICKT + MAC 后 3 字节（6 位，例 PICKT030201 / PICKT070208）；扫描过滤 namePrefix='PICKT'（兼容旧 PICKTIME_030201）")
    print("  设备名归一 : 旧缓存名 WZBZ_xxxxxx / PICKTIME_xxxxxx -> PICKTxxxxxx（字符码匹配旧品牌，产物无旧品牌字面量）")
    print("  唯一名称 : 默认名检测横幅 + MAC 卡片「随机唯一」/「填入出厂默认」")
    print(f"  默认品牌图 : 内嵌 {DEFAULT_IMG.name}（{len(default_png)} B → base64 {len(default_b64)} 字符），含「载入默认品牌图」「一键写入默认图」")
    print("  场景 5 守护 : 点「5 图片 / 品牌」先读 0x0B：pic_ready=1 直接切页；pic_ready=0 自动写入 PICKTIME 品牌默认图后再停在场景 5（不再出现固件内置交流群页）")
    print(f"  文字模式 : 6 版式（公告卡 / 文字卡 / 价签卡 / 金句横排 / 竖排古籍 / 大字单句）· {len(FONT_FILES)} 款字体 + 系统兜底（fonts/ {font_bytes} B）· 本地导入 · 保存 PNG · 场景 5 检查 · 草稿")
    print(f"  内置镜像 : {FW_PATH}")
    print("  自定义传图 : 导航/页面「传图」→「自定义传图」；2.13 build35 统一工作区移植到 400×300：裁切（铺满裁剪/完整显示留白/拉伸填满）· 旋转 90° · 缩放 10~300% · 拖动定位 · 居中重置 · 抖动算法（bwr_solid 纯色吸附 / bwr_floydsteinberg / bwr_Atkinson / bayer / none / Atkinson / floydsteinberg）· 阈值 · 边缘平滑 2×/3×/4× · 画笔/输入文字微调吸附三色 · 保存 PNG · 场景 5 检查后 sendimg()；2.13 壁纸库未移植")


if __name__ == "__main__":
    main()