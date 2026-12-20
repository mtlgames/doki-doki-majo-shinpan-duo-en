# Text Engine, Font, Script Bytecode, and Text Tables

## Encoding & Font (`_Data/font/font.NFTR`) (**verified** via NFTR parse + ARM9 disassembly)
- **Encoding:** Standard Shift-JIS (`cp932`) with native **1-byte ASCII (`0x20..0x7E`)** support.
  - Verified in NitroSystem's `NNSi_G2dGetNextCharSJIS` at `0x020E0590`: lead bytes `0x81..0x9F` and `0xE0..0xFF` consume 2 bytes; all other bytes (`0x00..0x80`, `0xA0..0xDF`) consume 1 byte.
  - Original game strings already mix 1-byte ASCII (`VS`, `Myself? Yourself?`, `1`, `2`, `(`, `)`, `=`, `!`, `,`) with 2-byte Shift-JIS.
- **Font file:** `_Data/font/font.NFTR` (150,100 bytes, `RTFN` v1.0, loaded from 17 sites in ARM9 via `0x020E0440`).
  - `FINF`: `encoding=2` (SJIS), `linefeed=11`, `default_width=12`.
  - `CGLP`: `12×11` px cell, `1 bpp`, `17` bytes/glyph, `baseline=10`, `max_w=12`, **7,111 glyphs**.
  - `CWDH`: per-glyph `(left, glyph_width, char_width)` for all 7,111 glyphs (`0..7110`).
    - Glyphs `0..94` (`CMAP` block 3: `0x0020..0x007E`) are half-width ASCII with `char_width = 6` (`glyph_width` 1..5).
    - Japanese glyphs (e.g. `0x829F..0x82F1` at glyph `367..`) have `char_width = 12`.
- **Native VWF (**verified** at `0x020DFE4C` `NNS_G2dTextCanvasDrawString`):**
  - Calls `NNS_G2dCharCanvasDrawChar` (`0x020DFBF0`), which returns the glyph's `char_width` from `CWDH` in `r0`, adds `hSpace` (`[fp, #8]`), and advances the X cursor by `char_width + hSpace`.
  - Editing `CGLP` and `CWDH` in `_Data/font/font.NFTR` yields crisp proportional English VWF natively without replacing the renderer.

## Critical Engine Findings for Phase 5 (Engine Spike) (**verified** via ARM9 disassembly)
1. **Dialogue typewriter stepper assumes 2-byte characters (`0x02064914`):**
   - At `0x02064988..0x020649DC`, each typewriter tick skips `0x1B` by `+2`, `0x0D` by `+2`, `0x0A` by `+1`, and **all other characters by `+2` (`0x020649CC`)**.
   - With 1-byte ASCII in dialogue, stepping `+2` can land mid-tag on a `0x1B` control code at an odd byte offset.
   - **Required Phase 5 hook:** Patch `0x020649CC` to check Shift-JIS lead bytes (`0x81..0x9F` or `>=0xE0` -> `+2`, else `+1`) and handle 4-byte `0x1B 0x14 0x1B <spd>` and 5-byte `0x1B 0x1E 0x1B <t> <id>` cleanly.
2. **Dialogue message buffer limit (`0x02064820` & `0x02064914`):**
   - Source buffer at `[msg_obj + 0x04 .. +0x83]` and display buffer at `[msg_obj + 0x84 .. +0x103]` are **128 bytes (`0x80`) each** (127 bytes + NUL).
   - `CScriptMsg` reads a `u8` length (max 255 bytes), and `CLogMsg` backlog expansion buffer (`0x02063980`) is `0x100` (256 bytes).
   - Max original JP dialogue entry across all 68,621 script strings is 114 bytes. Enforce `<= 127` bytes per `CScriptMsg`/`CScriptSubMsg` (or split long lines into an extra `CScriptMsg` + `0x06`/`0x05` page if ever needed).

