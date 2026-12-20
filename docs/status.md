# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: next. Phase 6 passed 2026-12-21 (`tools/check_phase6.py` exit 0). Last build: `build/majo_duo_en.nds` (translated, sha1 `69395eddd5367b61f37c6432bc038e1c3cbc5b87`).
- **Done (phases 0-6):** see git history and `docs/re/`. Phase checks in `docs/status.json`.
- **Phase 6 (done):**
  - All 362 batches translated, merged into `script/`, reviewed and closed (2026-12-21; `tl_status.py`: closed 362).
  - Story pass done: 52 parts reviewed by codex (49 fixed, 2 ok, 1 fixed by hand: Ch5 LAMP choice `034D:opt2` = "Ladies & Maids' Peanut-shampoo" to fit 164 px). `story.py rescore` rewrites results from the reports (codex shortens ids and sometimes lists issues in tables).
  - `tools/batches.py`: `{nl}` codes, px widths (`tools/font.py`), line counts/byte buffers (`tools/boxes_data.py`), choice-group 127 B budget, honorifics (D1). Repeats batched once; `batches.py propagate` fills them (D12). `terms-refresh` after glossary edits.
  - Review: `tools/review.py NAME bNNN..` -> review agent (**codex**, harness setting; D8) via the skill's `review_agent.py` -> applies `FIX` lines -> Minors to `docs/polish.md` -> `work/review/NAME.verdict` (`OPEN 0` closes). Codex shortens ids in its issue list; review.py matches them by suffix. FIX rows that fail a check stay open: fix by hand (`batches.py fix F.tsv --since work/review/NAME.txt`), then write the verdict (or `review.py NAME b.. --verdict-only` when the hand fix equals the FIX text).
  - Run reviews 6 at a time: `xargs -P 6 -L 1 sh -c 'python -X utf8 tools/review.py "$0" "$@" > work/review/$0.log 2>&1' < groups.txt` (no trailing space on a line: xargs joins it to the next).
  - Phase 6 check: `tools/check_phase6.py` (lint + story pass + every batch reviewed with OPEN 0 + `docs/graphics-rows.tsv` all redrawn/kept).
  - Glossary: new terms from translator reports collected in `work/new_terms*.tsv`; only rows with no clash against merged lines are enforced (others under "Not enforced"). Clash check: count lines where the JP term appears and the EN form doesn't.
- **Graphics track:** `tools/gfx.py` (export / draw GROUP / check / apply-all; the build applies every `gfx/out/**/*.json`). All 12 groups drawn, audited by graphics agents (2026-12-21: boss_vs drawn from scratch by `tools/gfx_boss_vs.py`; fixes in room_banners, event_cgs, adv_hud, modes); every manifest passes `gfx.py check`; `docs/graphics-rows.tsv` all redrawn/kept. Not yet seen in-game except title_menu and the day banner: phase 8 QA tours them. Agents' notes: Kamome plate (modes) cramped; Ninja Combat katakana logo in event CGs 53/54 kept (Latin logo printed under it).
  - Day banner ("01日目 午前" -> "Day 01 Morning / Afternoon / After School"): `tools/gfx_dayinfo.py` draws the cells and writes `gfx/dayinfo.json`; the build patches the .dat rects and two arm9 tables (docs/re/graphics.md §Day banner). Verified in-game with warp scenes `day_am`, `day_pm`, `day_after` (tools/debug/warp.lua; not in scenes.tsv so the phase 2 check is unchanged).
- **Story pass:** `batches.py chapters` (52 parts) -> `tools/story.py run PART.txt.. --jobs 6` (codex per chapter file, FIX lines applied) -> `story.py rescore` -> `story.py finish` (regen chapters, qa_gate init, verdicts). Minors in `docs/polish.md`.
- **Next:** Phase 7: build, `romdiff.py` allowed ranges (the day banner adds arm9 writes at 0x021078BC and 0x021078C8), one-command check.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in DeSmuME not confirmed by a human (unattended run; headless input passed `--selftest`). Non-blocking. School name 天桜守学園 romanised "Tenoumori Academy" (reading unconfirmed). Non-blocking.
