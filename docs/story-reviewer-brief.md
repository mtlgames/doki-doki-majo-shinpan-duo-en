# Story reviewer brief - Doki Doki Majo Shinpan! 2 Duo (NDS)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player
meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: lines in story progression order, `>> id | speaker | JP` / `EN`, with `### [...]` headers marking
  progression stages (`STAGE 1: OPENING`, `STAGE 2: MAIN STORY`, `STAGE 3: CLOSING`, `STAGE 4: ENDINGS`),
  `[MUTUALLY EXCLUSIVE ...]` alternative branches/endings, and `[OPTIONAL ...]` side events or room-examine scenes.
  Read ALL of it before judging, in passes (Read with offset/limit) if over ~4 KB, until you reach its last line,
  `## END - N entries`.
- For optional-event or exploration splits of a chapter, the chapter's main-story file is also linked in your dispatch
  so you can verify chapter-wide continuity, setups, and callbacks across splits.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
- The speaker column is the nameplate the game itself shows (a chara id in the script). A few original lines carry
  the wrong nameplate (Kuro's words under Akuji's plate in Chapter04/24/01_1_000.dat:0D5E; Akuji's question under
  Sophy's in Chapter05/02_14/00_003.dat:0194). That is the original game's bug: translate what the Japanese says,
  don't move text between boxes or rewrite a line to fit the wrong plate, and don't report these as issues.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
