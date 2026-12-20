# Glossary - Doki Doki Majo Shinpan! 2 Duo

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` enforces every table row: where the JP column's term appears, one of the EN forms (split on `/`) must appear; Avoid spellings fail.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Akuji-kun, Kureha-sama, Homa-san, Lulu-sama). Name order: Western (given name first): 羽織くれは -> Kureha Haori.
- Romanisation source: official English names where they exist (none for this game), else an earlier fan patch / fan wiki usage (Lulu, Sophy, Kamome Tomozato), else Hepburn without macrons (Mido not Midou, Yuma not Yuuma). Readings of names come from the game's own ASR word list (`script/tables/WordData.json` `reading`).
- Credits: English.
- Register / flavour (D10): natural, lively modern English with the comedy intact; each character keeps a distinct voice (docs/style-reference.md). Akuji is a self-styled bad boy: cocky, rude, blunt, not vulgar beyond the JP. Kuro is timid, grovelling and over-polite with creepy cackles; Lulu is the bossy one. Keep Japanese-school flavour (homeroom, student council, cultural festival); no Americanising of places or food (onigiri stays onigiri, but explain nothing in brackets).
- Sound effects and interjections (D10): English onomatopoeia where one exists (ドキッ -> *ba-dump*, ガラッ -> *slide*... use asterisks only for sounds, not actions); drawn-out cries stay drawn out ("Kyaaah!").
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...' (titles of things may also be plain), ・・・ / …… -> "..." or "…" (`…` is one 12 px glyph: use "..." where width is tight), ！？ -> "!?", ！！ -> "!!", ～ at a line end -> "~" (playful drawl), ♪ stays ♪.
- Full-width digits and letters become ASCII (３－Ａ -> 3-A).
- Line breaks: write `{nl}` only where a line must break; the box is 210 px wide (about 40 average characters) and holds 3 lines (Trial: 216 px, 2 lines). Check with `batches.py fit`.
- Em-dash codes `{dash_l}{dash_mid}{dash_r}` may be kept (they draw a long dash) or replaced by "--" / "..."; they are free codes.
- `{c2}...{c1}` colour highlights: keep them around the English words that carry the same meaning.
- Voice notes per character: docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 西村アクジ | Akuji Nishimura | 82 | protagonist, boy; self-styled "bad boy" (see synopsis) | Akuji Nishimra |
| アクジ | Akuji | | | Akuzi |
| 黒アクジ | Black Akuji | 82 | Akuji's devilish inner self | |
| 白アクジ | White Akuji | 82 | Akuji's angelic inner self | |
| 小アクジ | Little Akuji | 82 | | |
| 天使ルル | Angel Lulu / Lulu | 82 | nameplate form "Angel Lulu" | |
| ルル | Lulu | | apprentice angel, Akuji's guide from game 1 | Ruru, LuLu |
| 悪魔クロ | Demon Kuro / Kuro | 82 | nameplate form "Demon Kuro" | |
| クロ | Kuro | | Akuji's guide this game: a demon converted by Angel World 400 years ago, now a navi angel; timid, grovelling, creepy cackles | |
| クローディア・リバルディア | Claudia Rivaldia | | Kuro's real name (fallen angel) | Livalti |
| クローディア | Claudia | | | |
| ジョー | Joe | 82 | | |
| みぅ | Miu | 82 | Mari Himari's radio persona (みぅのときどきラジオ Miu's Sometimes Radio) | |
| 東郷 | Togo | | | |
| 希鈴 | Kirin | | | |
| ハヤブサ | Hayabusa | 82 | | |
| ペロケ | Peroke | 82 | | |
| 天使サノメ | Angel Sanome / Sanome | 82 | nameplate form "Angel Sanome" | |
| サノメ | Sanome | | angel | |
| 神洲セイジ | Seiji Kamisu / Seiji | 82 | full name in lists | |
| セイジ | Seiji | | | |
| 赤井まほ / まほ | Maho | 82 | Maho Akai | |
| 安倍マリア / マリア | Maria | 82 | Maria Abe | |
| 小田れんげ / れんげ | Renge | 82 | Renge Oda | |
| 御堂あやめ / あやめ | Ayame | 82 | Ayame Mido | Midou |
| 望月ゆーま / ゆーま | Yuma | 82 | Yuma Mochizuki | Yuuma |
| 綿引メリー / メリー | Merry | 82 | Merry Watabiki | Mary |
| 聖夜イブ / イブ | Eve | 82 | Eve Seiya | |
| 聖夜ノエル / ノエル | Noel | 82 | Noel Seiya | |
| 聖花ころん / ころん | Koron | 82 | Koron Seika | Coron |
| 羽織くれは / くれは | Kureha | 82 | Kureha Haori, student council president | |
| 比路ソフィ / ソフィ | Sophy | 82 | Sophy Hiro | Sophie |
| 友里かもめ / かもめ | Kamome | 82 | Kamome Tomozato | Yuri |
| 双葉なみ | Nami Futaba / Nami | 82 | twin, girl ("Nami" only where the full name can't fit, e.g. 双葉なみ＆なぎ -> Nami & Nagi Futaba / Nami & Nagi) | |
| 双葉なぎ | Nagi Futaba / Nagi | 82 | twin, BOY who wears girls' clothes (he/him) | |
| なみ＆なぎ | Nami & Nagi | 82 | | |
| 渚烈火 / 渚　烈火 / 烈火 | Rekka | 82 | Rekka Nagisa | |
| 理澄ねおん / ねおん | Neon | 82 | Neon Rizumi | |
| 桜ひめき / ひめき | Himeki | 82 | Himeki Sakura | |
| 穂真あかり | Akari Homa | 82 | Maho Akai in disguise (revealed ch. 4: don't hint earlier) | |
| 代千ちよ | Chiyo Daisen | 82 | | |
| 紫仔ゆかり | Yukari Yukarishi / Yukari | 82 | "Yukari" only where the full name can't fit (Free Witch Check list, 78 px) | |
| 長南みなみ | Minami Osanami | 82 | | |
| 狩枝えりか | Erika Karieda | 82 | | |
| 浪丘オミナ | Omina Namioka | 82 | | |
| 柾楽マサル | Masaru Masara | 82 | | |
| 瑞井いずみ | Izumi Mizui | 82 | | |
| 日麻里まり | Mari Himari | 82 | | |
| 木崎さき | Saki Kisaki | 82 | | |
| 三鬼松まきみ | Makimi Mikimatsu / Makimi | 82 | nameplate and lists "Makimi" (full name is 87 px) | |
| 山田喜一郎 | Kiichiro Yamada | 82 | | |
| 武藤トム | Tom Muto | 82 | | |
| シャオマオ | Xiaomao | 82 | | Shaomao |
| マーローくん | Marlowe-kun | 82 | | |
| ねおぽけくん | Neopoke-kun | 82 | | |
| 逆パンダ | Reverse Panda | 82 | the black-white-swapped panda creatures Akuji catches | |
| うさ丸 | Usamaru | 82 | | |
| マッホマン | Mahho Man | 82 | | |
| パティシエル | Patissiel | 82 | the reborn god; Koron (revealed ch. 7) | |
| 幻妖斎 | Gen'yosai | 82 | | |
| 担任の先生 | Teacher / homeroom teacher | 82 | nameplate "Teacher" (Akuji's homeroom teacher; "Homeroom Teacher" is 95 px) | |
| 校内放送 | PA System / announcement | 82 | nameplate "PA System" | |
| マスター | Master | 82 | café master (nameplate) | |
| お師匠様 | Mentor | | what Kuro calls Lulu | |
| ゲンブ | Genbu | 82 | | |
| カバ彦 | Kabahiko | 82 | | |
| シゲル | Shigeru | 82 | | |
| Ｍ仮面 | M Mask | 82 | calls himself マシュマロ仮面 Marshmallow Mask | |
| どきどきチェッカー | Doki-Doki Checker | | | |
| 熾天使 | Seraph | | | |
| 大天使 | Archangel | | | |
| 大天使様 | Archangel | | a title: no -sama needed ("the Archangel", "Lord Archangel") | |
| 天使評議会 | Angel Council | | | |
| 人間界 | Human World | | | |
| プルマージュ | Plumage | | god of the Angel World (プルマージュ様 Plumage-sama) | |
| 魔女判定機 | Witch Detector | | | |
| 魔女契約 | witch contract | | | |
| 委員長 | Class Rep | | | |
| 購買部 | school store | | | |
| アルティメット・グッドマン | Ultimate Goodman | | | |
| フランシス・ザビモンド | Francis Zabimond | | | |
| ザビモンド | Zabimond | | surname alone; ザビモンドさん -> Zabimond-san (D1) | Mr. Zabimond |
| 男子生徒 | Male Student | 82 | nameplate | |
| 女子生徒 | Female Student | 82 | nameplate | |
| ナレーション | Narration | 82 | nameplate | |
| 愚民シモベ | Peasant Servant | | Lulu's name for Akuji (愚民 "peasant" + シモベ "servant") | Shimobe |
| シモベ様 | Servant-sama | | Kuro's grovelling way of addressing Akuji | Shimobe |
| シモベ | servant | | plain noun ("the witch becomes his servant"); capitalised when used as a name | Shimobe |
| アクちゃん | Aku-chan | | Koron's name for Akuji | |
| アクジ隊長 | Captain Akuji | | | |
| かもりゅん | Kamoryun | | Kamome's name for herself | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天使界 | Angel World | | | |
| 魔界 | Demon World | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔女チェック | Witch Check | | the stylus touch-check minigame | |
| 魔女審判 / 魔女神判 | Witch Trial | | the script writes 魔女神判 | Witch Judgment |
| ナビ天使 | navi angel | | Kuro's rank | |
| 魔女探索人 | witch hunter | | | |
| モノリス通信 / モノ通 | Monolith Mail | | | |
| エンゼルペーパー / エンペ | Angel Paper | | | |
| ニンジャコンバット / ニンコン | Ninja Combat | | the game Kamome plays | |
| シャルムの首輪 | Charm Collar | | | |
| 天桜守学園 | Tenoumori Academy | | the school (reading unconfirmed) | |
| 星嶺街 | Seirei | | Akuji's home town | |
| ライ太 | Raita | 82 | | |
| 大吉 | Great Blessing | | fortune slip | |
| 中吉 | Middle Blessing | | fortune slip | |
| 小吉 | Small Blessing | | fortune slip | |
| 大凶 | Great Curse | | fortune slip (凶 alone: Curse) | |
| 探索キャラクタ切替 | Switch Search Character | | tutorial / menu | |
| パタータ | Patata | | 喫茶パタータ Cafe Patata | |
| エンゼ | Ange | | currency | |
| エグザメン | Examen | | | |
| 否人検査 | Inhuman Exam | | | |
| カルマレーザー | Karma Laser | | | |
| 学園防衛隊 | School Defense Force | | | |
| エンゼル３分カメラ | Angel 3-Minute Camera | | | |
| エンゼル日光カメラ | Angel Sunlight Camera | | | |
| デビルデカヤモリ | Devil Giant Gecko | | | |
| 天使界スタッフサービス | Angel World Staff Service | | | |
| 金ぷに | Gold Puni | | | |
| ラムーメン | Ramunemen | | | |
| ネオジオＣＤ | Neo Geo CD | | | |
| 鬼河原 | Onigawara | | Kureha's family servant | |
| ジョニ吉 | Johnnykichi | | | |
| 魔解液 | demon solvent | | Kuro's dissolve-anything liquid | |
| 天使剣イビルブレード | Angel Sword Evil Blade | | | |
| 邪聖銃ネクラアクマー | Unholy Gun Gloomy Demon | | | |
| 雑巾がけ部 | Floor-Scrubbing Club | | | |
| 万年桜 | eternal sakura | | | |
| 風船おばさん | Balloon Lady | | | |
| お悩みスクランボー | Trouble Scrambooo | | radio show; DJs ○Ａ/○Ｂ -> ○A/○B | |
| 魔女界 | Witch World | | | |
| エンゼルカメラ | Angel Camera | | | |
| デビルカメラ | Devil Camera | | | |
| ヒンズーロープ | Hindu Rope | | | |
| オヤジ天使 | Old-Man Angel / geezer angel | | Lulu (as an insult) | |
| 火炎龍 | Flame Dragon | | Ninja Combat pose | |
| えびぞりアタック | Back-Arch Attack | | Joe's move | |
| 帰宅部 | Go-Home Club | | | |
| ニョロニョロ大作戦 | Operation Wiggle-Wiggle | | | |
| コスショメメント | CosShop Memento | | メメント alone: Memento | |
| クマ太郎 | Kumataro | | Ayame's plush | |
| マンドラゴラ | Mandragora | | | |
| ジャスティスマスク | Justice Mask | | Ｊマスク J-Mask | |
| ゴールドマン商会 | Goldman Trading / Goldman | | ＧＭ商会会長 GM President | |
| クロハウス | Kuro House | | | |
| 劇崩脚 | Wrecking Leg Kick | | Akuji's kick | |
| 転送円 | teleport circle | | a witch's warp circle | |
| カゲロウ | Kagero | | Kamome's Ninja Combat persona (Hepburn, no macron) | Kagerou |
| コミスパ | ComiCosPa | | Comic Cosplay Party (the game spells it out) | ComiSpa |
| シャキシャキさん | Mr. Crunchy | | popsicle brand | |
| ころん隊員 | Private Koron | | Koron's own title | |
| 矢雅ミケ | Mike Yaga | | manga artist; Mike-sensei | |
| なの密 | Nano-Mitsu | | なのなの密判８分の１～リターンズ～: Nano Nano Mitsuban 1/8 ~Returns~ | |
| 忍ちゃんねる | Shinobi-channel | | message-board parody | |
| イタイゾー | Ouchimaru | | 鉄球忍者イタイゾー Iron Ball Ninja Ouchimaru | |
| クロサンジン | Kurosanjin | | the Culinary Superhuman | |
| 精霊戦士 | Spirit Warrior | | | |
| ジゴククロオーク | Hellish Black Orc | | Kuro's name for Masaru | |
| バキュームくん | Vacuum-kun | | ３代目: the Third | |
| ビビリンビー | Bibirinbee | | 鳥人くノ一: Bird-Kunoichi | |
| 白雲斎 | Hakuunsai | | Ninja Combat | |
| ガンデム | Gandem | | Gundam parody; 重機動忍者ガンデム Heavy Mobile Ninja Gandem | Gandam |
| ルル師匠 | Mentor Lulu | | | |
| レー剣 | Lasword | | laser-sword pun | |
| 林蔵 | Hayashikura | | talking marimo | |
| 橘乃心 | Tachibananoshin | | | |
| ポヨヨーン | Poyoyon | | 壊腹疫ポヨヨーン Gutrot Plague Poyoyon | |
| ぺんじゃみん | Penjamin | | | |
| ラ・クカラチャ | La Cucaracha | | | |
| 間違い石版 | Mistaken Tablet | | | |
| ネオポケ | Neo Poke | | Renge's handheld | |
| ころたん | Koro-tan | | Renge's name for Koron | |
| 予知ちよ | Psychic Chiyo | | | |
| 裏メニュー | Secret Menu | | Cafe Patata | |
| 雷撃忍王 | Lightning Ninja King | | manga | |
| 反転茸 | Reversal Mushroom | | | |
| シープリンセス | Sea Princess | | radio pen name; シープリ Sea Prin | |
| 来々軒 | Rairaiken | | ramen shop | |
| 人型兵器の設計図 | Humanoid Weapon Blueprint | | item | |
| 烈風百人斬り | Gale Hundred-Man Slash | | Kamome's ninja art | |
| 海パンダ | Swim-Panda | | | |
| 書庫のカギ | Archive Key | | 書庫 archive | |
| コロムズ | Koronlock | | Holmes parody (名探偵コロムズ Great detective Koronlock) | Kolmes |
| アクスン | Akuson | | Watson parody | |
| 巡査長 | Sergeant | | アクジ巡査長 Sergeant Akuji | |
| なみ子 | Namiko | | | Nami-ko |
| 肉体堂 | Bodyworks | | ショップ・肉体堂 Shop Bodyworks | |
| エンゼルネット | Angel Net | | Sanome's laptop | |
| ミルクックマ | Milkkuma | | | Milk Bear |
| クロイノ | Blackie | | Peroke's nickname (all caps in his voice) | |
| 魔除けの鈴 | Warding Bell | | item from Rekka | |
| 魔女たちの家 | House of Witches | | the school's nickname | |
| ムラクモ | Murakumo | | Rekka's clan sword | |
| ホノカ | Honoka | | Rekka's clan sword | |
| 偽烈火 | Fake Rekka | | | |
| カリバーン | Caliburn | | talking sword | |
| 一拍連刃 | One-Beat Chain Blades | | Rekka's strike | |
| リキュペア | Recupair | | Recupair Ritual | |
| ニンゲンモドキ | Pseudo-Human | | Kuro's name for Masaru | |
| ニャンフェス | Nyan Fest | | doujin/figure event | |
| ナンジャラモンジャラ | Nanjara-Monjara | | Nagi's doll | |
| マコロン | Macoron | | antiseptic | |
| かもめはうす | Kamome House | | Kamome's doujin circle | |
| 森下ゆっき | Yukki Morishita | | anime artist | |
| 朔月 | New Moon | | radio pen name | |
| 天界語 | Angel script | | | |
| ツノちゃん | Top-chan | | gargoyle | |
| ウケちゃん | Bottom-chan | | gargoyle | |
| 魚のミイラ | Fish Mummy | | item | |
| ノォトデス | Note Death | | Death Note parody | |
| りずむ・ぷりずむ・ふぁんたずむ | Rhythm Prism Phantasm | | Neon's 1st album | |
| テンター試験 | Angel SAT | | 天使対抗試験 Angel Standard Test | |
| チア部員 | Cheerleader | | name plate | |
| なのなの密判８分の１～リターンズ～ / なの密 | Nano Nano Mitsuban 1/8 ~Returns~ / Nano-Mitsu | | manga parody of this game | |
| バキュームくん３代目 | Vacuum-kun the Third | | Kuro's vacuum | |
| 鳥人くノ一ビビリンビー | Bird-Kunoichi Bibirinbee | | Ninja Combat | |
| クロアタマ | Kuro-noggin | | | |
| ＭＭＳ | MMS | | 町立防衛組織ＭＭＳ Town Defense Force MMS | |
| 天使迎撃班 | Angel Interception Squad | | Himeki's unit | |
| ちびまほ | Mini Maho | | | |
| ピピプルテクシャランパ | Pipipuru Tecsharampa | | Maho's chant | |
| ＺＯＯＤ | ZOOD | | 珍走隊 Joyride Gang | |
| ズード | Zood | | | |
| ズード様 | Lord Zood | | title, not Zood-sama | |
| ニンジャタワー | Ninja Tower | | | |
| ジュウドレス | Juudress | | Academy City | |
| アイドルシェスター | Idol Schwester | | idol group | |
| パックパクン | Chomp-Chomp | | flower shop | |
| ノーブルメイデン | Noble Maiden | | ojou-sama cafe | |
| 天使界全書 | Angel World Codex | | | |
| モリサキ | Morisaki | | gate angel | |
| マカイヘルトロール | Demon World Hell Troll | | Kuro's name for Masaru | |
| マル秘忍法帳 | Top-Secret Ninja Scroll | | Kamome's notebook | |
| 幻源斎 | Gengensai | | Ninja Combat villain | |
| ルーフータン | Rufutan | | doll | |
| 大自然のおしおき | Nature's Punishment | | password | |
| 終焉の書 | Book of the End | | item | |
| ルル様写真集 | Lulu-sama Photo Book | | item | |
| 地獄亭 | Hell's Diner | | Demon World restaurant | |
| ニテンジャネーゾ | Nintendon't | | Xiaomao's fake DS | |
| 悪太郎 | Akutaro | | hero of My Bad Boy | |
| とっとと戦えクマ太郎 | Hurry Up and Fight, Kumataro | | anime | |
| 真空投げ | Vacuum Throw | | | |
| 天界樹 | Heaven Tree | | Angel World plant | |
| ニンコンワールド | Ninja Combat World | | | |
| 万引屋 | Five-Finger Fruit Parlor | | Senbikiya parody | |
| 超級裸王幻影弾 | Ultimate Naked King Phantom Shot | | Akuji's move | |
| アクマジェネラル | Demon General | | | |
| 忍法みじん隠れの術 | Ninja Art: Smithereens Vanish | | | |
| 百劣拳 | Hundred Feeble Fists | | | |
| シノビパワー | Shinobi Power | | | |
| 謎の声 | Mystery Voice | | name plate | |
| 神刀 | sacred blade | | Rekka's | |
| 天使狩り | angel hunt | | | |
| 命力点 | Life Points / Life Point / Life | | gamebook stat; "Life [n]" in stat lines | |
| 技能点 | Skill Points / Skill Point / Skill | | gamebook stat; "Skill [n]" in stat lines | |
| 峠山の魔導師 | The Warlock of Ridgetop Mountain | | | |
| カンカンダート | Kankandart | | | |
| 魔女捜索人 | witch hunter | | | |
| イブローニュ | Ivrogne | | Lulu's drink | |
| うんじゃろー | Unjarooo | | Kuro's chant | |
| フトル君 | Futoru-kun | | | |
| ウッキーくん | Ukki-kun | | Lulu's bonsai | |
| 白豚野郎 | pasty pig / white pig | | Lulu insult (a child repeating it: white pig) | |
| チョコグローブ | Choco Glove | | | |
| 腐女子 | fujoshi | | | |
| 聖印 | holy mark | | | |
| 神の間 | God's Chamber | | | |
| 神衣 | divine raiment | | | |
| 兄様 | Brother | | Patissiel to her brother | |
| ボクちん | li'l ol' me | | Masaru's self-reference | |
| ミルキー幼天使 | Milky Little Angel | | | |
| 天使観察 | angel-watching | | | |
| ころんくん | Koron-kun | | Himeki | |
| ねおんくん | Neon-kun | | Himeki | |
| 凍りついた本 | frozen book | | Nami Trial evidence | |
| ウルトラポテト | Ultra Potato | | | |
| リックン | Rikkun | | Mari's tortoise | |
| ホメ殺しの術 | Death-by-Flattery Jutsu | | | |
| ベクシィ | Vexy | | magazine | |
| ゲンブにおまかせあれ | Leave it to Genbu! | | Makimi | |
| ちよパンチ | Chiyo Punch | | | |
| 七不思議 | Seven Mysteries | | | |
| 月刊ヌゥー | Monthly Nuuu | | | |
| アクジン先輩 | Akujin-senpai | | | |
| いずみん | Izumin | | | |
| ネーネ | Big Sis | | Merry's family | |

## Not enforced (common words; use these forms where they are names or nameplates)
- Nameplates: おっちゃん Old Man, おばちゃん Old Lady, 店員 Clerk, 声 Voice, みんな Everyone, 男子生徒 Male Student, 女子生徒 Female Student, 実況 Announcer, 小鳥 Little Bird.
- Common words with a preferred form (not enforced: earlier lines vary): 学園長 headmaster (principal also seen), 司書さん the librarian, 昇降口 Shoe Lockers (the room), 通学路 School Route (the room), 大富豪 Tycoon (the card game), 空気男 Air Guy (radio Mega Man parody; "Air Man" where the song is quoted), 悪のカリスマ Charisma of Evil, オカ研天桜守支部 Tenoumori Branch (of the Occult Club).
- ちょい悪 -> bad boy (Akuji's self-image; ちょい悪道 the bad-boy path; チョイワル as a taunt: wannabe bad boy).
- Akuji's nicknames: あーたん A-tan (Renge), ジョーさん Joe-san (Kamome), アクジ殿 Akuji-dono (Makimi), 少年 kiddo (Himeki), オニーサン Mister (Xiaomao), ストーカーセンパイ Stalker-senpai (Chiyo). Self-names: れんげどん Renge-don, メリィたん Merry-tan. Renge's tic うに -> "uni".
- Kuro: センエツながら "If I may be so bold...", キョウシュク "Begging your pardon", 死んでオワビ "atone with my life", ククッ "Heh heh...". マーローくん speaks katakana robot-speech -> ALL CAPS.

## Decisions from earlier batches
- <batch> <JP> -> <EN> (reason)
- b049 魅力 (the trained stat) -> charm, lowercase (matches b024; not a table row: 魅力的 etc. are common words).
- b049 取る / 調べる (tutorial command words) -> Take / Examine; 【調べる】 -> [Examine].
- b061-b080 names (enforce if they recur): 鬼河原 Onigawara (Kureha's servant), ジョニ吉 Johnnykichi, ボロ剣 Junk Sword, インディコ・ショーン Indico Shawn, ホールキン Hollkin, カバ太郎君 Kabataro-kun (M Mask's mistake), ショーユおばさん Auntie Soy Sauce, 名探偵コロムズ Great detective Koronlock, 大樹様 Great Tree-sama (Sophy's sakura), ほげ族/もげ族 Hoge/Moge tribe.
- 旧校舎 -> old school building (also "old building" in b001-b048); 教頭 -> vice principal; 善人/超善人 (Akuji's fear) -> saint / super-saint; ルルちん/クロちん (Maria) -> Lulu-chin / Kuro-chin.
- b081-b096: ころんちん (Maria) Koron-chin; マユゲ / マユ娘 (Lulu's names for Kureha) Eyebrows / Eyebrow Girl; ムサシ (Ninja Combat) Musashi; まかせてちょうだい！ (Joe's catchphrase) Leave it to me!; ござる (as a word) forsooth; アイラ・メバ Aira Meba; エグザメンの玉 Examen ball.
- 玉 (Kuro's lost item) -> ball; 珠 (the gargoyle's) -> orb. 怨みメモ -> grudge notebook. マジョノカクリツ (Marlowe) -> WITCH PROBABILITY.
