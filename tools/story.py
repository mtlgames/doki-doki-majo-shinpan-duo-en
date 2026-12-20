"""Story pass (phase 6): one review per chapter file through the review agent, fixes applied, verdicts for qa_gate.

    python -X utf8 tools/story.py run PART.txt [PART.txt ...] [--spec codex] [--jobs 4]
    python -X utf8 tools/story.py run --stale [--spec codex] [--jobs 4]   every part without a clean review of its
                                                                          current text
    python -X utf8 tools/story.py status      each part: clean / stale / issue, against the current chapter files
    python -X utf8 tools/story.py finish

A verdict is bound to the text the reviewer read. run first regenerates the chapter files (`batches.py chapters`),
then per part: prompt = docs/story-reviewer-brief.md + the file -> review_agent.py -> work/qa/story/reports/<part>.md,
with the file's sha1 in work/qa/story/reports/<part>.input.sha1 (and the text in <part>.input.txt). FIX lines
(`FIX<TAB>id<TAB>English`) for Critical and Important issues go through `batches.py fix` (D12 copies follow);
Minor ones to docs/polish.md with the full id. work/qa/story/results/<part>.tsv:
`<part><TAB>ok|fixed|issue|error<TAB>note<TAB>input sha1`:
  ok     the review found no Critical/Important issue (and its Assessment says ok);
  fixed  it found some and all got a FIX row that is now in script/ (the text changed: review it again);
  issue  some stay open, or the Assessment says issue with no issue listed;
  error  no report, or an issue line names no id (an unparsed section never passes as clean).
A part is clean when its result is `ok` and its input sha1 is the current chapter file's: a fix anywhere (a D12 copy
in another part too) makes the parts it touched stale. Repeat `run --stale` until none is left.
finish: regenerates the chapters, re-inits the qa_gate manifest and writes work/qa/story/verdicts/story.tsv with a
  verdict only for clean parts (written after init, so they are current). Exit 1 while any part is not clean;
  check_phase6.py then checks `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts`.
"""
import hashlib
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_APPLY_LOCK = threading.Lock()

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
from review import ID, issue_ids, same_id, section, unfixed, unparsed  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
STORY = ROOT / "work/qa/story"
CHAPTERS = STORY / "chapters"
REPORTS = STORY / "reports"
RESULTS = STORY / "results"
FIX_NOTE = """

## Fix lines (required)
After the report, for every Critical and Important issue give one line `FIX<TAB>id<TAB>full corrected English`
(a real tab; the FULL id exactly as the chapter file prints it after `>>`; keep every {nl} {c1} {c2} {var:...} code;
lines of at most ~40 characters between {nl}, at most 3 lines; names exactly as glossary.md). Give FIX lines only
for Critical/Important issues. In the issue lists too, start each issue with one full id.
"""
AGAIN_NOTE = """

## This chapter was reviewed before
Its earlier Critical/Important findings are fixed in the text you read. Judge the text as it is now, with the same
definitions: Critical/Important only for what a player would notice (wrong meaning, speaker, name, gender,
continuity, a lost beat or dead joke); wording preferences are Minor.
"""


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def part_path(p):
    p = Path(p)
    return p if p.exists() else CHAPTERS / p.name


def chapter_ids(path):
    return re.findall(r"^>> (\S+) \|", path.read_text(encoding="utf-8"), re.M)


def resolve(short, ids):
    """The chapter's full id for an issue's (possibly shortened) id; the short form when none or several match."""
    hits = [i for i in ids if same_id(i, short)]
    return hits[0] if len(hits) == 1 else short


