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
├─ picktime-4.2.html               picktime 控制台（单文件，脚本全部内联；pt-2）
├─ assets/
│  └─ picktime-default-400x300.png 图片页默认品牌图（400×300 严格三色，已内嵌进控制台）
├─ 启动本地服务.py                  本地预览服务（http://localhost:8080）
├─ firmware/
│  ├─ picktime-42-v1.1.0.bin       品牌化固件镜像（141390 B）
│  └─ manifest.json                镜像校验值 / 补丁清单
└─ build/
   ├─ build_firmware.py            固件品牌化构建脚本（可重复执行）
   ├─ build_console.py             控制台构建脚本（品牌化 + 设备名归一 + 默认品牌图，可重复执行）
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
| 广播名 | `WZBZ_%02X%02X%02X` | `PICKTIME_%02X%02X%02X`（例 `PICKTIME_070208`） |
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

来自原版单文件控制台 `tlsr8359.html`（247046 B / 5645 行），当前构建 `pt-2` 为 260272 B / 5775 行；所有 JS 已通过 `node --check` 语法校验。协议、GATT UUID、命令解析与下发逻辑均未改。

改动清单：

| 位置 | 原版 | picktime |
|---|---|---|
| 页面标题 | `TLSR8359 三色屏控制台（…）` | `picktime 4.2 三色屏控制台（…）` |
| 顶栏 Logo | `B4` | `PT` |
| 顶栏主标题 | `BLOZI 4.2` | `picktime 4.2` |
| 顶栏版本戳 | `v7 · 2026-12-06` | `pt-2 · 2026-12-25` |
| 返回链接 | `wzfmw42.html` | `index.html` |
| 全局对象 | `window.BLZ` | `window.PT`（页面内全部引用同步） |
| 本地存储命名空间 | `blz420.*`、`ble420_tab` | `pt420.*`、`pt420_tab`；**读取时自动兜底旧键**，写入走新键（旧课表 / 自定义节日 / 校准记录 / 上次设备 / 上次场景不丢） |
| 扫描过滤 | `namePrefix: 'WZBZ_'` | `namePrefix: 'PICKTIME_'`（勾「全部」仍可扫其它设备） |
| MAC 改名预览 | `WZBZ_` + 地址后 3 字节 | `PICKTIME_` + 地址后 3 字节（例 `PICKTIME_070208`） |
| 内置镜像按钮 | `读取 WZBZ.bin` | `读取 picktime 镜像`（读 `firmware/picktime-42-v1.1.0.bin`） |
| 内置镜像路径 | `../Firmware/WZBZ.bin` | `firmware/picktime-42-v1.1.0.bin`（相对控制台同目录） |
| 广告 / 统计 | AdSense（`ca-pub-5414095334113187`）+ 百度统计 `7331184a…` | **删除 AdSense**；百度统计换为 picktime 站点 `81dde4c2d5ad6f29bb5b2018fbd5cffc` |
| 全部提示 / 日志 / 注释 | 含 `WZBZ_` 的文案 | 同步为 `PICKTIME_` / picktime，产物中已无 `WZBZ` / `BLOZI` |
| 设备名归一（pt-2） | 直接显示浏览器返回的 `bleDevice.name` | 若系统/浏览器缓存了 OTA 前的旧广播名，日志与本地存储统一把旧前缀归一到 `PICKTIME_`（旧前缀用 `String.fromCharCode(87,90,66,90)` 匹配，产物无旧品牌字面量），并注明「浏览器/系统缓存了旧广播名」 |
| 唯一名称（pt-2） | 无 | 连上 `PICKTIME_030201`/`020301`（出厂默认地址）时页面顶部弹出横幅；MAC 卡片新增「随机唯一」（生成 6 字节回文地址 `[n0,n1,n2,n2,n1,n0]`，`n0` 置本地管理单播 bit0=0/bit1=1 → `0xE5` 写 `0x76000`）与「一键生成唯一名称（写入 MAC 并重启）」；「填入出厂默认」更正为 `A4:C1:38:03:02:01`（= 实际出厂默认，广播名 `PICKTIME_030201`） |
| 图片页默认图（pt-2） | 默认交流群二维码 | 场景 5 更名为「图片 / 品牌」；图片页内嵌 `assets/picktime-default-400x300.png`（PICKTIME / 拾光签 + 主口号「拾一页光，写自己的字」+ 控制台二维码 → `https://pt42.picktime.cc.cd/`），提供「载入默认品牌图」「一键写入默认图」（`data-conn` 连接后可用），推一次后设备一直保持 |

