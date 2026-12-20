# Synopsis - Doki Doki Majo Shinpan! 2 Duo

Spoiler reference for translators. The late reveals are marked; do not hint at them in earlier chapters.

### Structure

- Chapters 00-07 are the story. Chapter 00 opens with the prologue (Angel World, the move to a new town) and then
  plays as a full chapter (Kureha's case). Chapter 07 is the final chapter and contains the ending.
- Each story chapter follows one pattern: a stone tablet clue arrives from Angel World -> investigation (talk to
  people, collect evidence, feed it to Marlowe-kun) -> Witch Trial on the suspect -> witch contract -> a heart-to-heart
  where Akuji learns why the girl hid her magic, and she joins the group.
- Chapter 08 is not a story chapter. It holds side content: late-night snack scenes (Akuji cooks absurd curry
  dishes, Kuro and Koron barge in), a "Where's Ayumu?" picture-book parody full of joke cameo characters, a fantasy
  gamebook parody read by Narration, a school Cinderella play, a Christmas party, Reverse Panda hunts, Renge's retro
  game talk. Tone: pure gag.
- Progression order per story chapter (Chapters 00-07):
  1. Opening cutscene: `Logue/ChapterNN/00_0_*.dat`.
  2. Main story progression (investigation -> confrontation -> pre-trial): `ScriptCharaData/ChapterNN/00/*.dat` (step-numbered `01_*`..`24_*`; includes occasional optional Reverse Panda/radio files `*_077`/`*_2xx..5xx` and mutually exclusive variants such as `Chapter07/00/20_3_000.dat` vs `20_3_001.dat`).
  3. Closing cutscene (post-Trial): `Logue/ChapterNN/10_0_000.dat`.
  4. Post-ending character routes (Chapter 07 only): `ScriptCharaData/Chapter07/99/*.dat` (23 mutually exclusive endings).
  5. Optional character sub-events (playable in any order during the chapter): `ScriptCharaData/ChapterNN/01..52/*.dat`.
  6. Optional exploration / room-examine and touch scenes (any order during the chapter): `ScriptSceneData/ChapterNN/*.dat`.
  `tools/batches.py chapters` emits each chapter in this progression order with explicit `### [...]` stage and branch labels so a single reviewer follows the complete chapter arc (Opening -> Investigation -> Confrontation -> Closing, plus Chapter 7 endings) continuously before optional sub-events and room exploration.

## Chapter 0 - A New Town, a New Guide (prologue + Kureha)
scripts: Logue/Chapter00.json ScriptCharaData/Chapter00.json ScriptSceneData/Chapter00.json

A muffled late-night phone call; Akuji (a third-year, self-styled "bad boy", hero of game 1) wakes in Angel World. A
pre-recorded archangel voice and a timid little demon, Claudia Rivaldia (Akuji shortens it to "Kuro"), tell him the
Angel Council has picked him for another witch hunt. Kuro was a demon captured by Angel World and "converted" 400 years
ago; she now holds the rank of navigator angel ("navi angel") and calls Akuji "Servant-sama" (servant). If he refuses
or fails he becomes an "Ultimate Goodman", shown by a video of the brainwashed philanthropist Francis Zabimond, who
turns out to be Kiichiro Yamada from game 1 in disguise ("FZ Yamada").

The hunt is in a new town. Angels have already packed and moved him: he lives in the run-down Western-style annex of
his relative, the Master, who runs a café and makes Akuji work there for no pay. Akuji is enrolled at Tenoumori
Academy (天桜守学園) in class 2-A, held back a year "because of his grades". Next morning Koron Seika, the Master's
cheerful daughter, wakes him by sitting on him, meets Kuro without blinking and appoints herself his helper (calling
him "Aku-chan" and "Captain Akuji"). On the roof Kuro summons Marlowe-kun, a living witch-detector that judges evidence
and vomits up stone tablets (the "Monolith Mail") with clues. A trial run on Koron reads zero magic ("Garbage").

The first tablet reads "president": Kureha Haori, the perfect student council president from the rich Haori family.
She is a shape-changing witch who turns into a bird to unwind. She hid it so nobody would say her hard work was all
magic. Akuji tells her she can be angry and laugh like a normal girl; she agrees to help, and he calls her plain
"Kureha". Chapter ends with Koron forgetting her panties.

## Chapter 1 - The Maid of the Old School Building (Sophy)
scripts: Logue/Chapter01.json ScriptCharaData/Chapter01.json ScriptSceneData/Chapter01.json

Marlowe-kun is sick; Kureha rubs his back until he throws up the tablet, which shows a girl not wearing the school
uniform. The suspect is Sophy Hiro, a gentle girl who works at the academy as a maid/caretaker instead of studying.
Sophy can talk to animals (her companions are Raita, a growling beast, and Peroke) and has moved from town to town
whenever she was found out. She had been using a magic-boosting room on the second floor of the old school building to
send strength to the academy's great cherry tree, an "eternal sakura" that is losing its power. Akuji's childhood
friend Maria Abe (game 1, occult "fake witch") and the shop girl Xiaomao appear around this case. Kureha settles it by
getting Sophy enrolled as a student. Sophy, who reads Goethe and loves poetry, declares her body and soul belong to
Nishimura-sama, to everyone's misunderstanding.

## Chapter 2 - Net Idol Ninja (Kamome)
scripts: Logue/Chapter02.json ScriptCharaData/Chapter02.json ScriptSceneData/Chapter02.json

Sophy now studies and keeps her job. Kuro drops the new tablet off the roof and it shatters on Kureha. Lulu, Akuji's
lecherous angel guide from game 1 and Kuro's revered "master", arrives by groping Kureha ("cow witch") and fetches an
Angel Paper copy. The suspect is Kamome Tomozato of class 2-B, a ninja cosplayer and net idol "Kamoryun" who speaks in
mock-samurai "de gozaru" and is obsessed with Ninja Combat ("NinCom"); she insists Akuji is the hero Joe. Her secrets
(cosplay, doujinshi under the floor) matter more to her than being a witch. Akuji introduces her to Renge Oda, the
game-otaku witch from game 1; they fight over game-version versus anime-version poses, then become best friends.
Ayame Mido and other game-1 cast also drop in.

## Chapter 3 - Twins in the Pool (Nami & Nagi)
scripts: Logue/Chapter03.json ScriptCharaData/Chapter03.json ScriptSceneData/Chapter03.json

A first-year, Nami Futaba, tries to confess to Akuji; her swim-club friend Izumi Mizui cuts in. The tablet is a fortune
("a new encounter near water") and an upside-down drawing. The witches are the Futaba twins of the swim club: Nami (a
girl) and Nagi (a boy who swims on the girls' team in girls' clothes; both use "boku"). Nagi likes to fire his magic
off carelessly; Nami's scoldings about it sound filthy without her noticing. Both cheerfully become Akuji's "servants";
one contract covers twins. They are bad under pressure, but at the meet both finish first in a dead heat, so both
"also came second" and postpone the promise they made Akuji.

## Chapter 4 - The Exorcist (Rekka, and Akari's secret)
scripts: Logue/Chapter04.json ScriptCharaData/Chapter04.json ScriptSceneData/Chapter04.json

The twins now cling to Akuji. The tablet reads "Akai" (red/Akai). The suspect is Rekka Nagisa, a quiet, halting girl
from a clan of exorcists who fights monsters alone. Yuma Mochizuki (game 1, a boy who also fights monsters) comes to
help; a monster copy "Fake Rekka" attacks, and Rekka is poisoned. Akari Homa, a kind, meddling transfer student in 2-B,
heals her through a fake Witch Trial; the mark that appears is a cure mark, so Rekka is not a witch. Reveal: Akari is
Maho Akai, Akuji's witch friend from game 1 (now a big name in the Witch World), who came in disguise to watch over
him; the "Akai" tablet meant her. She returns to the Witch World, promising to come back as herself. Lulu brokers a
deal: the witches help Rekka fight monsters, Rekka becomes Akuji's "bodyguard". Lulu then leaves on a "journey".

## Chapter 5 - The Idol and the Rival (Neon)
scripts: Logue/Chapter05.json ScriptCharaData/Chapter05.json ScriptSceneData/Chapter05.json

Lulu is away; the tablets are illegible. Noel Seiya, the seraph who was the villain of game 1, has been demoted to a
stationed angel and now works as the academy librarian. Sanome, a prim navi angel, appears with high-tech info and
keeps getting Akuji's name wrong. The target is Neon Rizumi, a pop idol who is a demon-witch from the Demon World and
came to the human world only to sing. Before Akuji gets her, rival witch hunter Seiji Kamisu (Sanome's partner, proud,
thinks witches must be hunted down and "disciplined") captures her and forces her to fight Akuji with the Charm Collar, an item
banned from leaving Angel World. Sanome turns on Seiji and neutralises the collar, Rekka knocks Seiji out, and Akuji
contracts Neon, freeing her. She treats him as "Dumb-Akuji" in private and sweet in idol mode. Koron collapses during
this chapter; a strange "special medicine" brings her round. Himeki Sakura, a breezy freelance reporter who has been
advising Rekka, gives Akuji and Neon a photo and warns they may clash one day.

## Chapter 6 - The Reporter (Himeki)
scripts: Logue/Chapter06.json ScriptCharaData/Chapter06.json ScriptSceneData/Chapter06.json

At the café the gang teases Akuji about who his girlfriend is. A tablet arrives on its own: Himeki is a "violent
witch" posing as a reporter. Koron relapses and falls into a coma; Himeki finds that her medicine contains matter not
from the human world and says the attacks are something sleeping inside her. Akuji fights Himeki in the old school
building on purpose: the Trial shows a human mark. He deduces the false order came from the Angel Council, which wanted
the hunters to remove Himeki, who protects the town from those who misuse monsters, angels and humans. Akuji only beat
her so no one else could, and begs her to help Koron. Koron wakes briefly, asks him to remember her as she is, then
vanishes from her bed.

## Chapter 7 - The God Next Door (Koron; final chapter)
scripts: Logue/Chapter07.json ScriptCharaData/Chapter07.json ScriptSceneData/Chapter07.json

The Master tells how he found baby Koron 13 years ago and how a passing woman "pharmacist" gave him the medicine (later
guessed to be Maho's mother). Eve Seiya (Akuji's teacher in game 1, now Archangel and ruler of Angel World) and her
sister Noel explain: a dissatisfied faction used the council-approved witch hunt to look for a new leader. Long ago
Angel World was ruled by a brother and sister; the brother chose to live as a human and died saving a girl from a car.
The grieving sister, the god Patissiel, used a forbidden reincarnation spell 13 years ago to be reborn as a human,
intending to destroy the human world. That baby is Koron; the medicine kept her divine memories asleep. Angels are bound
by a contract never to defy her, so Eve and Noel can only watch.

In the god's domain Koron, now Patissiel, rejects everyone; each friend pleads (Kureha "like a sister", Sophy, the
twins, Kamome, Neon, Rekka), Maho brings the Master, and Patissiel lashes out at "the man in black". After the final
Witch Trial her human heart wins: Koron returns, crying about her lost brother, and Akuji carries her home. Himeki
leaves; the eternal cherry tree drops its petals for the first time, implying Himeki was the tree's spirit in human
form, and the town office has no record of her. At the celebration (Seiji attends, reformed) Akuji quietly leaves to go
back to his own town, Seirei (星嶺街). The girls see him off; Koron shouts that they will meet again.