## Inline Text Control Codes (`0x1B` escapes) (**verified** via `0x02064BC8`, `0x0206345C`, `0x020639B8`, `0x020342AC` + full-script scan)

### Dialogue / Script Text (`0x02064BC8` TagCallback)
| Bytes | Length | Meaning | Occurrences in scripts |
|---|---:|---|---:|
| `1B 01` | 2 | Newline (`x = start_x`, `y += 14`) | 55,357 |
| `1B 02` | 2 | Text color 1 (default) | 2,762 |
| `1B 03` | 2 | Text color 2 (highlight) | 2,614 |
| `1B 04` | 2 | Text color 3 (highlight 2) | 36 |
| `1B 14 1B <spd>` | 4 | Set typewriter frame delay to `<spd>` (`0x02..0x0F`) | 463 |
| `1B 15` | 2 | Horizontal dash segment — middle (`w=12`, `y+5`, `x+=12`) | 2,904 |
| `1B 16` | 2 | Horizontal dash segment — left end (`x+2`, `w=10`, `x+=12`) | 2,061 |
| `1B 17` | 2 | Horizontal dash segment — right end (`x+0`, `w=10`, `x+=12`) | 351 |
| `1B 1E 1B <type> <id>` | 5 | Print integer game variable (full-width digits, 12 px/digit) | 47 |

- Note on `1B 15`/`1B 16`/`1B 17`: rendered via `0x02064A64..0x02064AF0` as 1px-tall centered horizontal lines forming seamless Japanese em-dashes (`──`, `───`).

### Item Caption Text (`_Data/ItemData/Data/ItemCaption_*.dat`, `0x020342AC` TagCallback)
- `0x0A` (`\n`): Newline.
- `1B 01`: Text color 1 (body).
- `1B 02`: Text color 2 (item title header).

## Script Bytecode Format (`_Data/Script/`) (**verified** via ARM9 disassembly + 100% parse of all 3,288 live files)
- **Script loader:** `0x0206DC44`; **opcode factory switch (`0x00..0xC4`):** `0x0206BD14` (197 opcodes total: 183 fixed-size, 5 unused returning NULL: `0x43, 0x44, 0x7B, 0x7C, 0xA5`, and 9 variable-size). Full opcode table exported during recon from ARM9 `vt[3]` (`ReadFromStream`) methods.
- **Single-script binary layout** (`Logue`, `ScriptCharaData`, `ScriptCommonData`, `ScriptSceneData`):
  - `u16 op_count` (little-endian)
  - `op_count` sequential opcodes: `u8 opcode_id` + opcode payload.
  - **Jumps use label IDs (`0x00 CScriptLabel` / `0x01 CScriptJump`), NOT byte offsets.** Resizing strings inside a script requires zero offset recalculation.
  - Note: `_Data/Script/ScriptCharaData/Chapter06/36/01_2_020.dat` has trailing all-zero padding (`514` live bytes in an `8192`-byte file).
- **`PackScript` container layout** (`_Data/Script/Examen/PackScript00..33.dat` at `0x020932A4` and `_Data/Script/Trial/PackScript00..09.dat` at `0x0204D788`):
  - `u16 sub_count` (loop counter masked `& 0xFF`, max 255)
  - `sub_count` sequential entries: `u16 byte_size`, `u16 script_id`, `byte_size` bytes of standard single-script bytecode.
  - Note: all 10 `Trial/PackScript00..09.dat` files are zero-padded to fixed `46,080` (`0xB400`) bytes; all trailing bytes past the last entry were verified to be `0x00`.
