# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate in progress. Last build: `build/majo_duo_en.nds` (phase 5 marker/VWF build, sha1 `e9c98cb2ac0947f3cd4849b8698168547762cfbc`, smoke ok); test build `work/qa/dayinfo_test.nds` (translated, day banner verified).
- **Done (phases 0-5):** see git history and `docs/re/`. Phase checks in `docs/status.json`.
- **Phase 6 so far:**
  - All 362 batches translated and merged into `script/` (2026-12-21). b001-b268 reviewed and closed; b269-b362 reviews running (`work/review_groups_269.txt`, log `work/reviews_269.log`, one `work/review/rNNN.log` per group).
  - `tools/batches.py`: `{nl}` codes, px widths (`tools/font.py`), line counts/byte buffers (`tools/boxes_data.py`), choice-group 127 B budget, honorifics (D1). Repeats batched once; `batches.py propagate` fills them (D12). `terms-refresh` after glossary edits.
  - Review: `tools/review.py NAME bNNN..` -> review agent (**codex**, harness setting; D8) via the skill's `review_agent.py` -> applies `FIX` lines -> Minors to `docs/polish.md` -> `work/review/NAME.verdict` (`OPEN 0` closes). Codex shortens ids in its issue list; review.py matches them by suffix. FIX rows that fail a check stay open: fix by hand (`batches.py fix F.tsv --since work/review/NAME.txt`), then write the verdict (or `review.py NAME b.. --verdict-only` when the hand fix equals the FIX text).
  - Run reviews 6 at a time: `xargs -P 6 -L 1 sh -c 'python -X utf8 tools/review.py "$0" "$@" > work/review/$0.log 2>&1' < groups.txt` (no trailing space on a line: xargs joins it to the next).
  - Phase 6 check: `tools/check_phase6.py` (lint + story pass + every batch reviewed with OPEN 0 + `docs/graphics-rows.tsv` all redrawn/kept).
  - Glossary: new terms from translator reports collected in `work/new_terms*.tsv`; only rows with no clash against merged lines are enforced (others under "Not enforced"). Clash check: count lines where the JP term appears and the EN form doesn't.
- **Graphics track:** `tools/gfx.py` (export / draw GROUP / check / apply-all; the build applies every `gfx/out/**/*.json`). All 12 groups drawn and every manifest passes `gfx.py check`; graphics agents are auditing every group against `work/gfx/<group>.txt` (reports lost in the earlier session). Then set each row of `docs/graphics-rows.tsv` to `redrawn`.
  - Day banner ("01日目 午前" -> "Day 01 Morning"): `tools/gfx_dayinfo.py` draws the cells and writes `gfx/dayinfo.json`; the build patches the .dat rects and two arm9 tables (docs/re/graphics.md §Day banner). Seen in-game (warp ch1_card, frame ~1530). "After School" layout not yet seen in-game (needs a time-2 scene).
- **Story pass:** after reviews close: `batches.py chapters` (52 parts) -> `tools/story.py run PART.txt..` (codex per chapter file, FIX lines applied) -> `story.py finish` (regen chapters, qa_gate init, verdicts).
- **Next:** close reviews r269-r361; graphics audit reports -> graphics-rows.tsv; story pass; `check_phase6.py` green -> flip phase 6.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in DeSmuME not confirmed by a human (unattended run; headless input passed `--selftest`). Non-blocking. School name 天桜守学園 romanised "Tenoumori Academy" (reading unconfirmed). Non-blocking.
