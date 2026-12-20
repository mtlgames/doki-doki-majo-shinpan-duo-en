# Graphics brief - Doki Doki Majo Shinpan! 2 Duo (NDS)

You redraw Japanese text drawn as graphics (banners, plates, menu sheets, credits) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the drawing yourself; do not dispatch subagents. Read files over ~4 KB in parts (offset/limit): an
output-trimming plugin stubs whole reads. Run Python as `python -X utf8`. Unattended run: nobody answers questions.

## Read first
1. `work/gfx/<group>.txt` - your rows: ROM base paths, what the text says, notes.
2. The pilot: `gfx/title_menu.tsv`, `gfx/styles.json`, `gfx/out/title_menu/` and `python -X utf8 tools/gfx.py --help`.
   Copy the pilot's approach; don't invent another one.
3. `glossary.md` (names and terms exactly as written there) and `docs/fonts.md` (only fonts under `fonts/`;
   `vwf` = the game's own dialogue font, `tools/gfx.py vwf`, best for text under ~11 px).
4. `$SKILL/references/graphics.md` §Edit and re-import and §Lettering (`$SKILL` = output of `python tools/skill.py`).

## Workflow per group
1. `python -X utf8 tools/gfx.py export <ROM base> --out gfx/out/<group>` for each base in your rows (one manifest per
   base; `--pal N` picks the palette row for a sheet/atlas, `--nclr PATH` a palette file with another name).
   `gfx/out/<group>/jp/*.png` are the originals (never edit); the same names beside them are your copies.
2. Look at the jp PNGs (Read shows images; `sheet.py ... --zoom 3` to enlarge) and find each Japanese label's rect.
3. Write `gfx/<group>.tsv` rows `png<TAB>x,y,w,h<TAB>English<TAB>style` (`{nl}` = line break; `mask:<png>:r,g,b`
   = silhouette of an already drawn png, for glow/selected twins as in the pilot). Add your styles to
   `gfx/styles.json` under names starting with `<group>_` (keys: see `text_layer` in tools/gfx.py: font, size,
   min_size, fill, stroke, outline, shadow, xscale, aa, clear, align, valign, dy, tracking, spacing).
   Colours: take them from the original's pixels so they snap to the same palette entries.
4. `python -X utf8 tools/gfx.py draw <group>` then `python -X utf8 tools/gfx.py check gfx/out/<group>/*.json`
   (must exit 0: it imports into memory and fails if any pixel can't be shown, e.g. a tile shared elsewhere).
5. Things the TSV can't do (text over artwork that needs inpainting, labels split over several cells, a sheet
   drawn by hand): write `tools/gfx_<group>.py` that edits the PNGs in `gfx/out/<group>/` from the jp originals,
   then still pass `gfx.py check`. Any PNG you leave identical to its jp original is simply not imported; delete
   copies you don't change to keep the folder small.

## You may write only
- `gfx/<group>.tsv`, your `<group>_*` entries in `gfx/styles.json`, `gfx/out/<group>/`, `tools/gfx_<group>.py`.
  Don't edit `tools/gfx.py`, the build, `glossary.md` or another group's files; don't run the build or an
  emulator, and don't commit. If you need a change to shared code, describe it in your report.

## Style
- Per label class one font, size and fill, chosen before drawing. Full words: condense (`xscale`, or
  `sans-cond-b`) before abbreviating; if it still won't fit, report the shortest wording you'd accept.
- Match the original's colour, outline or glow and position. Under ~11 px use `aa: false` (crisp pixels) or vwf.
- Keep the Japanese logo `どきどき魔女神判2 DUO` (no official English logo). Credits: English (romanize names
  Western order, given name first; Hepburn without macrons unless an official spelling exists).

## Check every image, offline
- `python -X utf8 $SKILL/scripts/sheet.py gfx/out/<group>/X.png --compare gfx/out/<group>/jp/X.png --zoom 3 --out <scratch>.png`
  and read it: every letter readable, nothing left of the Japanese.
- `python -X utf8 $SKILL/scripts/rectcover.py gfx/out/<group>/jp/X.png x,y,w,h.. --new gfx/out/<group>/X.png` exits 0.

## Report (your final message, under 15 lines)
Per group: rows done, rows not done and why, new terms (`JP<TAB>EN`), shared-code changes you need.
