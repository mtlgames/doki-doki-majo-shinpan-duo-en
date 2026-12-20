"""Extract all text sources of Doki Doki Majo Shinpan! 2 Duo into script/*.json and tbl/*.tbl.

    python -X utf8 tools/extract.py

Reads the clean Japanese dump in rom/, writes:
  tbl/jp.tbl      Shift-JIS (cp932) + script dialogue control codes
  tbl/jp_text.tbl Shift-JIS (cp932) + data-table/ARM9 control codes (0x0A newline, 1B 01/02 colours)
  tbl/en.tbl      target-language table (ASCII + game punctuation/symbols)
  script/*.json   one JSON list per chapter/block (indent=1, ensure_ascii=False), with
                  stable address-based ids and full provenance fields.

Existing English is never clobbered: on a rerun, a matching id keeps its en/status.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import boxes_data  # noqa: E402
import ndspy.rom  # noqa: E402
import scriptio  # noqa: E402
from tbl import Table  # noqa: E402

# Target-language symbols beyond printable ASCII, all present in the game's SJIS font.
EN_EXTRA_SYMBOLS = "…‘’“”―～×÷±°℃※♪★☆○●◎△▲▽▼◇◆□■→←↑↓⇒♀♂§¶￥"


def cp932_lines():
    """Every single-byte printable/half-width and every valid two-byte cp932 mapping, as table lines."""
    lines = []
    for b in range(0x20, 0x7F):
        val = "\\s" if chr(b) == " " else chr(b)
        lines.append(f"{b:02X}={val}")
    for b in range(0xA1, 0xE0):
        lines.append(f"{b:02X}={bytes([b]).decode('cp932')}")
    for lead in list(range(0x81, 0xA0)) + list(range(0xE0, 0xFD)):
        for trail in range(0x40, 0xFD):
            if trail == 0x7F:
                continue
            raw = bytes([lead, trail])
            try:
                ch = raw.decode("cp932")
            except UnicodeDecodeError:
                continue
            if ch:
                lines.append(f"{raw.hex().upper()}={ch}")
    return lines


def build_tables():
    common = cp932_lines()
    tbl_dir = ROOT / "tbl"
    tbl_dir.mkdir(exist_ok=True)
    jp = [
        "# Shift-JIS (cp932) + script dialogue control codes (0x03/0x1E/0x3A text).",
        "# 1B 01 newline; 1B 02/03/04 colours 1-3; 1B 14 1B ss typewriter speed;",
        "# 1B 15/16/17 horizontal dash middle/left/right; 1B 1E 1B tt ii game variable.",
        "1B01={nl}",
        "1B02={c1}",
        "1B03={c2}",
        "1B04={c3}",
        "1B141B={speed:1}",
        "1B15={dash_mid}",
        "1B16={dash_l}",
        "1B17={dash_r}",
        "1B1E1B={var:2}",
    ] + common
    jp_text = [
        "# Shift-JIS (cp932) + data-table / ARM9 control codes.",
        "# 0A newline; 1B 01 colour/text 1; 1B 02 colour/title 2 (ItemCaption).",
        "0A={nl}",
        "1B01={c1}",
        "1B02={c2}",
    ] + common
    en = ["# English target table: native 1-byte ASCII + punctuation/symbols the NFTR font draws."]
    for b in range(0x20, 0x7F):
        val = "\\s" if chr(b) == " " else chr(b)
        en.append(f"{b:02X}={val}")
    for ch in EN_EXTRA_SYMBOLS:
        en.append(f"{ch.encode('cp932').hex().upper()}={ch}")
    (tbl_dir / "jp.tbl").write_text("\n".join(jp) + "\n", encoding="utf-8", newline="\n")
    (tbl_dir / "jp_text.tbl").write_text("\n".join(jp_text) + "\n", encoding="utf-8", newline="\n")
    (tbl_dir / "en.tbl").write_text("\n".join(en) + "\n", encoding="utf-8", newline="\n")


def load_rom():
    if not scriptio.ROM_PATH.is_file():
        sys.exit(f"missing dump: {scriptio.ROM_PATH}")
    rom = ndspy.rom.NintendoDSRom.fromFile(str(scriptio.ROM_PATH))
    names = sorted(rom.filenames.filenameOf(i) for i in range(len(rom.files)))
    files = {n: bytes(rom.files[rom.filenames.idOf(n)]) for n in names}
    return names, files, bytes(rom.arm9)


def decode(table, raw):
    text, used = table.decode(raw, 0, length=len(raw))
    if used != len(raw):
        raise ValueError(f"decode consumed {used} of {len(raw)} bytes: {raw.hex()}")
    return text


def data_rel(path):
    return path[len("_Data/"):] if path.startswith("_Data/") else path


def base_entry(span, text):
    return {
        "id": (f"arm9.bin:0x{span.meta['va']:08X}" if span.file == "arm9.bin"
               else f"{data_rel(span.file)}:{span.offset:04X}:{span.kind}"),
        "file": span.file,
        "offset": span.offset,
        "len": len(span.raw),
        "kind": span.kind,
        "jp": text,
        "en": "",
        "max": 0,
        "box": span.box,
        "speaker": "",
        "status": "todo",
        "notes": "",
    }


def extract(names, files, arm9, jp, jp_text, chara_names):
    docs = {}

    def add(span, entry):
        rel = ("arm9.json" if span.file == "arm9.bin"
               else scriptio.table_group(span.file) if scriptio.table_kind(span.file)
               else scriptio.script_group(span.file))
        docs.setdefault(rel, []).append(entry)

    # Scripts -----------------------------------------------------------------
    script_files = [n for n in names if n.startswith("_Data/Script/")]
    for path in script_files:
        if path in scriptio.LEGACY_UNUSED_SET:
            continue
        spans, _info = scriptio.parse_script_file(path, files[path])
        for span in spans:
            text = decode(jp, span.raw)
            e = base_entry(span, text)
            m = span.meta
            if span.kind == "name":
                cid = m["chara_id"]
                if not (0 <= cid <= len(chara_names)):
                    raise ValueError(f"{path}: custom name chara_id {cid} out of range")
                e["speaker"] = chara_names[cid - 1] if cid >= 1 else ""
                e["notes"] = "custom speaker name"
                e["chara_id"] = cid
                e["face"] = m["face"]
            elif span.kind == "msg":
                cid = m["chara_id"]
                if cid < 0 or cid > len(chara_names):
                    raise ValueError(f"{path}: speaker chara_id {cid} out of range")
                if m["has_name"]:
                    speaker = decode(jp, m["custom_raw"])
                else:
                    speaker = chara_names[cid - 1] if cid >= 1 else ""
                e["speaker"] = speaker
                if m["op"] == 0x1E:
                    e["notes"] = "sub message"
                e["chara_id"] = cid
                e["face"] = m["face"]
            elif span.kind.startswith("opt"):
                e["notes"] = f"choice option {m['choice_index'] + 1} of {m['choice_count']}"
                e["dup"] = f"{data_rel(path)}:{m['choice_op']:04X}:choice"
            add(span, e)

    # Non-script tables -------------------------------------------------------
    for path in names:
        if scriptio.table_kind(path) is None:
            continue
        spans, info = scriptio.parse_table_file(path, files[path])
        for span in spans:
            text = decode(jp_text, span.raw)
            e = base_entry(span, text)
            if span.kind == "disp":  # WordData: keep ASR katakana readings untouched
                e["notes"] = "ASR prompt; translate disp only, reading stays Japanese for the microphone model"
                e["reading"] = [decode(jp_text, r) for r in span.meta["readings"]]
            add(span, e)

    # ARM9 .rodata strings ----------------------------------------------------
    for span in scriptio.parse_arm9_refs(arm9):
        text = decode(jp_text, span.raw)
        e = base_entry(span, text)
        e["va"] = span.meta["va"]
        if len(text) == 1 and text in "０１２３４５６７８９":
            e["status"] = "data"
            e["notes"] = "fullwidth digit table; keep native digit"
        elif text in ("．", "★"):
            e["status"] = "data"
            e["notes"] = "symbol/punctuation table; keep as-is"
        add(span, e)

    # Apply Phase 5 measured box groups and pixel budgets to all translatable entries.
    for entries in docs.values():
        for e in entries:
            if e["status"] != "data":
                box, max_px = boxes_data.classify_entry(e)
                e["box"] = box
                e["max"] = max_px

    # Stable source order within every output file.
    for rel, entries in docs.items():
        entries.sort(key=lambda e: (e["file"], e["offset"]))
    return docs


def write_docs(docs):
    seen = set()
    for rel, entries in sorted(docs.items()):
        for e in entries:
            if e["id"] in seen:
                raise ValueError(f"duplicate id {e['id']}")
            seen.add(e["id"])
        path = ROOT / "script" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            old = {o["id"]: o for o in json.loads(path.read_text(encoding="utf-8"))}
            for e in entries:
                o = old.get(e["id"])
                if not o:
                    continue
                if o.get("en"):
                    e["en"] = o["en"]
                    e["status"] = o.get("status", "done")
                if o.get("max") and not e.get("max"):
                    e["max"] = o["max"]
                if o.get("box") and not e.get("box"):
                    e["box"] = o["box"]
                if o.get("notes"):
                    e["notes"] = o["notes"]
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    build_tables()
    jp = Table.load(ROOT / "tbl/jp.tbl")
    jp_text = Table.load(ROOT / "tbl/jp_text.tbl")
    Table.load(ROOT / "tbl/en.tbl")  # parse it now so a bad target table fails the run
    names, files, arm9 = load_rom()

    cn_spans, _ = scriptio.parse_table_file("_Data/Talk/CharaName.dat", files["_Data/Talk/CharaName.dat"])
    chara_names = [decode(jp_text, s.raw) for s in cn_spans]
    assert len(chara_names) == 75

    docs = extract(names, files, arm9, jp, jp_text, chara_names)
    write_docs(docs)

    entries = [e for es in docs.values() for e in es]
    print(f"wrote {len(docs)} script JSON files, {len(entries)} entries, {len(set(e['id'] for e in entries))} unique ids")
    print(f"boxes: {dict(Counter(e['box'] for e in entries))}")
    print(f"status: {dict(Counter(e['status'] for e in entries))}")


if __name__ == "__main__":
    main()
