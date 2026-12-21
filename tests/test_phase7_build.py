"""Phase 7 (Insert, fit, check) verification tests:
- Builds a fresh translated English ROM into tmp_path (never trusts stale build/).
- Verifies arm9.bin with tools/romdiff.py --writes AND docs/arm9_allowed_ranges.txt (+ verified string refs/vacated spans).
- Follows EVERY original ARM9 string reference through the built Autoload[2] entry to its exact NUL-terminated English payload.
- Verifies NitroFS leaf set is identical and ONLY allowed NitroFS files changed (NFTR, live scripts, live tables, redrawn gfx, dayinfo .dat).
- Verifies ARM7, ARM9 overlays, and icon/banner are byte-identical to original.
- Verifies every required redrawn graphic from gfx/*.tsv and tools/gfx_*.py exists, is accounted for with INTENTIONALLY_UNTOUCHED,
  matches pixel-for-pixel when re-rendered from the final built ROM, differs from the original JP ROM, and fails strict import if missing.
- Re-parses every rebuilt script and table from the built ROM: exact byte-for-byte payload match against encoded script/*.json,
  exact actual per-table and per-script replacement counts, WordData ASR katakana readings preserved byte-exact.
- Runs independent ROM-side jp_left.py scans across arm9.bin (including .rodata + Autoload[2] with --kanji-runs --min 2),
  arm7.bin, overlays, all non-extracted NitroFS data files, and all rebuilt text payloads.
- Regression tests for drawn dash/var pixel width lint (with text after dash) and Summon Room caller-table printf lint.
"""
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import ndspy.rom
from ndspy import _common as nds_common
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import arm9patch  # noqa: E402
import batches  # noqa: E402
import build  # noqa: E402
import export_boxes  # noqa: E402
import gfx  # noqa: E402
import gfx_dayinfo  # noqa: E402
import insert  # noqa: E402
import romdiff  # noqa: E402
import scriptio  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import jp_left  # noqa: E402

# Non-extracted NitroFS data files intentionally left Japanese (verified 0 ARM9 references, docs/re/text.md)
EXPECTED_UNUSED_JP_FILES = (
    set(scriptio.LEGACY_UNUSED_SET)
    | {
        "_Data/ASRData/DicData/CheckASRWord00.dat",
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
    }
)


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


def test_arm9_romdiff_pointers_and_payloads(built_en):
    orig_rom, new_rom, _, _, stats, writes_txt = built_en
    orig_arm9 = bytes(orig_rom.arm9)
    new_arm9 = bytes(new_rom.arm9)
    arm9patch.check_hook_branch_safety(orig_arm9)

    writes = romdiff.load_writes(writes_txt)
    assert writes, "arm9 writes log is empty"
    # 1. Strict write-log verification: every changed byte in arm9.bin has an exact non-overlapping write
    errs, ok = romdiff.check(orig_arm9, new_arm9, allowed=[], writes=writes)
    assert errs == [], "arm9 romdiff --writes failed:\n" + "\n".join(errs[:20])
    assert ok > 0

    # 2. Every write offset must fall inside docs/arm9_allowed_ranges.txt OR a verified relocated-string ref/vacated span
    allowed = load_allowed_ranges(ROOT / "docs/arm9_allowed_ranges.txt")
    spans = {s.meta["va"]: s for s in scriptio.parse_arm9_refs(orig_arm9)}
    arm9_entries = json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))
    reloc_entries = {e["va"]: e for e in arm9_entries if e["status"] != "data" and e.get("en")}
    assert len(reloc_entries) == stats["arm9_strings_relocated"] == 53
    for va in reloc_entries:
        sp = spans[va]
        for ref_va in sp.meta["refs"]:
            off = ref_va - arm9patch.ARM9_BASE
            assert struct.unpack_from("<I", orig_arm9, off)[0] == va
            allowed.append(range(off, off + 4))
        vac_off = va - arm9patch.ARM9_BASE
        allowed.append(range(vac_off, vac_off + len(sp.raw)))

    errs_range, _ = romdiff.check(orig_arm9, new_arm9, allowed=allowed, writes=[])
    assert errs_range == [], "arm9 bytes changed outside allowed ranges:\n" + "\n".join(errs_range[:20])

    # 3. Zero stale pointers left behind to any relocated ARM9 string VA
    new_words = set(struct.unpack_from(f"<{len(orig_arm9) // 4}I", new_arm9, 0))
    stale = sorted(hex(va) for va in reloc_entries if va in new_words)
    assert stale == [], f"stale ARM9 pointers left behind: {stale}"

    # 4. Parse the 3-entry autoload list directly from new_arm9 and follow EVERY original ref_va
    #    through Autoload[2] to verify the exact NUL-terminated English payload!
    list_start_va, list_end_va = struct.unpack_from("<2I", new_arm9, arm9patch.MODULE_PARAMS_OFF)
    list_start_off = list_start_va - arm9patch.ARM9_BASE
    list_end_off = list_end_va - arm9patch.ARM9_BASE
    assert list_end_off - list_start_off == 36, f"expected 3 autoload entries (36B), got {list_end_off - list_start_off}B"
    assert list_end_off == len(new_arm9)
    al2_va, al2_size, al2_bss = struct.unpack_from("<3I", new_arm9, list_start_off + 24)
    assert al2_va == arm9patch.AUTOLOAD2_VA and al2_bss == 0
    al2_file_off = list_start_off - al2_size
    assert al2_file_off == arm9patch.ORIG_AUTOLOAD_LIST_OFF
    al2_bytes = new_arm9[al2_file_off:al2_file_off + al2_size]

    _, text_tbl = insert.load_encode_tables("en")
    refs_verified = 0
    for va, exp in sorted(reloc_entries.items()):
        expected_raw = text_tbl.encode(exp["en"])
        sp = spans[va]
        assert sp.meta["refs"], f"no refs for {va:#x}"
        for ref_va in sp.meta["refs"]:
            new_ptr = struct.unpack_from("<I", new_arm9, ref_va - arm9patch.ARM9_BASE)[0]
            assert al2_va <= new_ptr < al2_va + al2_size, (
                f"ref {ref_va:#x} for {va:#x} points outside Autoload[2]: {new_ptr:#x}"
            )
            rel = new_ptr - al2_va
            nul = al2_bytes.find(b"\x00", rel)
            assert nul != -1, f"unterminated string at {new_ptr:#x} (ref {ref_va:#x})"
            got_raw = al2_bytes[rel:nul]
            assert got_raw == expected_raw, (
                f"ARM9 payload mismatch at ref {ref_va:#x} -> {new_ptr:#x} ({exp['id']}): "
                f"got {got_raw!r} != expected {expected_raw!r}"
            )
            refs_verified += 1
    assert refs_verified >= 53


