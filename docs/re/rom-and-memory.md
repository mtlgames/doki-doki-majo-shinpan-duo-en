# ROM, Filesystem, Memory Map, and Game States

## Prior work (**verified** via web search, 2026-12-20)
- No completed public English translation patch exists for *Doki Doki Majo Shinpan! 2 Duo* (`YUOJ`).
- Earlier GBAtemp attempts (~2009–2010) stalled before tooling/insertion; a machine-translation script dump (`git.sr.ht/~dajolly/dokimajo-en`) exists for the first game (*Doki Doki Majo Shinpan!*).
- Partial Chinese fan patches ("图片汉化 v1.1" / ~9.8% text) exist in the community without public source tools.
- All formats below were reverse-engineered directly from the ROM and ARM9 binary.

## NDS Header & Cart Space (**verified** via `ndspy` + raw header read)
- **Game title / code / maker / version:** `DOKIMAJO2` / `YUOJ` / `H4` (SNK Playmore) / `0`
- **Cart image size:** `0x10000000` (256.00 MiB / 268,435,456 bytes)
- **Used ROM size (header `0x80`):** `0x0B5C1628` (181.76 MiB)
- **Free cart padding at end (`0xFF`):** **74.24 MiB** — NitroFS files can grow freely when rebuilt with `tools/ndsrom.py`.
- **Overlays:** **0 ARM9 overlays, 0 ARM7 overlays.** All game code is resident in `arm9.bin`.

## NitroFS Layout & Compression (**verified** via full 13,137-file walk)
- **Total files in FAT / FNT:** 13,137 / 13,137 (100% named, all under `_Data/`).
- **Archives:** **0 NARC archives.** Every asset is an individual NitroFS file.
- **Compression:** **No LZ10/LZ11 compression** on `arm9.bin`, scripts, `.dat` tables, or graphics. (12 `.dat` files starting with byte `0x11` were inspected and confirmed to be uncompressed binary tables/scripts whose first count/value happens to be `0x11`.)
- **File counts by extension:**
  - `.dat`: 5,481 (scripts, tables, UV atlases, scene/boss/trial/ASR data)
  - `.nclr`: 1,875 (palettes, `RLCN`)
  - `.ncbr`: 1,715 (linear bitmap graphics, `RGCN` `char_fmt=0x101`)
  - `.ahx`: 1,320 (CRI AHX voices & SE)
  - `.ncer`: 1,197 (OAM cell definitions, `RECN`)
  - `.nanr`: 1,092 (cell animations, `RNAN`)
  - `.ncgr`: 251 (tiled 2D graphics, `RGCN`)
  - `.nscr`: 158 (BG tilemaps, `RCSN`)
  - `.adx`: 34 (CRI ADX BGM, 93.6 MiB total)
  - `.bin`: 12 (Japanese ASR acoustic/language models under `_Data/ASRData/Lang/{JPLarge,JPSmall}/`)
  - `.nftr`: 1 (`_Data/font/font.NFTR`, 150,100 B)
  - `.sdat`: 1 (`_Data/Sound/sound_data.sdat`, 1.37 MiB)
- **Top-level `_Data/` folders:**
  `ASRData` (24), `AdvMove` (705), `BackUp` (32), `Bg` (960), `Boss` (684), `ChapterTitle` (39), `CharaBustUp` (2,344), `ExtraMode` (31), `FreeTrial` (38), `Gallery` (38), `GameOver` (13), `ItemData` (13), `Logo` (6), `MainTitle` (15), `Scene` (435), `Script` (3,296), `Search` (13), `Secret` (1), `Sound` (1,355), `StaffRoll` (34), `SurvivalRank` (22), `Talk` (57), `Trial` (1,911), `WitchCheck` (1,070), `font` (1).

## ARM9 Memory Map & Free Space (**verified** via `ndspy` + ModuleParams parse)
- **ARM9 load address / size / entry:** `0x02000000..0x02123D18` (`0x123D18` = 1,195,288 bytes), entry `0x02000800`.
- **ARM9 compression:** **Uncompressed** (`ModuleParams.compressedStaticEnd = 0`).
- **ARM9 postData (`2106C0DE` footer):** `2106c0dea00b000000000000` -> `ModuleParams` at offset `0x0BA0` (`0x02000BA0`).
- **ModuleParams (`0x02000BA0`):**
  - `autoload_list`: `0x02123D00..0x02123D18` (2 entries)
  - `autoload_data`: `0x02122780` (ROM offset `0x122780` inside `arm9.bin`)
  - `static BSS`: `0x02122780..0x02240860` (size `0x11E0E0`)
  - `SDK version`: `0x04027531` (NitroSDK 4.2)
- **Autoload entries:**
  - `Autoload[0]` (ITCM): dest `0x01FF8000`, size `0x1520`, bss `0x0` (src off `0x122780`)
  - `Autoload[1]` (DTCM): dest `0x027E0000`, size `0x60`, bss `0x1820` (src off `0x123CA0`)
- **ARM9 `.rodata` range:** ~`0x02108000..0x02122780` (contains C++ RTTI, vtables, asset paths, and all 87 ARM9 Shift-JIS strings).
- **Main RAM free space for code hooks & expanded ARM9 strings (**verified**):**
  - References to `0x02240860` (`bss_end` / main arena-lo) appear at exactly two addresses: `0x02000BB0` (`ModuleParams.bss_end`) and `0x02005FFC` (`OS_GetInitArenaLo` literal pool).
  - Following `platform-nds.md`: append a resident `Autoload[2]` block targeting `0x02240860` (aligned), append it to the autoload table (updating `autoload_list` end pointer), and raise the main arena-lo literal at `0x02005FFC` past `Autoload[2]`'s end.

