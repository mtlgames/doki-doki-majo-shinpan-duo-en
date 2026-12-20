"""Text-source parsers and coverage helpers for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ).

All text lives in:
  * _Data/Script/ plain scripts and PackScript containers (opcodes 0x03/0x1E messages,
    0x3A choice options, plus optional custom speaker names inside message opcodes);
  * eight families of _Data/**/*.dat text tables;
  * 87 Shift-JIS strings referenced from p = 0x02108000..0x02122780 in arm9.bin .rodata.

The parsers only walk bytes and return TextSpan records (file, offset, raw bytes,
kind, box group, metadata); they never edit or decode text. Strict consumption is
asserted so the extractor and the coverage test share one definition of the format.
"""
from dataclasses import dataclass, field
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
ROM_PATH = ROOT / "rom" / "Doki Doki Majo Shinpan Duo (Japan).nds"

ARM9_BASE = 0x02000000
RODATA_START = 0x108000
RODATA_END = 0x122780

# Fixed payload sizes for the 183 fixed-size script opcodes (verified in Phase 1,
# work/re/opcodes_full.tsv; viewer.py carried the same table).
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
VARIABLE_OPS = {0x02, 0x03, 0x1E, 0x3A, 0x3C, 0x8A, 0x8C, 0x8D, 0xA2}
UNUSED_OPS = {0x43, 0x44, 0x7B, 0x7C, 0xA5}
assert len(FIXED_SIZES) == 183
assert set(FIXED_SIZES) | VARIABLE_OPS | UNUSED_OPS == set(range(0xC5))

# The 8 files under Chapter01/03_05 are legacy Doki Majo 1 scripts (no custom-name
# byte in 0x03, 0 ARM9 references); kept untouched and outside extraction (docs/re/text.md).
LEGACY_UNUSED = tuple(f"_Data/Script/ScriptSceneData/Chapter01/03_05/00_{n:03d}.dat" for n in range(6, 14))
LEGACY_UNUSED_SET = set(LEGACY_UNUSED)

# The 12 unused ASR development test files (0 ARM9 references; docs/re/text.md).
UNUSED_ASR = (
    "_Data/ASRData/DicData/CheckASRWord00.dat",
    "_Data/ASRData/DicData/test.dat",
    "_Data/ASRData/WordData/WordData00/ASRWordData00.dat",
    "_Data/ASRData/WordData/WordData00/ASRWordData01.dat",
    "_Data/ASRData/WordData/WordData00/ASRWordData02.dat",
    "_Data/ASRData/WordData/WordData00/WordData00.dat",
    "_Data/ASRData/WordData/WordData01/ASRWordData00.dat",
    "_Data/ASRData/WordData/WordData01/ASRWordData01.dat",
    "_Data/ASRData/WordData/WordData01/WordData01.dat",
    "_Data/ASRData/WordData/WordData02/ASRWordData00.dat",
    "_Data/ASRData/WordData/WordData02/ASRWordData01.dat",
    "_Data/ASRData/WordData/WordData02/WordData02.dat",
)
UNUSED_ASR_SET = set(UNUSED_ASR)


@dataclass
class TextSpan:
    file: str
    offset: int
    raw: bytes
    kind: str
    box: str
    table: str  # "jp" (script codec) or "jp_text" (table/ARM9 codec)
    meta: dict = field(default_factory=dict)


def _need(data, pos, n, limit, what):
    if pos < 0 or pos + n > limit:
        raise ValueError(f"{what}: truncated at {pos:#x} (need {n}, limit {limit:#x})")
    return data[pos:pos + n]


def _skip_if(data, pos, limit, what):
    n = _need(data, pos, 1, limit, what)[0]
    pos += 1
    if n > 1:
        _need(data, pos, n - 1, limit, what)
        pos += n - 1
    for _ in range(n):
        kind = _need(data, pos, 1, limit, what)[0]
        pos += 1
        if kind == 0:
            pos = _skip_if(data, pos, limit, what)
        else:
            _need(data, pos, 7, limit, what)
            pos += 7
    return pos


