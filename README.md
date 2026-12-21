# Doki Doki Majo Shinpan! 2 Duo English translation

Unofficial English fan translation of **Doki Doki Majo Shinpan! 2 Duo** (Nintendo DS, SNK Playmore, 2008): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (all 8 chapters, endings, side scenes) | Translated |
| Menus, items, skills, system messages | Translated |
| Title screen, banners, cards, event CGs with text | Translated (redrawn) |
| Name entry | Translated |
| Credits roll | Translated |
| Songs, voiced lines | Left in Japanese (audio) |

Known issues: none known; about 1,700 minor wording nits from review are accepted as shipped (D16 in `docs/decisions.md`). See [Issues](../../issues).

## Patching (release v{VERSION})

Apply the `.xdelta` patch to your own dump with xdelta3 or a GUI such as Delta Patcher.

- Base ROM `Doki Doki Majo Shinpan Duo (Japan).nds`: {BASE}
- Patched ROM: {PATCHED}
- Tested in DeSmuME from a cold boot (no save from another build; old savestates carry stale text). Not tested on hardware.
- Unofficial; no pre-patched ROMs are distributed.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/minhnhattonthat/doki-doki-majo-shinpan-duo-en
cd doki-doki-majo-shinpan-duo-en
# copy your dump to: rom/Doki Doki Majo Shinpan Duo (Japan).nds
#   (268,435,456 bytes, SHA-1 e0df176e1d3d126096d536c7ae364bb6bd29c9a1; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/majo_duo_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SNK Playmore's and is included only so
the translation can be checked against it. Doki Doki Majo Shinpan! 2 Duo is (c) SNK Playmore; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