- **Variable-size opcodes (all 9 verified from ARM9 `vt[3]`):**
  - `0x02 CScriptIf` (`0x02069B90`): `3` header bytes + recursive `CScriptIfData` tree (`u8 n`, `n-1` operator bytes if `n>1`, then `n` nodes of `kind=0` nested `CScriptIfData` or `kind=1` 7-byte leaf condition `0x02069FF4`).
  - `0x03 CScriptMsg` & `0x1E CScriptSubMsg` (`0x0206F500`) — **TEXT OPCODES:**
    - `u8 chara_id` (`0` = narration/no name tag, `>=1` = `CharaName.dat[chara_id - 1]`)
    - `s8 face_id` (`0xFF` = none)
    - `u8 has_custom_name` (`1` -> `u8 name_len` + `name_len` SJIS bytes follow; `0` -> none)
    - `u8 msg_len` + `msg_len` SJIS bytes
  - `0x3A CScriptChoice` (`0x02068584`) — **TEXT OPCODE:**
    - `u8 count`, `u8 label_id[count]`, then `count` entries of `u8 str_len` + `str_len` SJIS bytes.
  - `0x3C CScriptRandJump`, `0x8D CScriptChangeReaction`, `0xA2 CScriptSetSearchCharaIcon`: `u8 count` + `u8[count]`.
  - `0x8A CScriptCalculate` (`0x02091134`): `u8`, `u8`, `u8 count` + `count × 7` bytes.
  - `0x8C CScriptSwitch` (`0x020916CC`): `u8`, `u16`, `u8 count` + `count × 4` bytes.
- **Script corpus totals (verified across 3,288 live files = 9,062 scripts/sub-scripts):**
  - `64,812` `CScriptMsg` lines + `1,623` custom speaker names + `2,186` `CScriptChoice` options = **68,621 strings** (2,960,046 raw bytes; max single string = 114 bytes).
- **Unused legacy files (**verified**):**
  - `_Data/Script/ScriptSceneData/Chapter01/03_05/00_006..013.dat` (8 files): older Doki Majo 1 format (missing the `has_custom_name` byte in `0x03`). Confirmed 0 references to `03_05` in ARM9; leave untouched.

## Non-Script Text `.dat` Tables (**verified** — 100% parsed to exact EOF)
| File(s) | Entries | Binary Format | Notes |
|---|---:|---|---|
| `_Data/Talk/CharaName.dat` | 75 | `u8 count`; per entry: `u8 len`, `char[len]`, `6` metadata bytes | Speaker name tags |
| `_Data/AdvMove/MenuData/MenuCaption_00..01.dat` | 5 + 2 = 7 | `u8 count`; per entry: `u16 len`, `char[len]` | Menu & option help captions |
| `_Data/ItemData/Data/ItemCaption_00..09.dat` | 34 | `u32 count`; per entry: `u32 id`, `u32 len`, `char[len]` | Evidence names + descriptions (`1B 02`/`1B 01`/`\n`) |
| `_Data/ExtraMode/SetExtraData.dat` | 18 | `u8 count`; per entry: `u8 len`, `char[len]`, `8` metadata bytes | Extra Episode titles (entry 4 is already ASCII `Myself? Yourself?`) |
| `_Data/Boss/FreeBattleData/SetData/FreeBattleMember.dat` | 17 | `u8 count`; per entry: `u8 len`, `char[len]` | Free Battle opponent list |
| `_Data/WitchCheck/SetData/ExamenMember.dat` | 35 | `u8 count`; per entry: `u8 len`, `char[len]` | Free Witch Check character list |
| `_Data/WitchCheck/ASRWordData/DicData/DicData00..33.dat` | 215 | `u8 count`; per entry: `u8 len`, `char[len]` | Witch Check topic/dictionary categories |
| `_Data/WitchCheck/ASRWordData/WordData/WordData00..33.dat` | 1,196 | `u8 count`; per entry: `u8 disp_len`, `disp[disp_len]`, `u8 cat`, `u8 flag`, `u8 nread`, `nread × (u8 rlen, reading[rlen])`, `u8 nscr`, `u16 scr_id[nscr]` | **CRITICAL:** Translate ONLY `disp` (on-screen prompt); **keep `reading` katakana unchanged** so the Japanese microphone ASR model (`_Data/ASRData/Lang/`) does not break! |

