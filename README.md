# picktime 4.2 · 控制台与固件（独立项目）

**独立仓库**：[`guqiqi2008/picktime-42`](https://github.com/guqiqi2008/picktime-42)（仓库根 = 站点根），与 2.13 项目完全分开。

本仓库是把现有 **WZBZ 4.2（TLSR8359 + SSD1683，400×300 黑白红，ABI 18）** 整套整体换成 **picktime** 品牌后的可交付产物：一个单文件控制台、一个品牌化固件镜像、一个自包含介绍页，以及可复现的构建脚本。

> 原则：只做品牌层替换（广播名 / 页面品牌 / 统计 / 镜像标识），**不改任何 BLE 协议、GATT 服务、命令集、ABI、界面功能与设置格式**。原版 WZBZ 文件未被修改。

## 在线地址

| 用途 | 地址 |
|---|---|
| 主域（Cloudflare Pages 项目 `picktime-42`） | https://pt42.picktime.cc.cd/ |
| 控制台直链 | https://pt42.picktime.cc.cd/picktime-4.2.html |
| 固件镜像直链 | https://pt42.picktime.cc.cd/firmware/picktime-42-v1.1.0.bin |
| 备用（GitHub Pages） | https://guqiqi2008.github.io/picktime-42/ （已开启：source `main` / `/ (root)`，legacy build） |
| 源码 / 构建脚本 | 本仓库根（`build/`） |

---

## 目录结构

```
picktime-42/（仓库根 = 站点根）
├─ index.html                      介绍 / 下载页（自包含，无外部 CSS/JS）
├─ picktime-4.2.html               picktime 控制台（单文件，脚本全部内联；pt-6 · 2026-12-26）
├─ assets/
│  └─ picktime-default-400x300.png 图片页默认品牌图（400×300 严格三色，已内嵌进控制台）
├─ fonts/                          文字模式用的 7 款字体（GB2312 一级 3903 字子集，woff2，共 5,760,516 B）
│  ├─ bzharmony.woff2   499,220 B  鸿蒙黑体
│  ├─ bzharmonyb.woff2  504,072 B  鸿蒙粗黑
│  ├─ bzhei.woff2     1,241,352 B  现代黑体（Noto Sans CJK）
│  ├─ bzmisans.woff2    510,780 B  小米黑体（MiSans）
│  ├─ bzsmiley.woff2    501,068 B  海报斜黑（得意黑）
│  ├─ bzsong.woff2    1,629,712 B  古典宋体（Noto Serif CJK）
│  └─ bzwenkai.woff2    874,312 B  手写楷体（霞鹜文楷）
├─ 启动本地服务.py                  本地预览服务（http://localhost:8080）
├─ firmware/
│  ├─ picktime-42-v1.1.0.bin       品牌化固件镜像（141390 B）
│  └─ manifest.json                镜像校验值 / 补丁清单
└─ build/
   ├─ build_firmware.py            固件品牌化构建脚本（可重复执行）
   ├─ build_console.py             控制台构建脚本（品牌化 + 设备名归一 + 默认品牌图 + 文字模式 + 自定义传图，可重复执行）
   ├─ build_default_image.py       默认品牌图生成脚本（PIL + qrcode，输出 assets/…png）
   └─ reference/                   原版只读参考（构建输入）
      ├─ WZBZ_v1.1.0.bin
      ├─ tlsr8359.html
      └─ wzfmw42.html
```

---

## 一、固件镜像

| 项 | 原版 WZBZ | picktime 构建 |
|---|---|---|
| 文件 | `WZBZ_v1.1.0.bin` | `picktime-42-v1.1.0.bin` |
| 大小 | 141368 B (`0x22838`) | 141390 B (`0x2284E`)，+22 B |
| 扇区 | 35 × 4 KB | 35 × 4 KB（未多占扇区） |
| zlib CRC32（整文件，控制台显示值） | `0x8a60a77b` | `0x8760A573` |
| 尾部大端 CRC32（`offset24 == len-4`） | `0xF841854A`（存为 `f8 41 85 4a`） | `0x2AC7B45B` |
| SHA-256 | — | `161ba8205f4585e481a55a1c98e3194926c298242c69f86a97c5b3a7542f65c1` |
| 广播名 | `WZBZ_%02X%02X%02X` | `PICKTIME_%02X%02X%02X`（例 `PICKTIME_070208`）；注：pt-1 固件镜像沿用此格式串，而实机当前广播名为 `PICKT030201`，控制台 pt-5 起统一按 `PICKT` + 6 位规则筛选/命名并兼容 `PICKTIME_`（见「命名规则与扫描筛选（pt-5）」） |
| 版本 / ABI | v1.1.0 / 18 | v1.1.0 / 18（未改） |
| 构建日期串 | `Dec 15 2026` | `Dec 24 2026` |

### 具体改了什么（共 5 处）

1. **广播名格式串**：`WZBZ_%02X%02X%02X`（位于 `0x197BC`，槽位仅 20 B）改为 `PICKTIME_%02X%02X%02X`（21 字符 + NUL = 22 B）。新串迁移到原尾部 CRC 所在地址 `0x22834`（4 字节对齐），并改写代码里唯一一处 32 位小端指针（`0xC994`：`0x197BC → 0x22834`）。
2. **旧格式串槽位清零**：`0x197BC` 起 18 字节置 0（不再被任何指针引用），避免残留 `WZBZ` 字样。
3. **静态广播数据模板 ×2**：`0x590E`、`0x591E` 两处 `WZBZ_000000` → `PICKTIME_00`（同为 11 字节，外层 AD 长度 `0C 09` 不变）。
4. **构建日期串**：`0x19800` 处 `Dec 15 2026` → `Dec 24 2026`（同为 11 字节）。
5. **TLNK 头部长度字段 + 尾部 CRC**：偏移 `0x18` 的 u32 LE 长度字段更新为 `0x2284A`（= 文件长度 − 4）；文件末尾 4 字节重算大端 CRC32（覆盖前 141386 字节）。

除上述区间外，其余字节与原版逐字节一致（构建脚本会自动校验前 0x100 字节的启动头 / 中断向量区、字符串 / 指针位置、CRC、大小上限、无 `WZBZ` 残留）。固件仍满足：`0x08` 为 `KNLT`（TLNK 小端）、长度 ≤ `0x30000`（OTA 上限）与 ≤ `0x40000`（SWS 运行区）、35 个扇区，OTA / SWS 两种刷写路径格式均合法。

### 重新构建固件

```bash
cd build
python build_firmware.py                      # 默认日期 "Dec 24 2026"
python build_firmware.py --date "Dec 24 2026" # 指定构建日期（必须 11 字节）
```

脚本只依赖 Python 3 标准库；输入固定为 `build/reference/WZBZ_v1.1.0.bin`（会校验 MD5 / 大小 / 头部 / CRC 是否与基线一致，不匹配直接报错退出）。构建后自动写 `firmware/manifest.json`。

---

## 二、控制台 `picktime-4.2.html`

来自原版单文件控制台 `tlsr8359.html`（247046 B / 5645 行），当前构建 `pt-6 · 2026-12-26` 为 334020 B / 7087 行；所有 JS 已通过 `node --check` 语法校验。协议、GATT UUID、命令解析与下发逻辑均未改。

改动清单：

| 位置 | 原版 | picktime |
|---|---|---|
| 页面标题 | `TLSR8359 三色屏控制台（…）` | `picktime 4.2 三色屏控制台（…）` |
| 顶栏 Logo | `B4` | `PT` |
| 顶栏主标题 | `BLOZI 4.2` | `picktime 4.2` |
| 顶栏版本戳 | `v7 · 2026-12-06` | `pt-6 · 2026-12-26` |
| 返回链接 | `wzfmw42.html` | `index.html` |
| 全局对象 | `window.BLZ` | `window.PT`（页面内全部引用同步） |
| 本地存储命名空间 | `blz420.*`、`ble420_tab` | `pt420.*`、`pt420_tab`；**读取时自动兜底旧键**，写入走新键（旧课表 / 自定义节日 / 校准记录 / 上次设备 / 上次场景不丢） |
| 扫描过滤 | `namePrefix: 'WZBZ_'` | `namePrefix: 'PICKT'`（匹配新格式 `PICKT030201`，也兼容旧固件 `PICKTIME_030201`；勾「全部」仍可扫其它设备） |
| MAC 改名预览 | `WZBZ_` + 地址后 3 字节 | `PICKT` + 地址后 3 字节（6 位十六进制，无下划线，例 `PICKT070208`；默认地址 → `PICKT030201`） |
| 内置镜像按钮 | `读取 WZBZ.bin` | `读取 picktime 镜像`（读 `firmware/picktime-42-v1.1.0.bin`） |
| 内置镜像路径 | `../Firmware/WZBZ.bin` | `firmware/picktime-42-v1.1.0.bin`（相对控制台同目录） |
| 广告 / 统计 | AdSense（`ca-pub-5414095334113187`）+ 百度统计 `7331184a…` | **删除 AdSense**；百度统计换为 picktime 站点 `81dde4c2d5ad6f29bb5b2018fbd5cffc` |
| 全部提示 / 日志 / 注释 | 含 `WZBZ_` 的文案 | 同步为 `PICKT` / picktime，产物中已无 `WZBZ` / `BLOZI`；上一版 `PICKTIME_` 只保留在设备名归一与默认名兼容匹配里 |
| 设备名归一（pt-2） | 直接显示浏览器返回的 `bleDevice.name` | 若系统/浏览器缓存了旧广播名（旧品牌前缀或上一版 `PICKTIME_` 前缀），日志与本地存储统一归一到 `PICKT`（格式 `PICKTxxxxxx`，后缀不变；旧品牌前缀用 `String.fromCharCode(87,90,66,90)` 匹配，产物无旧品牌字面量），并注明「浏览器/系统缓存了旧广播名」 |
| 唯一名称（pt-2） | 无 | 连上 `PICKT030201`/`020301`（出厂默认地址；兼容旧 `PICKTIME_030201`/`020301`）时页面顶部弹出横幅；MAC 卡片新增「随机唯一」（生成 6 字节回文地址 `[n0,n1,n2,n2,n1,n0]`，`n0` 置本地管理单播 bit0=0/bit1=1 → `0xE5` 写 `0x76000`）与「一键生成唯一名称（写入 MAC 并重启）」；「填入出厂默认」更正为 `A4:C1:38:03:02:01`（= 实际出厂默认，广播名 `PICKT030201`） |
| 图片页默认图（pt-2） | 默认交流群二维码 | 场景 5 更名为「图片 / 品牌」；图片页内嵌 `assets/picktime-default-400x300.png`（PICKTIME / 拾光签 + 主口号「拾一页光，写自己的字」+ 控制台二维码 → `https://pt42.picktime.cc.cd/`），提供「载入默认品牌图」「一键写入默认图」（`data-conn` 连接后可用）。注意：固件只在 `epd_buffer` 还留着主机位图（`pic_ready=1`）时显示主机图，否则画它内置的交流群页；这一点由 pt-4 的进入守护处理，见下 |
| 文字模式（pt-3） | 无 | 左侧新增「文字模式」页签（位于「自定义传图」之后，「屏幕内容」分组）：标题 / 正文 / 底文三段文字 + 6 种版式 + 7 款内置字体（另有系统字体兜底）+ 本地字体导入 + 三色画布预览（400×300）+ 一键下发（复用既有 `sendimg()` 0x05/0x24/0x26/0x08 流式传图）+ 保存 PNG + 草稿自动保存；下发前先读 `0x0B` 确认屏幕在场景 5，不在则弹确认框并自动 `setScene(5)` |

| 场景 5 进入守护（pt-4） | `setScene(5)` 只发 `0xE1 05` | 进入 5 前先读 `0x0B`：`pic_ready=1` 直接切页（保留上次的图）；`pic_ready=0` 自动写入 PICKTIME 品牌默认图并停在 5（不再显示固件内置交流群页）；写入后画布原样还原；防连点；文字模式切页走 `setSceneDirect(5)` 不写默认图 |
| 命名规则（pt-5） | 广播名 = 旧品牌前缀 + 地址后 3 字节；扫描只认 `namePrefix: 'PICKTIME_'`（实机广播 `PICKT030201` 时列表为空） | 统一为 **`PICKT` + 6 位十六进制（无下划线）**：扫描过滤 `namePrefix: 'PICKT'`（同时命中 `PICKT030201` 与旧固件 `PICKTIME_030201`）；`macParse`/`macPreview`/改名确认/日志/默认名检测/横幅/设备名归一全部按 `PICKTxxxxxx`；`ptNameSuffix` 正则 `/^(?:PICKTIME_\|PICKT)([0-9A-Fa-f]{6})$/` 兼容新旧两种前缀 |
| 自定义传图（pt-6） | 「传图」页：选图 → 抖动算法（黑白模式为主）→ 手绘画笔 → `sendimg()` | 「传图」改名「**自定义传图**」（导航 / 页面标题 / 日志筛选 / 日志标签同步），移植 2.13 控制台 build35「自定义图片上传」统一工作区到 400×300：选图 → 裁切（cover 铺满裁剪 / contain 完整显示留白 / stretch 拉伸填满）· 旋转 90° · 缩放 10~300% · 舞台拖动定位 · 居中重置 → 抖动算法（`bwr_solid` 黑白红·纯色吸附 / `bwr_floydsteinberg` / `bwr_Atkinson` / 二值化 / Bayer / Floyd-Steinberg / Atkinson）→ 边缘平滑（`bwr_solid` 专属 4×/3×/2× 超采样区域抗锯齿）→ 右侧 400×300 三色预览上画笔 / 输入文字微调并吸附三色 → 保存 PNG / 场景 5 检查后 `sendimg()`；2.13 壁纸库（build33 / 预设）未移植 |

### 文字模式（pt-3 · 2026-12-26）

界面复刻自 2.13 控制台【文字模式】，按 4.2 的 400×300 横屏重新排了几何（**一期不做竖屏 / 屏幕旋转**）。

**6 种版式**（切换版式会把三段字号 / 颜色 / 对齐恢复成推荐值，字体保留你选的那款）：

| 版式 | 适用 | 预设（标题 / 正文 / 底文） | 画法要点 |
|---|---|---|---|
| 公告卡 · 红色标题栏 `notice` | 店内公告 | 32 px 白 居中 / 26 px 黑 靠左 / 15 px 黑 靠右 | 顶部红栏 `H×0.25`，标题压在红栏上，正文居中区，底文右下 |
| 文字卡 · 简洁留白 `quote` | 今日一句 / 语录 | 32 px 黑 靠左 / 26 px 黑 靠左 / 15 px 黑 靠右 | 左侧红竖条 + 留白大字，底文右下 |
| 价签卡 · 大号数字 `price` | 价格 / 促销 | 28 px 黑 靠左 / 96 px 朱红 居中 / 15 px 黑 靠右 | 正文换行合并成一行、加粗、朱红居中放大 |
| 金句横排（单段）`quote_h` | 一句话金句 | 36 px 黑 居中（只覆盖正文） | 大留白居中，无红色元素 |
| 竖排古籍（单段）`vertical` | 诗词 / 竖排 | 28 px 黑 靠右（只覆盖正文） | 按屏幕宽度自动分列、自右向左逐列竖排 |
| 大字单句（单段）`big` | 早安 / 打卡 | 64 px 黑 居中（只覆盖正文） | 加粗居中铺满，适合 2~6 个字 |

- 单段版式（`quote_h` / `vertical` / `big`）只使用「正文」，预设只覆盖正文，标题 / 底文控件的值保留不动；正文留空时自动用标题兜底，两者都空则整屏白（会拦住不下发）。
- 三段可分别选：字体、字号滑杆（标题 12–72 / 正文 12–120 / 底文 8–36 px）、颜色（黑 / 白 / 朱红）、对齐（居中 / 靠左 / 靠右）。
- 渲染走 4× 超采样后双线性缩回 400×300，再按阈值量化成**严格三色**（白 / 黑 / 红，与 `canvas2bytes420` 的取色规则一致），所以预览所见即屏幕上得到的；超长文字自动截断并加 `…`，下方会提示「部分文字超出可用空间」。

**7 款内置字体 + 系统兜底**（`fonts/*.woff2`，均为 GB2312 一级 3903 字子集，覆盖常见简体汉字；缺字会回退到系统字体）：

| 下拉项 | 族名 | 文件 |
|---|---|---|
| 现代黑体 · Noto Sans CJK | `BZHei` | `bzhei.woff2` |
| 古典宋体 · Noto Serif CJK | `BZSong` | `bzsong.woff2` |
| 鸿蒙黑体 · HarmonyOS Sans | `BZHarmony` | `bzharmony.woff2` |
| 鸿蒙粗黑 · HarmonyOS Sans Bold | `BZHarmonyB` | `bzharmonyb.woff2` |
| 小米黑体 · MiSans | `BZMiSans` | `bzmisans.woff2` |
| 手写楷体 · 霞鹜文楷 | `BZWenKai` | `bzwenkai.woff2` |
| 海报斜黑 · 得意黑 | `BZSmiley` | `bzsmiley.woff2` |
| 系统字体兜底 | `system` | 不加载外部字体 |

默认字体：标题 `BZHarmonyB` / 正文 `BZHei` / 底文 `BZWenKai`。控制台加载时按需 `document.fonts.load`，用 `document.fonts.check` 判定是否真的可用；外部字体加载失败会降级为 `sans-serif` 并在字体提示行标出（用 `file://` 直接打开时常见，走 http/https 正常）。**本地字体导入**：选择 `.ttf/.otf/.woff/.woff2` 文件，用 `FontFace` 注册为 `PTLocal_<时间戳>` 并自动选中（仅当前页面有效，刷新需重新导入）。

**下发流程（复用既有传图通道，不改固件）**：
1. 点「立即下发」→ 先在本地重绘一遍位图（并写入隐藏的 `#canvas`，400×300）。
2. 读 `0x0B` 状态：若 `scene == 5`（图片 / 品牌）直接下发；否则弹确认框说明「当前在 X 页，需要先切到场景 5（整刷约 20 秒）」——确认则 `setScene(5)`（等待重绘完成）后继续，取消则中止并记日志「已取消下发：场景检查未通过」。刚读不到状态时也会询问，不会盲目切页。
3. 走既有 `sendimg()`：`0x05` → 黑面 `0x24` 流式 → 有红像素时 `0x0F` + 红面 `0x26` 流式，无红则 `0x0A [0x26,0xFF]` 清红面 → `0x08` 启动刷新 → 等刷新结束。

**保存 PNG**：预览下方「保存 PNG」导出 `picktime-text-400x300-<时间戳>.png`（三色位图，可直接当普通图片再走「自定义传图」页下发）。

**草稿**：版式 / 标题 / 正文 / 底文与三段样式改动后 60 ms 防抖自动存 `localStorage['pt420.textDraft']`（命名空间同控制台其余设置），刷新页面自动还原；「恢复默认示例」会重置回 `notice` 版式与示例文案。

**重新构建控制台**

```bash
cd build
python build_default_image.py    # 可选：重新生成 assets/picktime-default-400x300.png（需 Pillow + qrcode）
python build_console.py          # 读取默认图并内嵌为 base64 data URI
```

`build_console.py` 逐条校验替换命中次数，并在结束时做残留扫描（`WZBZ`、`BLOZI`、旧百度 ID、AdSense、`wzfmw42`、`tlsr8359.html`、旧 tab 键只允许出现在兜底读取处），还会检查 `ptFixName` / `ptCheckDefaultName` / `macRandomBytes` / `ptSendDefaultImg` / `PT_DEFAULT_IMG` 等 pt-2 标记、`PICKT030201` / `PICKT070208` / `namePrefix: 'PICKT'` / `OLD_PICKTIME_PREFIX` 等 pt-5 命名规则标记、`ptEnsureScene5` / `ptAutoSendDefaultImg` / `ptScene5Busy` / `setSceneDirect` 等 pt-4 场景 5 守护标记，以及 `ptTxtDraw` / `ptTxtSend` / `ptTxtEnsureScene` / `ptTxtSavePng` / `PT_TXT_TPL` / `data-panel="text"` 等 pt-3 文字模式标记，`pt6Dither` / `pt6CropDrawTo` / `pt6Snap` / `pt6DrawText` / `pt6SavePng` / `pt6Upload` / `pt6ClearSource` / `pt6ApplyCropState` / `pt6CropRotate` / `pt6CropCenter` / `pt6CropZoom` / `ditheringCanvasSolid` / `ditheringCanvasSolidAA` / `drawFitted` / `bwr_solid` / `solid_ss` / `crop_stage_canvas` / `crop_zoom` / `crop_fit` / `edit-font` / `update-text` / `canvas-mode` / `picktime-image-400x300-` / `黑白红·纯色吸附` / `超采样` / `自定义传图` / `自定义图片上传` 等 pt-6 自定义传图标记；构建前会检查 `fonts/` 下 7 个 woff2 是否齐全（缺一直接失败）。产物中不允许出现 2.13 口径的 `B32_` / `view-text` / `250×122` 等字样，以及未移植壁纸库的 `b33_` / `preset_preview` / `image-pre-preset`。换行统一保持 CRLF。

### pt-2 解决的三个实机问题（2026-12-25 OTA 实测反馈）

**1. 控制台日志仍显示旧品牌名（如 `正在连接: WZBZ_030201`）**
- 控制台里没有任何旧品牌字面量：日志取的是 `bleDevice.name`（浏览器/系统缓存的 OTA 前广播名）；实机当前广播名为 `PICKT030201`（pt-5 口径）。
- 现在连接日志/存储会把旧品牌前缀与上一版 `PICKTIME_` 前缀都归一为 `PICKT` 并注明「浏览器/系统缓存了旧广播名」；想彻底清掉缓存：系统蓝牙里「忘记设备」，Chrome 打开 `chrome://bluetooth-internals` 移除设备，再在控制台勾「全部」重扫一次。

**2. 所有设备蓝牙名都默认 `…030201`（或 `020301`）**
- 根因：固件末尾 `0x2241C` 的出厂默认 MAC 模板 `01 02 03 38 C1 A4`（Telink OUI `A4C138`）在 flash `0x76000` 没写独立 MAC 时被使用；固件按 `mac[2]mac[1]mac[0]` 生成广播名后缀 `030201` → `PICKT030201`（旧镜像为 `PICKTIME_030201`），所以未逐台写 MAC 的设备全同名。
- 解决（无需改固件）：控制台连上默认名设备会自动弹横幅；点「一键生成唯一名称」或到「蓝牙地址（改 MAC）」卡片点「随机唯一」→「写入并重启」（`0xE5` 写 `0x76000`，回读校验失败自动回滚）。重启后广播名变为 `PICKTxxxxxx` 且唯一；之后需在系统蓝牙「忘记设备」再用新名字重连。
- 名称与地址对应关系：固件名称取 `mac[2]mac[1]mac[0]`。出厂默认模板在 flash 是 `01 02 03 38 C1 A4`（小端），按广播顺序打印即 `A4:C1:38:03:02:01` → 广播名 `PICKT030201`。若按广播顺序发送 `A4:C1:38:AA:BB:CC`，固件按小端落 flash 后名称是 `PICKTAABBCC`。
- 为不依赖「固件落 flash 是原序还是逆序」这一细节，「随机唯一」发的是一条回文地址 `[n0,n1,n2,n2,n1,n0]`（三个随机字节，`n0` 为本地管理单播）：两种落盘顺序下 flash 前 3 字节都是 `n0 n1 n2`，名称恒为 `PICKTn2n1n0`，与预览一致且不可复现默认值。

**3. 「图片 / 加群」页的交流群二维码换成 picktime 品牌**
- 操作：连上设备 → 「自定义传图」页 → 点「一键写入默认图」（或「载入默认品牌图」后点「立即传图（流式）」）→ 刷新约 15~40 秒 → 设备图片页即显示 `PICKTIME / 拾光签` 品牌页。
- ⚠ **pt-2 时的判断有误，pt-4 已纠正**：pt-2 曾认为「固件里没有整屏二维码位图、图片内容常驻 flash」，实机反馈「点 5 还是出现旧加群页」后重新反汇编确认——
  - 固件**确实内置了整页交流群二维码画面**：`0x20818` 是 QR 矩阵数据、`0x19750` 是 `WECHAT` 文字、`0xba70` 是绘制回调（0xeac8 表项里的 `0xba71` 函数指针），在 `pic_ready=0` 时由固件自己画出来；
  - `pic_ready` 不是 flash 常驻标记，而是「`epd_buffer` 里当前是主机位图」的**易失**标记：切到别的场景 / 重启后缓冲区被重绘，标记归零，再切到 5 又会画出内置页。
  - 所以只提供一个手动「一键写入默认图」按钮不够：用户点「5 图片 / 品牌」仍会看到旧加群页。解决见下节「场景 5 进入守护（pt-4）」。

### 命名规则与扫描筛选（pt-5 · 2026-12-26）

**起因**：实机当前广播名为 `PICKT030201`，而控制台上一版扫描过滤写成 `namePrefix: 'PICKTIME_'`，开启过滤后列表匹配不到设备（勾「全部」才能看到）。按要求统一改为 **`PICKT` + 6 位十六进制（无下划线）** 的格式。

| 位置 | 修改前（pt-4） | 修改后（pt-5） |
|---|---|---|
| 扫描过滤 `scanOptions()` | `filters = [{ namePrefix: 'PICKTIME_' }]` | `filters = [{ namePrefix: 'PICKT' }]`（前缀 `PICKT` 同时匹配新格式 `PICKT030201` 与旧固件 `PICKTIME_030201`）；勾「全部」仍走 `acceptAllDevices: true` |
| 扫描日志 / 复选框提示 | 「只列出广播名以 `PICKTIME_` 开头的设备」 | 「只列出广播名以 `PICKT` 开头的设备（新格式 `PICKT030201`，也兼容旧固件 `PICKTIME_030201`）」 |
| `macParse()` 预览名 | `'PICKTIME_' + bytes.slice(3)` | `'PICKT' + bytes.slice(3)`，例 `AA:BB:20:07:02:08` → `PICKT070208`；默认 `A4:C1:38:03:02:01` → `PICKT030201` |
| MAC 卡片提示 / 改 MAC 确认 / 日志 | `PICKTIME_...` | 全部显示 `PICKT...`（`macPreview`、`changeMac` 确认框与回执日志、`macFillDefault` 的「填入出厂默认」tooltip） |
| 出厂默认名识别 `ptNameSuffix()` | `/^PICKTIME_([0-9A-Fa-f]{6})$/` | `/^(?:PICKTIME_\|PICKT)([0-9A-Fa-f]{6})$/`（新旧前缀都识别为默认名；`PICKT030201`/`PICKT020301`/`PICKTIME_030201` 都会弹「设备还在用出厂默认名称」横幅） |
| 设备名归一 `ptFixName()` | 只把旧品牌前缀归一为 `PICKTIME_` | 旧品牌前缀（字符码匹配）与上一版 `PICKTIME_` 前缀均归一为 `PICKTxxxxxx`；新格式原样返回 |
| 默认名横幅 / 文案 | 「重启后名称变为 `PICKTIME_xxxxxx`」 | 「重启后名称变为 `PICKTxxxxxx`（例 `PICKT3A5C7E`）」 |

说明：
- **固件侧本轮未改**：`firmware/picktime-42-v1.1.0.bin`（pt-1）内的广播名格式串仍是 `PICKTIME_%02X%02X%02X`；由于筛选前缀取 `PICKT` 是前缀匹配，新格式 `PICKT030201` 与旧镜像的 `PICKTIME_030201` 都能被扫到。若以后要重建固件把广播名真正改成 `PICKT` 格式，控制台无需再改。
- pt-5 测试：`pt5_headless.py`（无头 Chrome，桩 BLE）47 项全过——pt-5 命名/筛选 17 项（`scanOptions` 过滤 `PICKT`、勾「全部」不过滤、复选框提示、`macParse`/`macPreview`/`macFillDefault`/`macRandom`、`ptNameSuffix`/`ptIsDefaultName`/`ptCheckDefaultName` 新旧前缀兼容、`ptFixName` 归一、`PT.fixName` 导出）+ pt-4 场景 5 守护 30 项回归；文字模式回归 `pt5_reg_text.py` 72 项全过；9 个内联脚本 `node --check` 全过。（pt-6 起合并回归脚本为 `pt6_reg_headless.py` 47 项 + `pt6_reg_text.py` 72 项。）

### 自定义传图（pt-6 · 2026-12-26）

**需求**：把 2.13 控制台的「自定义图片上传」（build35）移植到 4.2 控制台，现有「传图」改名「**自定义传图**」；裁切 · 旋转 · 缩放 · 抖动算法等功能全部带过来；2.13 图片模式中的在线壁纸库（build33 / presets / 配色预设）**暂不移植**。

| 项 | 2.13 控制台（build35） | 4.2 移植（pt-6） |
|---|---|---|
| 页面 / 导航 | 「传图」 | 「自定义传图」：导航副标「裁切 / 旋转 / 缩放 / 抖动」；`<title>` / 页面 h1 / 卡片「自定义图片上传」/ 日志筛选 chip / `TAG_NAME.img` / 文字模式说明中的「传图」全部同步改名 |
| 画布与舞台 | 250×122 窄屏 | **400×300**；左侧裁切舞台 800×600（= 2× 放大预览），坐标与拖动换算始终按 400×300 目标像素 |
| 选图 | 文件选择 → 统一工作区 | 同：`#image_file` → `pt6CropLoad()`；大图先按最长边 ≤ 1600×1200 降采样（保持比例）再进入工作区；成功 / 解码失败都记日志（「图片已加载并取模：文件名」） |
| 裁切 · 旋转 · 缩放 | 舞台拖动 + 适配 + 缩放 + 旋转 | `pt6CropDrawTo()` 统一构图：适配 **cover 铺满裁剪（推荐）/ contain 完整显示留白 / stretch 拉伸填满**；缩放滑块 10~300%（`#crop_zoom`，拖动只重画舞台、`requestAnimationFrame` 合并重算三色预览）；**旋转 90°**（`pt6CropRotate()`，奇数次旋转交换宽高）；舞台拖动（按 CSS 实际宽度换算到 400×300 像素）；**居中重置**（`pt6CropCenter()`，pan=0 / zoom=1 / 滑块 100%）；反复调整不破坏源图 |
| 抖动算法 | 黑白红多色 3 种 + 黑白 4 种 | 完全保留 7 项：`bwr_solid`（**黑白红·纯色吸附**，默认，不出黑点）、`bwr_floydsteinberg`、`bwr_Atkinson`；`none`（二值化）、`bayer`、`floydsteinberg`、`Atkinson`。`ditheringCanvasSolid` / `ditheringCanvasByPalette` 自 2.13 `js/dithering.js` 原样移植 |
| 纯色吸附 | 偏红 → 纯红、其余按亮度归黑白 | 同公式：`isRed = (r>70) && (r - max(g,b) > 90)` → 纯红；否则 `lum = 0.299r+0.587g+0.114b ≥ 阈值` 白 / 黑。阈值 `#threshold` 默认 125（输入 120ms 防抖 `pt6DitherSoon()`，`change` 立即重算） |
| 边缘平滑（超采样） | `js/dithering.js` 的 `ditheringCanvasSolidAA` | 同函数移植：**仅对 `bwr_solid` 生效**，可选 4× / 3× / 2× / 1 关（默认关）。在 ss 倍高分画布上按同一构图重绘源图 → 每目标像素统计红色覆盖率 `cov` 与平均亮度 `lum`（红子像素按白计）→ `cov` 做 3×3 均值平滑 → ≥0.5 记为红 → 孤立红点清理 / 四邻全红补洞 → 非红区按 `lum ≥ 阈值` 归黑 / 白；输出严格只有黑 / 白 / 纯红 |
| 微调（吸附三色） | 画笔 / 输入文字 + `b35Snap` | 在右侧 400×300 三色预览上直接操作：**画笔**（大小 1~20，颜色 黑 / 红 / 白擦除，圆头线段）、**输入文字**（点画面弹出文本框 → 输入 → 「保存文本框」；字体 6 款：微软雅黑 / 黑体（默认）/ 仿宋 / 宋体 / 楷体_GB2312 / 华文行楷；字号与画笔大小同口径 = size×10 px；颜色同画笔）；每次落笔 / 写完调用 `pt6Snap()` 把抗锯齿杂色按到黑 / 白 / 纯红三色最近距离吸附，保证下发位图严格三色 |
| 无裁切源图时 | 壁纸库预设 | 不移植壁纸库。没有裁切源图时（品牌默认图 / 文字模式写入的图 / 手绘）：切算法、`reload_dither()`「重新取模」直接对当前 `#canvas` 取模；「载入默认品牌图」会释放裁切源（`pt6ClearSource()`），若当前是黑白算法自动切回 `bwr_solid` 以保留三色 |
| 清空画布 | 清空 | `clear_canvas()`：确认 → 填白 → 同时释放裁切源图（避免之后再调缩放 / 算法把旧图画回来），日志「画布已清空（裁切源图已释放）」 |
| 保存 PNG | 保存 PNG | 「保存 PNG」→ `canvas.toBlob` 下载 `picktime-image-400x300-<时间戳>.png`（浏览器端，不需要连接设备） |
| 下发 | 传图 | 「立即传图（流式）」`pt6Upload()`：未连接提示「请先连接设备」；先读 `0x0B`（`readStatusOnce(8000, true)`，读不到回退 `lastStatus`）→ 不在场景 5 弹 confirm（写明当前页名 / 切页整刷约 20 秒 / 传图刷新约 15~40 秒）→ 确认后 `setSceneDirect(5)`（只切页，**不触发品牌默认图**）→ 既有 `sendimg()`（`0x05 → 0x24 → 0x26/0x0A → 0x08`）；取消则中止并记日志 |
| 快照 / 还原 | — | `ptCanvasSnapshot()` 由 pt-4 的 `{url, dither}` 扩为 `{url, dither, crop:{img,name,zoom,panX,panY,rot,fit,ss}}`；`ptRestoreCanvas()` 还原像素 + 算法下拉 + 裁切构图（源图 / 缩放 / 偏移 / 旋转 / 适配 / 超采样 / 舞台重画）。场景 5 `pic_ready=0` 自动写品牌默认图后用户编辑现场不丢，继续「重新取模」能与快照前逐像素一致 |
| 未移植 | — | 2.13 的在线壁纸库（build33 的 `#b33_card` 预制图片库 / 配色预设 / SVG 预设）；构建脚本把 `b33_`、`preset_preview`、`image-pre-preset` 列为禁用残留串，并在说明里注明「壁纸库暂不移植」 |
| 固件 / 协议 | — | 零改动：仍走既有 `sendimg()` 流式传图与 `setSceneDirect(5)` 切页，不新增命令 |

pt-6 测试：`pt6_headless.py`（无头 Chrome，桩 BLE）**98 项全过**——静态改名 / 默认值 17 项、抖动单元（`ditheringCanvasSolid` 纯色吸附与阈值、`ditheringCanvasSolidAA` ss=2/3/4 严格三色 + 孤立红点清理、`drawFitted`）5 项、选图 / 空状态 8 项、适配方式 3 项、缩放 / 旋转 90°（像素定位：红区从上下各半转为全在上半）/ 舞台拖动 / 居中重置 10 项、7 种算法严格三色与两两不同 / 阈值防抖 / 超采样 ss=2/4 / 超采样仅对 `bwr_solid` 生效 9 项、无源图（品牌默认图载入清源 + 自动切 `bwr_solid` + 无源取模 + `reload_dither`）7 项、画笔 / 输入文字微调吸附三色 9 项、画布快照与场景 5 自动写默认图后还原（含裁切构图与舞台、可继续取模）9 项、清空画布 6 项、保存 PNG 3 项、统一下发（未连接 / 已在场景 5 / 非场景 5 确认与取消 / 读状态失败回退 `lastStatus`）11 项、全程无 JS 错误 1 项。回归：`pt6_reg_headless.py`（pt-5 命名规则 + 场景 5 守护）47 项、`pt6_reg_text.py`（文字模式 6 版式 / 7 字体 / 场景检查 / 草稿 / PNG）72 项全过；9 个内联脚本 `node --check` 全过；产物自检无重复 id、无 `b33_` / `preset_preview` 残留。

### 场景 5 进入守护（pt-4 · 2026-12-26）

点顶部「界面切换 → **5 图片 / 品牌**」（`setScene(5)`）时不再直接发 `0xE1 05`，而是先读一次 `0x0B`：

| 0x0B 状态 | 行为 |
|---|---|
| `pic_ready=1`（缓冲区已有主机位图） | 直接发 `0xE1 05` 切页（等待整刷 22 s），显示上次推的照片 / 文字图，**不覆盖** |
| `pic_ready=0`（缓冲区没有主机位图） | 不先切页（切了就会画出固件内置交流群页），改为自动载入并下发内嵌 PICKTIME 品牌默认图（`0x05 → 0x24 → 0x26/0x0A → 0x08`）；传完再读 `0x0B`：若屏幕还没停在场景 5 就补发一次 `0xE1 05`（此时已有主机位图，固件显示主机图）；若 `pic_ready` 仍为 0 则中止切页并报错提示重试，绝不切过去显示内置页 |
| 读不到 `0x0B` / 无 `pic_ready` 字段 | 按普通切页兜底，并在日志提示「若出现内置交流群页请点一键写入默认图」 |
| 写入过程出错 | 中止切页并报错（不把用户带到内置页） |

实现细节：

- `setScene(n)` 只对 `n === 5` 走 `ptEnsureScene5()`；其余场景以及**文字模式下发前的切页**走 `setSceneDirect(n)`（原实现，只发 `0xE1`）。文字模式 `ensureScene()` 改用 `setSceneDirect(5)`，先切页再传文字图，不会多写一次默认图。
- 自动写默认图临时借用 `#canvas` 生成位图（`ptLoadDefaultImg` 现支持 `onDone/onErr` 回调），写完用 `ptCanvasSnapshot/ptRestoreCanvas` 把用户画布与抖动下拉**原样还原**，不会吃掉正在编辑的内容。
- `ptScene5Busy` 防连点：处理中再点 5 只记一条「处理中」日志，不会重复推图。
- 按钮 tooltip、图片面板按钮说明、「一键写入默认图」确认文案同步改为「离开图片页或重启后若缓冲区已空，点 5 会自动重新写入」，不再写「一直保持」。
- pt-4 测试：`pt4_headless.py`（无头 Chrome，桩 BLE）30 项全过（pt-5 合并进 `pt5_headless.py` 回归）——`pic_ready=1` 直接切、`pic_ready=0` 自动写图并补发 `0xE1`、设备自己停在 5 不补发、写入失败中止、读状态失败兜底、连点并发、其他场景不受影响、文字模式不写默认图；pt-3 文字模式 72 项回归全过。

---

## 三、本地运行与连接设备

Web Bluetooth 需要 https 或 `localhost`，**不要直接双击 `file://` 打开控制台**（「连接设备」不可用）。

```bash
python 启动本地服务.py            # 在仓库根执行，自动打开 http://localhost:8080/index.html
# 或
python -m http.server 8080
```

1. 用电脑版 Chrome / Edge 打开 `http://localhost:8080/picktime-4.2.html`。
2. 点「连接设备」，列表默认只显示 `PICKT` 开头的设备（`PICKT` + MAC 后 3 字节 6 位十六进制，例 `PICKT030201`；旧固件 `PICKTIME_xxxxxx` 也能被列出）。
3. 设备若已在系统蓝牙 / 浏览器里缓存了旧名称（旧品牌前缀或 `PICKTIME_` 前缀），控制台会把它归一到 `PICKT` 显示；想彻底清缓存就「忘记设备」+ `chrome://bluetooth-internals` 移除，或勾「全部」重扫。
4. 第一次连上默认名设备（`PICKT030201`，兼容 `PICKTIME_030201`）时，页面顶部会提示「设备还在用出厂默认名称」，每台设备点一次「一键生成唯一名称」即可避免同名。

### 刷入 picktime 固件（二选一）

- **BLE OTA（推荐，无需接线）**：连接设备 → 「固件升级」页 → 点「读取 picktime 镜像」（或手动选择 `firmware/picktime-42-v1.1.0.bin`）→ 确认信息框显示 **141390 B / CRC32 0x8760A573** → 开始传输并校验 → 回读通过后执行 APPLY（写入 0x0000 并重启）。
- **SWS 串口烧录（救砖 / 首刷）**：连接 USB 串口 → 「串口烧录」页 → 「读取 picktime 镜像」→ 确认 141390 B / CRC32 0x8760A573 → 按页面步骤激活 SWS 并写入 `0x000000`（35 个扇区）。

> **刷前建议**：保留原版 `WZBZ_v1.1.0.bin` 备份；若新镜像出现异常，可用 SWS 从 `0x000000` 写回原版镜像恢复（原版仍在 `WZBZ-4.2寸-…固件/` 目录与 `build/reference/` 中）。**已实机验证**：2026-12-25 通过 BLE OTA 刷入 `picktime-42-v1.1.0.bin`，开机、各界面、BLE 连接与传图均正常；广播名已改为 picktime 前缀（当时镜像为 `PICKTIME_`，实机当前显示 `PICKT030201`，均为控制台 pt-5 兼容范围）。

### 刷后确认

- 广播名：实机当前为 `PICKTxxxxxx`（如 `PICKT030201`）；若刷入本仓库 pt-1 镜像则为 `PICKTIME_xxxxxx`（二者都不再是 `WZBZ_xxxxxx`，控制台 pt-5 均能识别）。
- 0xFE 回读：版本仍为 **v1.1.0 / ABI 18**（固件版本号未改，功能与协议同原版）。
- 设备信息页：构建日期显示 `Dec 24 2026`。
- OTA / 断电重启后先对时，再走时采样 / 校准。

---

## 四、说明与注意

- **版本号为什么仍是 v1.1.0**：二进制里版本号是数值常量，本次只做品牌化，未动版本 / 数值；用广播名前缀与构建日期区分品牌构建。文件命名用 `picktime-42-v1.1.0.bin`，固件构建批次记作 `pt-1`，控制台当前为 `pt-6`（自定义传图；含 pt-2~pt-6 的品牌 / 命名 / 场景守护 / 文字模式 / 自定义传图，**均未改固件**，设备端不需要重刷）。
- **文字模式与 2.13 的差别**：2.13 是 250×122 竖窄屏、有竖屏/旋转；4.2 一期只做 400×300 横屏、无旋转。版式几何与字号范围按 4.2 重新定（标题 12–72 / 正文 12–120 / 底文 8–36 px），字体与渲染算法（4× 超采样 → 阈值量化三色）沿用 2.13 口径。文字图下发走的是既有场景 5 传图通道，不改固件、不改协议。
- **出厂默认名称**：未单独写 MAC 的设备广播名都是出厂默认模板导出的（`PICKT030201` 等，旧镜像为 `PICKTIME_030201`），多台同名是固件原有行为而非 OTA 引入；用控制台「随机唯一」逐台写入唯一 MAC 即可。随机地址是本地管理单播（首字节 bit0=0、bit1=1），长度为完整 6 字节，不保留 Telink OUI。
- **图片页默认图**：由控制台 `data:image/png;base64,…` 内嵌下发（非固件内置；固件内置的是旧的交流群二维码页，只有在 `pic_ready=0` 时才会画出来）。换图只需重跑 `build_default_image.py`（或直接用控制台传自己的图）。主机位图保存在设备帧缓冲里，离开图片页 / 重启后可能丢失，此时点「5 图片 / 品牌」会按 pt-4 逻辑自动重新写入品牌默认图。
- **广播名长度**：新格式 `PICKT`（5）+ 6 位十六进制 = 11 字符（+ NUL 12 B）；旧镜像 `PICKTIME_`（9）+ 6 位 = 15 字符（+ NUL 16 B），均符合 BLE 广播 31 B 限制。
- **改其它品牌前缀**：同时修改 `build/build_firmware.py` 的 `NEW_FMT`/`NEW_AD`（并同步长度断言与 manifest）、`build/build_console.py` 里的前缀常量（`scanOptions` 的 `namePrefix`、`macParse` 的 `'PICKT'`、`OLD_PICKTIME_PREFIX`、`ptNameSuffix` 正则、`must_have`），再各跑一次构建脚本；若新前缀长度变化，脚本里的地址 / 长度校验会提示，需要一起调整。
- **旧数据**：控制台自动继承旧 `blz420.*` 本地键（只读兜底）；首次写入后迁移到 `pt420.*`。
- **统计**：控制台与介绍页都已移除 AdSense，百度统计使用 picktime 站点 ID `81dde4c2d5ad6f29bb5b2018fbd5cffc`。

---

## 五、发布 / 同步（与 2.13 独立）

本仓库独立部署：GitHub 仓库 `guqiqi2008/picktime-42`（main 分支，根 = 站点根）→ Cloudflare Pages 项目 `picktime-42` 自动构建（Production branch `main`，Build output directory 留空）→ 自定义域名 `pt42.picktime.cc.cd`（DNS：`pt42` CNAME → `picktime-42.pages.dev`，Cloudflare 代理开启）。GitHub Pages 备用已开启（source `main` / `/ (root)`，legacy build）：`https://guqiqi2008.github.io/picktime-42/`，内容与仓库根逐字节一致。

在开发工作区（`BLOZI项目-迁移包-2026-12-19/`）修改 `picktime-4.2/` 后，运行：

```bash
python 同步picktime42到GitHub.py --status   # 先看差异（含固件 CRC / 控制台品牌自检）
python 同步picktime42到GitHub.py            # 把整个目录镜像到 picktime-42 仓库根（一次 commit）
```

脚本把所有改动一次 commit 推到 `picktime-42` 的 `main`，然后**自动调用 Cloudflare API 触发生产构建并轮询到 success/failure**（实测 Git 项目单纯 push 不一定会自动建构建，所以脚本主动触发；`--no-cf` 可跳过）。需要时也可在 CF Dash 里点 Retry deployment。

---

## 六、校验命令（可选）

```bash
# 看镜像校验值
python -c "import zlib,hashlib;d=open('firmware/picktime-42-v1.1.0.bin','rb').read();print(len(d),hex(zlib.crc32(d)&0xffffffff),hashlib.sha256(d).hexdigest())"
# 期望：141390 0x8760a573 161ba8205f4585e481a55a1c98e3194926c298242c69f86a97c5b3a7542f65c1

# 看头部长度 / 尾部 CRC
python -c "import struct,zlib;d=open('firmware/picktime-42-v1.1.0.bin','rb').read();print(hex(struct.unpack_from('<I',d,0x18)[0]),hex(struct.unpack('>I',d[-4:])[0]),hex(zlib.crc32(d[:-4])&0xffffffff))"
# 期望：0x2284a 0x2ac7b45b 0x2ac7b45b
```