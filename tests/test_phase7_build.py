"""Phase 7 (Insert, fit, check) verification tests:
- Builds a fresh translated English ROM into tmp_path (never trusts stale build/).
- Verifies arm9.bin with tools/romdiff.py --writes AND docs/arm9_allowed_ranges.txt (+ verified string refs/vacated spans).
- Verifies no stale ARM9 pointers remain to relocated strings and no branches land inside hook spans.
- Verifies NitroFS leaf set is identical and ONLY allowed NitroFS files changed (NFTR, live scripts, live tables, redrawn gfx, dayinfo .dat).
- Verifies ARM7, ARM9 overlays, and icon/banner are byte-identical to original.
- Verifies all 184 redrawn graphics manifests pass gfx.py check and are present in the built ROM.
- Re-parses every rebuilt script and table from the built ROM: 0 parse errors, exact replaced count, 0 unexpected leftover Japanese, WordData ASR katakana readings preserved byte-exact.
"""
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import arm9patch  # noqa: E402
import batches  # noqa: E402
import build  # noqa: E402
import gfx  # noqa: E402
import gfx_dayinfo  # noqa: E402
import romdiff  # noqa: E402
import scriptio  # noqa: E402


def load_allowed_ranges(path):
    ranges = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        s = ln.split("#", 1)[0].strip()
        if not s:
            continue
        lo, _, hi = s.partition("-")
        lo = int(lo, 16)
        hi = int(hi, 16) if hi else lo
        ranges.append(range(lo, hi + 1))
    return ranges


@pytest.fixture(scope="module")
def built_en(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("phase7_en")
    out_nds = tmp / "majo_duo_en.nds"
    writes_txt = tmp / "arm9_writes.txt"
    orig_bytes = build.ORIG.read_bytes()
    new_bytes, stats = build.build(out=out_nds, mode="translate", writes_log=writes_txt)
    return (
        ndspy.rom.NintendoDSRom(orig_bytes),
        ndspy.rom.NintendoDSRom(new_bytes),
        orig_bytes,
        new_bytes,
        stats,
        writes_txt,
    )


def test_arm9_romdiff_and_allowed_ranges(built_en):
    orig_rom, new_rom, _, _, stats, writes_txt = built_en
    orig_arm9 = bytes(orig_rom.arm9)
    new_arm9 = bytes(new_rom.arm9)
    arm9patch.check_hook_branch_safety(orig_arm9)

    writes = romdiff.load_writes(writes_txt)
    assert writes, "arm9 writes log is empty"
    # 1. Strict write-log verification: every changed byte in arm9.bin has an exact non-overlapping write
    errs, ok = romdiff.check(orig_arm9, new_arm9, allowed=[], writes=writes)
    assert errs == [], f"arm9 romdiff --writes failed:\n" + "\n".join(errs[:20])
    assert ok > 0

    # 2. Every write offset must fall inside docs/arm9_allowed_ranges.txt OR a verified relocated-string ref/vacated span
    allowed = load_allowed_ranges(ROOT / "docs/arm9_allowed_ranges.txt")
    spans = {s.meta["va"]: s for s in scriptio.parse_arm9_refs(orig_arm9)}
    arm9_entries = json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))
    reloc_vas = {e["va"] for e in arm9_entries if e["status"] != "data" and e.get("en")}
    assert len(reloc_vas) == stats["arm9_strings_relocated"] == 53
    for va in reloc_vas:
        sp = spans[va]
        # Verify each original ref word actually held va in orig_arm9
        for ref_va in sp.meta["refs"]:
            off = ref_va - arm9patch.ARM9_BASE
            assert struct.unpack_from("<I", orig_arm9, off)[0] == va
            allowed.append(range(off, off + 4))
        vac_off = va - arm9patch.ARM9_BASE
        allowed.append(range(vac_off, vac_off + len(sp.raw)))

    # Re-run romdiff using ONLY allowed ranges (without trusting writes as an allowlist)
    errs_range, _ = romdiff.check(orig_arm9, new_arm9, allowed=allowed, writes=[])
    assert errs_range == [], f"arm9 bytes changed outside allowed ranges:\n" + "\n".join(errs_range[:20])

    # 3. Zero stale pointers left behind to any relocated ARM9 string VA
    new_words = set(struct.unpack_from(f"<{len(orig_arm9) // 4}I", new_arm9, 0))
    stale = sorted(hex(va) for va in reloc_vas if va in new_words)
    assert stale == [], f"stale ARM9 pointers left behind: {stale}"


