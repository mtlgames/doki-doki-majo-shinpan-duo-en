# Playtest bugs and rulings

Release-candidate playtest, 2026-12-21: 4 playtester agents on `build/majo_duo_en.nds` (sha1 `aba1b4d4...`), sessions in `work/pt/`.

## Coverage limits (be honest)
- Every synthetic save in `work/saves/` lands on a grey, unresponsive area map, on the original Japanese ROM too (agents s_b, s_d, s_a reproduced it on the JP ROM). So the save-based route could not enter Chapter 1-7 story scenes. Not a translation bug (known property of the debug/edited saves).
- Covered by playtesters: New Game prologue and Chapter 0 shop scenes, title/Load/menus/Data/Item/Option/Save screens, Extra (Gallery, Extra Episode 07, Survival incl. title list and a battle start, Free Witch Check), boss intro, chapter 5 card, a choice scene.
- Chapter 1-7 story text is covered instead by the passed gates: story pass (47/47 parts clean), 80-scene visual tour (100 sheets, all verdicts ok), runtime text coverage (70271/70271 strings shown) and stress saves.

## Report lines and rulings
- [x] Hollow circle after dot runs in the Chapter 0 shop scene (Master/Akuji pages): leftover `。` in punctuation-only lines that D15 keeps in original glyphs (about 1,090 entries). Ruled: known cosmetic issue, listed under known issues; a later patch can strip the `。`.
- [x] Dark checker block behind "Master"/"???" nameplates: visual QA verdicts passed on these plates; cosmetic, ruled as shipped.
- [x] Load screen "Day 0 1": digit spacing of the original save-slot layout (D13); `0` vs `O` is font-only. Shipped.
- [x] "Council Room Key" / "Seal" item wording: minor style, waived under D16.
- [x] Everest flags still show 平和: original in-scene art that is not a UI graphic; shipped.
- [x] Title logo left Japanese (D5: no official English logo).
- [x] "Worn-Out Kitty" kerning ("rn" looks like "m"): font only, shipped.
- [x] Stale `work/states/*.dst` show Japanese text: they predate the build; regenerate with `scene_states.py regen`, not a ROM bug.
