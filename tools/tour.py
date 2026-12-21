"""Phase 8 QA tour, stress-save generator, and full string-viewer coverage runner.

    python -X utf8 tools/tour.py stress-saves
    python -X utf8 tools/tour.py tour --rom build/majo_duo_en.nds --out work/qa/tour [--scenes a,b]
    python -X utf8 tools/tour.py tour --rom "rom/Doki Doki Majo Shinpan Duo (Japan).nds" --out work/qa/tour_jp
    python -X utf8 tools/tour.py widest --rom build/majo_duo_en.nds --out work/qa/tour
    python -X utf8 tools/tour.py cover --rom build/majo_duo_en.nds --out work/qa/cover

Built on $SKILL/scripts/pool.py (worker cap, timeout process-tree kill, 1 retry, hash skip).
Produces matching <scene>.png (and <scene>_box.png for 2x dialogue box crops) in --out so
vqa.py --jp work/qa/tour_jp pairs every English sheet with its Japanese twin.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import pool  # noqa: E402
import ndspy.rom  # noqa: E402
import scriptio  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU_PY = str(Path(SCRIPTS) / "emu.py")
SHEET_PY = str(Path(SCRIPTS) / "sheet.py")
WARP_LUA = str(ROOT / "tools" / "debug" / "warp.lua")
VIEWER_LUA = str(ROOT / "tools" / "debug" / "viewer.lua")
SAVE_PY = str(ROOT / "tools" / "debug" / "save.py")
BASE_DSV = ROOT / "work" / "saves" / "base.dsv"
SAVES_DIR = ROOT / "work" / "saves"

# Scene definitions: (name, frames, shot_every, kind, extra_args)
# kind:
#   "dlg"   -> full sheet + 2x bottom dialogue-box crop sheet (<name>_box.png)
#   "trial" -> full sheet + 2x top-screen trial dialogue crop sheet (<name>_box.png)
#   "menu"  -> full-frame sheet at 2x (<= 2 frames) or 1x (3+ frames), deduped
#   "gfx"   -> full-frame zoomed sheet (2x) of key graphics frames, deduped
SCENES = [
    # Title & System Menus
    ("title", 900, 120, "gfx", []),
    ("option", 900, 120, "menu", []),
    ("option_sound", 1000, 120, "menu", []),
    ("title_load", 900, 120, "menu", []),
    ("save_menu", 900, 120, "menu", []),
    ("save_confirm", 1050, 100, "menu", []),
    ("load_menu", 900, 120, "menu", []),
    ("ch_end_save", 900, 120, "menu", []),
    ("clear_save", 900, 120, "menu", []),
    ("system_unlock", 1050, 100, "gfx", []),

    # Opening Prologue Slides & All 8 Chapter Title Cards
    ("prologue", 2400, 150, "gfx", ["--mash", "45"]),
    ("prologue_custom", 1500, 100, "dlg", ["--var", "FAST=1"]),
    ("ch1_card", 1360, 120, "gfx", []),
    ("ch2_card", 1360, 120, "gfx", []),
    ("ch3_card", 1360, 120, "gfx", []),
    ("ch4_card", 1360, 120, "gfx", []),
    ("ch5_card", 1360, 120, "gfx", []),
    ("ch6_card", 1360, 120, "gfx", []),
    ("ch7_card", 1360, 120, "gfx", []),
    ("ch8_card", 1360, 120, "gfx", []),

    # Adventure Dialogue, Choice, Backlog, Search, Map, Banners, Menus & Items
    ("adv_talk", 1100, 80, "dlg", []),
    ("adv_choice", 1050, 90, "dlg", []),
    ("adv_backlog", 1200, 100, "dlg", []),
    ("adv_choice_backlog", 1450, 100, "dlg", []),
    ("adv_search", 1100, 100, "gfx", []),
    ("adv_map", 1000, 120, "gfx", []),
    ("adv_map_1", 1000, 150, "gfx", []),
    ("adv_map_2", 1000, 150, "gfx", []),
    ("adv_map_3", 1000, 150, "gfx", []),
    ("adv_map_4", 1000, 150, "gfx", []),
    ("adv_map_5", 1000, 150, "gfx", []),
    ("adv_map_6", 1000, 150, "gfx", []),
    ("day_am", 1000, 150, "gfx", []),
    ("day_pm", 1000, 150, "gfx", []),
    ("day_after", 1000, 150, "gfx", []),
    ("adv_menu", 1050, 100, "menu", []),
    ("adv_data", 1150, 100, "gfx", []),
    ("adv_item", 1150, 100, "menu", []),
    ("adv_move", 1000, 150, "gfx", []),
    ("adv_move_a1", 1000, 150, "gfx", []),
    ("adv_move_a2", 1000, 150, "gfx", []),
    ("adv_move_a3", 1000, 150, "gfx", []),
    ("adv_move_a4", 1000, 150, "gfx", []),
    ("adv_move_a5", 1000, 150, "gfx", []),
    ("adv_move_a6", 1000, 150, "gfx", []),

    # Core Gameplay Modes (Witch Check, Trial, Boss, Summon Room)
    ("witch_check", 1050, 100, "menu", []),
    ("witch_check_yesno", 1300, 100, "menu", []),
    ("trial", 1050, 100, "menu", []),
    ("trial_msg", 1250, 80, "trial", []),
    ("trial_item", 1150, 100, "gfx", []),
    ("trial_select", 1050, 120, "menu", []),
    ("boss", 1150, 60, "gfx", []),
    ("boss_sophy", 1150, 60, "gfx", []),
    ("boss_kamome", 1150, 60, "gfx", []),
    ("boss_nami", 1150, 60, "gfx", []),
    ("boss_rekka", 1150, 60, "gfx", []),
    ("summon_examen", 1050, 120, "menu", []),
    ("summon_battle", 1050, 120, "menu", []),
    ("examen_select", 1300, 90, "dlg", []),
    ("free_battle_select", 1300, 90, "dlg", []),

    # Extras, Gallery, Survival, Free Modes, Game Over, Credits
    ("extra_mode", 1050, 120, "menu", []),
    ("extra_entry", 1250, 90, "dlg", []),
    ("gallery", 1050, 120, "menu", []),
    ("gallery_entry", 1150, 100, "gfx", []),
    ("free_trial", 1050, 120, "gfx", []),
    ("free_battle", 1050, 120, "menu", []),
    ("survival_mode", 1100, 80, "gfx", []),
    ("survival_rank", 1050, 120, "gfx", []),
    ("survival_titles", 1100, 120, "gfx", []),
    ("gameover", 1050, 120, "gfx", []),
    ("credits", 1400, 180, "gfx", []),

    # Event CGs with redrawn text & Item Close-up Cards
    ("cg_53", 1200, 80, "dlg", ["--var", "FAST=1"]),
    ("cg_28", 1200, 80, "dlg", ["--var", "FAST=1"]),
    ("cg_57", 1200, 80, "dlg", ["--var", "FAST=1"]),
    ("cg_33_50", 1600, 80, "dlg", ["--var", "FAST=1"]),
    ("item_card_99_26", 1300, 80, "dlg", ["--var", "FAST=1"]),
]

# Stress-save cold-boot menu tours (no warp.lua; boot directly from edited saves!)
# (name, sav_filename, route_str, shot_every, crop_box_or_None)
STRESS_SCENES = [
    (
        "stress_load",
        "stress_multislot.dsv",
        "500 -;8 t128,76;180 -;6 down;80 -;6 down;80 -;6 down;80 -",
        80,
        "0,192,256,192",
    ),
    (
        "stress_adv_item",
        "stress_ch0_widest.dsv",
        "500 -;8 t128,76;180 -;6 a;90 -;6 a;240 -;8 t238,176;80 -;8 t184,62;90 -;6 down;50 -;6 down;50 -;6 down;50 -;6 down;50 -",
        70,
        "0,192,256,192",
    ),
    (
        "stress_adv_menu_ch7",
        "stress_ch6_late.dsv",
        "500 -;8 t128,76;180 -;6 a;90 -;6 a;240 -;8 t238,176;80 -;8 t72,62;90 -;8 t238,176;80 -;8 t190,145;90 -",
        80,
        "0,192,256,192",
    ),
    (
        "stress_extra",
        "stress_ch7_clear.dsv",
        "500 -;8 t128,128;150 -;8 t128,76;150 -;6 down;50 -;6 down;50 -;6 down;50 -",
        80,
        "0,192,256,192",
    ),
]


def file_sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()[:12]


def make_stress_saves():
    if not BASE_DSV.is_file():
        sys.exit(f"missing base save {BASE_DSV}; run tools/debug/check_debug.py first")
    SAVES_DIR.mkdir(parents=True, exist_ok=True)
    # Each chapter's ItemCaption_0N.dat has valid item icons (Ch0: 1..6, Ch3: 1..3, Ch6: 1..3, Ch7: 1..5)
    specs = [
        ("stress_ch0_widest.dsv", ["--slot", "0", "--chapter", "0", "--day", "0", "--time", "0", "--items", "1,2,3,4,5,6", "--unlock-all"]),
        ("stress_ch3_mid.dsv", ["--slot", "0", "--chapter", "3", "--day", "11", "--time", "1", "--items", "1,2,3", "--unlock-all"]),
        ("stress_ch6_late.dsv", ["--slot", "0", "--chapter", "6", "--day", "98", "--time", "2", "--items", "1,2,3", "--unlock-all"]),
        ("stress_ch7_clear.dsv", ["--slot", "0", "--chapter", "7", "--day", "14", "--time", "2", "--clear", "0", "--items", "1,2,3,4,5", "--unlock-all"]),
    ]
    for fname, flags in specs:
        out = SAVES_DIR / fname
        r = subprocess.run(PY + [SAVE_PY, str(BASE_DSV), "-o", str(out), *flags], cwd=ROOT)
        if r.returncode:
            return r.returncode
        r2 = subprocess.run(PY + [SAVE_PY, str(out), "--verify"], cwd=ROOT)
        if r2.returncode:
            return r2.returncode
    # Also populate slot 1 of stress_ch7_clear.dsv with Game Cleared so slot 0 boots adv_map while slot 1 shows Clear
    r = subprocess.run(PY + [SAVE_PY, str(SAVES_DIR / "stress_ch7_clear.dsv"), "-o", str(SAVES_DIR / "stress_ch7_clear.dsv"),
                             "--copy-from", "0", "--slot", "1", "--chapter", "7", "--day", "14", "--time", "2", "--clear", "1"], cwd=ROOT)
    if r.returncode:
        return r.returncode

    # Build a 6-slot populated save showing every save-slot label variant on one screen
    multi = SAVES_DIR / "stress_multislot.dsv"
    shutil.copyfile(SAVES_DIR / "stress_ch0_widest.dsv", multi)
    slot_specs = [
        (1, ["--chapter", "3", "--day", "11", "--time", "1", "--items", "1,2,3"]),
        (2, ["--chapter", "6", "--day", "98", "--time", "2", "--items", "1,2,3"]),
        (3, ["--chapter", "7", "--day", "14", "--time", "2", "--clear", "1", "--items", "1,2,3,4,5"]),
        (4, ["--chapter", "1", "--day", "4", "--time", "0", "--items", "1,2,3,4"]),
        (5, ["--chapter", "5", "--day", "7", "--time", "2", "--items", "1,2,3"]),
    ]
    for sl, flags in slot_specs:
        r = subprocess.run(PY + [SAVE_PY, str(multi), "-o", str(multi), "--copy-from", "0", "--slot", str(sl), *flags], cwd=ROOT)
        if r.returncode:
            return r.returncode
    r = subprocess.run(PY + [SAVE_PY, str(multi), "--verify"], cwd=ROOT)
    return r.returncode


def dedupe_frames(frames, min_frame=0):
    """Keep only non-black, distinct frames (starting at min_frame), always keeping final if distinct."""
    kept = []
    prev_bytes = None
    for p in frames:
        stem = p.stem
        if stem.startswith("f") and stem[1:].isdigit() and int(stem[1:]) < min_frame:
            continue
        im = Image.open(p).convert("RGB")
        # Skip pure black/white transition frames
        ext = im.getextrema()
        if all(lo == hi for lo, hi in ext):
            continue
        b = im.tobytes()
        if b != prev_bytes:
            kept.append(p)
            prev_bytes = b
    return kept


def build_sheets_for_scene(scene_dir, out_dir, name, kind, crop_box=None):
    raw_frames = sorted(scene_dir.glob("f*.png"))
    final_png = scene_dir / "final.png"
    if final_png.is_file():
        raw_frames.append(final_png)
    # Skip boot/logo frames (< 600) for warped scenes; stress saves start shooting at frame 500+
    min_f = 500 if name.startswith("stress_") else 650
    frames = dedupe_frames(raw_frames, min_frame=min_f)
    if not frames and final_png.is_file():
        frames = [final_png]
    if not frames:
        raise RuntimeError(f"{name}: no frames captured in {scene_dir}")
    # Pick at most 4 key distinct frames (preserving first, mid-action, and final steady state)
    # and render EVERY sheet at --zoom 2 --cols 2 so 8-10px pixel text is 100% readable letter-by-letter!
    if len(frames) > 4:
        # Bias toward the settled/later frames after warp transitions
        settled = frames[1:] if len(frames) >= 5 else frames
        idxs = sorted({round(i * (len(settled) - 1) / 3) for i in range(4)})
        key_frames = [settled[i] for i in idxs]
    else:
        key_frames = list(frames)

    sheet_main = out_dir / f"{name}.png"
    cols = min(len(key_frames), 2)
    cmd = PY + [SHEET_PY, *(str(p) for p in key_frames), "--zoom", "2", "--cols", str(cols), "--out", str(sheet_main)]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        raise RuntimeError(f"{name}: sheet.py failed ({r.returncode})")

    if kind == "dlg":
        # For dialogue box crops, keep up to 8 distinct frames at 2x
        dlg_frames = frames
        if len(dlg_frames) > 8:
            idxs = sorted({round(i * (len(dlg_frames) - 1) / 7) for i in range(8)})
            dlg_frames = [dlg_frames[i] for i in idxs]
        box_out = out_dir / f"{name}_box.png"
        r2 = subprocess.run(
            PY + [SHEET_PY, *(str(p) for p in dlg_frames), "--crop", "0,304,256,80", "--zoom", "2", "--cols", "2", "--out", str(box_out)],
            cwd=ROOT,
        )
        if r2.returncode:
            raise RuntimeError(f"{name}: dialogue crop sheet.py failed ({r2.returncode})")
    elif kind == "trial":
        dlg_frames = frames
        if len(dlg_frames) > 8:
            idxs = sorted({round(i * (len(dlg_frames) - 1) / 7) for i in range(8)})
            dlg_frames = [dlg_frames[i] for i in idxs]
        box_out = out_dir / f"{name}_box.png"
        r2 = subprocess.run(
            PY + [SHEET_PY, *(str(p) for p in dlg_frames), "--crop", "0,112,256,80", "--zoom", "2", "--cols", "2", "--out", str(box_out)],
            cwd=ROOT,
        )
        if r2.returncode:
            raise RuntimeError(f"{name}: trial crop sheet.py failed ({r2.returncode})")
    elif crop_box:
        box_out = out_dir / f"{name}_zoom.png"
        r2 = subprocess.run(
            PY + [SHEET_PY, *(str(p) for p in key_frames), "--crop", crop_box, "--zoom", "2", "--cols", "2", "--out", str(box_out)],
            cwd=ROOT,
        )
        if r2.returncode:
            raise RuntimeError(f"{name}: zoom crop sheet.py failed ({r2.returncode})")


def run_tour(rom_path, out_dir, selected=None, workers=None):
    rom_path = Path(rom_path).resolve()
    out_dir = Path(out_dir).resolve()
    runs_dir = out_dir / "_runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)

    rom_hash = file_sha1(rom_path)
    warp_hash = file_sha1(WARP_LUA)
    jobs = {}
    for name, frames, every, kind, extra in SCENES:
        jobs[name] = ("warp", frames, every, kind, extra, None, None)
    for name, sav, route, every, crop in STRESS_SCENES:
        sav_p = SAVES_DIR / sav
        if sav_p.is_file():
            jobs[name] = ("stress", 0, every, "menu", [], sav_p, (route, crop))

    names = list(jobs)
    if selected:
        want = set(selected)
        unknown = want - set(jobs)
        if unknown:
            sys.exit(f"unknown scenes: {sorted(unknown)}")
        names = [n for n in names if n in want]

    def key_fn(n):
        mode, frames, every, kind, extra, sav_p, rc = jobs[n]
        sav_h = file_sha1(sav_p) if sav_p else ""
        return f"v2_2x:{rom_hash}:{warp_hash}:{mode}:{frames}:{every}:{kind}:{extra}:{sav_h}:{rc}"

    def marker_fn(n):
        return runs_dir / n / "done"

    def cost_fn(n):
        mode, frames, *_ = jobs[n]
        return frames if mode == "warp" else 1600

    def run_one(n):
        mode, frames, every, kind, extra, sav_p, rc = jobs[n]
        sdir = runs_dir / n
        if sdir.exists():
            shutil.rmtree(sdir, ignore_errors=True)
        sdir.mkdir(parents=True, exist_ok=True)
        log = sdir / "pool.log"
        if mode == "warp":
            cmd = PY + [
                EMU_PY, str(rom_path),
                "--out", str(sdir),
                "--script", WARP_LUA,
                "--var", f"SCENE={n!r}",
                "--frames", str(frames),
                "--shot-every", str(every),
                "--stall", "180",
                "--smoke",
                *extra,
            ]
            crop = None
        else:
            route, crop = rc
            cmd = PY + [
                EMU_PY, str(rom_path),
                "--out", str(sdir),
                "--sav", str(sav_p),
                "--route-str", route,
                "--shot-every", str(every),
                "--stall", "180",
                "--smoke",
            ]
        code = pool.run_cmd(cmd, log, timeout=240)
        if code != 0:
            return code
        try:
            build_sheets_for_scene(sdir, out_dir, n, kind, crop_box=crop)
        except Exception as e:
            with open(log, "a", encoding="utf-8") as f:
                f.write(f"\nSHEET ERROR: {e}\n")
            return 2
        return 0

    res = pool.run_pool(names, run_one, workers=workers or min(8, pool.default_workers()),
                        key=key_fn, marker=marker_fn, retries=1, cost=cost_fn)
    ok = sum(v == "ok" for v in res.values())
    skip = sum(v == "skipped" for v in res.values())
    fail = {k: v for k, v in res.items() if v not in ("ok", "skipped")}
    print(f"tour {out_dir.name}: {ok} ok, {skip} skipped, {len(fail)} failed")
    for k, v in sorted(fail.items()):
        print(f"  FAIL {k}: {v} (log: {runs_dir / k / 'pool.log'})")
    return 1 if fail else 0


def run_widest(rom_path, out_dir):
    """Show the widest script_msg / trial_msg / script_name / chara_name strings in the real dialogue box at 2x."""
    rom_path = Path(rom_path).resolve()
    out_dir = Path(out_dir).resolve()
    runs_dir = out_dir / "_runs" / "widest_dialogue"
    runs_dir.mkdir(parents=True, exist_ok=True)

    # Extract exact built bytes from rom_path for the widest lines in script_msg and trial_msg
    import boxes_data  # noqa: E402
    import batches  # noqa: E402
    entries = batches.index()
    # Pick top 16 widest script_msg + top 8 widest with dashes/vars/ellipsis
    cands = []
    for k, e in entries.items():
        if e.get("status") == "data" or e.get("box") != "script_msg":
            continue
        txt = e.get("en") or e.get("jp", "")
        if not txt:
            continue
        w = max((batches.width(ln, e) for ln in batches.raw_lines(txt)), default=0)
        cands.append((w, k, e))
    cands.sort(key=lambda r: (-r[0], r[1]))
    picks = cands[:16]
    # Also include 4 of our shortened 204px ellipsis lines and 4 lines with {dash_l}/{var:}
    extra_ids = [
        "Script/ScriptCommonData/Examen/03_001.dat:005B:msg",
        "Script/ScriptCharaData/Chapter04/25/02_2_000.dat:00D3:msg",
        "Script/ScriptSceneData/Chapter08/18_00/00_009.dat:0765:msg",
        "Script/Examen/PackScript17.dat:1646:msg",
    ]
    seen = {k for _, k, _ in picks}
    for eid in extra_ids:
        if eid in entries and eid not in seen:
            picks.append((204, eid, entries[eid]))
            seen.add(eid)
    # Build lookup from ROM
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    by_file = {}
    for _, eid, e in picks:
        by_file.setdefault(e["file"], []).append((eid, e))

    rows = []
    for fpath, items in sorted(by_file.items()):
        data = bytes(rom.files[rom.filenames.idOf(fpath)])
        spans, _ = scriptio.parse_script_file(fpath, data)
        # Match by original JSON order within the file
        jpath = ROOT / "script" / scriptio.script_group(fpath)
        jentries = [x for x in json.loads(jpath.read_text(encoding="utf-8")) if x["file"] == fpath]
        span_by_id = {je["id"]: sp for je, sp in zip(jentries, spans)}
        for eid, e in items:
            sp = span_by_id[eid]
            cid = sp.meta.get("chara_id", 0)
            rows.append((eid, cid, sp.raw.hex()))

    tsv = runs_dir / "view_list.tsv"
    tsv.write_text("".join(f"{i}\t{c}\t{h}\n" for i, c, h in rows), encoding="utf-8", newline="\n")
    frames = 1000 + len(rows) * 6
    cmd = PY + [
        EMU_PY, str(rom_path),
        "--out", str(runs_dir),
        "--script", VIEWER_LUA,
        "--var", f"VIEW_LIST={str(tsv)!r}",
        "--var", "VIEW_SETTLE=4",
        "--frames", str(frames),
        "--smoke",
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        return r.returncode
    shots = sorted(runs_dir.glob("v*.png"))
    for idx in range(0, len(shots), 10):
        chunk = shots[idx:idx + 10]
        part = idx // 10 + 1
        out_png = out_dir / f"widest_dialogue_p{part:02d}_box.png"
        sr = subprocess.run(
            PY + [SHEET_PY, *(str(p) for p in chunk), "--crop", "0,304,256,80", "--zoom", "2", "--cols", "2", "--out", str(out_png)],
            cwd=ROOT,
        )
        if sr.returncode:
            return sr.returncode
    print(f"widest_dialogue: OK ({len(shots)} strings -> {out_dir})")
    return 0


def run_cover(rom_path, out_dir, chunks=16, workers=None):
    """Render ALL 70,271 non-data strings from the built ROM through CMsgWindow via viewer.lua,
    logging TEXT <hex_id> for textcover.py (0 waived)."""
    rom_path = Path(rom_path).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    strings_tsv = ROOT / "build" / "strings.tsv"
    if not strings_tsv.is_file():
        import build  # noqa: E402
        build.write_strings_tsv(strings_tsv)
    shutil.copyfile(strings_tsv, out_dir / "strings.tsv")

    id_to_hex = {}
    for ln in strings_tsv.read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#"):
            eid, hx = ln.split("\t", 1)
            id_to_hex[eid] = hx

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    arm9 = bytes(rom.arm9)
    # Parse ARM9 Autoload[2] payloads by following each relocated ref
    import arm9patch  # noqa: E402
    orig_rom = ndspy.rom.NintendoDSRom.fromFile(str(scriptio.ROM_PATH))
    orig_arm9 = bytes(orig_rom.arm9)
    orig_spans = {s.meta["va"]: s for s in scriptio.parse_arm9_refs(orig_arm9)}
    list_start_va, list_end_va = __import__("struct").unpack_from("<2I", arm9, arm9patch.MODULE_PARAMS_OFF)
    lstart = list_start_va - arm9patch.ARM9_BASE
    al2_va, al2_size, _ = __import__("struct").unpack_from("<3I", arm9, lstart + 24)
    al2_off = lstart - al2_size
    al2_bytes = arm9[al2_off:al2_off + al2_size]

    all_items = []  # (hex_id, chara_id, raw_bytes_for_cmsgwindow)
    by_file_json = {}
    for p in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(p.read_text(encoding="utf-8")):
            by_file_json.setdefault(e["file"], []).append(e)

    for fpath, jentries in sorted(by_file_json.items()):
        if fpath == "arm9.bin":
            for e in jentries:
                if e.get("status") == "data":
                    continue
                sp = orig_spans[e["va"]]
                ptr = __import__("struct").unpack_from("<I", arm9, sp.meta["refs"][0] - arm9patch.ARM9_BASE)[0]
                rel = ptr - al2_va
                nul = al2_bytes.find(b"\x00", rel)
                raw = al2_bytes[rel:nul].replace(b"\x0a", b"\x1b\x01")[:127]
                all_items.append((id_to_hex[e["id"]], 0, raw))
        else:
            data = bytes(rom.files[rom.filenames.idOf(fpath)])
            if fpath.startswith("_Data/Script/"):
                spans, _ = scriptio.parse_script_file(fpath, data)
            else:
                spans, _ = scriptio.parse_table_file(fpath, data)
            assert len(spans) == len(jentries), f"{fpath}: {len(spans)} != {len(jentries)}"
            for sp, e in zip(spans, jentries):
                if e.get("status") == "data":
                    continue
                raw = sp.raw if fpath.startswith("_Data/Script/") else sp.raw.replace(b"\x0a", b"\x1b\x01")
                cid = sp.meta.get("chara_id", 0) if fpath.startswith("_Data/Script/") else 0
                all_items.append((id_to_hex[e["id"]], cid, raw[:127]))

    assert len(all_items) == len(id_to_hex), f"items {len(all_items)} != strings.tsv {len(id_to_hex)}"
    rom_hash = file_sha1(rom_path)
    viewer_hash = file_sha1(VIEWER_LUA)
    per = (len(all_items) + chunks - 1) // chunks
    blocks = {}
    for i in range(chunks):
        part = all_items[i * per:(i + 1) * per]
        if part:
            blocks[f"block_{i:02d}"] = part

    def key_fn(bname):
        h = hashlib.sha1(f"v1:{rom_hash}:{viewer_hash}:".encode())
        for hx, cid, raw in blocks[bname]:
            h.update(f"{hx}:{cid}:".encode())
            h.update(raw)
        return h.hexdigest()[:16]

    def marker_fn(bname):
        return out_dir / bname / "done"

    def run_block(bname):
        bdir = out_dir / bname
        if bdir.exists():
            shutil.rmtree(bdir, ignore_errors=True)
        bdir.mkdir(parents=True, exist_ok=True)
        tsv = bdir / "view_list.tsv"
        part = blocks[bname]
        tsv.write_text("".join(f"{hx}\t{cid}\t{raw.hex()}\n" for hx, cid, raw in part), encoding="utf-8", newline="\n")
        frames = 1200 + len(part) * 2
        cmd = PY + [
            EMU_PY, str(rom_path),
            "--out", str(bdir),
            "--script", VIEWER_LUA,
            "--var", f"VIEW_LIST={str(tsv)!r}",
            "--var", "VIEW_SETTLE=1",
            "--var", "VIEW_NOSHOT=1",
            "--frames", str(frames),
            "--stall", "300",
        ]
        code = pool.run_cmd(cmd, bdir / "pool.log", timeout=600)
        if code != 0:
            return code
        # Verify every expected hex id was logged
        log = (bdir / "log.txt").read_text(encoding="utf-8", errors="replace")
        got = {ln.split()[1] for ln in log.splitlines() if ln.startswith("TEXT ")}
        want = {hx for hx, _, _ in part}
        if got != want:
            with open(bdir / "pool.log", "a", encoding="utf-8") as f:
                f.write(f"\nMISSING {len(want - got)} TEXT ids\n")
            return 2
        return 0

    res = pool.run_pool(list(blocks), run_block, workers=workers or min(8, pool.default_workers()),
                        key=key_fn, marker=marker_fn, retries=1)
    ok = sum(v == "ok" for v in res.values())
    skip = sum(v == "skipped" for v in res.values())
    fail = {k: v for k, v in res.items() if v not in ("ok", "skipped")}
    print(f"cover: {ok} ok, {skip} skipped, {len(fail)} failed ({len(all_items)} strings)")
    for k, v in sorted(fail.items()):
        print(f"  FAIL {k}: {v}")
    return 1 if fail else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stress-saves")
    p_t = sub.add_parser("tour")
    p_t.add_argument("--rom", required=True)
    p_t.add_argument("--out", required=True)
    p_t.add_argument("--scenes", help="comma-separated scene names")
    p_t.add_argument("--workers", type=int)
    p_w = sub.add_parser("widest")
    p_w.add_argument("--rom", required=True)
    p_w.add_argument("--out", required=True)
    p_c = sub.add_parser("cover")
    p_c.add_argument("--rom", required=True)
    p_c.add_argument("--out", required=True)
    p_c.add_argument("--chunks", type=int, default=16)
    p_c.add_argument("--workers", type=int)
    a = ap.parse_args(argv)
    if a.cmd == "stress-saves":
        return make_stress_saves()
    if a.cmd == "tour":
        sel = [s.strip() for s in a.scenes.split(",") if s.strip()] if a.scenes else None
        return run_tour(a.rom, a.out, sel, a.workers)
    if a.cmd == "widest":
        return run_widest(a.rom, a.out)
    if a.cmd == "cover":
        return run_cover(a.rom, a.out, a.chunks, a.workers)
    return 1


if __name__ == "__main__":
    sys.exit(main())
