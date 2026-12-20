# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup passed 2026-12-20). Last build: none yet.
- **Done:** Phase 0: template wired (`setup_repo.py`), pre-commit hook runs `tools/check.py`, `rom.sha1` written (YUOJ, 256 MiB), DeSmuME QA build qa-5 in `tools/desmume/`, xdelta3 3.1.0 in `tools/xdelta3/`, `emu.py --selfcheck` ok (boots, input, Lua), smoke route `tools/routes/boot.txt` reaches the intro text, guard hook blocks the `sed -i` canary in-session, AGENTS.md and decisions D1-D9 filled from the owner's standing answers.
- **Next:** Phase 1 recon: earlier patches/docs, NitroFS layout (ndspy), compression, text encoding, pointer formats, control codes, font (NFTR?), free space; graphics-text survey into `docs/re/graphics.md`.
- **Open bugs:** none. (Phase 0 check moved into `tools/doctor_check.py`: the harness runs checks through cmd.exe, which left `$(python tools/skill.py)` unexpanded. Write later phase checks without `$(...)` or `$SKILL`.)
- **Waiting on the user:** GUI keyboard input in DeSmuME not confirmed by a human (unattended run; headless input passed `--selfcheck`). Non-blocking.
