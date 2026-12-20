# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

Source for D1-D8: the owner's standing answers in the one-shot harness prompt (injected into every run).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-20 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer. |
| D2 | 2026-12-20 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-20 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-20 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default); abbreviate only as a flagged last resort. |
| D5 | 2026-12-20 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-20 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-20 | Existing saves / savestates | user provides, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-20 | Review agent for independent reviews | this agent, other agent:model | codex (from 2026-12-21; before that antigravity:gemini-4-neon-high, which reviewed b001-b196), via `scripts/review_agent.py` (harness setting; wins over anything else here). |
| D9 | 2026-12-20 | Git identity | ask, keep | Already set by the harness (minhnhattonthat); do not change it. |
| D10 | 2026-12-20 | Register, sound effects (unattended run: controller's default under D6) | literal/stiff, natural lively English; romanized SFX, English SFX | Natural, lively modern English keeping the comedy and each voice; English onomatopoeia. Japanese-school setting kept. |
| D11 | 2026-12-20 | Name romanization details (controller default under D2) | Hepburn throughout, fan-wiki forms | Readings from the game's ASR word list; fan-wiki forms where they exist (Lulu not Ruru, Sophy, Kamome Tomozato); Hepburn without macrons otherwise. Nameplates with titles: Angel Lulu, Demon Kuro, Angel Sanome. |
| D13 | 2026-12-20 | Text that can't fit its fixed cell (unattended default under D4) | abbreviate, engine work | Phase 7 widened save-slot col 1 (`0x020396A4`/`0x020396C8`, +0x0B..+0x3B -> +0x09..+0x45 = 60 px) so `第%s話` ships as full `"Chapter %s"` (55 px) instead of `"Ch. %s"`. Fixed sprite-bordered boxes that cannot widen cleanly keep natural non-abbreviated given names/titles: 82 px dialogue nameplate (`CharaName.dat`, stars at x=8/96): `"Teacher"` (`"Homeroom Teacher"` 95 px), `"PA System"` (full English, 54 px), `"Makimi"` (`"Makimi Mikimatsu"` 87 px), `"Kamome"` (`Talk/CharaName.dat:00EA:name`, `"Kamome Tomozato"` 92 px); 78 px Summon Room Free Witch Check list (`ExamenMember.dat`, right of hat icon x=135..216): `"Kamome"` (`0089:member`, 92 px full), `"Yukari"` (81 px full; `CharaName.dat` has `"Yukari Yukarishi"`), `"Makimi"`, `"Teacher"`, `"Nami & Nagi"` (`FreeBattleMember.dat` has `"Kamome Tomozato"` at 92/94 px). |
| D12 | 2026-12-20 | Identical repeated lines (unattended default) | translate each copy, translate once and copy | Translate once (same JP, box and speaker), `batches.py propagate` copies it; saves ~23% of the text. Choice options always translated per group (shared byte budget). Refined by D14. |
| D14 | 2026-12-21 | Review fixes that reached only some D12 copies (phase 6 review: 136 groups differed) | leave per-copy, unify, unify with exceptions | Unify (unattended default under D6): `batches.py fix` carries a fix to every copy still holding the old English and lists copies that differ; `check`/`lint` fail while copies differ. A copy whose context needs other English (he/she, a reply to a different line) goes in `script/repeat_keep.txt` with the reason. The 136 groups were judged in context by codex: 131 unified, 5 kept. |
| D15 | 2026-12-21 | Untranslated full-width text with no kana/kanji (phase 6 review) | leave, translate | Full-width Latin/digits and half-width katakana are text: they need English like any JP line (batch b363: ○A/○B, MADE IN HEAVEN, ｱｸｼﾞ＆ｿﾌｨ). Punctuation-only lines (？？？, ………。, ！？; ~1,500 entries) keep the original glyphs for now, which the font still draws; converting them to ASCII is a polish-pass item. |
