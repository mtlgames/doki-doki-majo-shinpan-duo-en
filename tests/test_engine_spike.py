"""Phase 5 engine spike & marker-build verification tests.

    python -X utf8 -m pytest -q tests/test_engine_spike.py
"""
import json
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import arm9patch  # noqa: E402
import boxes_data  # noqa: E402
import build  # noqa: E402
import font  # noqa: E402
import insert  # noqa: E402
import scriptio  # noqa: E402


@pytest.fixture(scope="module")
def orig_rom():
    data = build.ORIG.read_bytes()
    return ndspy.rom.NintendoDSRom(data), data


def test_vwf_font_patch(orig_rom):
    rom, _ = orig_rom
    orig_nftr = bytes(rom.files[rom.filenames.idOf("_Data/font/font.NFTR")])
    patched = font.patch_nftr(orig_nftr)
    assert len(patched) == len(orig_nftr)
    widths = font.char_widths(patched)
    # Every printable ASCII glyph has a tight proportional advance width
    for code in range(0x20, 0x7F):
        ch = chr(code)
        assert widths[ch] == font.ASCII_GLYPHS[ch][0]
    assert widths["i"] < widths["a"] < widths["m"]
    assert widths["I"] < widths["A"] < widths["W"]
    # Japanese glyphs stay untouched (12 px)
    assert widths["あ"] == 12
    assert widths["…"] == 12


def test_arm9_hooks_and_autoload2(orig_rom):
    rom, _ = orig_rom
    orig_arm9 = bytes(rom.arm9)
    arm9patch.check_hook_branch_safety(orig_arm9)
    spans = {s.meta["va"]: s for s in scriptio.parse_arm9_refs(orig_arm9)}
    # Relocate one sample string and verify pointer update, vacated zeroing, and Autoload[2]
    va = 0x021118B8  # はい
    sp = spans[va]
    new_arm9, writes, info = arm9patch.patch_arm9(orig_arm9, {va: (b"Yes", sp.meta["refs"], len(sp.raw))})
    assert len(new_arm9) > len(orig_arm9)
    assert info["autoload2_va"] == 0x02240860
    assert info["autoload2_size"] % 32 == 0
    assert info["new_arena_lo"] == info["autoload2_va"] + info["autoload2_size"]
    # Vacated original bytes are zeroed
    assert new_arm9[sp.offset:sp.offset + len(sp.raw)] == b"\x00" * len(sp.raw)
    # Pointer ref updated to Autoload[2] address
    new_va = info["reloc_map"][va]
    assert info["autoload2_va"] <= new_va < info["new_arena_lo"]
    for ref_va in sp.meta["refs"]:
        ref_off = ref_va - arm9patch.ARM9_BASE
        assert int.from_bytes(new_arm9[ref_off:ref_off + 4], "little") == new_va
    assert writes


def test_boxes_coverage_and_shots():
    # Every translatable entry in script/*.json has a measured box group with a proof shot
    seen_groups = set()
    for path in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(path.read_text(encoding="utf-8")):
            if e["status"] == "data":
                continue
            g = e["box"]
            assert g in boxes_data.BOXES, f"{e['id']}: unknown box {g!r}"
            assert e["max"] > 0, f"{e['id']}: unmeasured max={e['max']}"
            seen_groups.add(g)
    assert seen_groups == set(boxes_data.BOXES)
    for g, info in boxes_data.BOXES.items():
        shot = ROOT / info["shot"]
        assert shot.is_file() and shot.read_bytes()[:4] == b"\x89PNG", f"{g}: missing/bad shot {info['shot']}"
    # Torture sheet proof exists
    torture = ROOT / "work/qa/shots/torture_sheet.png"
    assert torture.is_file() and torture.read_bytes()[:4] == b"\x89PNG"


def test_marker_build_in_tmp(tmp_path):
    """Build a fresh marker ROM into tmp_path and verify all scripts/tables parse cleanly with 0 leftover JP."""
    out = tmp_path / "marker.nds"
    new_bytes, stats = build.build(out=out, mode="marker")
    assert len(new_bytes) == build.ORIG.stat().st_size
    assert stats["replaced_entries"] == 70271
    assert stats["arm9_strings_relocated"] == 53
    assert stats["tables_patched"] == 84
    assert stats["nftr_patched"] is True

    rom = ndspy.rom.NintendoDSRom(new_bytes)
    names = sorted(rom.filenames.filenameOf(i) for i in range(len(rom.files)))
    en_symbols = {ln.split("=", 1)[1] for ln in (ROOT / "tbl/en.tbl").read_text(encoding="utf-8").splitlines()
                  if "=" in ln and not ln.startswith("#")}

    class _NoSymbols:  # JP_CHAR without the symbols English may use (… ♪ ★ ― ～)
        @staticmethod
        def search(t):
            return scriptio.JP_CHAR.search("".join(c for c in t if c not in en_symbols))
    # Re-parse every rebuilt script and table; assert zero Japanese characters remain in translatable fields
    jp_left = []
    for n in names:
        data = bytes(rom.files[rom.filenames.idOf(n)])
        if n.startswith("_Data/Script/") and n not in scriptio.LEGACY_UNUSED_SET:
            spans, _ = scriptio.parse_script_file(n, data)
            for s in spans:
                # cp932: translated lines (which the marker build keeps) may hold en.tbl symbols (○ ♪ …)
                try:
                    t = s.raw.decode("cp932")
                except UnicodeDecodeError:
                    jp_left.append((n, s.offset, s.raw.hex()))
                    continue
                if _NoSymbols.search(t):
                    jp_left.append((n, s.offset, t))
        elif scriptio.table_kind(n):
            spans, _ = scriptio.parse_table_file(n, data)
            for s in spans:
                try:
                    t = s.raw.decode("cp932")
                except UnicodeDecodeError:
                    jp_left.append((n, s.offset, s.raw.hex()))
                    continue
                if _NoSymbols.search(t):
                    jp_left.append((n, s.offset, t))
    assert jp_left == [], f"leftover JP in marker build: {jp_left[:5]}"
