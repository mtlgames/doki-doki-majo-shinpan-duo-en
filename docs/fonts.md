# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/LiberationSans-{Bold,Regular}.ttf`, `fonts/LiberationSerif-Bold.ttf` | github.com/liberationfonts/liberation-fonts release 2.1.5 | SIL OFL 1.1 (`fonts/LICENSE-Liberation.txt`) | yes | Graphics-text lettering (`tools/gfx.py`, `typeset.py`) | none |
| `fonts/LiberationSansNarrow-{Bold,Regular}.ttf` | github.com/liberationfonts/liberation-sans-narrow release 1.07.6 | GPLv2 with font exception (`fonts/LICENSE-LiberationNarrow.txt`) | yes (rendered pixels) | Condensed graphics labels | none |
| `tools/font.py` | Drawn for this project (95 ASCII 1bpp 12x11 VWF glyphs) | MIT (same as repo) | yes | Native `CGLP`/`CWDH` VWF patched into `_Data/font/font.NFTR` | Replaces ASCII `0x20..0x7E` bitmaps and widths; leaves all Japanese/symbol glyphs intact |