- **Unused ASR test files (**verified** 0 ARM9 refs):** `_Data/ASRData/DicData/{CheckASRWord00,test}.dat` and `_Data/ASRData/WordData/WordData00..02/*` are unused dev test data; skip.

## ARM9 Embedded Strings (**verified** via 32-bit pointer/xref scan of `.rodata` `0x02108000..0x02122780`)
- **87 referenced NUL-terminated Shift-JIS strings** in `arm9.bin` `.rodata` (every one has a verified 32-bit literal pool pointer in `.text`):
  - **UI / system prompts (~54 strings):** Save/Load/Init/Error messages (`セーブしてもよろしいですか？`, `ロード中です`, `データを書けませんでした。\n...`, etc.), Yes/No (`はい`/`いいえ` × 3 copies at `0x021118B8`, `0x0211FA80`, `0x021219AC`), unlock notifications (`サバイバルモードが追加されました`, etc.), Save slot labels (`クリアデータ`, `最終話`, `第%s話`, `%s%s日目`, `終了`, `午前`, `午後`, `放課後`, `★`), Choice header (`選択肢`), Extra/Gallery/FreeCheck/Boss prompts (`どのお話をお選びで…？`, `中断してもよろしいですか？`, `回想シーンに移りますか？`, `%s を` / `呼び出しますですか？`, `%s で` / `ございますですか？`, etc.).
  - **Full-width digit tables (3 × 10 = 30 strings):** `０`..`９` at `0x021121F8`, `0x02115140`, `0x021151FC` (plus `．` at `0x02111FCC`, `0x02112074`, `0x021126EC`).
  - **Warning:** In Metrowerks `.rodata`, vtable words often immediately precede 4-byte-aligned strings with no separating NUL byte (`はい` at `0x021118B8`, `セーブしてもよろしいですか？` at `0x02111F08`). Always extract/repoint ARM9 strings by their exact literal-pool pointer table, relocating longer English strings into the new `Autoload[2]` block.

## Phase 4 Extraction Format (**verified** by `tests/test_extract.py` roundtrip + coverage, 6 passed)
- **Entry point:** `python -X utf8 tools/extract.py` writes `tbl/jp.tbl`, `tbl/jp_text.tbl`, `tbl/en.tbl` and `script/**/*.json` (82 files, 70,305 entries, 70,305 unique ids). Parsers and output grouping live in `tools/scriptio.py`; `tools/tbl.py` is the skill table codec copied into the repo.
- **Output layout:** `script/ScriptCharaData/Chapter00..08.json`, `script/ScriptSceneData/Chapter00..08.json`, `script/Logue/Chapter00..07.json`, `script/ScriptCommonData/{common,Battle,Examen}.json`, `script/Examen/PackScript00..33.json`, `script/Trial/PackScript00..09.json`, `script/tables/{CharaName,MenuCaption,ItemCaption,SetExtraData,FreeBattleMember,ExamenMember,DicData,WordData}.json`, and `script/arm9.json`.
- **Entry fields:** `id` (stable address-based: `<NitroFS path without _Data/>:<hex byte offset>:<kind>`, or `arm9.bin:0x<VA>`), `file`, `offset`, `len` (raw JP bytes), `kind`, `jp` (decoded through `tbl/`), `en` (`""` until translated), `max` (0 = unmeasured; set in the Phase 5 width gate), `box` (initial group: `script_msg`, `script_name`, `script_choice`, `chara_name`, `menu_caption`, `item_caption`, `extra_title`, `free_battle_member`, `examen_member`, `dic_data`, `word_data`, `arm9`), `speaker` (resolved `CharaName.dat[chara_id-1]` or custom name), `status` (`todo` / `done` / `data`), `notes`; optional `chara_id`, `face` (script messages/custom names), `dup` (choice options of one 0x3A opcode share a batch group), `reading` (WordData ASR katakana list, kept Japanese), `va` (ARM9 virtual address). Re-running `extract.py` preserves existing `en`/`status`/`max`/`box`/`notes`.
- **Tables (bytes in the repo):**
  - `tbl/jp.tbl`: full cp932 (ASCII 0x20..0x7E, half-width katakana 0xA1..0xDF, all valid two-byte pairs) plus script dialogue controls `1B01={nl}`, `1B02={c1}`, `1B03={c2}`, `1B04={c3}`, `1B141B={speed:1}`, `1B15={dash_mid}`, `1B16={dash_l}`, `1B17={dash_r}`, `1B1E1B={var:2}`.
  - `tbl/jp_text.tbl`: full cp932 plus data-table/ARM9 controls `0A={nl}`, `1B01={c1}`, `1B02={c2}` (ItemCaption title/body colours). Non-canonical duplicate cp932 mappings would decode as `[XX]` and re-encode; extracted text uses none.
  - `tbl/en.tbl`: printable 1-byte ASCII plus punctuation/symbols present in the NFTR font (`… ‘ ’ “ ” ― ～ × ÷ ± ° ℃ ※ ♪ ★ ☆ ○ ● ◎ △ ▲ ▽ ▼ ◇ ◆ □ ■ → ← ↑ ↓ ⇒ ♀ ♂ § ¶ ￥`).