# Verified NDS header byte ranges (within 0x0000..0x4000) allowed to change when ARM9/NitroFS grow:
# 0x02C arm9_size, 0x030 arm7_rom_off, 0x040 fnt_off, 0x048 fat_off, 0x068 icon_off, 0x080 used_rom_size, 0x15E hdr_crc16
ALLOWED_HEADER_DIFF_RANGES = (
    range(0x02C, 0x030),
    range(0x030, 0x034),
    range(0x040, 0x044),
    range(0x048, 0x04C),
    range(0x068, 0x06C),
    range(0x080, 0x084),
    range(0x15E, 0x160),
)


def check_nds_header(orig_bytes, new_bytes, orig_rom, new_rom):
    """Compare full 0x0000..0x4000 NDS header region, allowing ONLY verified layout, size, and CRC16 changes."""
    allowed_offsets = {o for r in ALLOWED_HEADER_DIFF_RANGES for o in r}
    bad_offs = [o for o in range(0x4000) if orig_bytes[o] != new_bytes[o] and o not in allowed_offsets]
    if bad_offs:
        raise AssertionError(
            f"disallowed NDS header/boot byte changes at offsets {[hex(o) for o in bad_offs[:16]]}"
        )

    arm9_size = struct.unpack_from("<I", new_bytes, 0x02C)[0]
    if arm9_size != len(new_rom.arm9):
        raise AssertionError(f"header arm9_size {arm9_size:#x} != len(arm9) {len(new_rom.arm9):#x}")

    arm7_off = struct.unpack_from("<I", new_bytes, 0x030)[0]
    arm7_size = struct.unpack_from("<I", new_bytes, 0x03C)[0]
    if new_bytes[arm7_off:arm7_off + arm7_size] != bytes(orig_rom.arm7):
        raise AssertionError(f"arm7 slice at {arm7_off:#x}..{arm7_off + arm7_size:#x} does not match orig arm7")

    orig_fnt_off, orig_fnt_size = struct.unpack_from("<2I", orig_bytes, 0x040)
    fnt_off, fnt_size = struct.unpack_from("<2I", new_bytes, 0x040)
    if fnt_size != orig_fnt_size or new_bytes[fnt_off:fnt_off + fnt_size] != orig_bytes[orig_fnt_off:orig_fnt_off + orig_fnt_size]:
        raise AssertionError("FNT bytes changed or fnt_off points to wrong data")

    fat_off, fat_size = struct.unpack_from("<2I", new_bytes, 0x048)
    fat_words = struct.unpack_from(f"<{fat_size // 4}I", new_bytes, fat_off)
    max_fat_end = max(fat_words[1::2], default=0)
    used = struct.unpack_from("<I", new_bytes, 0x080)[0]
    if used != max_fat_end:
        raise AssertionError(f"header used size {used:#x} != max FAT end {max_fat_end:#x}")
    if any(b != 0xFF for b in new_bytes[used:]):
        raise AssertionError(f"non-0xFF padding after used size {used:#x}")

    icon_off = struct.unpack_from("<I", new_bytes, 0x068)[0]
    orig_icon = bytes(orig_rom.iconBanner)
    if new_bytes[icon_off:icon_off + len(orig_icon)] != orig_icon:
        raise AssertionError(f"icon/banner at {icon_off:#x} does not match orig iconBanner")

    hdr_crc = struct.unpack_from("<H", new_bytes, 0x15E)[0]
    want_crc = nds_common.crc16(new_bytes[:0x15E])
    if hdr_crc != want_crc:
        raise AssertionError(f"header CRC16 {hdr_crc:#06x} != computed {want_crc:#06x}")


