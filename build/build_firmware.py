#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""picktime 4.2 固件品牌化构建脚本

以原始 WZBZ v1.1.0 镜像（只读参考）为输入，在不改变协议 / 功能 / ABI 的前提下
做二进制层品牌化，输出 picktime 镜像。

做的修改（全部可校验）：
  1. 广播名格式串  WZBZ_%02X%02X%02X  ->  PICKTIME_%02X%02X%02X
     - 原串槽位只有 20 B（17 字符 + NUL + 2 个对齐 0），新串需要 22 B，
       因此把新串迁移到原尾部 CRC 的位置（0x22834，4 字节对齐），
       并改写代码里唯一一处 32 位小端指针（位于 0xC994）。
  2. 两处静态广播数据模板 "WZBZ_000000" -> "PICKTIME_00"（11 字节同长，
     外层 AD 结构 0x0C 0x09 长度字段保持不变）。
  3. 构建日期串 "Dec 15 2026" -> 新的日期串（11 字节同长，默认 "Dec 24 2026"）。
  4. 按 TLNK（文件内小端存为 KNLT）头部约定更新长度字段（偏移 0x18 = 文件长度 - 4），
     并重算尾部大端 CRC32（覆盖除末尾 4 字节外的全部内容）。

用法：
  python build_firmware.py
  python build_firmware.py --date "Dec 24 2026" --out ../firmware/picktime-42-v1.1.0.bin