### 重新构建控制台

```bash
cd build
python build_default_image.py    # 可选：重新生成 assets/picktime-default-400x300.png（需 Pillow + qrcode）
python build_console.py          # 读取默认图并内嵌为 base64 data URI
```

`build_console.py` 逐条校验替换命中次数，并在结束时做残留扫描（`WZBZ`、`BLOZI`、旧百度 ID、AdSense、`wzfmw42`、`tlsr8359.html`、旧 tab 键只允许出现在兜底读取处），还会检查 `ptFixName` / `ptCheckDefaultName` / `macRandomBytes` / `ptSendDefaultImg` / `PT_DEFAULT_IMG` 等 pt-2 标记存在。换行统一保持 CRLF。

### pt-2 解决的三个实机问题（2026-12-25 OTA 实测反馈）

**1. 控制台日志仍显示旧品牌名（如 `正在连接: WZBZ_030201`）**
- 控制台里没有任何旧品牌字面量：日志取的是 `bleDevice.name`（浏览器/系统缓存的 OTA 前广播名），OTA 后设备实际广播的已是 `PICKTIME_030201`。
- 现在连接日志/存储会把旧前缀归一为 `PICKTIME_` 并注明「浏览器/系统缓存了旧广播名」；想彻底清掉缓存：系统蓝牙里「忘记设备」，Chrome 打开 `chrome://bluetooth-internals` 移除设备，再在控制台勾「全部」重扫一次。

**2. 所有设备蓝牙名都默认 `…030201`（或 `020301`）**
- 根因：固件末尾 `0x2241C` 的出厂默认 MAC 模板 `01 02 03 38 C1 A4`（Telink OUI `A4C138`）在 flash `0x76000` 没写独立 MAC 时被使用；固件按 `mac[2]mac[1]mac[0]` 生成广播名 → `PICKTIME_030201`，所以未逐台写 MAC 的设备全同名。
- 解决（无需改固件）：控制台连上默认名设备会自动弹横幅；点「一键生成唯一名称」或到「蓝牙地址（改 MAC）」卡片点「随机唯一」→「写入并重启」（`0xE5` 写 `0x76000`，回读校验失败自动回滚）。重启后广播名变为 `PICKTIME_xxxxxx` 且唯一；之后需在系统蓝牙「忘记设备」再用新名字重连。
- 名称与地址对应关系：固件名称取 `mac[2]mac[1]mac[0]`。出厂默认模板在 flash 是 `01 02 03 38 C1 A4`（小端），按广播顺序打印即 `A4:C1:38:03:02:01` → 广播名 `PICKTIME_030201`。若按广播顺序发送 `A4:C1:38:AA:BB:CC`，固件按小端落 flash 后名称是 `PICKTIME_AABBCC`。
- 为不依赖「固件落 flash 是原序还是逆序」这一细节，「随机唯一」发的是一条回文地址 `[n0,n1,n2,n2,n1,n0]`（三个随机字节，`n0` 为本地管理单播）：两种落盘顺序下 flash 前 3 字节都是 `n0 n1 n2`，名称恒为 `PICKTIME_n2n1n0`，与预览一致且不可复现默认值。

**3. 「图片 / 加群」页的交流群二维码换成 picktime 品牌**
- 固件镜像里没有可定位的整屏二维码位图（已做全量 ASCII / 熵 / 周期性 / 多种取模方式扫描）；图片页内容实际由主机下发并常驻 flash（`pic_ready`），所以改为在控制台内置品牌默认图，一键覆盖。
- 操作：连上设备 → 「传图」页 → 点「一键写入默认图」（或「载入默认品牌图」后点「立即传图（流式）」）→ 刷新约 15~40 秒 → 设备图片页即显示 `PICKTIME / 拾光签` 品牌页；若停在别的界面，点「界面切换 → 5 图片 / 品牌」。