## Chapter 8 - Extras
scripts: ScriptSceneData/Chapter08.json ScriptCharaData/Chapter08.json

Bonus side content, see Structure. Game-1 cast (Maria, Renge, Ayame, Yuma, Merry, Maho, Eve, Noel) appear freely;
Lulu is back and calls everyone "peasants".

### Who is who

| Character | Sex | Role | Relation to Akuji | Witch? |
|---|---|---|---|---|
| Akuji Nishimura | M | protagonist, third-year placed in 2-A; "bad boy" in a black uniform; works at the café | - | no |
| Kuro (Claudia Rivaldia) | F | navi angel for this hunt; actually a demon converted by Angel World, 400 years ago; timid, grovelling, slips into evil cackles | calls him Servant-sama | no (demon) |
| Lulu | F | angel, Akuji's guide in game 1; Kuro's "master"; lazy, lecherous "old-man angel" | calls him Servant / peasant | no |
| Koron Seika | F | Master's adopted daughter, 2-A, home-ec club; catchphrase "too amazing~" | childhood-style buddy, "Aku-chan" | no; reveal ch7: reborn god Patissiel |
| Master | M | café owner, Koron's adoptive father, stingy deadpan joker | relative, landlord, unpaid boss | no |
| Kureha Haori | F | student council president, rich family, huge appetite | ally, "Nishimura-kun" | yes, ch0 (bird shapeshifter) |
| Sophy Hiro | F | school maid, then student; reads Goethe | "Nishimura-sama" | yes, ch1 (talks to animals) |
| Kamome Tomozato | F | 2-B ninja cosplayer, net idol Kamoryun | "Joe-san" | yes, ch2 |
| Nami Futaba | F | first-year, swim club | "Senpai" | yes, ch3 |
| Nagi Futaba | M | Nami's twin, crossdresses, swims on girls' team | "Senpai", flirts | yes, ch3 |
| Rekka Nagisa | F | exorcist clan, fights monsters | "Nishimura-kun", later bodyguard | no (ch4) |
| Akari Homa / Maho Akai | F | 2-B transfer student = Maho in disguise | "Akuji-san" | yes, revealed ch4 |
| Neon Rizumi | F | idol, demon-witch from the Demon World | "Akuji", "Dumb-Akuji" | yes, ch5 |
| Himeki Sakura | F | freelance reporter, town guardian, implied sakura-tree spirit | "kid" (少年) | no (ch6) |
| Seiji Kamisu | M | rival witch hunter; Kamome calls him "Hayabusa" | rival, "Nishimura" | no |
| Sanome | F | Seiji's navi angel, prim, gets Akuji's name wrong | helps Akuji in ch5 | no |
| Eve Seiya | F | Archangel, Akuji's teacher in game 1 | flirty "Nishimura-kun" | no |
| Noel Seiya | F | Eve's sister, seraph, game-1 villain, now librarian | "Akuji Nishimura" | no |
| Marlowe-kun | - | living witch detector, robotic, vomits tablets | tool | - |
| Homeroom Teacher | F | unnamed, teaches music, health-food fanatic | "Nishimura-kun" | no |
| Xiaomao | F | greedy shopkeeper (costumes, junk) | "customer", "mister" | no |
| Masaru Masara | M | odd classmate ("afu..."), at one point takes Kuro | "Akuji-kun" | no |
| A and B (○Ａ ○Ｂ) | - | radio DJ duo reading listener letters | - | - |
| Yuma Mochizuki | M | game-1 monster fighter | "Nishimura-san" | (game 1) |
| Renge Oda, Ayame Mido, Maria Abe, Merry Watabiki | F | game-1 cast making guest appearances | friends | (game 1) |

