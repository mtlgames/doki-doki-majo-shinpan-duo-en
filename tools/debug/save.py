"""Save editor & checksum verifier for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ).

Edits a game-written DeSmuME .dsv (or raw 64 KiB .sav) file, updates Config,
System unlocks, and Save Slot 0..5 fields, and fixes all 32-bit byte-sum
checksums (0x02086C78). Layout documented in tools/debug/save_layout.md.

Examples:
    python -X utf8 tools/debug/save.py work/saves/base.dsv --verify
    python -X utf8 tools/debug/save.py work/saves/base.dsv -o work/saves/case_ch4.dsv \
        --slot 0 --chapter 3 --day 2 --time 1 --items 1,2,3,4,5,6,7,8 --unlock-all
"""
import argparse
import os
import struct
import sys

RAW_SIZE = 0x10000
MAGIC = b"-DOKI-MAJO-2"

SECTIONS = {
    "cfg": (0x000C, 0x0010),
    "sys": (0x003C, 0x0274),
}
SLOT_BASE = 0x0534
SLOT_STRIDE = 0x2608
SLOT_BANK_SIZE = 0x12FC
SLOT_COUNT = 6


def checksum(data: bytes) -> int:
    return sum(data) & 0xFFFFFFFF


def slot_offset(slot: int) -> int:
    if not (0 <= slot < SLOT_COUNT):
        raise ValueError(f"slot must be 0..{SLOT_COUNT - 1}, got {slot}")
    return SLOT_BASE + slot * SLOT_STRIDE


def read_section(buf: bytearray, base: int, bank_size: int):
    valid, vchk = struct.unpack_from("<II", buf, base)
    bank, bchk = struct.unpack_from("<II", buf, base + 8)
    bank_idx = bank if bank in (0, 1) else 0
    boff = base + 16 + bank_idx * bank_size
    payload = bytearray(buf[boff : boff + bank_size - 8])
    pvalid, pchk = struct.unpack_from("<II", buf, boff + bank_size - 8)
    return {
        "valid": valid,
        "vchk_ok": vchk == checksum(buf[base : base + 4]),
        "bank": bank,
        "bchk_ok": bchk == checksum(buf[base + 8 : base + 12]),
        "payload_valid": pvalid,
        "pchk_ok": pchk == checksum(buf[boff : boff + bank_size - 4]),
        "payload": payload,
    }


def write_section(buf: bytearray, base: int, bank_size: int, payload: bytes, valid: int = 1, bank: int = 0):
    assert len(payload) == bank_size - 8
    # Valid header
    vbytes = struct.pack("<I", valid)
    struct.pack_into("<4sI", buf, base, vbytes, checksum(vbytes))
    # Bank selector header
    bbytes = struct.pack("<I", bank)
    struct.pack_into("<4sI", buf, base + 8, bbytes, checksum(bbytes))
    # Write both banks identically so fallback recovery also has valid edited data
    for b in (0, 1):
        boff = base + 16 + b * bank_size
        buf[boff : boff + len(payload)] = payload
        struct.pack_into("<I", buf, boff + bank_size - 8, valid)
        c = checksum(buf[boff : boff + bank_size - 4])
        struct.pack_into("<I", buf, boff + bank_size - 4, c)


