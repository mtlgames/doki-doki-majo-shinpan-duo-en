"""Text & asset insertion and marker-build generator for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ).

Rebuilds:
  * _Data/Script/**/*.dat (plain scripts + Examen/Trial PackScripts) from script/*.json
  * all 8 families of _Data/**/*.dat text tables (keeping WordData ASR katakana readings untouched)
  * arm9.bin via tools/arm9patch.py (Autoload[2] hooks + relocated ARM9 .rodata strings)
  * _Data/font/font.NFTR via tools/font.py (proportional 12x11 English VWF)

Supports target language parameter (`lang="en"`), marker mode (`marker=True`),
and per-id text overrides (`overrides={id: text}`) for torture lines and box measuring.
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9patch  # noqa: E402
import font  # noqa: E402
import scriptio  # noqa: E402
from tbl import Table  # noqa: E402

SCRIPT_CONTROLS = [
    ("1B01", "{nl}"),
    ("1B02", "{c1}"),
    ("1B03", "{c2}"),
    ("1B04", "{c3}"),
    ("1B141B", "{speed:1}"),
    ("1B15", "{dash_mid}"),
    ("1B16", "{dash_l}"),
    ("1B17", "{dash_r}"),
    ("1B1E1B", "{var:2}"),
]

TEXT_CONTROLS = [
    ("0A", "{nl}"),
    ("1B01", "{c1}"),
    ("1B02", "{c2}"),
]

# Engine hard byte limits (verified via ARM9 disassembly, docs/re/text.md)
MAX_MSG_BYTES = 127       # CMsgWindow src/dst buffers (0x80) and CLogMsg msg buffer (0x80)
MAX_NAME_BYTES = 31       # CLogMsg speaker name buffer (0x20)
MAX_CHOICE_GROUP_BYTES = 127  # CScriptChoice backlog concat buffer at 0x020686C0 (0x80)

FILLER = "The quick brown fox jumps over the lazy dog. 0123456789 Pack my box with five dozen liquor jugs! "
PRINTF_RE = re.compile(r"%[0-9.\-]*[sdxX]")
VAR_RE = re.compile(r"\{var:[0-9A-Fa-f]{4}\}")


def load_encode_tables(lang="en"):
    """Load (script_tbl, text_tbl) for target language `lang` (default 'en')."""
    base_path = ROOT / "tbl" / f"{lang}.tbl"
    base_lines = base_path.read_text(encoding="utf-8").splitlines()
    script_lines = [f"{h}={t}" for h, t in SCRIPT_CONTROLS] + base_lines
    text_lines = [f"{h}={t}" for h, t in TEXT_CONTROLS] + base_lines
    return Table(script_lines), Table(text_lines)


def load_all_entries():
    """Load all script/**/*.json entries as a dict {id: entry} and list of entries."""
    entries = []
    for path in sorted((ROOT / "script").rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        entries.extend(doc)
    return entries


def short_marker_id(entry):
    """Compact human-readable marker id for an entry."""
    eid = entry["id"]
    if eid.startswith("arm9.bin:0x"):
        return "A" + eid[-4:]
    # e.g. Script/ScriptCharaData/Chapter00/01/01_0_000.dat:0042:msg -> 01_0_000:42
    parts = eid.split(":")
    stem = Path(parts[0]).stem
    off = parts[1].lstrip("0") or "0"
    if len(stem) > 8:
        stem = stem[:4] + stem[-4:]
    return f"{stem}:{off}"


def make_marker_text(entry):
    """Build a marker string for Phase 5 verification: '[id] The quick brown fox...' sized to box."""
    box = entry["box"]
    jp = entry["jp"]
    tag = f"[{short_marker_id(entry)}]"

    # Preserve printf format specifiers for ARM9 strings so sprintf never crashes!
    fmts = PRINTF_RE.findall(jp)
    if fmts:
        body = " ".join(fmts)
        return f"{tag} {body}" if len(tag) + 1 + len(body) <= 24 else f"[{short_marker_id(entry)[-4:]}] {body}"

    # Preserve {var:XXXX} codes in script messages so tag callback is exercised
    vars_found = VAR_RE.findall(jp)
    var_suffix = (" " + " ".join(vars_found)) if vars_found else ""

    if box in ("chara_name", "script_name", "arm9_choice_hdr"):
        # Short 1-line nameplate (<= 14 chars, <= 31 bytes)
        return (f"{tag} Name")[:14]

    if box == "script_choice":
        # Keep each option <= 28 bytes so up to 3 options fit comfortably in the 127-byte concat buffer
        return (f"{tag} {FILLER}")[:28].rstrip()

    if box == "item_caption":
        # Title in color 2 + 2 body lines in color 1
        return f"{{c2}}{tag} Item Title{{c1}}{{nl}}Line two of item caption text.{{nl}}Line three ends here."

    if box == "menu_caption":
        # Scrolling marquee ticker
        return f"{tag} Marquee caption text scrolling across the bottom help bar cleanly!"

    if box in ("extra_title", "free_battle_member", "examen_member", "dic_data", "word_data"):
        limit = {"extra_title": 24, "free_battle_member": 14, "examen_member": 14,
                 "dic_data": 18, "word_data": 26}[box]
        return (f"{tag} {FILLER}")[:limit].rstrip()

    if box == "trial_msg" or (box == "script_msg" and entry["file"].startswith("_Data/Script/Trial/")):
        # 2-line Trial dialogue box
        line1 = (f"{tag} {FILLER}")[:34].rstrip()
        line2 = ("Trial line two text." + var_suffix)[:34].rstrip()
        return f"{line1}{{nl}}{line2}"

    if box == "script_msg":
        # 3-line dialogue box (<= 127 bytes total)
        line1 = (f"{tag} {FILLER}")[:34].rstrip()
        line2 = "The quick brown fox jumps over the"
        line3 = ("lazy dog! 0123456789" + var_suffix)[:32].rstrip()
        return f"{line1}{{nl}}{line2}{{nl}}{line3}"

    if box.startswith("arm9") or entry["file"] == "arm9.bin":
        if jp in ("はい", "いいえ"):
            return "Yes" if jp == "はい" else "No"
        if "{nl}" in jp:
            nlines = jp.count("{nl}") + 1
            parts = [f"{tag} Line 1 error/msg"] + [f"Line {i + 1} continuation text" for i in range(1, nlines)]
            return "{nl}".join(parts)
        return (f"{tag} {FILLER}")[:26].rstrip()

    return (f"{tag} {FILLER}")[:24].rstrip()


def _rebuild_single_script(data, pos, limit, file_path, repl_by_off, sub_index=None, applied=None):
    """Rebuild one single script (u16 op_count + opcodes), replacing strings in repl_by_off."""
    what = file_path if sub_index is None else f"{file_path}#{sub_index}"
    out = bytearray()
    count = struct.unpack_from("<H", scriptio._need(data, pos, 2, limit, what), 0)[0]
    out.extend(struct.pack("<H", count))
    pos += 2
    for _ in range(count):
        op_pos = pos
        op = scriptio._need(data, pos, 1, limit, what)[0]
        pos += 1
        if op in (0x03, 0x1E):
            hdr = scriptio._need(data, pos, 3, limit, what)
            _chara, _face_raw, has_name = hdr
            pos += 3
            out.append(op)
            out.extend(hdr)
            if has_name:
                nlen = scriptio._need(data, pos, 1, limit, what)[0]
                pos += 1
                noff = pos
                orig_raw = scriptio._need(data, pos, nlen, limit, what)
                pos += nlen
                key = (noff, "name")
                if key in repl_by_off:
                    new_raw = repl_by_off[key]
                    if applied is not None:
                        applied.add(key)
                else:
                    new_raw = orig_raw
                if len(new_raw) > MAX_NAME_BYTES:
                    raise ValueError(f"{what}@{noff:#x}: speaker name {len(new_raw)}B > {MAX_NAME_BYTES}B")
                out.append(len(new_raw))
                out.extend(new_raw)
            mlen = scriptio._need(data, pos, 1, limit, what)[0]
            pos += 1
            moff = pos
            orig_raw = scriptio._need(data, pos, mlen, limit, what)
            pos += mlen
            key = (moff, "msg")
            if key in repl_by_off:
                new_raw = repl_by_off[key]
                if applied is not None:
                    applied.add(key)
            else:
                new_raw = orig_raw
            if len(new_raw) > MAX_MSG_BYTES:
                raise ValueError(f"{what}@{moff:#x}: message {len(new_raw)}B > {MAX_MSG_BYTES}B")
            out.append(len(new_raw))
            out.extend(new_raw)
        elif op == 0x3A:
            c = scriptio._need(data, pos, 1, limit, what)[0]
            pos += 1
            labels = scriptio._need(data, pos, c, limit, what)
            pos += c
            out.append(op)
            out.append(c)
            out.extend(labels)
            total_concat = 0
            for i in range(c):
                slen = scriptio._need(data, pos, 1, limit, what)[0]
                pos += 1
                soff = pos
                orig_raw = scriptio._need(data, pos, slen, limit, what)
                pos += slen
                key = (soff, f"opt{i}")
                if key in repl_by_off:
                    new_raw = repl_by_off[key]
                    if applied is not None:
                        applied.add(key)
                else:
                    new_raw = orig_raw
                if len(new_raw) > 125:
                    raise ValueError(f"{what}@{soff:#x}: choice opt{i} {len(new_raw)}B > 125B")
                total_concat += len(new_raw) + 2 + (2 if i < c - 1 else 0)
                out.append(len(new_raw))
                out.extend(new_raw)
            if total_concat > MAX_CHOICE_GROUP_BYTES:
                raise ValueError(
                    f"{what}@{op_pos:#x}: choice group concat {total_concat}B > {MAX_CHOICE_GROUP_BYTES}B"
                )
        elif op == 0x02:
            end = scriptio._skip_if(data, pos + 3, limit, what)
            out.append(op)
            out.extend(data[pos:end])
            pos = end
        elif op in (0x3C, 0x8D, 0xA2):
            n = scriptio._need(data, pos, 1, limit, what)[0]
            end = pos + 1 + n
            scriptio._need(data, pos, 1 + n, limit, what)
            out.append(op)
            out.extend(data[pos:end])
            pos = end
        elif op == 0x8A:
            scriptio._need(data, pos, 3, limit, what)
            n = data[pos + 2]
            end = pos + 3 + n * 7
            scriptio._need(data, pos, end - pos, limit, what)
            out.append(op)
            out.extend(data[pos:end])
            pos = end
        elif op == 0x8C:
            scriptio._need(data, pos, 4, limit, what)
            n = data[pos + 3]
            end = pos + 4 + n * 4
            scriptio._need(data, pos, end - pos, limit, what)
            out.append(op)
            out.extend(data[pos:end])
            pos = end
        elif op in scriptio.FIXED_SIZES:
            sz = scriptio.FIXED_SIZES[op]
            payload = scriptio._need(data, pos, sz, limit, what)
            out.append(op)
            out.extend(payload)
            pos += sz
        else:
            raise ValueError(f"{what}: invalid opcode {op:#x} at {op_pos:#x}")
    return bytes(out), pos


def rebuild_script_file(path, orig_data, repl_by_off, applied_out=None):
    """Rebuild a plain script or PackScript container with replacements in repl_by_off."""
    if not repl_by_off:
        return orig_data
    applied = set()
    if path.startswith("_Data/Script/Examen/") or path.startswith("_Data/Script/Trial/"):
        n = struct.unpack_from("<H", orig_data, 0)[0]
        pos = 2
        out = bytearray(struct.pack("<H", n))
        for k in range(n):
            byte_size, script_id = struct.unpack_from("<HH", orig_data, pos)
            pos += 4
            sub_bytes, end = _rebuild_single_script(
                orig_data, pos, pos + byte_size, path, repl_by_off, sub_index=k, applied=applied,
            )
            if len(sub_bytes) > 0xFFFF:
                raise ValueError(f"{path}#{k}: rebuilt sub-script {len(sub_bytes)}B > 65535B")
            out.extend(struct.pack("<HH", len(sub_bytes), script_id))
            out.extend(sub_bytes)
            pos += byte_size
        # Keep trailing zero padding if rebuilt file fits in original padded size
        if len(out) < len(orig_data) and orig_data[pos:] == b"\x00" * (len(orig_data) - pos):
            out.extend(b"\x00" * (len(orig_data) - len(out)))
        rebuilt = bytes(out)
    else:
        rebuilt, end = _rebuild_single_script(orig_data, 0, len(orig_data), path, repl_by_off, applied=applied)
        if len(rebuilt) < len(orig_data) and orig_data[end:] == b"\x00" * (len(orig_data) - end):
            rebuilt += b"\x00" * (len(orig_data) - len(rebuilt))
    if applied != set(repl_by_off):
        missed = sorted(set(repl_by_off) - applied)
        raise ValueError(f"{path}: {len(missed)} requested replacement(s) never matched: {missed[:5]}")
    if applied_out is not None:
        applied_out.update(applied)
    return rebuilt


def rebuild_table_file(path, orig_data, repl_by_off, applied_out=None):
    """Rebuild one non-script text table with replacements in repl_by_off."""
    if not repl_by_off:
        return orig_data
    applied = set()

    def take(off, kind, orig_raw):
        key = (off, kind)
        if key in repl_by_off:
            applied.add(key)
            return repl_by_off[key]
        return orig_raw

    out = bytearray()
    p = 0
    if path == "_Data/Talk/CharaName.dat":
        n = orig_data[p]; p += 1; out.append(n)
        for _ in range(n):
            ln = orig_data[p]; p += 1
            off = p
            orig_raw = orig_data[p:p + ln]; p += ln
            meta = orig_data[p:p + 6]; p += 6
            new_raw = take(off, "name", orig_raw)
            if len(new_raw) > MAX_NAME_BYTES:
                raise ValueError(f"{path}@{off:#x}: name {len(new_raw)}B > {MAX_NAME_BYTES}B")
            out.append(len(new_raw)); out.extend(new_raw); out.extend(meta)
    elif path.startswith("_Data/AdvMove/MenuData/MenuCaption_"):
        n = orig_data[p]; p += 1; out.append(n)
        for _ in range(n):
            ln = struct.unpack_from("<H", orig_data, p)[0]; p += 2
            off = p
            orig_raw = orig_data[p:p + ln]; p += ln
            new_raw = take(off, "caption", orig_raw)
            out.extend(struct.pack("<H", len(new_raw))); out.extend(new_raw)
    elif path.startswith("_Data/ItemData/Data/ItemCaption_"):
        n = struct.unpack_from("<I", orig_data, p)[0]; p += 4
        out.extend(struct.pack("<I", n))
        for _ in range(n):
            item_id, ln = struct.unpack_from("<II", orig_data, p); p += 8
            off = p
            orig_raw = orig_data[p:p + ln]; p += ln
            new_raw = take(off, "item", orig_raw)
            out.extend(struct.pack("<II", item_id, len(new_raw))); out.extend(new_raw)
    elif path == "_Data/ExtraMode/SetExtraData.dat":
        n = orig_data[p]; p += 1; out.append(n)
        for _ in range(n):
            ln = orig_data[p]; p += 1
            off = p
            orig_raw = orig_data[p:p + ln]; p += ln
            meta = orig_data[p:p + 8]; p += 8
            new_raw = take(off, "title", orig_raw)
            if len(new_raw) > 255:
                raise ValueError(f"{path}@{off:#x}: title > 255B")
            out.append(len(new_raw)); out.extend(new_raw); out.extend(meta)
    elif path in ("_Data/Boss/FreeBattleData/SetData/FreeBattleMember.dat",
                  "_Data/WitchCheck/SetData/ExamenMember.dat") or path.startswith("_Data/WitchCheck/ASRWordData/DicData/"):
        kind = scriptio.table_kind(path)[1]
        n = orig_data[p]; p += 1; out.append(n)
        for _ in range(n):
            ln = orig_data[p]; p += 1
            off = p
            orig_raw = orig_data[p:p + ln]; p += ln
            new_raw = take(off, kind, orig_raw)
            if len(new_raw) > 255:
                raise ValueError(f"{path}@{off:#x}: entry > 255B")
            out.append(len(new_raw)); out.extend(new_raw)
    elif path.startswith("_Data/WitchCheck/ASRWordData/WordData/"):
        n = orig_data[p]; p += 1; out.append(n)
        for _ in range(n):
            dl = orig_data[p]; p += 1
            off = p
            orig_raw = orig_data[p:p + dl]; p += dl
            new_raw = take(off, "disp", orig_raw)
            if len(new_raw) > 127:
                raise ValueError(f"{path}@{off:#x}: WordData disp {len(new_raw)}B > 127B")
            out.append(len(new_raw)); out.extend(new_raw)
            # Copy cat, flag, nread, ALL readings (katakana ASR untouched!), nscr, screens verbatim
            tail_start = p
            _cat, _flag, nread = orig_data[p:p + 3]; p += 3
            for _r in range(nread):
                rl = orig_data[p]; p += 1 + rl
            nscr = orig_data[p]; p += 1 + 2 * nscr
            out.extend(orig_data[tail_start:p])
    else:
        raise ValueError(f"unknown table file {path}")
    assert p == len(orig_data), f"{path}: consumed {p} != {len(orig_data)}"
    if applied != set(repl_by_off):
        missed = sorted(set(repl_by_off) - applied)
        raise ValueError(f"{path}: {len(missed)} requested table replacement(s) never matched: {missed[:5]}")
    if applied_out is not None:
        applied_out.update(applied)
    return bytes(out)


def apply_all(rom, lang="en", marker=False, overrides=None, apply_engine=True):
    """Patch rom in-place with VWF font, ARM9 hooks/strings, and script/table text.

    Returns stats dict (counts of patched files, entries, arm9 writes/info).
    """
    overrides = overrides or {}
    script_tbl, text_tbl = load_encode_tables(lang)
    entries = load_all_entries()

    # Validate every override id exists
    all_ids = {e["id"] for e in entries}
    for oid in overrides:
        if oid not in all_ids:
            raise ValueError(f"override id not found in script/*.json: {oid}")

    # Group replacements by file
    by_file = {}
    arm9_repl = {}
    requested_count = 0
    for e in entries:
        if e["status"] == "data" and e["id"] not in overrides:
            continue
        eid = e["id"]
        if eid in overrides:
            text = overrides[eid]
        elif e.get(lang):
            text = e[lang]
        elif marker:
            text = make_marker_text(e)
        else:
            continue

        f = e["file"]
        tbl = script_tbl if f.startswith("_Data/Script/") else text_tbl
        raw = tbl.encode(text)
        if f == "arm9.bin":
            arm9_repl[e["va"]] = raw
        else:
            by_file.setdefault(f, {})[(e["offset"], e["kind"])] = raw
        requested_count += 1

    # Patch NFTR font
    nftr_patched = False
    if apply_engine:
        nftr_id = rom.filenames.idOf("_Data/font/font.NFTR")
        rom.files[nftr_id] = font.patch_nftr(bytes(rom.files[nftr_id]))
        nftr_patched = True

    # Patch scripts & tables, counting actual replacements written during binary rebuild
    scripts_patched = 0
    tables_patched = 0
    per_script_replaced = {}
    per_table_replaced = {}
    for f, repl_map in sorted(by_file.items()):
        fid = rom.filenames.idOf(f)
        orig_data = bytes(rom.files[fid])
        applied = set()
        if f.startswith("_Data/Script/"):
            new_data = rebuild_script_file(f, orig_data, repl_map, applied_out=applied)
            scripts_patched += 1
            per_script_replaced[f] = len(applied)
        else:
            new_data = rebuild_table_file(f, orig_data, repl_map, applied_out=applied)
            tables_patched += 1
            per_table_replaced[f] = len(applied)
        rom.files[fid] = new_data

    # Patch ARM9 (hooks + Autoload[2] + relocated strings)
    arm9_writes = []
    arm9_info = {}
    if apply_engine or arm9_repl:
        arm9_orig = bytes(rom.arm9)
        spans = {s.meta["va"]: s for s in scriptio.parse_arm9_refs(arm9_orig)}
        reloc = {}
        for va, new_raw in arm9_repl.items():
            sp = spans[va]
            reloc[va] = (new_raw, sp.meta["refs"], len(sp.raw))
        new_arm9, arm9_writes, arm9_info = arm9patch.patch_arm9(arm9_orig, reloc)
        rom.arm9 = new_arm9

    arm9_actual = len(arm9_info.get("reloc_map", {}))
    actual_replaced = sum(per_script_replaced.values()) + sum(per_table_replaced.values()) + arm9_actual
    if actual_replaced != requested_count:
        raise ValueError(f"actual applied replacements {actual_replaced} != requested {requested_count}")

    # Graphics text redrawn in English (gfx/out/**/*.json manifests + PNGs, tools/gfx.py)
    import gfx
    gfx_files = 0 if marker else gfx.apply_all(rom)
    if not marker:  # Day banner cell rects (its arm9 tables are in arm9patch)
        import gfx_dayinfo
        gfx_dayinfo.apply(rom)

    return {
        "gfx_files_patched": gfx_files,
        "replaced_entries": actual_replaced,
        "scripts_patched": scripts_patched,
        "tables_patched": tables_patched,
        "per_script_replaced": per_script_replaced,
        "per_table_replaced": per_table_replaced,
        "arm9_strings_relocated": arm9_actual,
        "nftr_patched": nftr_patched,
        "arm9_writes": arm9_writes,
        "arm9_info": arm9_info,
    }