def walk_script(data, pos, limit, file, spans, sub_index=None):
    """Walk one script (u16 op_count + opcodes) inside data[pos:limit]; append TextSpans."""
    what = file if sub_index is None else f"{file}#{sub_index}"
    start = pos
    count = struct.unpack_from("<H", _need(data, pos, 2, limit, what), 0)[0]
    pos += 2
    for _ in range(count):
        op_pos = pos
        op = _need(data, pos, 1, limit, what)[0]
        pos += 1
        if op in (0x03, 0x1E):
            hdr = _need(data, pos, 3, limit, what)
            chara, face_raw, has_name = hdr
            if has_name not in (0, 1):
                raise ValueError(f"{what}: bad has_custom_name {has_name} at {op_pos:#x}")
            pos += 3
            face = face_raw - 256 if face_raw >= 128 else face_raw
            custom_raw = None
            if has_name:
                nlen = _need(data, pos, 1, limit, what)[0]
                pos += 1
                noff = pos
                custom_raw = _need(data, pos, nlen, limit, what)
                pos += nlen
                spans.append(TextSpan(
                    file, noff, custom_raw, "name", "script_name", "jp",
                    {"op": op, "op_pos": op_pos, "chara_id": chara, "face": face,
                     "has_name": True, "sub_index": sub_index},
                ))
            mlen = _need(data, pos, 1, limit, what)[0]
            pos += 1
            moff = pos
            raw = _need(data, pos, mlen, limit, what)
            pos += mlen
            spans.append(TextSpan(
                file, moff, raw, "msg", "script_msg", "jp",
                {"op": op, "op_pos": op_pos, "chara_id": chara, "face": face,
                 "has_name": bool(has_name), "custom_raw": custom_raw, "sub_index": sub_index},
            ))
        elif op == 0x3A:
            c = _need(data, pos, 1, limit, what)[0]
            pos += 1
            labels = _need(data, pos, c, limit, what)
            pos += c
            for i in range(c):
                slen = _need(data, pos, 1, limit, what)[0]
                pos += 1
                soff = pos
                raw = _need(data, pos, slen, limit, what)
                pos += slen
                spans.append(TextSpan(
                    file, soff, raw, f"opt{i}", "script_choice", "jp",
                    {"op": op, "op_pos": op_pos, "choice_op": op_pos, "choice_index": i,
                     "choice_count": c, "label_id": labels[i], "sub_index": sub_index},
                ))
        elif op == 0x02:
            pos = _skip_if(data, pos + 3, limit, what)
        elif op in (0x3C, 0x8D, 0xA2):
            n = _need(data, pos, 1, limit, what)[0]
            pos += 1 + n
            if pos > limit:
                raise ValueError(f"{what}: variable op {op:#x} overruns at {op_pos:#x}")
        elif op == 0x8A:
            _need(data, pos, 2, limit, what)
            pos += 2
            n = _need(data, pos, 1, limit, what)[0]
            pos += 1 + n * 7
        elif op == 0x8C:
            _need(data, pos, 3, limit, what)
            pos += 3
            n = _need(data, pos, 1, limit, what)[0]
            pos += 1 + n * 4
        elif op in FIXED_SIZES:
            _need(data, pos, FIXED_SIZES[op], limit, what)
            pos += FIXED_SIZES[op]
        else:
            raise ValueError(f"{what}: unused/invalid opcode {op:#x} at {op_pos:#x}")
        if pos > limit:
            raise ValueError(f"{what}: opcode {op:#x} at {op_pos:#x} overruns limit")
    return pos


def parse_script_file(path, data):
    """Parse a plain script or a PackScript container. Returns (spans, info); strict EOF/padding checks."""
    if path in LEGACY_UNUSED_SET:
        raise ValueError(f"{path}: legacy unused script must not be parsed")
    spans = []
    if path.startswith("_Data/Script/Examen/") or path.startswith("_Data/Script/Trial/"):
        n = struct.unpack_from("<H", _need(data, 0, 2, len(data), path), 0)[0]
        pos = 2
        for k in range(n):
            byte_size, script_id = struct.unpack_from("<HH", _need(data, pos, 4, len(data), path), 0)
            pos += 4
            if pos + byte_size > len(data):
                raise ValueError(f"{path}: sub {k} overruns file")
            end = walk_script(data, pos, pos + byte_size, path, spans, sub_index=k)
            tail = data[end:pos + byte_size]
            if any(tail):
                raise ValueError(f"{path}: nonzero sub padding {len(tail)} bytes at {end:#x}")
            pos += byte_size
        tail = data[pos:]
        if any(tail):
            raise ValueError(f"{path}: nonzero pack tail {len(tail)} bytes at {pos:#x}")
        return spans, {"scripts": n, "packs": 1, "subs": n, "zero_tail": len(tail)}
    end = walk_script(data, 0, len(data), path, spans, sub_index=None)
    tail = data[end:]
    if any(tail):
        raise ValueError(f"{path}: nonzero script tail {len(tail)} bytes at {end:#x}")
    return spans, {"scripts": 1, "packs": 0, "subs": 0, "zero_tail": len(tail)}