def verify_buf(buf: bytearray) -> list[str]:
    errs = []
    if len(buf) < RAW_SIZE:
        return [f"file too short: {len(buf)} < {RAW_SIZE}"]
    if bytes(buf[:12]) != MAGIC:
        errs.append(f"bad magic: {bytes(buf[:12])!r} != {MAGIC!r}")
    for name, (off, bsz) in [("CFG", SECTIONS["cfg"]), ("SYS", SECTIONS["sys"])] + [
        (f"SLOT{i}", (slot_offset(i), SLOT_BANK_SIZE)) for i in range(SLOT_COUNT)
    ]:
        info = read_section(buf, off, bsz)
        if not info["vchk_ok"]:
            errs.append(f"{name}: valid header checksum mismatch")
        if not info["bchk_ok"]:
            errs.append(f"{name}: bank header checksum mismatch")
        if info["valid"] and not info["pchk_ok"]:
            errs.append(f"{name}: payload checksum mismatch")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="Input game-written .dsv or raw 64 KiB .sav file")
    ap.add_argument("-o", "--output", help="Output save file path")
    ap.add_argument("--verify", action="store_true", help="Verify headers and checksums and exit")
    ap.add_argument("--slot", type=int, default=0, help="Target save slot 0..5 (default 0)")
    ap.add_argument("--copy-from", type=int, help="Copy base slot payload from this slot (default: same as --slot)")
    ap.add_argument("--chapter", type=int, help="Chapter 0..7 (0=Ch1, 7=Final Ch)")
    ap.add_argument("--day", type=int, help="Day (0-based: 0=Day 1, 1=Day 2, ...)")
    ap.add_argument("--time", type=int, help="Time of day (0=Morning, 1=Afternoon, 2=After School)")
    ap.add_argument("--clear", type=int, choices=[0, 1], help="Clear data flag (0 or 1)")
    ap.add_argument("--boss", type=int, help="Boss ID (0..16)")
    ap.add_argument("--items", help="Comma-separated item IDs to place in inventory (e.g. 1,2,3,4)")
    ap.add_argument("--unlock-all", action="store_true", help="Unlock Extra, Gallery, Survival, Free modes, all CGs/Episodes/Titles")
    a = ap.parse_args(argv)

    raw = bytearray(open(a.input, "rb").read())
    errs = verify_buf(raw)
    if a.verify:
        if errs:
            for e in errs:
                print("FAIL:", e)
            return 1
        print(f"OK: {a.input} ({len(raw)} bytes, magic={MAGIC.decode()}, all checksums valid)")
        return 0
    if errs:
        print("Input save failed verification:", "; ".join(errs), file=sys.stderr)
        return 1
    if not a.output:
        ap.error("-o/--output is required when editing")

    if a.unlock_all:
        sys_off, sys_bsz = SECTIONS["sys"]
        sys_sec = read_section(raw, sys_off, sys_bsz)
        sp = sys_sec["payload"]
        for off in (0x1CC, 0x1CD, 0x1CE, 0x1CF, 0x26A):
            sp[off] = 1
        for i in range(0x1D0, 0x1EE):
            sp[i] = 1
        for i in range(0x1EE, 0x252):
            sp[i] = 1
        for i in range(0x252, 0x26A):
            sp[i] = 1
        write_section(raw, sys_off, sys_bsz, sp, valid=1, bank=0)

    src_slot = a.copy_from if a.copy_from is not None else a.slot
    src_sec = read_section(raw, slot_offset(src_slot), SLOT_BANK_SIZE)
    if src_sec["valid"] == 0:
        print(f"Error: source slot {src_slot} is empty; start from a game-written slot", file=sys.stderr)
        return 1
    p = src_sec["payload"]

    if a.chapter is not None:
        p[0x12DB] = a.chapter & 0xFF
    if a.day is not None:
        p[0x12D9] = a.day & 0xFF
    if a.time is not None:
        p[0x12DA] = a.time & 0xFF
    if a.clear is not None:
        p[0x12DC] = a.clear & 0xFF
    if a.boss is not None:
        p[0x12DF] = a.boss & 0xFF
    if a.items is not None:
        ids = [int(x.strip()) for x in a.items.split(",") if x.strip()]
        for i in range(15):
            p[0x01F4 + i] = ids[i] if i < len(ids) else 0
        p[0x12D8] = min(len(ids), 15)

    write_section(raw, slot_offset(a.slot), SLOT_BANK_SIZE, p, valid=1, bank=0)
    post_errs = verify_buf(raw)
    assert not post_errs, f"internal checksum bug: {post_errs}"

    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    with open(a.output, "wb") as f:
        f.write(raw)
    print(f"Wrote {a.output} (slot {a.slot}, chapter={p[0x12DB]}, day={p[0x12D9]}, time={p[0x12DA]}, items={p[0x12D8]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
