# Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path. One-time per clone: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/majo_duo_en.nds (checks the dump against `rom.sha1` first; written in phase 3)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/majo_duo_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/majo_duo_en.nds --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 1050 --sheet` (scenes: `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- Debug:    `python -X utf8 tools/debug/check_debug.py` (regenerates all 40 states via `scene_states.py regen`, verifies edited saves via `tools/debug/save.py`, and runs the string viewer `tools/debug/viewer.py`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (xdelta patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Doki Doki Majo Shinpan Duo (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own DeSmuME QA build in `tools/desmume/` (gitignored; version and URL in its `SOURCE.txt`). Patcher: `tools/xdelta3/`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format set in phase 4). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's agent types (translator, reviewer, visual-qa, playtester, graphics) as `translate-retro-game:<type>`, never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Run `emu.py` on its own (no `| tail`): the guard blocks piping it, since that hides the exit code.
- NDS: build with `tools/ndsrom.py` `save(rom, orig)`, not plain ndspy `save()` (not byte-exact).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