### Terms

- Witch Trial (魔女神判, the game's spelling; the glossary row is 魔女審判): the touch-screen hunt for the witch mark
  on the suspect. Witch contract (魔女契約): binds a caught witch to Akuji as his "servant" (シモベ); nothing else
  changes. Witch Check (魔女チェック): the free touch-check minigame.
- Ultimate Goodman (アルティメット・グッドマン): the fate of a failed hunter.
- Examen/PackScript00-33: Witch Check reaction lines, one file per character in `tables/ExamenMember.json` order
  (00 Akuji, 01 Lulu, 02 Maho, 03 Maria, 04 Renge, 05 Ayame, 06 Yuma, 07 Merry, 08 Eve, 09 Noel, 10 Koron, 11 Kureha,
  12 Sophy, 13 Kamome, 14 Nami, 15 Nagi, 16 Rekka, 17 Neon, 18 Himeki, 19 Akari, 20 Seiji, 21 Xiaomao, 22 Chiyo,
  23 Yukari, 24 Erika, 25 Omina, 26 Minami, 27 Izumi, 28 Mari, 29 Saki, 30 Makimi, 31 Homeroom Teacher, 32 Tom,
  33 Masaru). No speaker tag: every line is the touched character reacting. ScriptCommonData/Examen.json holds shared
  Witch Check text.
- Trial/PackScript00-09: Witch Trial reaction lines (2-line Trial box, no speaker tag): 00 Kureha, 01 Sophy,
  02 Kamome, 03 Nagi, 04 Nami, 05 Rekka (the fake cure trial), 06 Neon, 07 Himeki, 08 Patissiel (Koron), 09 Noel (some
  lines may be Eve's; likely bonus content).

## Witch Checks
scripts: ScriptCommonData/Examen.json Examen/*.json
One file per character, no speaker tags: each line is the touched character reacting (order above).

## Witch Trials
scripts: Trial/*.json
Trial reaction lines in story order of the suspects (2-line box).

## System, menus and tables
scripts: tables/*.json arm9.json ScriptCommonData/Battle.json ScriptCommonData/common.json
Names, evidence, Witch Check word lists, menus, save/load and system dialogs.