def _walk_script_skeleton(data, pos, limit, what):
    """Extract ordered (op, non_text_bytes) command skeleton from one script, ignoring text lengths and payloads."""
    count = struct.unpack_from("<H", scriptio._need(data, pos, 2, limit, what), 0)[0]
    pos += 2
    ops = []
    for _ in range(count):
        op_pos = pos
        op = scriptio._need(data, pos, 1, limit, what)[0]
        pos += 1
        if op in (0x03, 0x1E):
            hdr = scriptio._need(data, pos, 3, limit, what)  # chara_id, face_raw, has_name
            pos += 3
            if hdr[2] not in (0, 1):
                raise ValueError(f"{what}: bad has_name {hdr[2]} at {op_pos:#x}")
            if hdr[2]:
                nlen = scriptio._need(data, pos, 1, limit, what)[0]
                pos += 1
                scriptio._need(data, pos, nlen, limit, what)
                pos += nlen
            mlen = scriptio._need(data, pos, 1, limit, what)[0]
            pos += 1
            scriptio._need(data, pos, mlen, limit, what)
            pos += mlen
            ops.append((op, hdr))
        elif op == 0x3A:
            c = scriptio._need(data, pos, 1, limit, what)[0]
            pos += 1
            labels = scriptio._need(data, pos, c, limit, what)
            pos += c
            for _i in range(c):
                slen = scriptio._need(data, pos, 1, limit, what)[0]
                pos += 1
                scriptio._need(data, pos, slen, limit, what)
                pos += slen
            ops.append((op, bytes([c]) + labels))
        elif op == 0x02:
            end = scriptio._skip_if(data, pos + 3, limit, what)
            ops.append((op, data[pos:end]))
            pos = end
        elif op in (0x3C, 0x8D, 0xA2):
            n = scriptio._need(data, pos, 1, limit, what)[0]
            end = pos + 1 + n
            ops.append((op, scriptio._need(data, pos, 1 + n, limit, what)))
            pos = end
        elif op == 0x8A:
            scriptio._need(data, pos, 3, limit, what)
            n = data[pos + 2]
            end = pos + 3 + n * 7
            ops.append((op, scriptio._need(data, pos, end - pos, limit, what)))
            pos = end
        elif op == 0x8C:
            scriptio._need(data, pos, 4, limit, what)
            n = data[pos + 3]
            end = pos + 4 + n * 4
            ops.append((op, scriptio._need(data, pos, end - pos, limit, what)))
            pos = end
        elif op in scriptio.FIXED_SIZES:
            sz = scriptio.FIXED_SIZES[op]
            ops.append((op, scriptio._need(data, pos, sz, limit, what)))
            pos += sz
        else:
            raise ValueError(f"{what}: invalid opcode {op:#x} at {op_pos:#x}")
    return count, ops, pos


def script_command_skeleton(path, data):
    """Independent structural fingerprint of all non-text script bytes: pack IDs, op counts, opcodes,
    speaker/face/custom-name flags, choice destination labels, and all fixed/variable control operands."""
    if path.startswith("_Data/Script/Examen/") or path.startswith("_Data/Script/Trial/"):
        n = struct.unpack_from("<H", scriptio._need(data, 0, 2, len(data), path), 0)[0]
        pos = 2
        subs = []
        for k in range(n):
            byte_size, script_id = struct.unpack_from("<HH", scriptio._need(data, pos, 4, len(data), path), 0)
            pos += 4
            if pos + byte_size > len(data):
                raise ValueError(f"{path}#{k}: sub overruns file")
            count, ops, end = _walk_script_skeleton(data, pos, pos + byte_size, f"{path}#{k}")
            if any(data[end:pos + byte_size]):
                raise ValueError(f"{path}#{k}: nonzero sub padding")
            subs.append((script_id, count, ops))
            pos += byte_size
        if any(data[pos:]):
            raise ValueError(f"{path}: nonzero pack tail")
        return ("pack", subs)
    count, ops, end = _walk_script_skeleton(data, 0, len(data), path)
    if any(data[end:]):
        raise ValueError(f"{path}: nonzero script tail")
    return ("plain", [(None, count, ops)])


