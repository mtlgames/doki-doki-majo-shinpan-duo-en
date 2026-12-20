"""In-game String Viewer CLI for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ).

Displays arbitrary script strings (by global string index or from a TSV) inside
the game's own dialogue box on a single cold boot using tools/debug/viewer.lua,
logs `TEXT <id>` for textcover.py, saves one screenshot per string, and builds
a zoomed dialogue-box contact sheet.

Examples:
    python -X utf8 tools/debug/viewer.py --rom "rom/Doki Doki Majo Shinpan Duo (Japan).nds" \
        --out work/qa/viewer_test --script-file _Data/Script/ScriptCharaData/Chapter00/00/01_0_000.dat --limit 8
    python -X utf8 tools/debug/viewer.py --rom "rom/Doki Doki Majo Shinpan Duo (Japan).nds" \
        --out work/qa/viewer_test --tsv work/qa/my_strings.tsv
"""
import argparse
import glob
import os
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402

import ndspy.rom  # noqa: E402


# Minimal script opcode fixed-size table (all 197 opcodes verified in Phase 1)
FIXED_SIZES = {
    0x00: 1, 0x01: 1, 0x04: 4, 0x05: 0, 0x06: 0, 0x07: 2, 0x08: 2, 0x09: 3, 0x0A: 3, 0x0B: 4,
    0x0C: 4, 0x0D: 5, 0x0E: 5, 0x0F: 6, 0x10: 1, 0x11: 2, 0x12: 3, 0x13: 1, 0x14: 1, 0x15: 1,
    0x16: 1, 0x17: 2, 0x18: 3, 0x19: 3, 0x1A: 5, 0x1B: 5, 0x1C: 1, 0x1D: 1, 0x1F: 0, 0x20: 1,
    0x21: 1, 0x22: 3, 0x23: 0, 0x24: 1, 0x25: 0, 0x26: 2, 0x27: 3, 0x28: 2, 0x29: 3, 0x2A: 3,
    0x2B: 3, 0x2C: 5, 0x2D: 5, 0x2E: 1, 0x2F: 1, 0x30: 1, 0x31: 2, 0x32: 3, 0x33: 0, 0x34: 1,
    0x35: 0, 0x36: 2, 0x37: 2, 0x38: 3, 0x39: 6, 0x3B: 1, 0x3D: 0, 0x3E: 1, 0x3F: 1, 0x40: 2,
    0x41: 2, 0x42: 4, 0x45: 0, 0x46: 1, 0x47: 3, 0x48: 3, 0x49: 5, 0x4A: 0, 0x4B: 0, 0x4C: 2,
    0x4D: 2, 0x4E: 2, 0x4F: 2, 0x50: 2, 0x51: 2, 0x52: 4, 0x53: 4, 0x54: 4, 0x55: 4, 0x56: 0,
    0x57: 0, 0x58: 0, 0x59: 0, 0x5A: 0, 0x5B: 0, 0x5C: 0, 0x5D: 1, 0x5E: 0, 0x5F: 0, 0x60: 8,
    0x61: 2, 0x62: 3, 0x63: 1, 0x64: 1, 0x65: 9, 0x66: 1, 0x67: 3, 0x68: 2, 0x69: 4, 0x6A: 3,
    0x6B: 0, 0x6C: 1, 0x6D: 2, 0x6E: 2, 0x6F: 1, 0x70: 6, 0x71: 1, 0x72: 0, 0x73: 2, 0x74: 2,
    0x75: 2, 0x76: 3, 0x77: 2, 0x78: 5, 0x79: 1, 0x7A: 1, 0x7D: 1, 0x7E: 2, 0x7F: 0, 0x80: 2,
    0x81: 5, 0x82: 0, 0x83: 0, 0x84: 1, 0x85: 1, 0x86: 0, 0x87: 4, 0x88: 2, 0x89: 3, 0x8B: 2,
    0x8E: 1, 0x8F: 5, 0x90: 5, 0x91: 5, 0x92: 5, 0x93: 11, 0x94: 11, 0x95: 2, 0x96: 2, 0x97: 1,
    0x98: 0, 0x99: 1, 0x9A: 2, 0x9B: 2, 0x9C: 2, 0x9D: 2, 0x9E: 2, 0x9F: 1, 0xA0: 2, 0xA1: 2,
    0xA3: 1, 0xA4: 1, 0xA6: 2, 0xA7: 3, 0xA8: 3, 0xA9: 3, 0xAA: 2, 0xAB: 2, 0xAC: 1, 0xAD: 0,
    0xAE: 1, 0xAF: 0, 0xB0: 0, 0xB1: 0, 0xB2: 0, 0xB3: 1, 0xB4: 2, 0xB5: 2, 0xB6: 4, 0xB7: 6,
    0xB8: 2, 0xB9: 4, 0xBA: 3, 0xBB: 5, 0xBC: 5, 0xBD: 5, 0xBE: 5, 0xBF: 5, 0xC0: 2, 0xC1: 2,
    0xC2: 2, 0xC3: 1, 0xC4: 5,
}


def _skip_if(buf: bytes, pos: int) -> int:
    n = buf[pos]
    pos += 1
    if n > 1:
        pos += n - 1
    for _ in range(n):
        kind = buf[pos]
        pos += 1
        pos = _skip_if(buf, pos) if kind == 0 else pos + 7
    return pos