# ---- Text tables ----------------------------------------------------------

TABLE_BOXES = {
    "_Data/Talk/CharaName.dat": ("chara_name", "name"),
    "_Data/ExtraMode/SetExtraData.dat": ("extra_title", "title"),
    "_Data/Boss/FreeBattleData/SetData/FreeBattleMember.dat": ("free_battle_member", "member"),
    "_Data/WitchCheck/SetData/ExamenMember.dat": ("examen_member", "member"),
}


def table_kind(path):
    """(box group, kind) for a text table path, else None."""
    if path in TABLE_BOXES:
        return TABLE_BOXES[path]
    if path.startswith("_Data/AdvMove/MenuData/MenuCaption_") and path.endswith(".dat"):
        return "menu_caption", "caption"
    if path.startswith("_Data/ItemData/Data/ItemCaption_") and path.endswith(".dat"):
        return "item_caption", "item"
    if path.startswith("_Data/WitchCheck/ASRWordData/DicData/DicData") and path.endswith(".dat"):
        return "dic_data", "dic"
    if path.startswith("_Data/WitchCheck/ASRWordData/WordData/WordData") and path.endswith(".dat"):
        return "word_data", "disp"
    return None


def parse_table_file(path, data):
    """Parse one text table to exact EOF. Returns (spans, info)."""
    kind_info = table_kind(path)
    if not kind_info:
        raise ValueError(f"{path}: not a known text table")
    box, kind = kind_info
    spans = []
    p = 0
    if path == "_Data/Talk/CharaName.dat":
        n = _need(data, p, 1, len(data), path)[0]
        p += 1
        for i in range(n):
            ln = _need(data, p, 1, len(data), path)[0]
            p += 1
            off = p
            raw = _need(data, p, ln, len(data), path)
            p += ln
            meta = _need(data, p, 6, len(data), path)
            p += 6
            spans.append(TextSpan(path, off, raw, kind, box, "jp_text",
                                  {"index": i, "chara_id": i + 1, "meta": meta.hex()}))
        info = {"entries": n}
    elif path.startswith("_Data/AdvMove/MenuData/MenuCaption_"):
        n = _need(data, p, 1, len(data), path)[0]
        p += 1
        for i in range(n):
            ln = struct.unpack_from("<H", _need(data, p, 2, len(data), path), 0)[0]
            p += 2
            off = p
            raw = _need(data, p, ln, len(data), path)
            p += ln
            spans.append(TextSpan(path, off, raw, kind, box, "jp_text", {"index": i}))
        info = {"entries": n}
    elif path.startswith("_Data/ItemData/Data/ItemCaption_"):
        n = struct.unpack_from("<I", _need(data, p, 4, len(data), path), 0)[0]
        p += 4
        for i in range(n):
            item_id = struct.unpack_from("<I", _need(data, p, 4, len(data), path), 0)[0]
            p += 4
            ln = struct.unpack_from("<I", _need(data, p, 4, len(data), path), 0)[0]
            p += 4
            off = p
            raw = _need(data, p, ln, len(data), path)
            p += ln
            spans.append(TextSpan(path, off, raw, kind, box, "jp_text",
                                  {"index": i, "item_id": item_id}))
        info = {"entries": n}
    elif path == "_Data/ExtraMode/SetExtraData.dat":
        n = _need(data, p, 1, len(data), path)[0]
        p += 1
        for i in range(n):
            ln = _need(data, p, 1, len(data), path)[0]
            p += 1
            off = p
            raw = _need(data, p, ln, len(data), path)
            p += ln
            meta = _need(data, p, 8, len(data), path)
            p += 8
            spans.append(TextSpan(path, off, raw, kind, box, "jp_text",
                                  {"index": i, "meta": meta.hex()}))
        info = {"entries": n}
    elif path in ("_Data/Boss/FreeBattleData/SetData/FreeBattleMember.dat",
                  "_Data/WitchCheck/SetData/ExamenMember.dat") or path.startswith("_Data/WitchCheck/ASRWordData/DicData/"):
        n = _need(data, p, 1, len(data), path)[0]
        p += 1
        for i in range(n):
            ln = _need(data, p, 1, len(data), path)[0]
            p += 1
            off = p
            raw = _need(data, p, ln, len(data), path)
            p += ln
            spans.append(TextSpan(path, off, raw, kind, box, "jp_text", {"index": i}))
        info = {"entries": n}
    elif path.startswith("_Data/WitchCheck/ASRWordData/WordData/"):
        n = _need(data, p, 1, len(data), path)[0]
        p += 1
        reading_bytes = 0
        for i in range(n):
            dl = _need(data, p, 1, len(data), path)[0]
            p += 1
            off = p
            raw = _need(data, p, dl, len(data), path)
            p += dl
            cat, flag, nread = _need(data, p, 3, len(data), path)
            p += 3
            readings = []
            for _ in range(nread):
                rl = _need(data, p, 1, len(data), path)[0]
                p += 1
                r = _need(data, p, rl, len(data), path)
                p += rl
                readings.append(r)
                reading_bytes += rl
            nscr = _need(data, p, 1, len(data), path)[0]
            p += 1
            screens = _need(data, p, 2 * nscr, len(data), path)
            p += 2 * nscr
            spans.append(TextSpan(path, off, raw, kind, box, "jp_text",
                                  {"index": i, "cat": cat, "flag": flag, "readings": readings,
                                   "nscr": nscr, "screens": screens.hex()}))
        info = {"entries": n, "reading_bytes": reading_bytes}
    else:
        raise ValueError(f"{path}: unknown table layout")
    if p != len(data):
        raise ValueError(f"{path}: {len(data) - p} unexplained bytes at {p:#x} (EOF {len(data):#x})")
    return spans, info