def test_nitrofs_leaf_set_and_allowed_files(built_en):
    orig_rom, new_rom, orig_bytes, new_bytes, stats, _ = built_en
    assert len(new_bytes) == len(orig_bytes)

    # Full NDS header & boot metadata verification (0x0000..0x4000)
    check_nds_header(orig_bytes, new_bytes, orig_rom, new_rom)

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

    # Derive expected graphics targets from gfx/*.tsv + generators (NOT from remaining PNGs on disk)
    exp_by_group = gfx.expected_outputs()
    orig_files = lambda p: bytes(orig_rom.getFileByName(p))  # noqa: E731
    expected_edited_manifests = []
    gfx_targets = set()
    for man in sorted((ROOT / "gfx/out").rglob("*.json")):
        man_obj = json.loads(man.read_text(encoding="utf-8"))
        imgs = set(gfx.Source(man_obj, orig_files).images())
        if imgs & exp_by_group.get(man.parent.name, set()):
            expected_edited_manifests.append(man)
            gfx_targets.add(man_obj["char"])

    allowed_files = {"_Data/font/font.NFTR", gfx_dayinfo.DAT} | gfx_targets
    for n in orig_names:
        if n.startswith("_Data/Script/") and n not in scriptio.LEGACY_UNUSED_SET:
            allowed_files.add(n)
        elif scriptio.table_kind(n):
            allowed_files.add(n)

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
    assert stats["gfx_files_patched"] == len(expected_edited_manifests) == 176
    assert gfx_targets.issubset(set(changed))
    for n in scriptio.LEGACY_UNUSED_SET:
        assert n not in changed
    for n in changed:
        assert not n.startswith("_Data/ASRData/")


def test_graphics_manifests_and_final_rom_cells(built_en):
    """Verify every required graphic from gfx/*.tsv and tools/gfx_*.py is present, accounted for,
    renders pixel-identically from the FINAL built ROM, and differs from the original JP ROM."""
    orig_rom, new_rom, _, _, stats, _ = built_en
    orig_files = lambda p: bytes(orig_rom.getFileByName(p))  # noqa: E731
    new_files = lambda p: bytes(new_rom.getFileByName(p))  # noqa: E731

    exp_by_group = gfx.expected_outputs()
    total_required = sum(len(v) for v in exp_by_group.values())
    assert total_required == 306

    seen_required = {g: set() for g in exp_by_group}
    manifests = sorted((ROOT / "gfx/out").rglob("*.json"))
    assert len(manifests) == 184

    mismatches = []
    unchanged_vs_jp = []
    for man_path in manifests:
        group = man_path.parent.name
        man = json.loads(man_path.read_text(encoding="utf-8"))
        new_src = gfx.Source(man, new_files)
        orig_src = gfx.Source(man, orig_files)
        imgs = new_src.images()
        req = set(imgs) & exp_by_group.get(group, set())
        seen_required.setdefault(group, set()).update(req)
        unt_entry = gfx.INTENTIONALLY_UNTOUCHED.get((group, man_path.stem))
        unt = unt_entry[0] if unt_entry else set()

        for i, png in enumerate(imgs):
            if png not in req:
                assert i in unt, f"{group}/{man_path.stem}: cell {i} ({png}) unaccounted"
                continue
            p = man_path.parent / png
            assert p.is_file(), f"required redrawn image missing: {p}"
            want_im = Image.open(p).convert("RGBA")
            got_im = new_src.render(i)
            orig_im = orig_src.render(i)
            assert got_im.size == want_im.size, f"{png}: size mismatch {got_im.size} != {want_im.size}"
            wa = np.asarray(want_im)
            ga = np.asarray(got_im)
            vis = (wa[..., 3] >= 128) | (ga[..., 3] >= 128)
            diff = int(np.count_nonzero(vis & np.any(wa != ga, axis=-1)))
            if diff:
                mismatches.append((f"{group}/{png}", diff))
            if got_im.tobytes() == orig_im.tobytes():
                unchanged_vs_jp.append(f"{group}/{png}")

    for group, req_pngs in sorted(exp_by_group.items()):
        assert req_pngs == seen_required.get(group, set()), f"{group}: unowned expected PNGs"
    assert mismatches == [], f"final ROM cells differ from expected PNGs: {mismatches[:10]}"
    assert unchanged_vs_jp == [], f"required cells unchanged vs JP ROM: {unchanged_vs_jp[:10]}"
    assert stats["gfx_files_patched"] == 176


