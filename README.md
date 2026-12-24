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
| 备用（GitHub Pages，可选） | https://guqiqi2008.github.io/picktime-42/ （**未开启**：当前自动化 token 缺 Pages 写权限；在仓库 Settings → Pages 选 `main` / `/ (root)` 即可开启） |
| 源码 / 构建脚本 | 本仓库根（`build/`） |

---

## 目录结构

```
picktime-42/（仓库根 = 站点根）
├─ index.html                      介绍 / 下载页（自包含，无外部 CSS/JS）
├─ picktime-4.2.html               picktime 控制台（单文件，脚本全部内联）
├─ 启动本地服务.py                  本地预览服务（http://localhost:8080）
├─ firmware/
│  ├─ picktime-42-v1.1.0.bin       品牌化固件镜像（141390 B）
│  └─ manifest.json                镜像校验值 / 补丁清单
└─ build/
   ├─ build_firmware.py            固件品牌化构建脚本（可重复执行）
   ├─ build_console.py             控制台品牌化构建脚本（可重复执行）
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

来自原版单文件控制台 `tlsr8359.html`（247046 B / 5645 行），品牌化后 247332 B / 5646 行；所有 JS 已通过 `node --check` 语法校验。功能、协议、GATT UUID、命令解析、布局与交互均未改。

改动清单：

| 位置 | 原版 | picktime |
|---|---|---|
| 页面标题 | `TLSR8359 三色屏控制台（…）` | `picktime 4.2 三色屏控制台（…）` |
| 顶栏 Logo | `B4` | `PT` |
| 顶栏主标题 | `BLOZI 4.2` | `picktime 4.2` |
| 顶栏版本戳 | `v7 · 2026-12-06` | `pt-1 · 2026-12-24` |
| 返回链接 | `wzfmw42.html` | `index.html` |
| 全局对象 | `window.BLZ` | `window.PT`（页面内全部引用同步） |
| 本地存储命名空间 | `blz420.*`、`ble420_tab` | `pt420.*`、`pt420_tab`；**读取时自动兜底旧键**，写入走新键（旧课表 / 自定义节日 / 校准记录 / 上次设备 / 上次场景不丢） |
| 扫描过滤 | `namePrefix: 'WZBZ_'` | `namePrefix: 'PICKTIME_'`（勾「全部」仍可扫其它设备） |
| MAC 改名预览 | `WZBZ_` + 地址后 3 字节 | `PICKTIME_` + 地址后 3 字节（例 `PICKTIME_070208`） |
| 内置镜像按钮 | `读取 WZBZ.bin` | `读取 picktime 镜像`（读 `firmware/picktime-42-v1.1.0.bin`） |
| 内置镜像路径 | `../Firmware/WZBZ.bin` | `firmware/picktime-42-v1.1.0.bin`（相对控制台同目录） |
| 广告 / 统计 | AdSense（`ca-pub-5414095334113187`）+ 百度统计 `7331184a…` | **删除 AdSense**；百度统计换为 picktime 站点 `81dde4c2d5ad6f29bb5b2018fbd5cffc` |
| 全部提示 / 日志 / 注释 | 含 `WZBZ_` 的文案 | 同步为 `PICKTIME_` / picktime，产物中已无 `WZBZ` / `BLOZI` |

### 重新构建控制台

```bash
cd build
python build_console.py
```

脚本逐条校验替换命中次数，并在结束时做残留扫描（`WZBZ`、`BLOZI`、旧百度 ID、AdSense、`wzfmw42`、`tlsr8359.html`、旧 tab 键只允许出现在兜底读取处）。换行统一保持 CRLF。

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
3. 设备若已在系统蓝牙 / 浏览器里配过旧 `WZBZ_` 名称，建议先在系统设置里「忘记设备」或直接勾「全部」重扫。

### 刷入 picktime 固件（二选一）

- **BLE OTA（推荐，无需接线）**：连接设备 → 「固件升级」页 → 点「读取 picktime 镜像」（或手动选择 `firmware/picktime-42-v1.1.0.bin`）→ 确认信息框显示 **141390 B / CRC32 0x8760A573** → 开始传输并校验 → 回读通过后执行 APPLY（写入 0x0000 并重启）。
- **SWS 串口烧录（救砖 / 首刷）**：连接 USB 串口 → 「串口烧录」页 → 「读取 picktime 镜像」→ 确认 141390 B / CRC32 0x8760A573 → 按页面步骤激活 SWS 并写入 `0x000000`（35 个扇区）。

> **刷前建议**：保留原版 `WZBZ_v1.1.0.bin` 备份；若新镜像出现异常，可用 SWS 从 `0x000000` 写回原版镜像恢复（原版仍在 `WZBZ-4.2寸-…固件/` 目录与 `build/reference/` 中）。本次构建只做了字节级校验与语法检查，**尚未在真机上烧录实测**，首次烧录请优先走 BLE OTA 或先备份。

### 刷后确认

- 广播名：`PICKTIME_xxxxxx`（不再是 `WZBZ_xxxxxx`）。
- 0xFE 回读：版本仍为 **v1.1.0 / ABI 18**（固件版本号未改，功能与协议同原版）。
- 设备信息页：构建日期显示 `Dec 24 2026`。
- OTA / 断电重启后先对时，再走时采样 / 校准。

---

## 四、说明与注意

- **版本号为什么仍是 v1.1.0**：二进制里版本号是数值常量，本次只做品牌化，未动版本 / ABI 数值；用广播名前缀与构建日期区分品牌构建。文件命名用 `picktime-42-v1.1.0.bin`，构建批次记作 `pt-1`。
- **广播名长度**：`PICKTIME_`（9）+ 6 位十六进制 = 15 字符（+ NUL 16 B），符合 BLE 广播 31 B 限制。
- **改其它品牌前缀**：同时修改 `build/build_firmware.py` 的 `NEW_FMT`/`NEW_AD`（并同步长度断言与 manifest）、`build/build_console.py` 里的 `PICKTIME_` 常量，再各跑一次构建脚本；若新前缀长度变化，脚本里的地址 / 长度校验会提示，需要一起调整。
- **旧数据**：控制台自动继承旧 `blz420.*` 本地键（只读兜底）；首次写入后迁移到 `pt420.*`。
- **统计**：控制台与介绍页都已移除 AdSense，百度统计使用 picktime 站点 ID `81dde4c2d5ad6f29bb5b2018fbd5cffc`。

---

## 五、发布 / 同步（与 2.13 独立）

本仓库独立部署：GitHub 仓库 `guqiqi2008/picktime-42`（main 分支，根 = 站点根）→ Cloudflare Pages 项目 `picktime-42` 自动构建（Production branch `main`，Build output directory 留空）→ 自定义域名 `pt42.picktime.cc.cd`（DNS：`pt42` CNAME → `picktime-42.pages.dev`，Cloudflare 代理开启）。GitHub Pages 可作备用（在仓库 Settings → Pages 选 `main` / `/ (root)` 开启，即 `https://guqiqi2008.github.io/picktime-42/`；自动化 token 缺 Pages 写权限，未代开）。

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