# ---- ARM9 .rodata strings -------------------------------------------------

JP_CHAR = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff01-\uff5e\u2026\u2015\u2605\u266a]")


def parse_arm9_refs(arm9):
    """All NUL-terminated .rodata strings that have a 32-bit literal-pool pointer anywhere in arm9."""
    sites = {}
    for off in range(0, len(arm9) - 4 + 1, 4):
        v = int.from_bytes(arm9[off:off + 4], "little")
        t = v - ARM9_BASE
        if not (RODATA_START <= t < RODATA_END):
            continue
        z = arm9.find(b"\x00", t, min(len(arm9), t + 256))
        if z <= t:
            continue
        raw = arm9[t:z]
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if not JP_CHAR.search(text):
            continue
        if any(ord(c) < 32 and c != "\n" for c in text):
            continue
        sites.setdefault(t, []).append(off)
    spans = []
    for t in sorted(sites):
        z = arm9.find(b"\x00", t)
        raw = arm9[t:z]
        spans.append(TextSpan("arm9.bin", t, raw, "arm9", "arm9", "jp_text",
                              {"va": ARM9_BASE + t, "refs": [ARM9_BASE + o for o in sites[t]]}))
    return spans


# ---- Output grouping ------------------------------------------------------

def script_group(path):
    """Relative JSON path under script/ for a script file."""
    rel = path[len("_Data/Script/"):]
    parts = rel.split("/")
    if parts[0] in ("ScriptCharaData", "ScriptSceneData", "Logue"):
        return f"{parts[0]}/{parts[1]}.json"
    if parts[0] == "ScriptCommonData":
        return "ScriptCommonData/common.json" if len(parts) == 2 else f"ScriptCommonData/{parts[1]}.json"
    if parts[0] in ("Examen", "Trial"):
        return f"{parts[0]}/{Path(parts[1]).stem}.json"
    raise ValueError(f"{path}: no output group")


TABLE_GROUPS = (
    ("_Data/Talk/CharaName.dat", "CharaName"),
    ("_Data/AdvMove/MenuData/MenuCaption_", "MenuCaption"),
    ("_Data/ItemData/Data/ItemCaption_", "ItemCaption"),
    ("_Data/ExtraMode/SetExtraData.dat", "SetExtraData"),
    ("_Data/Boss/FreeBattleData/SetData/FreeBattleMember.dat", "FreeBattleMember"),
    ("_Data/WitchCheck/SetData/ExamenMember.dat", "ExamenMember"),
    ("_Data/WitchCheck/ASRWordData/DicData/", "DicData"),
    ("_Data/WitchCheck/ASRWordData/WordData/", "WordData"),
)


def table_group(path):
    for prefix, name in TABLE_GROUPS:
        if path.startswith(prefix):
            return f"tables/{name}.json"
    raise ValueError(f"{path}: no table group")