def test_missing_chapter_art_fails_strict_import(tmp_path):
    """Regression: hiding Chapter 1 title PNGs named in gfx/chapter_cards.tsv:4-5 MUST fail strict import."""
    orig_rom = ndspy.rom.NintendoDSRom.fromFile(str(build.ORIG))
    files = lambda p: bytes(orig_rom.getFileByName(p))  # noqa: E731

    # 1. Single-manifest strict check with c02/c03 missing
    iso_cc = tmp_path / "chapter_cards"
    iso_cc.mkdir()
    man_src = ROOT / "gfx/out/chapter_cards/ChapterTitleObject_01_00.json"
    shutil.copy2(man_src, iso_cc / man_src.name)
    for c in (0, 1):
        name = f"ChapterTitleObject_01_00_c{c:02d}.png"
        shutil.copy2(ROOT / "gfx/out/chapter_cards" / name, iso_cc / name)
    req = {f"ChapterTitleObject_01_00_c{c:02d}.png" for c in range(4)}
    _, _, problems = gfx.apply_manifest(iso_cc / man_src.name, files, report=False, required=req, untouched=set())
    assert any("ChapterTitleObject_01_00_c02.png: required redrawn image is missing" in p for p in problems)
    assert any("ChapterTitleObject_01_00_c03.png: required redrawn image is missing" in p for p in problems)

    # 2. Full apply_all(..., strict=True) on an isolated out_dir with chapter_cards missing c02/c03 raises ValueError
    iso_out = tmp_path / "gfx_out"
    dst_cc = iso_out / "chapter_cards"
    dst_cc.mkdir(parents=True)
    for f in (ROOT / "gfx/out/chapter_cards").iterdir():
        if f.is_file() and f.name not in ("ChapterTitleObject_01_00_c02.png", "ChapterTitleObject_01_00_c03.png"):
            shutil.copy2(f, dst_cc / f.name)
    with pytest.raises(ValueError, match="ChapterTitleObject_01_00_c02.png"):
        gfx.apply_all(orig_rom, report=False, strict=True, out_dir=iso_out)


def test_rebuilt_scripts_tables_exact_payloads_and_counts(built_en):
    """Verify every rebuilt script and table span matches its exact encoded source in script/*.json,
    and verify actual per-table and per-script replacement counts reported by tools/insert.py."""
    orig_rom, new_rom, _, _, stats, _ = built_en
    assert stats["tables_patched"] == 84
    assert stats["nftr_patched"] is True

    script_tbl, text_tbl = insert.load_encode_tables("en")
    by_file_entries = {}
    expected_per_table = {}
    expected_per_script = {}
    for p in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(p.read_text(encoding="utf-8")):
            by_file_entries.setdefault(e["file"], []).append(e)
            if e["status"] != "data" and e.get("en"):
                f = e["file"]
                if f.startswith("_Data/Script/"):
                    expected_per_script[f] = expected_per_script.get(f, 0) + 1
                elif f != "arm9.bin":
                    expected_per_table[f] = expected_per_table.get(f, 0) + 1

    # Assert exact actual per-table & per-script replacement counts (all 84 tables + all live scripts)
    assert stats["per_table_replaced"] == expected_per_table
    assert len(stats["per_table_replaced"]) == 84
    assert stats["per_script_replaced"] == expected_per_script
    assert stats["replaced_entries"] == (
        sum(expected_per_table.values()) + sum(expected_per_script.values()) + stats["arm9_strings_relocated"]
    )

    mismatches = []
    names = sorted(new_rom.filenames.filenameOf(i) for i in range(len(new_rom.files)))
    for n in names:
        orig_data = bytes(orig_rom.files[orig_rom.filenames.idOf(n)])
        new_data = bytes(new_rom.files[new_rom.filenames.idOf(n)])
        if n.startswith("_Data/Script/") and n not in scriptio.LEGACY_UNUSED_SET:
            orig_spans, _ = scriptio.parse_script_file(n, orig_data)
            new_spans, _ = scriptio.parse_script_file(n, new_data)
            assert script_command_skeleton(n, new_data) == script_command_skeleton(n, orig_data), (
                f"{n}: script command/control-flow bytes changed"
            )
            tbl = script_tbl
        elif scriptio.table_kind(n):
            orig_spans, _ = scriptio.parse_table_file(n, orig_data)
            new_spans, _ = scriptio.parse_table_file(n, new_data)
            assert [s.meta for s in new_spans] == [s.meta for s in orig_spans], (
                f"{n}: table metadata changed"
            )
            tbl = text_tbl
        else:
            continue

        expected = by_file_entries.get(n, [])
        assert len(new_spans) == len(orig_spans) == len(expected), (
            f"{n}: span count new={len(new_spans)} orig={len(orig_spans)} json={len(expected)}"
        )
        for osp, nsp, exp in zip(orig_spans, new_spans, expected):
            if exp["status"] != "data" and exp.get("en"):
                want_raw = tbl.encode(exp["en"])
                if nsp.raw != want_raw:
                    mismatches.append((exp["id"], nsp.raw.hex(), want_raw.hex()))
            else:
                if nsp.raw != osp.raw:
                    mismatches.append((exp["id"], nsp.raw.hex(), osp.raw.hex()))

    assert mismatches == [], f"rebuilt payload mismatches ({len(mismatches)}): {mismatches[:10]}"


