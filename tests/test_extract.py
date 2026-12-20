"""Phase 4 checks: every extracted string roundtrips through tbl/ and all text ranges are covered.

    python -X utf8 -m pytest -q tests/test_extract.py

Tests read the original ROM plus the committed script/*.json and tbl/*.tbl files.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import scriptio  # noqa: E402
from tbl import Table  # noqa: E402

KANA = re.compile(r"[\u3040-\u30ff]")


@pytest.fixture(scope="module")
def extracted():
    check_rom.check()
    tables = {
        "jp": Table.load(ROOT / "tbl/jp.tbl"),
        "jp_text": Table.load(ROOT / "tbl/jp_text.tbl"),
        "en": Table.load(ROOT / "tbl/en.tbl"),
    }
    docs = {}
    for path in sorted((ROOT / "script").rglob("*.json")):
        rel = path.relative_to(ROOT / "script").as_posix()
        doc = json.loads(path.read_text(encoding="utf-8"))
        assert isinstance(doc, list), rel
        docs[rel] = doc
    rom = ndspy.rom.NintendoDSRom.fromFile(str(scriptio.ROM_PATH))
    names = sorted(rom.filenames.filenameOf(i) for i in range(len(rom.files)))
    files = {n: bytes(rom.files[rom.filenames.idOf(n)]) for n in names}
    return {"tables": tables, "docs": docs, "names": names, "files": files, "arm9": bytes(rom.arm9)}


def all_entries(extracted):
    return [(rel, e) for rel, es in extracted["docs"].items() for e in es]


def test_roundtrip_and_schema(extracted):
    tables = extracted["tables"]
    entries = all_entries(extracted)
    assert len(extracted["docs"]) == 82
    assert len(entries) == 70305
    ids = set()
    for rel, e in entries:
        for field in ("id", "file", "offset", "len", "kind", "jp", "en", "max", "box", "speaker", "status", "notes"):
            assert field in e, (rel, e.get("id"), field)
        assert e["id"] not in ids, e["id"]
        ids.add(e["id"])
        assert isinstance(e["en"], str), e["id"]
        assert e["status"] in ("todo", "done", "data"), e["id"]
        assert isinstance(e["max"], int) and e["max"] >= 0, e["id"]
        if e["file"] == "arm9.bin":
            data, table = extracted["arm9"], tables["jp_text"]
        elif e["file"].startswith("_Data/Script/"):
            data, table = extracted["files"][e["file"]], tables["jp"]
        else:
            data, table = extracted["files"][e["file"]], tables["jp_text"]
        raw = data[e["offset"]:e["offset"] + e["len"]]
        assert len(raw) == e["len"] and e["len"] > 0, e["id"]
        text, used = table.decode(raw, 0, length=len(raw))
        assert used == len(raw), e["id"]
        assert e["jp"] == text, e["id"]
        assert table.encode(e["jp"]) == raw, e["id"]
        assert not re.search(r"\[[0-9A-F]{2}\]", e["jp"]), e["id"]
    # target table roundtrips ASCII and the game's typographic symbols
    en = tables["en"]
    sample = "Hello, world! ... ‘quoted’ “double” ― ♪ ★ × …"
    assert en.decode(en.encode(sample), length=len(en.encode(sample)))[0] == sample


def test_en_table_ascii(extracted):
    en = extracted["tables"]["en"]
    for b in range(0x20, 0x7F):
        assert en.encode(chr(b)) == bytes([b])


def test_script_coverage(extracted):
    names, files = extracted["names"], extracted["files"]
    script_files = [n for n in names if n.startswith("_Data/Script/")]
    assert len(script_files) == 3296
    assert set(n for n in script_files if n in scriptio.LEGACY_UNUSED_SET) == set(scriptio.LEGACY_UNUSED)
    live = [n for n in script_files if n not in scriptio.LEGACY_UNUSED_SET]
    assert len(live) == 3288

    spans = []
    scripts = packs = subs = zero_tail = 0
    for n in live:
        sp, info = scriptio.parse_script_file(n, files[n])
        spans.extend(sp)
        scripts += info["scripts"]
        packs += info["packs"]
        subs += info["subs"]
        zero_tail += info["zero_tail"]
    assert scripts == 9062 and packs == 44 and subs == 5818
    kinds = Counter(s.kind for s in spans)
    options = sum(v for k, v in kinds.items() if k.startswith("opt"))
    choice_ops = {(s.file, s.meta["choice_op"]) for s in spans if s.kind.startswith("opt")}
    assert kinds["msg"] == 64812
    assert kinds["name"] == 1623
    assert options == 2186 and len(choice_ops) == 884
    assert len(spans) == 68621
    assert sum(len(s.raw) for s in spans) == 2960046
    assert zero_tail > 0  # documented zero padding still fully consumed by the parsers

    entries = [e for _, e in all_entries(extracted) if e["file"].startswith("_Data/Script/")]
    assert len(entries) == 68621
    assert {(e["file"], e["offset"], e["len"], e["kind"]) for e in entries} == {
        (s.file, s.offset, len(s.raw), s.kind) for s in spans}
    assert not any(e["file"] in scriptio.LEGACY_UNUSED_SET for e in entries)
    # output file grouping matches every live script source
    assert {scriptio.script_group(n) for n in live} <= set(extracted["docs"])


def test_table_coverage(extracted):
    names, files = extracted["names"], extracted["files"]
    table_files = [n for n in names if scriptio.table_kind(n)]
    assert len(table_files) == 84
    # no file with a text-table prefix escaped classification
    for n in names:
        if any(n.startswith(p) for p in ("_Data/ItemData/Data/ItemCaption_", "_Data/WitchCheck/ASRWordData/DicData/",
                                         "_Data/WitchCheck/ASRWordData/WordData/", "_Data/AdvMove/MenuData/MenuCaption_")):
            assert scriptio.table_kind(n), n

    spans = []
    by_box = Counter()
    reading_bytes = 0
    for n in table_files:
        sp, info = scriptio.parse_table_file(n, files[n])
        spans.extend(sp)
        by_box[sp[0].box] += len(sp)
        reading_bytes += info.get("reading_bytes", 0)
    assert len(spans) == 1597
    assert by_box == Counter({
        "chara_name": 75, "menu_caption": 7, "item_caption": 34, "extra_title": 18,
        "free_battle_member": 17, "examen_member": 35, "dic_data": 215, "word_data": 1196,
    })
    assert reading_bytes == 58052

    entries = [e for _, e in all_entries(extracted) if e["file"] in set(table_files)]
    assert len(entries) == 1597
    assert {(e["file"], e["offset"], e["len"], e["kind"]) for e in entries} == {
        (s.file, s.offset, len(s.raw), s.kind) for s in spans}
    by_id = {e["id"]: e for e in entries}
    jp_text = extracted["tables"]["jp_text"]
    for s in spans:
        if s.kind == "disp":
            eid = f"{s.file[len('_Data/'):]}:{s.offset:04X}:{s.kind}"
            want = [jp_text.decode(r, 0, length=len(r))[0] for r in s.meta["readings"]]
            assert by_id[eid]["reading"] == want
    assert {scriptio.table_group(n) for n in table_files} <= set(extracted["docs"])


def test_arm9_coverage(extracted):
    arm9 = extracted["arm9"]
    spans = scriptio.parse_arm9_refs(arm9)
    assert len(spans) == 87
    entries = [e for _, e in all_entries(extracted) if e["file"] == "arm9.bin"]
    assert len(entries) == 87
    assert {(e["offset"], e["len"]) for e in entries} == {(s.offset, len(s.raw)) for s in spans}
    assert all(e["va"] == scriptio.ARM9_BASE + e["offset"] for e in entries)
    assert all(s.meta["refs"] for s in spans)
    assert sum(e["status"] == "data" for e in entries) == 34
    assert sum(e["status"] != "data" for e in entries) == 53

    # No unreferenced NUL-preceded Japanese string in .rodata (the only 3 raw hits are 2-kanji data noise).
    ref_offs = {s.offset for s in spans}
    rod = arm9[scriptio.RODATA_START:scriptio.RODATA_END]
    bad = []
    for i in range(len(rod)):
        b = rod[i]
        if b == 0:
            continue
        if not (0x20 <= b <= 0x7E or 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC or 0xA1 <= b <= 0xDF):
            continue
        z = rod.find(b"\x00", i, i + 256)
        if z < 0:
            continue
        raw = rod[i:z]
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if not scriptio.JP_CHAR.search(text):
            continue
        if any(ord(c) < 32 and c != "\n" for c in text):
            continue
        if any(0x80 <= ord(c) < 0xA0 for c in text):
            continue
        off = scriptio.RODATA_START + i
        if off in ref_offs or arm9[off - 1] != 0:
            continue
        if KANA.search(text) or len(text) >= 3:
            bad.append((hex(scriptio.ARM9_BASE + off), text))
    assert bad == []


def japanese_runs(data):
    """Runs of >= 5 Japanese text chars with kana in a .dat file (controls break runs)."""
    found = []
    cur = []
    start = 0
    i = 0
    n = len(data)

    def flush():
        nonlocal cur
        if cur:
            s = "".join(cur)
            jp = sum(1 for c in s if scriptio.JP_CHAR.match(c))
            if jp >= 5 and KANA.search(s):
                found.append((start, s))
        cur = []

    while i < n:
        b = data[i]
        if 0x20 <= b <= 0x7E or b == 0x0A:
            if not cur:
                start = i
            cur.append(chr(b))
            i += 1
            continue
        if (0x81 <= b <= 0x9F or b <= 0xFC and b >= 0xE0) and i + 1 < n:
            try:
                c = data[i:i + 2].decode("cp932")
            except UnicodeDecodeError:
                flush()
                i += 1
                continue
            if scriptio.JP_CHAR.match(c) or c in "、。「」（）！？：；・ー―…‥★♪":
                if not cur:
                    start = i
                cur.append(c)
                i += 2
                continue
            flush()
            i += 1
            continue
        if 0xA1 <= b <= 0xDF:
            if not cur:
                start = i
            cur.append(bytes([b]).decode("cp932"))
            i += 1
            continue
        flush()
        i += 1
    flush()
    return found


def test_no_unlisted_dat_text(extracted):
    names, files = extracted["names"], extracted["files"]
    assert [n for n in names if n.startswith("_Data/ASRData/") and n.endswith(".dat")] == sorted(scriptio.UNUSED_ASR)
    hits = []
    for n in names:
        if not n.endswith(".dat"):
            continue
        if n.startswith("_Data/Script/") or scriptio.table_kind(n) or n in scriptio.UNUSED_ASR_SET:
            continue
        runs = japanese_runs(files[n])
        if runs:
            hits.append((n, runs[:3]))
    assert hits == []
