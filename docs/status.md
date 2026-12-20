# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate in progress. Last build: `build/majo_duo_en.nds` (phase 5 marker/VWF build, sha1 `e9c98cb2ac0947f3cd4849b8698168547762cfbc`, smoke ok); no translated build yet.
- **Done (phases 0-5):** see git history and `docs/re/`. Phase checks in `docs/status.json`.
- **Phase 6 so far:**
  - `tools/batches.py` fitted: `{nl}` codes, px widths from `tools/font.py`, line counts/byte buffers from `tools/boxes_data.py`, choice-group 127 B budget, honorifics (D1), story order (tables, system, then per chapter Logue/SceneData/CharaData, then Examen, Trial). Repeats (same JP+box+speaker) are batched once; `batches.py propagate` copies merged English to them (D12). `terms-refresh` rewrites terms files after glossary edits. `merge` takes `work/.merge.lock`.
  - 362 batches `work/tl/b001..b362.tsv` (50,932 unique lines). `docs/translator-brief.md`, `docs/reviewer-brief.md`, `docs/story-reviewer-brief.md`, `docs/synopsis.md` (with `scripts:` lines: 52 story-pass parts via `batches.py chapters`), `docs/style-reference.md`, `glossary.md` seeded (names from the game's ASR readings).
  - Review: `tools/review.py NAME bNNN..` runs pairs -> review agent (antigravity:gemini-4-neon-high via the skill's `review_agent.py`, which needed an `antigravity` spec: see docs/skill-gotchas.md) -> applies `FIX` lines -> Minors to `docs/polish.md` -> `work/review/NAME.verdict` (`OPEN 0` closes the batches).
  - Phase 6 check: `tools/check_phase6.py` (lint + story pass + every batch reviewed with OPEN 0 + `docs/graphics-rows.tsv` all redrawn/kept).
- **Translation progress (end of session 1, context limit):**
  - Merged + propagated: b001-b048 (all of them; ~8,900 repeats filled by propagate). Lint of shipped English: 0 problems.
  - Reviews closed (OPEN 0): r005, r009, r013, r017, r021, r025, r037. Running in the background at hand-off: r001, r029, r045 (retries) and r033, r041. Each group of 4 is `rNNN` = bNNN..bNNN+3. First thing next session: `git status` (a finished review applies fixes to script/: commit them), then for every group without `work/review/rNNN.verdict` holding `OPEN 0`, re-run `python -X utf8 tools/review.py rNNN bA bB bC bD`.
  - Not started: b049-b362 (b049 onward = rest of Chapter00 scenes, then CharaData Chapter00, then Chapter01...).
  - `work/` is gitignored: batch TSVs, outputs and reviews live only on this machine; script/ holds the merged English.
  - Landing recipe: `batches.py merge bA bB ..` -> `batches.py propagate` -> `tools/review.py rA bA bB bC bD` (background, parallel ok) -> commit.
  - Translators' NEW TERM reports go into glossary.md between waves (then `batches.py terms-refresh`). Rows must not fire on common words (has_term matches any kana run).
- **Next:** keep dispatching 4 batches per translator agent (~8 agents at a time) through b362; review each landed group; story pass per part (`qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, story-reviewer via review_agent.py) once a part is fully translated; graphics track (28 rows in `docs/graphics-rows.tsv`, survey in `docs/re/graphics.md`): build the pipeline + pilot group in the main thread, then graphics agents.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in DeSmuME not confirmed by a human (unattended run; headless input passed `--selftest`). Non-blocking. School name 天桜守学園 romanised "Tenoumori Academy" (reading unconfirmed). Non-blocking.
