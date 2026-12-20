# Translator brief - Doki Doki Majo Shinpan! 2 Duo (NDS, 2009)

You translate part of the Japanese script of Doki Doki Majo Shinpan! 2 Duo (SNK) into English for a fan patch. It is a
comedy school adventure: Akuji Nishimura, a self-proclaimed "bad boy", is guided by the timid, grovelling navi angel
Kuro (a converted demon who calls him "Servant-sama") and bossed around by Lulu, his angel guide from game 1, to unmask witches hiding among the girls at school, by gathering
evidence, questioning people and "Witch Check" touch-screen inspections. Tone: silly, flirty, fast banter, slapstick.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut (an output-trimming plugin returns a stub instead).

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - plot, who is who and the late reveals. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`
- speaker: the Japanese name tag (look it up in glossary.md). Empty speaker in a `script_msg`/`trial_msg` line = no name
  tag: usually Akuji's inner monologue or narration; decide from content (thoughts in first person: write them as
  Akuji's thoughts, no quotes).
- box: `script_msg` (dialogue box: 210 px wide, max 3 lines), `trial_msg` (Trial screen: 216 px, max 2 lines),
  `script_choice` (one choice button: 164 px, one line; the options of one choice are consecutive rows),
  `script_name` / `chara_name` (name plate: 82 px, one line), others are menus and tables (see `docs/boxes.tsv`).
- limit: the pixel width of the widest line. The font is proportional: about 5 px per average character, so a
  210 px line holds ~40 characters, an 82 px name plate ~14.
- `{nl}` is a line break. Lines are in story order: use neighbours for context.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. One line per id: never a real tab or newline inside the English.

## Line breaks and codes
- The game does NOT wrap text: you place `{nl}` yourself so no line exceeds the limit, max 3 lines (`trial_msg`: 2).
  Break at natural phrase boundaries; balance lines; don't leave one short word alone on the last line.
- The engine buffer holds 127 bytes per message (ASCII = 1 byte, each code 2, `…` and other symbols 2). A full
  3-line box is about 115 characters. If the English doesn't fit, tighten wording, keep meaning; never abbreviate names.
- Keep every `{c1}` `{c2}` `{c3}` colour code (highlight around the matching English words) and `{var:XXXX}`.
  `{speed:XX}` (typewriter speed), `{dash_l}{dash_mid}{dash_r}` (a long dash) may be kept, moved or dropped.
- Choices: the options of one choice together must stay under ~110 characters total; keep each option short.
- Dry-run: `python -X utf8 tools/batches.py fit "First line{nl}second line" --id <id>` shows px per line and every check.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Run python with `-X utf8`.
Your file tools strip trailing spaces; where `check` wants trailing blanks (a Japanese line ending in spaces), pad
those lines with a tiny one-off script in your scratchpad as the last step.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible (see style reference). JP register markers become English devices, not nothing:
  Kuro's grovelling over-politeness (センエツながら "if I may be so bold", キョウシュク "I'm terribly sorry"), ojou-sama ですわ/ですの -> prim "I daresay", "my dear"; rough ぜ/ねぇ -> clipped, "ya";
  whiny 〜ぅ -> stretched words; robotic or odd speech patterns stay odd. A line any speaker could have said is a mistake.
- Names and terms exactly as in the glossary; Western order (Kureha Haori). Honorifics kept and hyphenated after names
  (Akuji-kun, Kureha-sama, Homa-san, Neon-chan, Haori-senpai, Yamada-sensei); a bare title like 先生 alone = "Teacher"
  / "Sensei" as context needs; 会長 = "President" (student council).
- Punctuation: 「」 -> "...", 『』 -> '...', ……/・・・ -> "...", ！？ -> "!?", ～ -> "~". Plain ASCII preferred;
  `…` ♪ ★ are allowed. Full-width digits/letters -> ASCII. Japanese stays out of the English.
- Never abbreviate to fit. If a line truly can't fit the box, keep the meaning and report it as `LONG: id`.
- Lines of Akuji's inner monologue use no quotation marks. Shouted sound effects in plain text (Kyaaah!, Whoa!).

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