def chapters():
    return subprocess.run(PY + ["tools/batches.py", "chapters"], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8").returncode


def chapter_main_story(path):
    """For an optional-events or exploration split of a story chapter, return its sibling main_story file."""
    m = re.match(r"^\d+_(chapter_\d+_.*?)_(?:optional_events|exploration)", path.stem)
    if not m:
        return None
    prefix = m.group(1)
    hits = sorted(CHAPTERS.glob(f"*_{prefix}_main_story.txt"))
    return hits[0] if hits else None


def review_part(path, spec):
    name = path.stem
    REPORTS.mkdir(parents=True, exist_ok=True)
    report = REPORTS / f"{name}.md"
    again = report.exists()
    text_in = path.read_bytes()
    digest = hashlib.sha1(text_in).hexdigest()
    (REPORTS / f"{name}.input.txt").write_bytes(text_in)
    (REPORTS / f"{name}.input.sha1").write_text(digest + "\n", encoding="utf-8")
    snap = REPORTS / f"{name}.input.txt"  # the reviewer reads the snapshot: other parts' fixes can't change it
    main_ref = chapter_main_story(path)
    extra = (f"\nMain story arc for this chapter (for continuity & callback context across splits): "
             f"{main_ref.as_posix()}" if main_ref else "")
    prompt = ((ROOT / "docs/story-reviewer-brief.md").read_text(encoding="utf-8") + FIX_NOTE
              + (AGAIN_NOTE if again else "")
              + f"\n\nChapter file: {snap.as_posix()}{extra}\nAlso read: {(ROOT / 'docs/synopsis.md').as_posix()}, "
              f"{(ROOT / 'docs/style-reference.md').as_posix()}, {(ROOT / 'glossary.md').as_posix()}\n")
    (REPORTS / f"{name}.prompt.md").write_text(prompt, encoding="utf-8")
    r = subprocess.run(PY + [str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out", str(report)],
                       input=prompt.encode("utf-8"), cwd=ROOT, capture_output=True)
    if r.returncode or not report.exists():
        return write_result(name, "error", f"review_agent exit {r.returncode}", digest)
    return score(name, report.read_text(encoding="utf-8"), chapter_ids(snap), digest, apply=True)


def score(name, text, ids, digest, apply=False):
    serious_text = section(text, "Critical") + "\n" + section(text, "Important")
    serious = {resolve(i, ids) for i in issue_ids(serious_text)}
    bad_lines = unparsed(serious_text)
    assessment = section(text, "Assessment").lower()
    says_issue = bool(re.search(r"\bissue\b", assessment)) and not re.search(r"\bok\b", assessment.split("-")[0])
    fixes = [(resolve(i.strip().strip("`"), ids), e.rstrip("\r\n")) for i, e in
             (ln.split("\t", 2)[1:] for ln in text.splitlines() if ln.startswith("FIX\t") and ln.count("\t") >= 2)]
    failed = set()
    with _APPLY_LOCK:
        if apply and fixes:
            tsv = REPORTS / f"{name}.fix.tsv"
            tsv.write_text("".join(f"{i}\t{e}\n" for i, e in fixes), encoding="utf-8", newline="\n")
            r = subprocess.run(PY + ["tools/batches.py", "fix", str(tsv)], cwd=ROOT, capture_output=True, text=True,
                               encoding="utf-8")
            (REPORTS / f"{name}.fix.log").write_text(r.stdout + r.stderr, encoding="utf-8")
            if r.returncode:
                failed = {m.group(1) for m in re.finditer(rf"^\s+({ID}):", r.stdout, re.M)} or {i for i, _ in fixes}
                good = [(i, e) for i, e in fixes if i not in failed]
                if good:
                    tsv.write_text("".join(f"{i}\t{e}\n" for i, e in good), encoding="utf-8", newline="\n")
                    r = subprocess.run(PY + ["tools/batches.py", "fix", str(tsv)], cwd=ROOT, capture_output=True,
                                       text=True, encoding="utf-8")
                    if r.returncode:
                        failed |= {i for i, _ in good}
        if apply:
            file_minors(name, section(text, "Minor"), ids)
        import batches as B
        idx = B.index()
        fixed = {i for i, e in fixes if i not in failed and (idx.get(i) or {}).get("en") == e}
    open_ = unfixed(serious, fixed)
    note = f"{len(serious)} serious, {len(fixed)} fixed"
    if bad_lines:
        verdict, note = "error", note + f", {len(bad_lines)} issue lines without an id: {bad_lines[0][:80]!r}"
    elif not serious and not says_issue:
        verdict = "ok"
    elif not serious:
        verdict, note = "issue", note + ", Assessment says issue but no issue parsed"
    else:
        verdict = "fixed" if not open_ else "issue"
        if open_:
            note += f", open: {' '.join(sorted(open_))}"
    return write_result(name, verdict, note, digest)


def file_minors(name, text, ids):
    """Minor issues -> docs/polish.md as `- [ ] <full id> - note (story <part>)`; shortened ids are resolved
    against the chapter and deduplicated against existing lines in docs/polish.md."""
    polish = ROOT / "docs/polish.md"
    existing = polish.read_text(encoding="utf-8") if polish.exists() else ""
    existing_lines = existing.splitlines()
    tag = f"(story {name})"
    added = []
    for ln in text.splitlines():
        s = ln.strip().lstrip("-*0123456789.) |").strip()
        m = re.match(rf"\**`?({ID})`?\**", s)
        if not m:
            continue
        full = resolve(m.group(1), ids)
        if any(full in el and (tag in el or "(story " in el) for el in existing_lines):
            continue
        entry = f"- [ ] `{full}`{s[m.end():].rstrip(' |')} {tag}"
        added.append(entry)
        existing_lines.append(entry)
    if added:
        prefix = "" if (not existing or existing.endswith("\n")) else "\n"
        with open(polish, "a", encoding="utf-8", newline="\n") as f:
            f.write(prefix + "\n".join(added) + "\n")


def write_result(name, verdict, note, digest):
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.tsv").write_text(f"{name}\t{verdict}\t{note}\t{digest}\n", encoding="utf-8", newline="\n")
    return name, verdict, note


def results():
    out = {}
    for p in RESULTS.glob("*.tsv"):
        cols = p.read_text(encoding="utf-8").rstrip("\n").split("\t")
        out[cols[0]] = cols + [""] * (4 - len(cols))
    return out


def state():
    """part -> (clean|stale|issue|new, note) against the current chapter files."""
    res, out = results(), {}
    for path in sorted(CHAPTERS.glob("*.txt")):
        r = res.get(path.stem)
        if not r:
            out[path.stem] = ("new", "never reviewed")
        elif r[3] != sha1(path):
            out[path.stem] = ("stale", f"text changed since its review ({r[1]}: {r[2]})")
        elif r[1] != "ok":
            out[path.stem] = ("issue", f"{r[1]}: {r[2]}")
        else:
            out[path.stem] = ("clean", r[2])
    return out


def status():
    if chapters():
        return 1
    st = state()
    for name, (s, note) in st.items():
        print(f"{s:6} {name}  {note}")
    left = [n for n, (s, _) in st.items() if s != "clean"]
    print(f"{len(st) - len(left)} clean, {len(left)} to review")
    return 1 if left else 0


def finish():
    if chapters():
        return 1
    r = subprocess.run(PY + [str(Path(SKILL) / "scripts/qa_gate.py"), "init", str(STORY / "manifest.tsv"),
                             str(CHAPTERS), "--glob", "*.txt"], cwd=ROOT)
    if r.returncode:
        return 1
    st, res = state(), results()
    vd = STORY / "verdicts"
    vd.mkdir(parents=True, exist_ok=True)
    rows = [f"{n}\tok\t{res[n][2]}; reviewed text sha1 {res[n][3]}\n" for n, (s, _) in st.items() if s == "clean"]
    (vd / "story.tsv").write_text("".join(rows), encoding="utf-8", newline="\n")
    bad = [f"{n}: {s} ({note})" for n, (s, note) in st.items() if s != "clean"]
    print(f"{len(rows)} clean verdicts, {len(bad)} parts not clean" + "".join(f"\n  {b}" for b in bad))
    return 1 if bad else 0


def main(argv):
    if not argv or argv[0] not in ("run", "finish", "status"):
        print(__doc__)
        return 2
    if argv[0] == "status":
        return status()
    if argv[0] == "finish":
        return finish()
    spec, jobs = "codex", 4
    if "--spec" in argv:
        spec = argv[argv.index("--spec") + 1]
    if "--jobs" in argv:
        jobs = int(argv[argv.index("--jobs") + 1])
    if chapters():
        print("batches.py chapters failed")
        return 1
    if "--stale" in argv:
        parts = [CHAPTERS / f"{n}.txt" for n, (s, _) in state().items() if s != "clean"]
    else:
        parts = [part_path(a) for a in argv[1:] if a.endswith(".txt")]
    print(f"{len(parts)} parts to review", flush=True)
    with ThreadPoolExecutor(jobs) as ex:
        for name, verdict, note in ex.map(lambda p: review_part(p, spec), parts):
            print(f"{name}: {verdict} ({note})", flush=True)
    chapters()
    left = [n for n, (s, _) in state().items() if s != "clean"]
    print(f"after this round: {len(left)} parts not clean (run --stale again)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