- **Extracted counts (exact, checked against source files):**
  - Scripts: 3,288 live files (3,244 plain + 44 PackScript containers with 5,818 sub-scripts) = 9,062 scripts; 64,812 `0x03` messages (no `0x1E` in the live corpus), 1,623 custom speaker names, 884 `0x3A` choices with 2,186 options = **68,621 script strings / 2,960,046 raw bytes**. One custom speaker name occurs with `chara_id = 0` (speaker has no `CharaName.dat` base name). All non-live trailing bytes are zero padding (7,678 bytes in plain scripts; pack padding/tails 190,935 zero bytes) and are consumed/checked.
  - Tables: 84 files, **1,597 entries** across the 8 table families (75 + 7 + 34 + 18 + 17 + 35 + 215 + 1,196); every file parses to exact EOF; WordData's 58,052 bytes of ASR katakana readings are kept raw/Japanese and only `disp` is translatable.
  - ARM9: **87** referenced `.rodata` strings (derived from 4-aligned 32-bit literal-pool pointers into `0x02108000..0x02122780`); 53 translatable UI/system prompts and 34 marked `data` (30 full-width digit table cells `０..９`, 3 `．`, 1 `★`).
  - Excluded by design (documented in recon): 8 unused Doki Majo 1 legacy scripts under `ScriptSceneData/Chapter01/03_05/00_006..013.dat`; 12 unused ASR dev-test `.dat` files under `_Data/ASRData/` (0 ARM9 refs). Tile-drawn graphics text (pixel data, not SJIS) is covered by the Phase 1 survey in `docs/re/graphics.md` and redrawn in Phase 6.
- **Coverage check:** `python -X utf8 -m pytest -q tests/test_extract.py` verifies `tbl.encode(tbl.decode(raw)) == raw` for every extracted string against the original ROM, exact JSON/source offset sets for all script/table/ARM9 entries, source counts above, strict EOF/padding consumption, and a sweep of all non-source `.dat` files for Japanese runs (only the 12 excluded unused ASR test files match). It does not cover tile-drawn graphics text or reinterpret other binary formats.

## Phase 5 Engine Spike, VWF, Hooks & Measured Boxes (**verified** by `tools/check_phase5.py` + marker ROM warps)
- **Native VWF (`tools/font.py` -> `_Data/font/font.NFTR`):**
  - All 16 `NNS_G2dTextCanvas` init sites (`0x02087EF8` callers) set `hSpace = 0`, `vSpace = 2`, so `NNS_G2dTextCanvasDrawString` (`0x020DFE4C`) and `NNS_G2dTextCanvasDrawTaggedText` (`0x020E018C`) advance X by exact `CWDH.char_width` px.
  - Replaced ASCII `0x20..0x7E` (glyphs `0..94`) with a custom 1bpp proportional `12×11` VWF pixel font (9 px caps `y=0..8`, 6 px x-height `y=3..8`, 2 px descenders `y=9..10`, `left=0`, `char_width = gw + 1` for 1 px drop-shadow / outline clearance; tabular 6 px digits `0..9`). Non-ASCII/symbol glyphs kept untouched. Verified on a 2× zoomed all-ASCII + symbols + color-tag torture sheet (`work/qa/shots/torture_sheet.png`).
