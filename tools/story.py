"""Story pass (phase 6): one review per chapter file through the review agent, fixes applied, verdicts for qa_gate.

    python -X utf8 tools/story.py run PART.txt [PART.txt ...] [--spec codex] [--jobs 4]
    python -X utf8 tools/story.py rescore     rewrite results from the existing reports (no agent run)
    python -X utf8 tools/story.py finish

run: for each chapter file under work/qa/story/chapters (name or path): prompt = docs/story-reviewer-brief.md + the
  file -> review_agent.py -> work/qa/story/reports/<part>.md. FIX lines (`FIX<TAB>id<TAB>English`) for Critical and
  Important issues go through `batches.py fix`; Minor ones to docs/polish.md. Writes work/qa/story/results/<part>.tsv
  (`<part><TAB>ok|fixed|issue<TAB>note`): ok = no Critical/Important, fixed = all of them fixed, issue = some open.
finish: regenerates the chapter files (`batches.py chapters`), re-inits the qa_gate manifest, then copies every
  result into work/qa/story/verdicts/story.tsv (written after init, so they are current). Run it once all parts
  are reviewed; check_phase6.py then checks `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts`.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
from review import issue_ids, section, unfixed  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
STORY = ROOT / "work/qa/story"
FIX_NOTE = """

## Fix lines (required)
After the report, for every Critical and Important issue give one line `FIX<TAB>id<TAB>full corrected English`
(a real tab; keep every {nl} {c1} {c2} {var:...} code; lines of at most ~40 characters between {nl}, at most 3 lines;
names exactly as glossary.md). Give FIX lines only for Critical/Important issues.
"""


def part_path(p):
    p = Path(p)
    return p if p.exists() else STORY / "chapters" / p.name


def review_part(path, spec):
    name = path.stem
    reports = STORY / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    report = reports / f"{name}.md"
    prompt = ((ROOT / "docs/story-reviewer-brief.md").read_text(encoding="utf-8") + FIX_NOTE +
              f"\n\nChapter file: {path}\nAlso read: {ROOT / 'docs/synopsis.md'}, {ROOT / 'docs/style-reference.md'}, "
              f"{ROOT / 'glossary.md'}\n")
    (reports / f"{name}.prompt.md").write_text(prompt, encoding="utf-8")
    r = subprocess.run(PY + [str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(report)],
                       input=prompt.encode("utf-8"), cwd=ROOT, capture_output=True)
    if r.returncode or not report.exists():
        return name, "error", f"review_agent exit {r.returncode}"
    text = report.read_text(encoding="utf-8")
    serious = set(issue_ids(section(text, "Critical")) + issue_ids(section(text, "Important")))
    fixes = [ln.split("\t", 2)[1:] for ln in text.splitlines() if ln.startswith("FIX\t") and ln.count("\t") >= 2]
    fixed, failed = set(), set()
    if fixes:
        tsv = reports / f"{name}.fix.tsv"
        tsv.write_text("".join(f"{i.strip()}\t{e.rstrip(chr(13) + chr(10))}\n" for i, e in fixes), encoding="utf-8", newline="\n")
        r = subprocess.run(PY + ["tools/batches.py", "fix", str(tsv)], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8")
        if r.returncode:
            failed = {m.group(1) for m in re.finditer(
                r"^\s+(\S+?\.dat:[0-9A-Fa-f]+:\w+|arm9\.bin:0x[0-9A-Fa-f]+):", r.stdout, re.M)}
            good = [(i, e) for i, e in fixes if i.strip() not in failed]
            if good and failed:
                tsv.write_text("".join(f"{i.strip()}\t{e.rstrip(chr(13) + chr(10))}\n" for i, e in good), encoding="utf-8", newline="\n")
                r = subprocess.run(PY + ["tools/batches.py", "fix", str(tsv)], cwd=ROOT, capture_output=True,
                                   text=True, encoding="utf-8")
            if r.returncode:
                failed |= {i.strip() for i, _ in fixes}
        fixed = {i.strip() for i, _ in fixes} - failed
    minors = section(text, "Minor")
    with open(ROOT / "docs/polish.md", "a", encoding="utf-8", newline="\n") as f:
        for ln in minors.splitlines():
            ln = ln.strip().lstrip("-* ").strip()
            if ln and re.match(r"`?\S+\.dat:[0-9A-Fa-f]+:\w+", ln):
                f.write(f"- [ ] {ln} (story {name})\n")
    return write_result(name, serious, fixed)


def write_result(name, serious, fixed):
    open_ = unfixed(serious, fixed)  # issue ids are often shortened; FIX ids are full
    verdict = "ok" if not serious else "fixed" if not open_ else "issue"
    note = f"{len(serious)} serious, {len(fixed)} fixed" + (f", open: {' '.join(sorted(open_))}" if open_ else "")
    results = STORY / "results"
    results.mkdir(parents=True, exist_ok=True)
    (results / f"{name}.tsv").write_text(f"{name}\t{verdict}\t{note}\n", encoding="utf-8", newline="\n")
    return name, verdict, note


def rescore():
    """Rewrite every result from its report without an agent run: a FIX row counts as fixed when script/ holds
    exactly its English (after fixing a failed row by hand with other wording, edit the result instead)."""
    import batches as B
    idx = B.index()
    for report in sorted((STORY / "reports").glob("*.md")):
        if report.name.endswith(".prompt.md"):
            continue
        text = report.read_text(encoding="utf-8")
        if not text.strip():  # still running (review_agent writes the report at the end)
            continue
        serious = set(issue_ids(section(text, "Critical")) + issue_ids(section(text, "Important")))
        fixes = [ln.split("\t", 2)[1:] for ln in text.splitlines() if ln.startswith("FIX\t") and ln.count("\t") >= 2]
        fixed = {i.strip() for i, e in fixes if (idx.get(i.strip()) or {}).get("en") == e.rstrip("\r\n")}
        print("\t".join(write_result(report.stem, serious, fixed)))
    return 0


def finish():
    r = subprocess.run(PY + ["tools/batches.py", "chapters"], cwd=ROOT)
    if r.returncode:
        return 1
    r = subprocess.run(PY + [str(Path(SKILL) / "scripts/qa_gate.py"), "init", str(STORY / "manifest.tsv"),
                             str(STORY / "chapters"), "--glob", "*.txt"], cwd=ROOT)
    if r.returncode:
        return 1
    rows = [p.read_text(encoding="utf-8") for p in sorted((STORY / "results").glob("*.tsv"))]
    vd = STORY / "verdicts"
    vd.mkdir(parents=True, exist_ok=True)
    (vd / "story.tsv").write_text("".join(rows), encoding="utf-8", newline="\n")
    bad = [r for r in rows if "\tok\t" not in r and "\tfixed\t" not in r]
    print(f"{len(rows)} results, {len(bad)} not ok/fixed" + "".join(f"\n  {b.strip()}" for b in bad))
    return 1 if bad else 0


def main(argv):
    if not argv or argv[0] not in ("run", "finish", "rescore"):
        print(__doc__)
        return 2
    if argv[0] == "rescore":
        return rescore()
    if argv[0] == "finish":
        return finish()
    spec, jobs = "codex", 4
    if "--spec" in argv:
        spec = argv[argv.index("--spec") + 1]
    if "--jobs" in argv:
        jobs = int(argv[argv.index("--jobs") + 1])
    parts = [part_path(a) for a in argv[1:] if a.endswith(".txt")]
    with ThreadPoolExecutor(jobs) as ex:
        for name, verdict, note in ex.map(lambda p: review_part(p, spec), parts):
            print(f"{name}: {verdict} ({note})", flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