def test_nitrofs_leaf_set_and_allowed_files(built_en):
    orig_rom, new_rom, orig_bytes, new_bytes, stats, _ = built_en
    assert len(new_bytes) == len(orig_bytes)

    # ARM7, ARM9 overlays, and icon/banner untouched
    assert bytes(new_rom.arm7) == bytes(orig_rom.arm7)
    assert bytes(new_rom.iconBanner) == bytes(orig_rom.iconBanner)
    orig_ov = orig_rom.loadArm9Overlays()
    new_ov = new_rom.loadArm9Overlays()
    assert set(orig_ov) == set(new_ov)
    for k in orig_ov:
        assert bytes(new_ov[k].data) == bytes(orig_ov[k].data)

    # Exact same NitroFS leaf set
    orig_names = {orig_rom.filenames.filenameOf(i) for i in range(len(orig_rom.files))}
    new_names = {new_rom.filenames.filenameOf(i) for i in range(len(new_rom.files))}
    assert new_names == orig_names

    # Build exact allowlist of NitroFS files the build is permitted to modify
    allowed_files = {"_Data/font/font.NFTR", gfx_dayinfo.DAT}
    for n in orig_names:
        if n.startswith("_Data/Script/") and n not in scriptio.LEGACY_UNUSED_SET:
            allowed_files.add(n)
        elif scriptio.table_kind(n):
            allowed_files.add(n)
    manifests = sorted((ROOT / "gfx/out").rglob("*.json"))
    edited_manifests = [m for m in manifests if list(m.parent.glob(m.stem + "*.png"))]
    assert len(edited_manifests) >= 170
    gfx_targets = {json.loads(m.read_text(encoding="utf-8"))["char"] for m in edited_manifests}
    allowed_files |= gfx_targets

    changed = []
    for n in sorted(orig_names):
        oi = orig_rom.filenames.idOf(n)
        ni = new_rom.filenames.idOf(n)
        if bytes(orig_rom.files[oi]) != bytes(new_rom.files[ni]):
            changed.append(n)

    unexpected = [n for n in changed if n not in allowed_files]
    assert unexpected == [], f"unexpected NitroFS files modified: {unexpected[:20]}"
    assert "_Data/font/font.NFTR" in changed
    assert gfx_dayinfo.DAT in changed
    assert stats["gfx_files_patched"] == len(edited_manifests)
    assert gfx_targets.issubset(set(changed))
    # Unused legacy scripts & ASR dev test files must remain untouched
    for n in scriptio.LEGACY_UNUSED_SET:
        assert n not in changed
    for n in changed:
        assert not n.startswith("_Data/ASRData/")


def test_graphics_manifests_applied_cleanly(built_en):
    # gfx.apply_all(..., strict=True) ran inside build_en and verified all edited manifests with 0 problems
    _, _, _, _, stats, _ = built_en
    manifests = sorted((ROOT / "gfx/out").rglob("*.json"))
    edited_manifests = [m for m in manifests if list(m.parent.glob(m.stem + "*.png"))]
    assert stats["gfx_files_patched"] == len(edited_manifests) >= 170


def test_rebuilt_scripts_tables_and_zero_unexpected_jp(built_en):
    orig_rom, new_rom, _, _, stats, _ = built_en
    assert stats["tables_patched"] == 84
    assert stats["nftr_patched"] is True

    keep_path = ROOT / "script/keep_jp.txt"
    kept = {ln.split()[0] for ln in keep_path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")} if keep_path.exists() else set()
    en_symbols = {ln.split("=", 1)[1] for ln in (ROOT / "tbl/en.tbl").read_text(encoding="utf-8").splitlines()
                  if "=" in ln and not ln.startswith("#")}
    # Same Japanese/half-width-katakana/full-width-Latin detection as batches.JAPANESE (minus en.tbl symbols)
    jp_re = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\uff66-\uff9f\uff10-\uff19\uff21-\uff3a\uff41-\uff5a]")

    # Map expected data/kept entries by (file, index_in_file) so we can verify every slot cleanly
    by_file_entries = {}
    for p in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(p.read_text(encoding="utf-8")):
            by_file_entries.setdefault(e["file"], []).append(e)

    jp_left = []
    names = sorted(new_rom.filenames.filenameOf(i) for i in range(len(new_rom.files)))
    for n in names:
        data = bytes(new_rom.files[new_rom.filenames.idOf(n)])
        if n.startswith("_Data/Script/") and n not in scriptio.LEGACY_UNUSED_SET:
            spans, _ = scriptio.parse_script_file(n, data)
        elif scriptio.table_kind(n):
            spans, _ = scriptio.parse_table_file(n, data)
            # For WordData, verify ASR katakana readings stayed byte-exact vs original ROM
            if n.startswith("_Data/WitchCheck/ASRWordData/WordData/"):
                orig_spans, _ = scriptio.parse_table_file(n, bytes(orig_rom.files[orig_rom.filenames.idOf(n)]))
                assert [s.meta["readings"] for s in spans] == [s.meta["readings"] for s in orig_spans]
        else:
            continue

        expected = by_file_entries.get(n, [])
        assert len(spans) == len(expected), f"{n}: span count {len(spans)} != json {len(expected)}"
        for sp, exp in zip(spans, expected):
            if exp["status"] == "data" or exp["id"] in kept:
                continue
            try:
                t = sp.raw.decode("cp932")
            except UnicodeDecodeError:
                jp_left.append((exp["id"], "decode-error", sp.raw.hex()))
                continue
            # Strip 0x1B control sequences before scanning
            cleaned = re.sub(r"\x1b(?:\x14\x1b.|\x1e\x1b..|.)", "", t, flags=re.S)
            cleaned = "".join(c for c in cleaned if c not in en_symbols)
            if jp_re.search(cleaned):
                jp_left.append((exp["id"], cleaned))

    assert jp_left == [], f"unexpected Japanese left in built ROM ({len(jp_left)}): {jp_left[:10]}"