- **ARM9 `Autoload[2]` & hooks (`tools/arm9patch.py`):**
  - Appends a 32-byte-aligned resident `Autoload[2]` block at `0x02240860` (immediately past static BSS end; updates `ModuleParams` at `0x02000BA0` to a 3-entry autoload list and raises `OS_GetInitArenaLo` at `0x02005FFC` past `Autoload[2]`).
  - `0x0206496C` (`hook_typewriter_step` -> returns to `0x020649EC`): steps 1-byte ASCII `+1`, 2-byte Shift-JIS (`0x81..0x9F`, `0xE0..0xFF`) `+2`, `1B 14 1B <spd>` `+4`, `1B 1E 1B <t> <id>` `+5`, and all other `1B xx` `+2`.
  - `0x020646DC`: default typewriter delay changed `2 -> 1` frame/char so 1-byte English types at the same reading pace as 2-byte Japanese.
  - `0x0206EFDC` (`hook_nametag_center` -> returns to `0x0206F070`): replaces manual `x = 0x35 - (strlen * 12) / 4` centering for both `CharaName.dat` and custom `0x03` speaker names with exact VWF width via `NNSi_G2dTextCanvasGetStringWidth` (`0x020DEDB8`), centered around `x = 53` clamped `>= 8`.
  - `0x0203BFB4` / `0x0203BFD0`: switches `CProcSystemSave` unlock banner from manual `strlen`-centering (`H_LEFT = 0x209`) to native NitroSystem `H_CENTER` (`0x411`).
  - Relocates all 53 translatable ARM9 `.rodata` strings into `Autoload[2]`, updates every literal-pool / `.rodata` pointer, and zeroes vacated original bytes.
- **Hard engine buffer limits (**verified** via ARM9 disassembly):**
  - `script_msg` / `trial_msg`: `127` bytes (`CMsgWindow` src/dst buffers `0x80` at `+0x04`/`+0x84` and `CLogMsg` buffer `0x80` at `+0x228`).
  - `chara_name` / `script_name` / `arm9_choice_hdr`: `31` bytes (`CLogMsg` speaker buffer `0x20` at `+0x0C`).
  - `script_choice`: all options of one `0x3A` opcode concatenated with `1B 05`/`1B 06` + `1B 01` into a `0x80` stack buffer at `0x020686C0` (`sum(len(opt)+2) + 2*(n-1) <= 127` bytes).
  - `arm9_unlock`: `63` bytes (`0x40` buffer at `+0x2C`, `0x0203BCBC`); `arm9_save_slot` `sprintf` buffers: `35` bytes (`0x24` stack buffers at `0x020397C8` / `0x02039890`).
  - `MenuCaption_00..01`: native horizontal scrolling marquee (`0x0203EE80` / `0x020C1320`, width measured via `0x020DEE64`).
- **20 measured box groups (`docs/boxes.tsv`, `tools/boxes_data.py`):** split `Trial/PackScript` (`trial_msg`, **2 lines max**, 216 px) from `script_msg` (**3 lines max**, 210 px — ruler verified 4 px clear of `▼` arrow at `x=234`) and split `arm9` into 8 screen-layout groups (`arm9_yesno`, `arm9_save_slot`, `arm9_dialog`, `arm9_unlock`, `arm9_choice_hdr`, `arm9_bubble`, `arm9_summon_bubble`, `arm9_summon_confirm`). All 20 groups have in-game proof shots in `work/qa/shots/box_*.png` and pass `boxes.py` with 0 problems.

