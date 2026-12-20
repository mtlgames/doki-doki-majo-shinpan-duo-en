"""Phase 2 check: debug warp library, save editor + --sav-cases, and in-game string viewer.

    python -X utf8 tools/debug/check_debug.py

Plain command with no $(...) or $SKILL shell expansion so harnesses run it cleanly
under cmd.exe, PowerShell, or bash. Exits 0 only when:
  1. A game-written base save exists (captured cold if absent) and 3 edited saves
     from tools/debug/save.py pass checksum verification.
  2. scene_states.py regen passes all 40 scenes in tools/debug/scenes.tsv from a
     cold boot with savestates and proof shots, AND all 3 edited saves pass --sav-cases.
  3. tools/debug/viewer.py displays 8 strings across 2 scripts in the game's own
     dialogue box with distinct rendered frames and TEXT <id> log entries.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402

ROM = os.path.join(ROOT, "rom", "Doki Doki Majo Shinpan Duo (Japan).nds")
PY = [sys.executable, "-X", "utf8"]
SAVES_DIR = os.path.join(ROOT, "work", "saves")
BASE_DSV = os.path.join(SAVES_DIR, "base.dsv")
SAV_ROUTE = "500 -;8 t128,76;180 -;6 a;90 -;6 a;240 -"
SAV_FLAG = "0x0212C6B4=0x05"


def run(label, cmd):
    print(f"== {label} ==", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        print(f"FAIL: {label} (exit {r.returncode})", flush=True)
        sys.exit(r.returncode)


def ensure_base_save():
    if os.path.isfile(BASE_DSV):
        return
    os.makedirs(SAVES_DIR, exist_ok=True)
    out = os.path.join(ROOT, "work", "qa", "make_base_save")
    run("capture game-written base save", PY + [
        os.path.join(SCRIPTS, "emu.py"), ROM,
        "--out", out,
        "--script", os.path.join(ROOT, "tools", "debug", "warp.lua"),
        "--var", "SCENE='adv_map'",
        "--route-str", "820 -;8 t238,176;80 -;8 t128,152;180 -;6 a;90 -;6 a;300 -",
        "--smoke",
    ])
    dsv = os.path.join(out, "Doki Doki Majo Shinpan Duo (Japan).dsv")
    if not os.path.isfile(dsv):
        sys.exit(f"FAIL: expected game-written save at {dsv}")
    shutil.copyfile(dsv, BASE_DSV)


def main():
    ensure_base_save()
    save_py = os.path.join(ROOT, "tools", "debug", "save.py")
    run("verify base save", PY + [save_py, BASE_DSV, "--verify"])

    cases = [
        ("case_ch1_items.dsv", ["--slot", "0", "--chapter", "0", "--day", "0", "--time", "0",
                                "--items", "1,2,3,4,5,6,7,8", "--unlock-all"]),
        ("case_ch4_mid.dsv", ["--slot", "0", "--chapter", "3", "--day", "2", "--time", "1",
                              "--items", "1,2,3,4,5,6,7,8,9,10,11,12", "--unlock-all"]),
        ("case_ch7_late.dsv", ["--slot", "0", "--chapter", "6", "--day", "4", "--time", "2",
                               "--items", "1,2,3,4,5,6,7,8,9,10,11,12,13,14,15", "--unlock-all"]),
    ]
    for fname, flags in cases:
        out_path = os.path.join(SAVES_DIR, fname)
        run(f"edit {fname}", PY + [save_py, BASE_DSV, "-o", out_path, *flags])
        run(f"verify {fname}", PY + [save_py, out_path, "--verify"])

    run("scene_states.py regen + --sav-cases", PY + [
        os.path.join(SCRIPTS, "scene_states.py"), "regen",
        os.path.join(ROOT, "tools", "debug", "scenes.tsv"),
        "--rom", ROM,
        "--warp", os.path.join(ROOT, "tools", "debug", "warp.lua"),
        "--out", os.path.join(ROOT, "work", "states"),
        "--jobs", "4",
        "--sav-cases", os.path.join(SAVES_DIR, "case_*.dsv"),
        "--sav-route", SAV_ROUTE,
        "--sav-flag", SAV_FLAG,
    ])

    run("in-game string viewer", PY + [
        os.path.join(ROOT, "tools", "debug", "viewer.py"),
        "--rom", ROM,
        "--out", os.path.join(ROOT, "work", "qa", "viewer_check"),
        "--script-file", "_Data/Script/ScriptCharaData/Chapter00/00/01_0_000.dat",
        "--script-file", "_Data/Script/ScriptSceneData/Chapter01/00_00/00_001.dat",
        "--ids", "0,1,2,3,10,15,20,25",
    ])

    print("check_debug: OK", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
