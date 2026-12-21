# Graphics Formats and Graphics-Text Survey

## Nitro Graphics Formats Used (**verified** via full directory render + NCER/NSCR/NCLR parse)
All graphics are uncompressed individual Nitro files under `_Data/`:
1. **Tiled 2D BG (`NCGR` + `NSCR` + `NCLR`):** Standard 4bpp/8bpp tiled character graphics with tilemap screen (e.g. `Logo/`, `AdvMove/MainBack/`, `AdvMove/SubBack/`, `Bg/Search/`, `SurvivalRank/`, `GameOver/BG/`).
2. **2D OAM Cell Sprites (`NCGR` or `NCBR` + `NCER` + `NCLR` [+ `NANR`]):** 1D OBJ sheets assembled via `.NCER` cell OAM tables (`MainTitle/OBJData`, `ChapterTitle/OBJData`, `AdvMove/MenuIcon/Interface_00_02..03_m`, `ExtraMode/OBJData`, `FreeTrial/OBJData`, `Gallery/OBJData`, `SurvivalRank`, `Talk/Interface_10..11`, `Search/Interface_02_00_s`, `WitchCheck/Select`, `Boss/BossSubObj`, `CharaBustUp`, `Bg/Talk/Event/Main`).
   - `.NCBR` has `RGCN` `char_fmt = 0x101` (linear bitmap per OAM sprite); `.NCGR` is 8×8 tiled per OAM sprite.
3. **3D / Texture Atlases (`_m.NCBR` + `.NCLR` + `.dat`):** Flat linear 2D texture atlases with companion `.dat` UV/rect table (`AdvMove/DayInfo/`, `AdvMove/MenuIcon/Interface_00_00_m`, `BackUp/OBJData/Interface_06_01_m`, `GameOver/OBJ/Interface_05_01_m`, `SurvivalRank/Interface_07_01_00_m`, `Talk/Interface_00_00_00_m`, `Trial/TrialItem/Interface_01_00_m`, `Boss/BossDirect/`, `Boss/BattleDirectMsg/`, `StaffRoll/`).

## Graphics-Text Survey (**verified** via full static render of all UI/Title/Chapter/Map/Boss/Event/Special sheets + cold-boot DeSmuME tour `work/re/tour_boot/`)

Per Decision D5: translate all Japanese graphics text; keep the main title logo (`どきどき魔女神判2 DUO`) Japanese because the game has no official English logo. Per Decision D3: credits in English.