---

## 三、本地运行与连接设备

Web Bluetooth 需要 https 或 `localhost`，**不要直接双击 `file://` 打开控制台**（「连接设备」不可用）。

```bash
python 启动本地服务.py            # 在仓库根执行，自动打开 http://localhost:8080/index.html
# 或
python -m http.server 8080
```

1. 用电脑版 Chrome / Edge 打开 `http://localhost:8080/picktime-4.2.html`。
2. 点「连接设备」，列表默认只显示 `PICKTIME_` 开头的设备；第一次刷完新固件后广播名为 `PICKTIME_` + MAC 后 3 字节（6 位十六进制）。
3. 设备若已在系统蓝牙 / 浏览器里缓存了 OTA 前的旧名称，控制台会把它归一到 `PICKTIME_` 显示；想彻底清缓存就「忘记设备」+ `chrome://bluetooth-internals` 移除，或勾「全部」重扫。
4. 第一次连上默认名设备（`PICKTIME_030201`）时，页面顶部会提示「设备还在用出厂默认名称」，每台设备点一次「一键生成唯一名称」即可避免同名。

### 刷入 picktime 固件（二选一）

- **BLE OTA（推荐，无需接线）**：连接设备 → 「固件升级」页 → 点「读取 picktime 镜像」（或手动选择 `firmware/picktime-42-v1.1.0.bin`）→ 确认信息框显示 **141390 B / CRC32 0x8760A573** → 开始传输并校验 → 回读通过后执行 APPLY（写入 0x0000 并重启）。
- **SWS 串口烧录（救砖 / 首刷）**：连接 USB 串口 → 「串口烧录」页 → 「读取 picktime 镜像」→ 确认 141390 B / CRC32 0x8760A573 → 按页面步骤激活 SWS 并写入 `0x000000`（35 个扇区）。

> **刷前建议**：保留原版 `WZBZ_v1.1.0.bin` 备份；若新镜像出现异常，可用 SWS 从 `0x000000` 写回原版镜像恢复（原版仍在 `WZBZ-4.2寸-…固件/` 目录与 `build/reference/` 中）。**已实机验证**：2026-12-25 通过 BLE OTA 刷入 `picktime-42-v1.1.0.bin`，开机、各界面、BLE 连接与传图均正常；广播名已是 `PICKTIME_` 前缀。

### 刷后确认

- 广播名：`PICKTIME_xxxxxx`（不再是 `WZBZ_xxxxxx`）。
- 0xFE 回读：版本仍为 **v1.1.0 / ABI 18**（固件版本号未改，功能与协议同原版）。
- 设备信息页：构建日期显示 `Dec 24 2026`。
- OTA / 断电重启后先对时，再走时采样 / 校准。

---

## 四、说明与注意

- **版本号为什么仍是 v1.1.0**：二进制里版本号是数值常量，本次只做品牌化，未动版本 / ABI 数值；用广播名前缀与构建日期区分品牌构建。文件命名用 `picktime-42-v1.1.0.bin`，固件构建批次记作 `pt-1`，控制台当前为 `pt-2`。
- **出厂默认名称**：未单独写 MAC 的设备广播名都是出厂默认模板导出的（`PICKTIME_030201` 等），多台同名是固件原有行为而非 OTA 引入；用控制台「随机唯一」逐台写入唯一 MAC 即可。随机地址是本地管理单播（首字节 bit0=0、bit1=1），长度为完整 6 字节，不保留 Telink OUI。
- **图片页默认图**：由控制台 `data:image/png;base64,…` 内嵌下发（非固件内置），换图只需重跑 `build_default_image.py`（或直接用控制台传自己的图）；设备会一直保持最后推送的那张图。
- **广播名长度**：`PICKTIME_`（9）+ 6 位十六进制 = 15 字符（+ NUL 16 B），符合 BLE 广播 31 B 限制。
- **改其它品牌前缀**：同时修改 `build/build_firmware.py` 的 `NEW_FMT`/`NEW_AD`（并同步长度断言与 manifest）、`build/build_console.py` 里的 `PICKTIME_` 常量，再各跑一次构建脚本；若新前缀长度变化，脚本里的地址 / 长度校验会提示，需要一起调整。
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