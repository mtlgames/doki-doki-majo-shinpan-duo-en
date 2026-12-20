# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate in progress. Last build: `build/majo_duo_en.nds` (phase 5 marker/VWF build, sha1 `e9c98cb2ac0947f3cd4849b8698168547762cfbc`, smoke ok); no translated build yet.
- **Done (phases 0-5):** see git history and `docs/re/`. Phase checks in `docs/status.json`.
- **Phase 6 so far:**
  - `tools/batches.py` fitted: `{nl}` codes, px widths from `tools/font.py`, line counts/byte buffers from `tools/boxes_data.py`, choice-group 127 B budget, honorifics (D1), story order (tables, system, then per chapter Logue/SceneData/CharaData, then Examen, Trial). Repeats (same JP+box+speaker) are batched once; `batches.py propagate` copies merged English to them (D12). `terms-refresh` rewrites terms files after glossary edits. `merge` takes `work/.merge.lock`.
  - 362 batches `work/tl/b001..b362.tsv` (50,932 unique lines). `docs/translator-brief.md`, `docs/reviewer-brief.md`, `docs/story-reviewer-brief.md`, `docs/synopsis.md` (with `scripts:` lines: 52 story-pass parts via `batches.py chapters`), `docs/style-reference.md`, `glossary.md` seeded (names from the game's ASR readings).
  - Review: `tools/review.py NAME bNNN..` runs pairs -> review agent (antigravity:gemini-4-neon-high via the skill's `review_agent.py`, which needed an `antigravity` spec: see docs/skill-gotchas.md) -> applies `FIX` lines -> Minors to `docs/polish.md` -> `work/review/NAME.verdict` (`OPEN 0` closes the batches).
  - Phase 6 check: `tools/check_phase6.py` (lint + story pass + every batch reviewed with OPEN 0 + `docs/graphics-rows.tsv` all redrawn/kept).
- **Translation progress:** run `python -X utf8 tools/tl_status.py` (per batch: todo / bad / ready / merged / closed; `--list ready` for land.py). Session 3 (2026-12-20): b001-b156 closed; b157-b196 landing; wave 3 b199-b238 dispatched (10 agents x 4). New terms from translator reports: work/new_terms.tsv -> glossary.md between waves, then `batches.py terms-refresh`.
  - Review fix rows that fail a check: review.py now applies the passing rows and leaves only failing ones OPEN (fix by hand: edit work/review/rNNN.fix.ok.tsv, `batches.py fix ... --since work/review/rNNN.txt`, write the verdict OPEN 0).
- **Graphics track:** `tools/gfx.py` (export Nitro NCGR/NCBR + NCER cells / NSCR screen / atlas sheet to PNG; `draw GROUP` from `gfx/GROUP.tsv` + `gfx/styles.json`; `check`; the build applies every `gfx/out/**/*.json` via `insert.apply_all`). Pilot `title_menu` drawn (not yet seen in-game: headless warp timed out under agent load; retry). Group files `work/gfx/*.txt` (12 groups) + `docs/graphics-brief.md` ready for graphics agents. Fonts: `fonts/` Liberation (docs/fonts.md).
- **Story pass:** `tools/story.py run PART.txt..` (review agent per chapter file, FIX lines applied) then `story.py finish` (regen chapters, qa_gate init, verdicts). Run after all batches close.
  - `tools/land.py bA ..` = merge + propagate + one review per group of 4 (run it in the background). Land whole aligned groups (b(4k+1)..b(4k+4)) so review names stay rNNN. Translator brief now says how to pad trailing blanks.
  - First thing next session: `git status` / commit any review fixes, then `tl_status.py`: land `ready` groups, re-dispatch `todo`/`bad`.
  - `work/` is gitignored: batch TSVs, outputs and reviews live only on this machine; script/ holds the merged English.
  - Landing recipe: `batches.py merge bA bB ..` -> `batches.py propagate` -> `tools/review.py rA bA bB bC bD` (background, parallel ok) -> commit.
  - Translators' NEW TERM reports go into glossary.md between waves (then `batches.py terms-refresh`). Rows must not fire on common words (has_term matches any kana run).
- **Next:** keep dispatching 4 batches per translator agent (~8 agents at a time) through b362; review each landed group; story pass per part (`qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, story-reviewer via review_agent.py) once a part is fully translated; graphics track (28 rows in `docs/graphics-rows.tsv`, survey in `docs/re/graphics.md`): build the pipeline + pilot group in the main thread, then graphics agents.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in DeSmuME not confirmed by a human (unattended run; headless input passed `--selftest`). Non-blocking. School name 天桜守学園 romanised "Tenoumori Academy" (reading unconfirmed). Non-blocking.