### 1. Title, Opening Prologue, and Chapter Cards
| Screen / Element | Files | Format | Original Japanese / Notes | Action |
|---|---|---|---|---|
| Main Title Logo | `_Data/MainTitle/OBJData/MainTitleObject_00.{NCBR,NCER}` + `MainTitle.NCLR` | NCBR+NCER (3 cells) | `どきどき魔女神判2 DUO` | **Keep Japanese (D5 — no official EN logo)** |
| Small Logo on Save/Load | `_Data/BackUp/OBJData/Interface_06_01_s.{NCGR,NCER,NCLR}` (cell 5) | NCGR+NCER | Small `どきどき魔女神判2 DUO` logo | **Keep Japanese (D5)** |
| Main Title Menu | `_Data/MainTitle/OBJData/MainTitleObject_01.{NCBR,NCER,NCLR}` | NCBR+NCER (19 cells, normal+glow pairs) | `ニューゲーム`, `コンティニュー`, `エクストラ`, `ギャラリー`, `エクストラエピソード`, `サバイバル`, `フリー魔女チェック`, `オプション` | Redraw EN |
| Opening Prologue Slides (6) | `_Data/CharaBustUp/TalkChara_97_00..05.{NCBR,NCER,NCLR,NANR}` | NCBR+NCER | `かつて世界には / ほんの少しだけ魔法があって` … `これはその騒動から / ほんの少しあとの物語―――` (verified in cold-boot tour!) | Redraw EN |
| Chapter Title Cards (8 chapters) | `_Data/ChapterTitle/OBJData/ChapterTitleObject_01_00..07.{NCBR,NCER,NCLR}` | NCBR+NCER (4 cells each: normal+mask for chapter# & title) | `第1話 りっちなうぃっち？おじょうさまはまじょ？` .. `最終話 ...` | Redraw EN |

### 2. Adventure Map, Area/Room Banners, and Menus
| Screen / Element | Files | Format | Original Japanese / Notes | Action |
|---|---|---|---|---|
| Area Map Banners (7) | `_Data/AdvMove/MainBack/AreaBg00_00_s..AreaBg06_00_s.{NCGR,NSCR,NCLR}` | NCGR+NSCR | `旧校舎`, `郊外`, `グラウンド周辺`, `普通校舎`, `校門周辺`, `イベント会場`, `商店街` | Redraw EN |
| Room Name Banners (69) | `_Data/AdvMove/SubBack/TalkBg_*_s.{NCGR,NSCR,NCLR}` (69 files) | NCGR+NSCR | `2-A教室`, `生徒会室`, `家庭科室`, `職員室`, `保健室`, `音楽室`, `2-A教室前廊下`, etc. (all 69 room headers) | Redraw EN |
| Day / Time HUD | `_Data/AdvMove/DayInfo/Interface_00_04_m.{NCBR,NCLR,dat}` | NCBR+dat atlas | `午前`, `午後`, `放課後`, `日目` (digits `0..9` OK) | Redraw EN |
| Adventure Menu & Time Pills | `_Data/AdvMove/MenuIcon/Interface_00_00_m.{NCBR,NCLR,dat}` | NCBR+dat atlas | `メニュー`, `データ`, `アイテム`, `オプション`, `午前`, `午後`, `放課後`, `真夜中` | Redraw EN |
| Options Menu Labels | `_Data/AdvMove/MenuIcon/Interface_00_02_m.{NCGR,NCER,NCLR,NANR}` | NCGR+NCER (31 cells) | `システム`, `サウンド`, `シングル`, `ダブル`, `遅い`, `普通`, `速い`, `分割`, `連結`, `探索時タッチ方式`, `ダブルタッチ速度`, `魔女チェック表示モード`, `メッセージ音` | Redraw EN |
| Panda / Usamaru Labels | `_Data/AdvMove/MenuIcon/Interface_00_03_m.{NCGR,NCER,NCLR,NANR}` | NCGR+NCER (cells 17..20) | `逆パンダ`, `うさ丸` | Redraw EN |
| Save / Load Buttons | `_Data/BackUp/OBJData/Interface_06_01_m.{NCBR,NCLR,dat}` | NCBR+dat atlas | `セーブ`, `ロード` | Redraw EN |
| Search Screen Controls | `_Data/Bg/Search/Interface_02_01_s.{NCGR,NSCR,NCLR}` | NCGR+NSCR | `調べる`, `取る`, `ログ` | Redraw EN |
| Search Character Plates | `_Data/Search/Interface_02_00_s.{NCGR,NCER,NCLR,NANR}` | NCGR+NCER (cells 24..32) | `西村アクジ`, `悪魔クロ`, `羽織くれは`, `比路ソフィ`, `友里かもめ`, `双葉なぎ＆なみ`, `渚烈火`, `理澄ねおん`, `桜ひめき` | Redraw EN |
| Talk / Capture Status | `_Data/Talk/Interface_00_00_00_m.{NCBR,NCLR,dat}` | NCBR+dat atlas | `逆パンダ捕獲数`, `データ` | Redraw EN |
| Item Screen Header (Trial) | `_Data/Trial/TrialItem/Interface_01_00_m.{NCBR,NCLR,dat}` | NCBR+dat atlas | `アイテム` | Redraw EN |

### 3. Witch Check, Trial, Extras, Gallery, Survival, and Game Over
| Screen / Element | Files | Format | Original Japanese / Notes | Action |
|---|---|---|---|---|
| Doki-Doki Checker Header & Dict Tabs | `_Data/Talk/Interface_10_01_01_s.{NCGR,NCER}` & `Interface_11_01_s.{NCGR,NCER,NCLR}` | NCGR+NCER | `どきどきチェッカー`, `辞書選択`, `言葉選択` | Redraw EN |
| Witch Check Yes/No Buttons | `_Data/WitchCheck/Select/Interface_10_02_m.{NCBR,NCER,NCLR}` | NCBR+NCER (cells 12..17) | `はい`, `いいえ` (3 states each) | Redraw EN |
| Extra Mode Header | `_Data/ExtraMode/OBJData/Interface_09_02_00_s.{NCGR,NCER,NCLR}` | NCGR+NCER | `エクストラエピソード` | Redraw EN |
| Extra Mode Character Preview Cards (8) | `_Data/ExtraMode/OBJData/Interface_09_02_01..08_s.{NCGR,NCER}` + `09_02_00_s.NCLR` | NCGR+NCER (8bpp ext pal) | Character nameplates on filmstrip preview (`聖花ころん`, `羽織くれは`, `比路ソフィ`, `友里かもめ`, `双葉なぎ＆なみ`, `渚烈火`, `理澄ねおん`, `桜ひめき`; added in Phase 8 QA) | Redraw EN |
| Gallery Header | `_Data/Gallery/OBJData/Interface_12_01_s.{NCGR,NCER,NCLR}` | NCGR+NCER | `ギャラリー` | Redraw EN |
| Free Witch Check Character Plates | `_Data/FreeTrial/OBJData/Interface_14_03_s.{NCGR,NCER}` | NCGR+NCER (10 cells) | `羽織くれは`, `比路ソフィ`, `友里かもめ`, `双葉なぎ`, `双葉なみ`, `渚烈火`, `理澄ねおん`, `桜ひめき`, `聖花ころん`, `聖夜ノエル` | Redraw EN |
| Survival Rank Headers & Titles | `_Data/SurvivalRank/Interface_07_00_01_s.{NCGR,NSCR,NCLR}`, `Interface_07_01_00_m.{NCBR,NCLR,dat}`, `Interface_07_01_00_s.{NCGR,NCER}`, `Interface_07_01_01_s.{NCGR,NCER}` | Mixed BG/OBJ/Atlas | `称号一覧`, `サバイバル`, `人`, `称号`, and 24 rank titles (`ぐったりにゃんこ` .. `ひめき親衛隊`) | Redraw EN |
| Game Over Menu & SFX | `_Data/GameOver/OBJ/Interface_05_01_m.{NCBR,NCLR,dat}`, `Interface_05_00_s.{NCGR,NCER,NCLR}` | Atlas + NCGR+NCER | `リトライ`, `タイトル` (`Interface_05_01_m`); comic SFX `にょ〜!!` (`Interface_05_00_s` cells 71..73) | Redraw EN |

### 4. Boss Battle UI, VS Banners, and Sub-Screen Tips
| Screen / Element | Files | Format | Original Japanese / Notes | Action |
|---|---|---|---|---|
| Boss Result & Rank Titles | `_Data/Boss/BossDirect/Interface_04_01_00..02_m.{NCBR,NCLR,dat}` | NCBR+dat atlas | `人抜き` (`00_m`), 24 Survival rank titles (`01_m`, `02_m` — mirror of SurvivalRank titles) | Redraw EN |
| Boss VS Cut-in Banners | `_Data/Boss/BattleDirectMsg/BossVs_01_*_m.{NCBR,NCLR,dat}` (43 files; 17 bosses) | NCBR+dat atlas | `VS 赤井まほ`, `VS 安倍マリア`, `VS 羽織くれは`, …, `VS マーローくん` (some bosses span 2–3 files including white silhouette mask) | Redraw EN |
| Boss Sub-Screen Name Plates | `_Data/Boss/BossSubObj/Interface_04_00_s.{NCGR,NCER,NCLR,NANR}` | NCGR+NCER (cells 24..32) | 9 character name plates (`西村アクジ`..`桜ひめき`) | Redraw EN |
| Boss Sub-Screen Advice Bubbles (9 files) | `_Data/Boss/BossSubObj/Interface_04_01_00_s.{NCGR,NCER}` & `Interface_04_02_00..07_s.{NCGR,NCER}` | NCGR+NCER (2 tip bubbles each = 18 bubbles) | Claudia's baked-in Japanese boss-fight strategy hints! | Redraw EN |
| Boss Sub-Screen Partner Skill Cards (8 files) | `_Data/Boss/BossSubBg/Interface_04_03_00..07_s.{NCGR,NCER}` + `BossSubObj/Interface_04_00_s.NCLR` | NCGR+NCER (8bpp ext pal) | Partner ability names & descriptions (`天使剣`, `ネガティブアタック`, `百日紅`, `桜梅桃李`, `ライ太`, `ペロケ`, `雷神の術`, `手裏剣`, `毒手裏剣`, `アイスシュート`, `アイスクラッシュ`, `スノーシーン`, `一閃`, `紅蓮`, `アブソーブワルツ`, `ソニックウェーブ`, `エンジェルブラスター`, `エンジェルスィーパー`; added in Phase 8 QA) | Redraw EN |

### 5. Story Event CGs, Item Cards, and Credits
| Screen / Element | Files | Format | Original Japanese / Notes | Action |
|---|---|---|---|---|
| Staff Roll (Credits) | `_Data/StaffRoll/StaffImage_00..16.{NCBR,NCLR}` (17 files) | NCBR+NCLR | Already English (`PRODUCER`, `DIRECTION & GAME DESIGN`, etc.) **EXCEPT** `StaffImage_15.NCBR` has `ALL キミの勇者 STAFF` (`Kimi no Yuusha`) | Redraw `StaffImage_15.NCBR` EN (D3) |
| Item Close-Up Cards (2) | `_Data/CharaBustUp/TalkChara_99_01.{NCBR,NCER,NCLR}`, `TalkChara_99_26.{NCBR,NCER,NCLR}` | NCBR+NCER | `羽織くれは様ファンクラブ会員証` (`99_01`), Himeki's business card `桜ひめき` (`99_26`) | Redraw EN |
| Story Event CGs with Baked JP Text (12) | `_Data/Bg/Talk/Event/Main/TalkBg_01_{28,31,32,33,36,39,41,46,50,53,54,55,57}_m.{NCBR,NCER,NCLR}` | NCBR+NCER | Sale flyer (`28`), Angel dossiers/tablets (`31,32,33,36`: `アカイ`, `友里かもめ`, `桜ひめき`), webpage (`39`), Francis Zavimond dossier (`41,46`: `48歳`), karaoke (`50`), Ninja Combat TV (`53,54`), Neon scandal (`55`), manga panel (`57`) | Redraw EN |

### 6. Verified English-Only / Unused Graphics (Out of Scope)
- **Already English:** `_Data/Logo/{SnkLogoBg,criware256x192sw}.NCGR`, `_Data/Boss/BossDirect/Interface_04_00_m.NCBR` (`PERFECT!!`, `BARELY REVIVED!!`), `_Data/Trial/TrialEffect/TrialInterFace_00.NCBR` (`GOOD`, `EXCELLENT`, `HEAVENLY`), `_Data/FreeTrial/OBJData/Interface_14_01_s.NCGR` (`WIN`, `LOSE`, `RANKING`, `TIME`, `CHAIN`, `RANK`), `_Data/GameOver/BG/Interface_05_00_m.NCGR` (`GAME OVER`), `_Data/SurvivalRank/Interface_07_00_00_s.NCGR` (`RANKING`), `_Data/StaffRoll/StaffImage_00..14,16.NCBR`.
- **Unused Doki Majo 1 leftovers (**verified** 0 ARM9 references):** `_Data/Scene/ChapterTitle/Object/TitleString_00..07.*`, `_Data/Bg/Field/Field00..01.*`.
- **Follow-up in Phase 5/8:** Re-check all marker-build tour screens and warped mid-game screens (chapter cards, game over, boss, trial, survival, gallery, extra mode, credits) for any missed tile-drawn Japanese and append any hit here before redrawing.

## Day banner (`_Data/AdvMove/DayInfo/Interface_00_04_m`)
The "01日目 午前" banner on the adventure sub screen is composed at run time from atlas cells (code 0x0203F9D8):
digits = cell d (back layer, pal 1) + d+10 (front, pal 3); 日目 = cells 25, 26 (+7 front); the time-of-day label =
3 cells per time from the arm9 table 0x021078BC (back b, front b+7; times 0 午前, 1 午後, 2 放課後, 3 unused).
Each cell is drawn centred at x from 0x021078C8 (7 s32 per layout: digit1, digit2, 日, 目, t1, t2, t3; layout 1
when time == 2). The .dat holds 50 rects `x0 y0 x1 y1 pal` (inclusive) after a count byte, then 2 swoosh animations.
English ("Day 01 Morning / Afternoon / After School"): `tools/gfx_dayinfo.py` draws the cells, writes
`gfx/dayinfo.json` (rects, time table, x table); the build patches the .dat rects (insert.py) and both tables
(arm9patch.py). Verified in-game for "Day 01 Morning" (warp ch1_card, frame ~1530).
Palette trap: export this atlas with `--pal 1` (the back layer's palette). In palette 0 indices 3..15 are all black,
so a black fill snaps to index 3 (lavender in game) instead of 11 (white). Seen in-game for all three times
(warp scenes day_am, day_pm, day_after in tools/debug/warp.lua).