## Game Process Classes (`CProc*`) (**verified** via ARM9 RTTI)
All 31 top-level game states have intact Metrowerks C++ RTTI names in `arm9.bin` (key starting point for the Phase 2 debug warp tool):

| Category | Classes (RTTI address) |
|---|---|
| Boot / Title | `CProcBootSystemLoad` (`0x02112FCC`), `CProcBackupInit` (`0x021125B8`), `CProcLogo` (`0x02111570`), `CProcMainTitle` (`0x02120624`) |
| Adventure / Story | `CProcChapterTitle` (`0x021186EC`), `CProcLogue` (`0x021116B8`), `CProcAdvTalk` (`0x021116C8`), `CProcAdvMove` (`0x02112C6C`), `CProcAdvMapMove` (`0x0211291C`) |
| Gameplay Modes | `CProcWitchCheck` (`0x02116B78`), `CProcTrial` (`0x02113DE4`), `CProcTrialCharaSelect` (`0x02114AA4`), `CProcBoss` (`0x021142B4`) |
| Save / Load | `CProcBackUp` (`0x02111968`), `CProcSave` (`0x02111DF4`), `CProcLoad` (`0x02111F28`), `CProcTitleLoad` (`0x0211209C`), `CProcChapterEndSave` (`0x02111E18`), `CProcClearSave` (`0x02111E98`), `CProcSystemSave` (`0x02112370`), `CProcTrialSave` (`0x02122348`), `CProcSurvivalSave` (`0x021222F0`) |
| Extras / Endings | `CProcOption` (`0x021223FC`), `CProcExtraMode` (`0x02118A80`), `CProcGallery` (`0x0211E5AC`), `CProcFreeTrial` (`0x02121CF4`), `CProcFreeBattle` (`0x02121FC4`), `CProcSurvivalMode` (`0x02120A34`), `CProcSurvivalRank` (`0x021200D0`), `CProcGameOver` (`0x02119014`), `CProcStaffRoll` (`0x02112294`) |

## Process Manager, `CGameData`, and Canvas Control (**verified** via ARM9 disassembly + DeSmuME warps)
- **Process Manager (`0x0212C6B0`):**
  - `0x0212C6B0` (`u32`): `CProc* current_proc`
  - `0x0212C6B4` (`u32`): `current_proc_id` (`0x00..0x1D`, factory switch at `0x02072CA8`)
  - `[current_proc + 0x08]` (`s32`): `next_proc_id` (`-1` when idle; writing `0x00..0x1D` triggers a clean native process switch in `0x02073520`).
  - Enum: `00=BootSystemLoad`, `01=BackupInit`, `02=Logo`, `03=MainTitle`, `04=AdvTalk`, `05=AdvMapMove`, `06=AdvMove`, `07=Boss`, `08=Trial`, `09=Save`, `0A=ChapterEndSave`, `0B=Load`, `0C=TitleLoad`, `0D=Logue`, `0E=ChapterTitle`, `0F=GameOver`, `10=TrialCharaSelect`, `11=SurvivalRank`, `12=ExtraMode`, `13=SurvivalMode`, `14=SystemSave`, `15=StaffRoll`, `16=ClearSave`, `17=WitchCheck`, `18=Gallery`, `19=FreeTrial`, `1A=FreeBattle`, `1B=SurvivalSave`, `1C=TrialSave`, `1D=Option`.
- **`CGameData` (`0x0212C6B8`):**
  - `0x0212C6B8` (`0x08` B): Config/Options (`OPT`)
  - `0x0212C6C0` (`0x26C` B): System/Global unlocks (`SYS`: title unlock flags `+0x1CC..0x1CF`, Extra `+0x1D0..0x1ED`, Gallery `+0x1EE..0x251`, Survival Titles `+0x252..0x269`, Clear `+0x26A`)
  - `0x0212C92C` (`0x12F4` B): Active Save Slot (`SLOT`: location `+0x12C`, items `+0x1F4..0x202`, item count `+0x12D8`, day `+0x12D9` [0-based], time `+0x12DA`, chapter `+0x12DB` [0..7], clear `+0x12DC`, boss id `+0x12DF`)
  - `0x0212DC24..0x0212DC5C`: Transient mode/script parameters (`GD+0x156C..0x15A4`).
- **Save format & checksum (`0x02086C78`):** 64 KiB double-buffered backup (`magic="-DOKI-MAJO-2"`, 32-bit byte-sum checksums); full map in `tools/debug/save_layout.md` and editor in `tools/debug/save.py`.
- **Dialogue canvas continuous redraw (`0x02119FD8`):** `0x02087F68(1, 1)` sets `[0x02119FD4 + 4] = 1`, forcing `CanvasClear` (`0x020884EC`), `CMsgWindow::Draw` (`0x02064B10`), and `CanvasFlush` (`0x0208842C`) to re-render the live `CScript` (`cur_proc + 0x210`) + `CMsgWindow` (`cur_proc + 0x318`) dialogue box and speaker name tag every frame — used by `tools/debug/viewer.lua`.
