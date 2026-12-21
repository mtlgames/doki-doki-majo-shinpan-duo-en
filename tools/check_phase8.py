"""Phase 8 (QA in the emulator) done-when, one command (exit 0 only when all hold):

1. Smoke passes on build/majo_duo_en.nds (emu.py --smoke).
2. Visual-QA gate passes on the current build: qa_gate.py check work/qa/manifest.tsv work/qa/verdicts
   (100 crisp 2x contact sheets incl. dialogue crops, widest dialogue, all graphics-survey rows,
   and stress-save menu sheets, paired with JP reference tour).
3. Text coverage passes: textcover.py work/qa/cover build/strings.tsv (70,271/70,271 shown, 0 failing).
4. Choice & centred boxes pass inkbox.py (system_unlock, witch_check header, adv_talk/adv_choice
   nameplates, save_confirm Yes button).
5. Stress saves (work/saves/stress_*.dsv) exist and pass save.py --verify.
6. OCR Japanese backstop (work/qa/ocr_jp.tsv) records 0 flagged Japanese frames across all tour finals.

No $(...) or $SKILL: runs cleanly under cmd.exe, PowerShell, or bash (the harness re-runs it).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
BUILT = ROOT / "build" / "majo_duo_en.nds"


def run(label, args):
    print(f"== {label} ==", flush=True)
    r = subprocess.run(PY + [str(a) for a in args], cwd=ROOT)
    if r.returncode != 0:
        print(f"FAIL: {label} (exit {r.returncode})", flush=True)
        return False
    return True


def main():
    failed = []
    if not BUILT.is_file():
        print(f"FAIL: missing built ROM {BUILT}")
        return 1

    # 1. Smoke test on the built ROM
    if not run("smoke", [
        Path(SCRIPTS) / "emu.py", BUILT,
        "--out", ROOT / "work/qa/smoke",
        "--route", ROOT / "tools/routes/boot.txt",
        "--smoke",
    ]):
        failed.append("smoke")

    # 2. Visual-QA gate on current build
    if not run("qa_gate", [
        Path(SCRIPTS) / "qa_gate.py", "check",
        ROOT / "work/qa/manifest.tsv",
        ROOT / "work/qa/verdicts",
    ]):
        failed.append("qa_gate")

    # 3. Text coverage
    if not run("textcover", [
        Path(SCRIPTS) / "textcover.py",
        ROOT / "work/qa/cover",
        ROOT / "build/strings.tsv",
    ]):
        failed.append("textcover")

    # 4. Centred boxes (inkbox.py)
    inkbox_py = Path(SCRIPTS) / "inkbox.py"
    ink_checks = [
        ("inkbox:system_unlock", [inkbox_py, ROOT / "work/qa/tour/_runs/system_unlock/final.png", "30,282,196,14", "--ink", "255,255,255", "--diff", "40"]),
        ("inkbox:witch_check_hdr", [inkbox_py, ROOT / "work/qa/tour/_runs/witch_check/final.png", "56,28,144,16", "--ink", "0,0,0", "--diff", "40"]),
        ("inkbox:adv_talk_name", [inkbox_py, ROOT / "work/qa/tour/_runs/adv_talk/final.png", "12,315,82,14", "--ink", "255,255,255", "--diff", "40"]),
        ("inkbox:adv_choice_name", [inkbox_py, ROOT / "work/qa/tour/_runs/adv_choice/final.png", "12,315,82,14", "--ink", "255,255,255", "--diff", "40"]),
        ("inkbox:save_confirm_yes", [inkbox_py, ROOT / "work/qa/tour/_runs/save_confirm/final.png", "44,322,60,14", "--ink", "255,255,255", "--diff", "80"]),
    ]
    for label, cmd in ink_checks:
        if not run(label, cmd):
            failed.append(label)

    # 5. Stress saves exist and verify checksums
    stress_saves = sorted((ROOT / "work/saves").glob("stress_*.dsv"))
    if len(stress_saves) < 5:
        print(f"FAIL: expected >= 5 stress saves, found {len(stress_saves)}")
        failed.append("stress_saves")
    else:
        for sav in stress_saves:
            if not run(f"save:{sav.name}", [ROOT / "tools/debug/save.py", sav, "--verify"]):
                failed.append(f"save:{sav.name}")

    # 6. OCR Japanese backstop recorded 0 flagged frames
    ocr_tsv = ROOT / "work/qa/ocr_jp.tsv"
    if not ocr_tsv.is_file():
        print("FAIL: work/qa/ocr_jp.tsv missing")
        failed.append("ocr_jp")
    else:
        hits = [ln for ln in ocr_tsv.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if hits:
            print(f"FAIL: ocr_jp.tsv has {len(hits)} flagged Japanese frame(s): {hits[0]}")
            failed.append("ocr_jp")

    if failed:
        print("phase 8 FAIL: " + ", ".join(failed))
        return 1
    print("phase 8 OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
