# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/font.py` | Drawn for this project (95 ASCII 1bpp 12x11 VWF glyphs) | MIT (same as repo) | yes | Native `CGLP`/`CWDH` VWF patched into `_Data/font/font.NFTR` | Replaces ASCII `0x20..0x7E` bitmaps and widths; leaves all Japanese/symbol glyphs intact |