def test_independent_rom_jp_left_scan(built_en, tmp_path):
    """Independent ROM-side jp_left.py scan across arm9.bin (.text, .rodata, Autoload[2]), arm7.bin,
    ARM9 overlays, ALL non-extracted NitroFS files, and ALL rebuilt translated text payloads."""
    _, new_rom, _, _, _, _ = built_en
    jp_left_py = Path(SKILL) / "scripts/jp_left.py"
    py = [sys.executable, "-X", "utf8", str(jp_left_py)]

    # 1. arm9.bin whole binary (--sjis --min 4) with verified per-run .text known list
    a9_path = tmp_path / "arm9.bin"
    a9_bytes = bytes(new_rom.arm9)
    a9_path.write_bytes(a9_bytes)
    r1 = subprocess.run(
        py + [str(a9_path), "--sjis", "--min", "4", "--known", str(ROOT / "docs/jp_left_known.txt")],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert r1.returncode == 0, f"arm9 jp_left (--sjis --min 4) found unexpected runs:\n{r1.stdout}\n{r1.stderr}"

    # 2. arm9.bin .rodata + ITCM/DTCM + Autoload[2] with strict --kanji-runs --min 2
    r2 = subprocess.run(
        py + [
            str(a9_path), "--sjis", "--kanji-runs", "--min", "2",
            "--range", f"108000-{len(a9_bytes) - 1:X}",
            "--known", str(ROOT / "docs/jp_left_rodata_known.txt"),
        ],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert r2.returncode == 0, f"arm9 rodata/autoload2 jp_left (--kanji-runs --min 2) failed:\n{r2.stdout}\n{r2.stderr}"

    # 3. arm7.bin and all ARM9 overlays (--sjis --min 4): 0 hits
    for label, blob in [("arm7", bytes(new_rom.arm7))] + [
        (f"overlay_{k}", bytes(ov.data)) for k, ov in sorted(new_rom.loadArm9Overlays().items())
    ]:
        runs = [
            (s, blob[s:e].decode("shift_jis", "replace"))
            for s, e in jp_left.scan(blob, jp_left.sjis_char, 0, len(blob), 4)
            if jp_left.text_like(blob[s:e].decode("shift_jis", "replace"))
        ]
        assert runs == [], f"{label} has unexpected SJIS runs: {runs[:5]}"

    # 4. ALL non-extracted non-gfx/audio/font NitroFS files (outside extractor's list)
    extracted = set()
    for p in (ROOT / "script").rglob("*.json"):
        for e in json.loads(p.read_text(encoding="utf-8")):
            extracted.add(e["file"])
    skip_ext = (".NCGR", ".NCBR", ".NCLR", ".NCER", ".NSCR", ".NANR", ".NMAR", ".NMCR", ".SDAT", ".sdat", ".NFTR", ".mods")
    non_ext_hits = {}
    for i in range(len(new_rom.files)):
        n = new_rom.filenames.filenameOf(i)
        if n in extracted or n.endswith(skip_ext):
            continue
        data = bytes(new_rom.files[i])
        runs = [
            (s, data[s:e].decode("shift_jis", "replace"))
            for s, e in jp_left.scan(data, jp_left.sjis_char, 0, len(data), 4)
            if jp_left.text_like(data[s:e].decode("shift_jis", "replace"))
        ]
        if runs:
            non_ext_hits[n] = runs[0]
    unexpected_files = set(non_ext_hits) - EXPECTED_UNUSED_JP_FILES
    assert unexpected_files == set(), (
        f"unexpected non-extracted NitroFS files with JP text: "
        f"{[(f, non_ext_hits[f]) for f in sorted(unexpected_files)[:10]]}"
    )

    # 5. All rebuilt translated script & table display payloads walked in exact SJIS steps
    #    (prevents false cross-boundary matches between 2-byte en.tbl symbols while catching any 1+ kana/kanji char)
    keep_path = ROOT / "script/keep_jp.txt"
    kept = {
        ln.split()[0] for ln in keep_path.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.startswith("#")
    } if keep_path.exists() else set()
    by_file = {}
    for p in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(p.read_text(encoding="utf-8")):
            by_file.setdefault(e["file"], []).append(e)

    ctrl_re = re.compile(rb"\x1b(?:\x14\x1b.|\x1e\x1b..|.)", re.S)
    leftover = []
    for n, expected in sorted(by_file.items()):
        if n == "arm9.bin":
            continue
        data = bytes(new_rom.files[new_rom.filenames.idOf(n)])
        spans, _ = (
            scriptio.parse_script_file(n, data)
            if n.startswith("_Data/Script/")
            else scriptio.parse_table_file(n, data)
        )
        for sp, exp in zip(spans, expected):
            if exp["status"] == "data" or exp["id"] in kept:
                continue
            raw = ctrl_re.sub(b"", sp.raw)
            i = 0
            while i < len(raw):
                if jp_left.sjis_char_hw(raw, i):
                    leftover.append((exp["id"], raw[i:i + 8].decode("cp932", "replace")))
                    break
                i += 2 if (raw[i] >= 0x81 and raw[i] <= 0x9F) or raw[i] >= 0xE0 else 1
    assert leftover == [], f"unexpected Japanese in rebuilt payloads ({len(leftover)}): {leftover[:10]}"


def test_width_lint_regressions():
    """Regressions for drawn dash/var width accounting (with text after dash) and Summon Room caller tables."""
    # Finding 1: prose following {dash_l}{dash_mid}{dash_r} must count 3x12 = 36 px
    msg_entry = {"id": "reg:dash", "jp": "人{dash_l}{dash_mid}{dash_r}後", "max": 210, "box": "script_msg"}
    bad_dash = "sorts of people{dash_l}{dash_mid}{dash_r}taking turns, one after"
    assert batches.width(bad_dash, msg_entry) == 228
    assert any("228 px" in p for p in batches.width_problems(msg_entry, bad_dash))
    good_dash = "sorts of people--taking turns, one after"
    assert batches.width(good_dash, msg_entry) <= 210
    assert batches.width_problems(msg_entry, good_dash) == []

    # Finding 1: numeric variable {var:XXXX} must reserve 3 full-width digits (36 px)
    var_entry = {"id": "reg:var", "jp": "{var:0118}", "max": 100, "box": "script_msg"}
    assert batches.width("Points: {var:0118} total", var_entry) == (
        batches.font.text_width("Points: ０００ total", batches._WIDTHS)
    )
    assert batches.width_problems(var_entry, "Total Life Points: {var:0118}") != []

    # Finding 2: Summon Room Free Witch Check (0x0211AB48, x=135, 110 px) uses actual ExamenMember names
    arm9_by_id = {e["id"]: e for e in json.loads((ROOT / "script/arm9.json").read_text(encoding="utf-8"))}
    fwc = arm9_by_id["arm9.bin:0x0211AB48"]
    assert fwc["max"] == 110
    assert batches.width("Summon %s", fwc) == 122
    assert any("122 px with 'Akuji Nishimura'" in p for p in batches.width_problems(fwc, "Summon %s"))
    assert batches.width(fwc["en"], fwc) == 81
    assert batches.width_problems(fwc, fwc["en"]) == []

    # Finding 2: Summon Room Free Battle (0x0211AB80, x=116, 128 px) uses actual FreeBattleMember names
    fb = arm9_by_id["arm9.bin:0x0211AB80"]
    assert fb["box"] == "arm9_summon_confirm_fb" and fb["max"] == 128
    assert batches.width(fb["en"], fb) == 124
    assert batches.width_problems(fb, fb["en"]) == []
    assert any("Kamome Tomozato" in p for p in batches.width_problems(fb, "Challenge %s?"))
    assert any("sprintf buffer holds 127" in p for p in batches.width_problems(fb, "%s " + "x" * 115))

    # Save-slot printf prompts (0x02112254 / 0x0211225C) still expand %s as full-width digit
    sv1 = arm9_by_id["arm9.bin:0x02112254"]
    sv2 = arm9_by_id["arm9.bin:0x0211225C"]
    assert batches.is_printf_entry(sv1) and batches.is_printf_entry(sv2)
    assert batches.width(sv1["en"], sv1) == batches.font.text_width("Chapter ０", batches._WIDTHS) == 56
    assert batches.width(sv2["en"], sv2) == batches.font.text_width("Day ００", batches._WIDTHS) == 46

    # Minor 1: literal percentages in ordinary dialogue must NOT expand as printf conversions
    pct_off_entry = {
        "id": "Script/ScriptCharaData/Chapter01/37/01_3_020.dat:01A5:msg",
        "jp": "今日は20％オフ！", "max": 210, "box": "script_msg",
    }
    pct_off_line = "20% off. That's why everyone's"
    assert not batches.is_printf_entry(pct_off_entry)
    assert batches.width(pct_off_line, pct_off_entry) == 157
    assert export_boxes.as_drawn(pct_off_line, pct_off_entry) == pct_off_line

    pct_fruit_entry = {
        "id": "Script/ScriptCharaData/Chapter07/42/01_3_050.dat:030D:msg",
        "jp": "100％果汁ジュース！", "max": 210, "box": "script_msg",
    }
    pct_fruit_line = "Nothing beats 100% fruit juice"
    assert not batches.is_printf_entry(pct_fruit_entry)
    assert batches.width(pct_fruit_line, pct_fruit_entry) == batches.font.text_width(pct_fruit_line, batches._WIDTHS)
    assert export_boxes.as_drawn(pct_fruit_line, pct_fruit_entry) == pct_fruit_line

    # Phase 7 review Important 1: retained line of 18 full-width ellipses (empty en) must fail check_all
    retained_entries = {
        "reg:ell18": {"id": "reg:ell18", "jp": "…" * 18, "en": "", "max": 210, "box": "script_msg", "status": "todo"},
    }
    assert batches.check_all(retained_entries, [], strict=False) == 1


def test_nds_header_and_script_control_flow_mutations_rejected(built_en):
    """Negative tests for Phase 7 review Important 2: mutating ARM9 entry point in the NDS header,
    swapping choice destination labels, changing speaker ID, or changing a PackScript ID must all fail."""
    orig_rom, new_rom, orig_bytes, new_bytes, _, _ = built_en

    # 1. Mutate ARM9 entry point at ROM offset 0x24 from 0x02000800 to 0x02000804 (even with valid recomputed CRC16)
    bad_hdr = bytearray(new_bytes)
    assert struct.unpack_from("<I", bad_hdr, 0x24)[0] == 0x02000800
    struct.pack_into("<I", bad_hdr, 0x24, 0x02000804)
    struct.pack_into("<H", bad_hdr, 0x15E, nds_common.crc16(bad_hdr[:0x15E]))
    with pytest.raises(AssertionError, match="0x24"):
        check_nds_header(orig_bytes, bytes(bad_hdr), orig_rom, new_rom)

    # 2. Swap choice labels 2 and 3 in rebuilt _Data/Script/Logue/Chapter00/00_0_000.dat
    script_name = "_Data/Script/Logue/Chapter00/00_0_000.dat"
    orig_script = bytes(orig_rom.files[orig_rom.filenames.idOf(script_name)])
    new_script = bytearray(new_rom.files[new_rom.filenames.idOf(script_name)])
    new_spans, _ = scriptio.parse_script_file(script_name, bytes(new_script))
    choice_op = next(s.meta["op_pos"] for s in new_spans if s.meta["op"] == 0x3A and s.meta["choice_count"] >= 3)
    assert new_script[choice_op] == 0x3A
    # Swap labels[1] and labels[2] (choice labels 2 and 3, 1-indexed)
    a, b = new_script[choice_op + 3], new_script[choice_op + 4]
    assert a != b
    new_script[choice_op + 3], new_script[choice_op + 4] = b, a
    assert script_command_skeleton(script_name, bytes(new_script)) != script_command_skeleton(script_name, orig_script)

    # 3. Mutate speaker chara_id on the first 0x03/0x1E command
    spk_script = bytearray(new_rom.files[new_rom.filenames.idOf(script_name)])
    msg_op = next(s.meta["op_pos"] for s in new_spans if s.meta["op"] in (0x03, 0x1E))
    spk_script[msg_op + 1] ^= 1
    assert script_command_skeleton(script_name, bytes(spk_script)) != script_command_skeleton(script_name, orig_script)

    # 4. Mutate a PackScript sub-script ID
    pack_name = "_Data/Script/Examen/PackScript17.dat"
    orig_pack = bytes(orig_rom.files[orig_rom.filenames.idOf(pack_name)])
    bad_pack = bytearray(new_rom.files[new_rom.filenames.idOf(pack_name)])
    bad_pack[4] ^= 1  # sub 0 script_id low byte (header: u16 n, u16 byte_size, u16 script_id)
    assert script_command_skeleton(pack_name, bytes(bad_pack)) != script_command_skeleton(pack_name, orig_pack)
