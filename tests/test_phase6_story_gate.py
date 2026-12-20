"""Regression tests for Phase 6 review findings:
- Story pass progression order (Opening -> Investigation -> Confrontation -> Closing -> Endings)
- Editing script/ invalidates story freshness & check_phase6 even without manually regenerating chapters
- Particle-aware glossary matching for アクちゃん
- Abbreviated ID resolution in review.py
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402
import review  # noqa: E402
import story  # noqa: E402
from skill import SKILL  # noqa: E402


def test_story_progression_order_all_chapters():
    """Every story chapter (0-7) orders Opening -> Main Story (00/) -> Closing (10_0_000) [-> Ch7 Endings 99/]."""
    parts = batches.story(ROOT / "docs/synopsis.md")
    by_name = {name: entries for name, entries in parts}
    for ch in range(8):
        main_matches = [entries for name, entries in by_name.items()
                        if name.startswith(f"Chapter {ch} ") and name.endswith(" - main story")]
        assert len(main_matches) == 1, f"Chapter {ch} missing single main story part"
        ids = [e["id"] for e in main_matches[0]]
        open_idx = [i for i, k in enumerate(ids) if f"/Logue/Chapter0{ch}/00_" in k]
        main_idx = [i for i, k in enumerate(ids) if f"/ScriptCharaData/Chapter0{ch}/00/" in k]
        close_idx = [i for i, k in enumerate(ids) if f"/Logue/Chapter0{ch}/10_" in k]
        assert open_idx and main_idx and close_idx, f"Chapter {ch} missing opening/main/closing"
        assert max(open_idx) < min(main_idx), f"Chapter {ch}: opening after main story"
        assert max(main_idx) < min(close_idx), f"Chapter {ch}: main story after closing"
        if ch == 7:
            med = next(i for i, k in enumerate(ids) if "Chapter07/00/01_3_000.dat:" in k)
            reveal = next(i for i, k in enumerate(ids) if "Chapter07/00/19_3_000.dat:" in k)
            boss_a = next(i for i, k in enumerate(ids) if "Chapter07/00/20_3_000.dat:" in k)
            boss_b = next(i for i, k in enumerate(ids) if "Chapter07/00/20_3_001.dat:" in k)
            farewell = next(i for i, k in enumerate(ids) if "Logue/Chapter07/10_0_000.dat:2C38:msg" in k)
            endings = [i for i, k in enumerate(ids) if "/ScriptCharaData/Chapter07/99/" in k]
            assert med < reveal < boss_a < boss_b < farewell < min(endings)


def test_script_edit_invalidates_story_status_and_qa_gate(tmp_path, monkeypatch):
    """Mutating one line in script/ without manually regenerating chapters must fail story.status() and qa_gate."""
    iso_script = tmp_path / "script"
    for kind in ("Logue", "ScriptCharaData", "ScriptSceneData"):
        dst = iso_script / kind / "Chapter07.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((ROOT / "script" / kind / "Chapter07.json").read_bytes())

    iso_synopsis = tmp_path / "synopsis.md"
    iso_synopsis.write_text(
        "## Chapter 7 - The God Next Door (Koron; final chapter)\n"
        "scripts: Logue/Chapter07.json ScriptCharaData/Chapter07.json ScriptSceneData/Chapter07.json\n",
        encoding="utf-8",
    )
    iso_story = tmp_path / "work/qa/story"
    iso_chapters = iso_story / "chapters"
    iso_results = iso_story / "results"
    iso_verdicts = iso_story / "verdicts"
    manifest = iso_story / "manifest.tsv"

    monkeypatch.setattr(batches, "SCRIPT", iso_script)
    monkeypatch.setattr(story, "STORY", iso_story)
    monkeypatch.setattr(story, "CHAPTERS", iso_chapters)
    monkeypatch.setattr(story, "RESULTS", iso_results)
    monkeypatch.setattr(story, "chapters", lambda: batches.chapters(iso_synopsis, iso_chapters))

    assert batches.chapters(iso_synopsis, iso_chapters) == 0
    # Mark all generated parts clean with their unmodified SHA-1 and build manifest + verdicts
    iso_results.mkdir(parents=True, exist_ok=True)
    iso_verdicts.mkdir(parents=True, exist_ok=True)
    for p in sorted(iso_chapters.glob("*.txt")):
        h = hashlib.sha1(p.read_bytes()).hexdigest()
        (iso_results / f"{p.stem}.tsv").write_text(f"{p.stem}\tok\t0 serious, 0 fixed\t{h}\n", encoding="utf-8")
    r_init = subprocess.run(
        [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "init",
         str(manifest), str(iso_chapters), "--glob", "*.txt"],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert r_init.returncode == 0, r_init.stdout + r_init.stderr
    rows = [f"{p.stem}\tok\tclean\n" for p in sorted(iso_chapters.glob("*.txt"))]
    (iso_verdicts / "story.tsv").write_text("".join(rows), encoding="utf-8")

    # Unmodified snapshot passes both story.status() and qa_gate check
    assert story.status() == 0
    r_ok = subprocess.run(
        [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "check",
         str(manifest), str(iso_verdicts)],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert r_ok.returncode == 0, r_ok.stdout + r_ok.stderr

    # Edit one line in script/Logue/Chapter07.json without regenerating chapters
    logue_p = iso_script / "Logue/Chapter07.json"
    doc = json.loads(logue_p.read_text(encoding="utf-8"))
    target = next(e for e in doc if e["id"] == "Script/Logue/Chapter07/00_0_000.dat:004C:msg")
    assert "where in the world" in target["en"].lower()
    target["en"] = target["en"].replace("where in the world", "where on earth").replace(
        "Where in the world", "Where on earth"
    )
    logue_p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # Now story.status() regenerates chapters and MUST fail with exit 1 on the stale part
    assert story.status() == 1
    st = story.state()
    main_key = next(k for k in st if k.endswith("_main_story"))
    assert st[main_key][0] == "stale"

    # And qa_gate.py check MUST ALSO fail because the regenerated file's digest changed
    r_bad = subprocess.run(
        [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "check",
         str(manifest), str(iso_verdicts)],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert r_bad.returncode != 0


def test_akuchan_particle_glossary_check():
    assert batches.has_term("ううん。{nl}アクちゃんに案内してるんだよ？", "アクちゃん")
    assert batches.has_term("アクちゃんが転校してくる前に", "アクちゃん")
    assert batches.has_term("アクちゃんの気持ちは嬉しいけど", "アクちゃん")
    assert batches.has_term("アクちゃんとこに行ってあげる。", "アクちゃん")


def test_review_abbreviated_id_resolution():
    assert review.same_id("Script/ScriptCharaData/Chapter07/99/00_0_004.dat:0518:msg", "004:0518")
    assert review.same_id("Script/ScriptCharaData/Chapter05/00/06_2_000.dat:016A:msg", "06_2_000.dat:016A:msg")
    assert review.same_id("Script/ScriptCharaData/Chapter05/00/06_2_000.dat:016A:msg", "06_2_000.dat:016A")
    assert not review.same_id("Script/ScriptCharaData/Chapter07/99/00_0_005.dat:0518:msg", "004:0518")