"""

import argparse
import hashlib
import json
import struct
import sys
import zlib
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_IN = HERE / "reference" / "WZBZ_v1.1.0.bin"
DEFAULT_OUT = HERE.parent / "firmware" / "picktime-42-v1.1.0.bin"
MANIFEST_OUT = HERE.parent / "firmware" / "manifest.json"

# ---- 输入基线（原版 WZBZ v1.1.0）----
ORIG_MD5 = "7337b55e480e57dcaf4cd81797682e64"
ORIG_WHOLE_CRC32 = 0x8A60A77B  # 对整文件（含尾部 CRC 字段）做 zlib.crc32，与页面显示一致
ORIG_LEN = 0x22838

# ---- TLNK / KNLT 头部约定 ----
KNLT_OFF = 0x08
KNLT_MAGIC = b"KNLT"          # 文件内实际字节（TLNK 的小端写法）
LEN_FIELD_OFF = 0x18          # u32 LE = 文件长度 - 4
CRC_TAIL_LEN = 4              # 文件末尾 4 字节：大端 CRC32（覆盖前面全部内容）

# ---- 原始串 / 指针位置（脚本会逐项校验，防止误配其它镜像）----
OLD_FMT = b"WZBZ_%02X%02X%02X\x00"
NEW_FMT = b"PICKTIME_%02X%02X%02X\x00"
OLD_FMT_OFF = 0x197BC
FMT_PTR_OFF = 0xC994
OLD_AD = b"WZBZ_000000"
NEW_AD = b"PICKTIME_00"       # 与原名同为 11 字节，0x0C 0x09 的 AD 长度不变
OLD_DATE = b"Dec 15 2026"
DATE_OFF = 0x19800

# ---- 设备端限制 ----
OTA_MAX_IMAGE = 0x30000       # 与固件 OTA_MAX_IMAGE / 控制台一致
SWS_FLASH_LIMIT = 0x40000     # 运行镜像区上限 0x00000..0x3FFFF
SECTOR = 0x1000


def die(msg: str) -> None:
    print("[FAIL] " + msg, file=sys.stderr)
    raise SystemExit(1)


def crc32_be(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def find_all(hay: bytes, needle: bytes):
    out, i = [], 0
    while True:
        i = hay.find(needle, i)
        if i < 0:
            return out
        out.append(i)
        i += 1


def check_original(d: bytes) -> None:
    if len(d) != ORIG_LEN:
        die(f"输入大小 {len(d)} 与基线 {ORIG_LEN} 不符，可能不是 WZBZ v1.1.0")
    if hashlib.md5(d).hexdigest() != ORIG_MD5:
        die("输入 MD5 与基线不符，可能不是 WZBZ v1.1.0")
    if d[KNLT_OFF:KNLT_OFF + 4] != KNLT_MAGIC:
        die("0x08 处不是 KNLT 启动头")
    if struct.unpack_from("<I", d, LEN_FIELD_OFF)[0] != len(d) - 4:
        die("头部长度字段（0x18）不等于 文件长度-4")
    if struct.unpack(">I", d[-4:])[0] != crc32_be(d[:-4]):
        die("原始镜像尾部 CRC32 与内容不符")
    if crc32_be(d) != ORIG_WHOLE_CRC32:
        die("原始镜像整文件 CRC32 与基线不符")
    if find_all(d, OLD_FMT) != [OLD_FMT_OFF]:
        die("广播名格式串位置 / 数量与预期不符")
    if find_all(d, struct.pack("<I", OLD_FMT_OFF)) != [FMT_PTR_OFF]:
        die("格式串指针引用位置 / 数量与预期不符")
    if find_all(d, OLD_AD) != [0x590E, 0x591E]:
        die("静态广播模板位置 / 数量与预期不符")
    if find_all(d, OLD_DATE) != [DATE_OFF]:
        die("构建日期串位置 / 数量与预期不符")


def build(d: bytes, new_date: bytes) -> tuple:
    if len(new_date) != len(OLD_DATE):
        die(f"新日期串必须为 {len(OLD_DATE)} 字节，当前 {len(new_date)} 字节")
    if len(NEW_FMT) != 22 or len(NEW_AD) != len(OLD_AD):
        die("新字符串长度常量有误")

    work = bytearray(d)

    # 1) 静态广播模板（两处，同长替换）
    for off in find_all(d, OLD_AD):
        work[off:off + len(OLD_AD)] = NEW_AD

    # 2) 构建日期（同长替换）
    work[DATE_OFF:DATE_OFF + len(OLD_DATE)] = new_date

    # 3) 迁移广播名格式串到尾部 CRC 原位置，并改写指针
    #    原槽位（20 B）不再被引用，清零避免残留旧品牌串
    work[OLD_FMT_OFF:OLD_FMT_OFF + len(OLD_FMT)] = b"\x00" * len(OLD_FMT)
    new_str_addr = len(d) - CRC_TAIL_LEN          # 0x22834，4 字节对齐
    if new_str_addr % 4 != 0:
        die("新串地址未 4 字节对齐")
    if len(NEW_FMT) > SECTOR - (new_str_addr % SECTOR):
        die("新串超出当前扇区尾部")
    struct.pack_into("<I", work, FMT_PTR_OFF, new_str_addr)

    # 4) 组装新镜像：原内容去尾 CRC + 新串，更新头部长度，重算尾部 CRC
    payload = bytes(work[:-CRC_TAIL_LEN]) + NEW_FMT
    new_len = len(payload) + CRC_TAIL_LEN
    pay = bytearray(payload)
    struct.pack_into("<I", pay, LEN_FIELD_OFF, new_len - CRC_TAIL_LEN)
    tail = struct.pack(">I", crc32_be(bytes(pay)))
    return bytes(pay) + tail, new_str_addr


def verify(new: bytes, orig: bytes, new_date: bytes, new_str_addr: int) -> None:
    n = len(new)
    if n != ORIG_LEN + len(NEW_FMT):
        die(f"新镜像大小 {n} 与预期 {ORIG_LEN + len(NEW_FMT)} 不符")
    if n > OTA_MAX_IMAGE:
        die(f"新镜像 {n} 字节超过 OTA 上限 {OTA_MAX_IMAGE}")
    if n > SWS_FLASH_LIMIT:
        die("新镜像超过 SWS 运行区上限 0x40000")
    if (n + SECTOR - 1) // SECTOR != (ORIG_LEN + SECTOR - 1) // SECTOR:
        die("新镜像跨越了额外的 4 KB 扇区")
    if new[KNLT_OFF:KNLT_OFF + 4] != KNLT_MAGIC:
        die("新镜像 KNLT 头损坏")
    if struct.unpack_from("<I", new, LEN_FIELD_OFF)[0] != n - 4:
        die("新镜像头部长度字段不等于 文件长度-4")
    if struct.unpack(">I", new[-4:])[0] != crc32_be(new[:-4]):
        die("新镜像尾部 CRC32 校验失败")
    if b"WZBZ" in new:
        die("新镜像中仍残留 WZBZ 字符串")
    if new[new_str_addr:new_str_addr + len(NEW_FMT)] != NEW_FMT:
        die("新串未落在预期地址")
    if struct.unpack_from("<I", new, FMT_PTR_OFF)[0] != new_str_addr:
        die("格式串指针未指向新串")
    if new.count(NEW_AD) != 2:
        die("静态广播模板替换数量不对")
    if new.count(NEW_FMT) != 1:
        die("广播名格式串数量不对")
    if new[DATE_OFF:DATE_OFF + len(OLD_DATE)] != new_date:
        die("构建日期未写入")
    if new[:LEN_FIELD_OFF] != orig[:LEN_FIELD_OFF] or new[LEN_FIELD_OFF + 4:0x100] != orig[LEN_FIELD_OFF + 4:0x100]:
        die("镜像前段 0x000..0x0FF（启动头 / 中断向量，除长度字段外）被意外改动")


def main():
    ap = argparse.ArgumentParser(description="picktime 4.2 固件品牌化构建")
    ap.add_argument("--in", dest="src", default=str(DEFAULT_IN), help="原始 WZBZ_v1.1.0.bin")
    ap.add_argument("--out", dest="dst", default=str(DEFAULT_OUT), help="输出镜像路径")
    ap.add_argument("--date", default="Dec 24 2026", help='构建日期串，11 字节，如 "Dec 24 2026"')
    ap.add_argument("--no-manifest", action="store_true", help="不写 manifest.json")
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    if not src.is_file():
        die(f"找不到输入文件：{src}")
    d = src.read_bytes()
    check_original(d)

    new_date = args.date.encode("ascii", "strict")
    new, new_str_addr = build(d, new_date)
    verify(new, d, new_date, new_str_addr)

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(new)

    whole_crc = crc32_be(new)
    sha = hashlib.sha256(new).hexdigest()
    info = {
        "name": dst.name,
        "brand": "picktime",
        "base": "WZBZ v1.1.0 (ABI 18)",
        "version": "1.1.0",
        "abi": 18,
        "size": len(new),
        "size_hex": f"0x{len(new):X}",
        "sectors": (len(new) + SECTOR - 1) // SECTOR,
        "crc32_whole": f"0x{whole_crc:08X}",
        "crc32_tail": f"0x{struct.unpack('>I', new[-4:])[0]:08X}",
        "sha256": sha,
        "build_date": new_date.decode("ascii"),
        "broadcast_format": NEW_FMT[:-1].decode("ascii"),
        "broadcast_example": "PICKTIME_070208",
        "patches": [
            {"what": "broadcast name format string", "at": f"0x{new_str_addr:X}", "from": OLD_FMT[:-1].decode(), "to": NEW_FMT[:-1].decode()},
            {"what": "format string pointer", "at": f"0x{FMT_PTR_OFF:X}", "from": f"0x{OLD_FMT_OFF:X}", "to": f"0x{new_str_addr:X}"},
            {"what": "old format string slot zeroed", "at": f"0x{OLD_FMT_OFF:X}", "from": OLD_FMT[:-1].decode(), "to": "(zeros)"},
            {"what": "static AD name template x2", "at": "0x590E/0x591E", "from": OLD_AD.decode(), "to": NEW_AD.decode()},
            {"what": "build date string", "at": f"0x{DATE_OFF:X}", "from": OLD_DATE.decode(), "to": new_date.decode()},
        ],
    }
    print("[OK] 已生成 picktime 镜像")
    print(f"  输出      : {dst}")
    print(f"  大小      : {len(new)} 字节 ({info['size_hex']})，{info['sectors']} 个 4 KB 扇区（与原版相同）")
    print(f"  整文件CRC : 0x{whole_crc:08X}")
    print(f"  尾部CRC   : 0x{struct.unpack('>I', new[-4:])[0]:08X}（大端，覆盖前 {len(new)-4} 字节）")
    print(f"  SHA-256   : {sha}")
    print(f"  广播名    : {NEW_FMT[:-1].decode()}  例：PICKTIME_070208")
    print(f"  构建日期  : {new_date.decode()}")
    for p in info["patches"]:
        print(f"  - {p['what']}: {p['from']} -> {p['to']} @ {p['at']}")

    if not args.no_manifest:
        MANIFEST_OUT.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  manifest  : {MANIFEST_OUT}")


if __name__ == "__main__":
    main()