def extract_script_msgs(data: bytes, prefix: str):
    """Extract (id, chara_id, raw_bytes) for every CScriptMsg/CScriptSubMsg in a single script."""
    cnt = struct.unpack_from("<H", data, 0)[0]
    pos = 2
    out = []
    msg_idx = 0
    for _ in range(cnt):
        op = data[pos]
        pos += 1
        if op in (0x03, 0x1E):
            chara_id = data[pos]
            pos += 2  # chara_id, face_id
            has_name = data[pos]
            pos += 1
            if has_name:
                nlen = data[pos]
                pos += 1 + nlen
            mlen = data[pos]
            pos += 1
            raw = data[pos : pos + mlen]
            pos += mlen
            out.append((f"{prefix}_{msg_idx:04d}", chara_id, raw))
            msg_idx += 1
        elif op == 0x3A:
            c = data[pos]
            pos += 1 + c
            for _ in range(c):
                clen = data[pos]
                pos += 1 + clen
        elif op == 0x02:
            pos = _skip_if(data, pos + 3)
        elif op in (0x3C, 0x8D, 0xA2):
            pos += 1 + data[pos]
        elif op == 0x8A:
            pos += 2
            pos += 1 + data[pos] * 7
        elif op == 0x8C:
            pos += 3
            pos += 1 + data[pos] * 4
        else:
            pos += FIXED_SIZES[op]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", required=True, help="Path to NDS ROM")
    ap.add_argument("--out", required=True, help="Output directory for shots, sheet, and log")
    ap.add_argument("--script-file", action="append", help="NitroFS script path to extract messages from (repeatable)")
    ap.add_argument("--ids", help="Comma-separated indices (or lo..hi) within extracted messages")
    ap.add_argument("--limit", type=int, help="Max messages to view")
    ap.add_argument("--tsv", help="Pre-built viewer TSV (id<TAB>chara_id<TAB>hex_bytes)")
    ap.add_argument("--settle", type=int, default=4, help="Frames to wait per string before shooting (default 4)")
    ap.add_argument("--no-sheet", action="store_true", help="Skip building the dialogue-box contact sheet")
    a = ap.parse_args(argv)

    os.makedirs(a.out, exist_ok=True)
    list_path = os.path.join(a.out, "view_list.tsv")
    expected_ids = []

    if a.tsv:
        with open(a.tsv, encoding="utf-8") as f:
            lines = [ln.rstrip("\r\n") for ln in f if ln.strip() and not ln.startswith("#")]
        with open(list_path, "w", encoding="utf-8", newline="\n") as f:
            for ln in lines:
                expected_ids.append(ln.split("\t")[0])
                f.write(ln + "\n")
    else:
        scripts = a.script_file or ["_Data/Script/ScriptCharaData/Chapter00/00/01_0_000.dat"]
        rom = ndspy.rom.NintendoDSRom.fromFile(a.rom)
        rows = []
        for spath in scripts:
            fid = rom.filenames.idOf(spath)
            if fid is None:
                sys.exit(f"viewer.py: NitroFS file not found: {spath}")
            tag = os.path.splitext(os.path.basename(spath))[0]
            rows.extend(extract_script_msgs(bytes(rom.files[fid]), tag))
        if a.ids:
            picks = []
            for part in a.ids.split(","):
                part = part.strip()
                if ".." in part:
                    lo, hi = map(int, part.split(".."))
                    picks.extend(range(lo, hi + 1))
                else:
                    picks.append(int(part))
            rows = [rows[i] for i in picks if 0 <= i < len(rows)]
        if a.limit:
            rows = rows[: a.limit]
        if not rows:
            sys.exit("viewer.py: no strings selected")
        with open(list_path, "w", encoding="utf-8", newline="\n") as f:
            for sid, cid, raw in rows:
                expected_ids.append(sid)
                f.write(f"{sid}\t{cid}\t{raw.hex()}\n")

    frames = 1000 + len(expected_ids) * (a.settle + 2)
    emu_py = os.path.join(SCRIPTS, "emu.py")
    viewer_lua = os.path.join(ROOT, "tools", "debug", "viewer.lua")
    cmd = [
        sys.executable, "-X", "utf8", emu_py, a.rom,
        "--out", a.out,
        "--script", viewer_lua,
        "--var", f"VIEW_LIST={os.path.abspath(list_path)!r}",
        "--var", f"VIEW_SETTLE={a.settle}",
        "--frames", str(frames),
        "--smoke",
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        return r.returncode

    log_path = os.path.join(a.out, "log.txt")
    logged = []
    with open(log_path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("TEXT "):
                logged.append(ln.split()[1])

    missing = [x for x in expected_ids if x not in set(logged)]
    if missing:
        print(f"viewer.py: FAIL missing {len(missing)}/{len(expected_ids)} TEXT ids: {missing[:5]}")
        return 1

    shots = sorted(glob.glob(os.path.join(a.out, "v*.png")))
    if len(shots) != len(expected_ids):
        print(f"viewer.py: FAIL expected {len(expected_ids)} shots, got {len(shots)}")
        return 1

    # Verify dialogue box actually rendered distinct frames when multiple unique strings were viewed
    if len(shots) >= 2:
        from PIL import Image
        crops = []
        for s in shots[: min(8, len(shots))]:
            im = Image.open(s).crop((8, 326, 248, 378)).convert("RGB")
            crops.append(im.tobytes())
        if len(set(crops)) < 2:
            print("viewer.py: FAIL dialogue box pixels did not change across strings (text did not redraw)")
            return 1

    if not a.no_sheet and shots:
        sheet_py = os.path.join(SCRIPTS, "sheet.py")
        sheet_out = os.path.join(a.out, "sheet_boxes.png")
        sr = subprocess.run(
            [sys.executable, "-X", "utf8", sheet_py, *shots, "--crop", "0,304,256,80", "--zoom", "2", "--cols", "2", "--out", sheet_out],
            cwd=ROOT,
        )
        if sr.returncode != 0:
            return sr.returncode

    print(f"viewer.py: OK {len(logged)}/{len(expected_ids)} strings shown in {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
