"""Prologue slides: letter the narration with the game's own VWF font (tools/font.py), white on transparent.

    python -X utf8 tools/gfx_prologue.py      # writes gfx/out/prologue/TalkChara_97_0N_c00.png from jp/
then `python -X utf8 tools/gfx.py check gfx/out/prologue/*.json`.
A trailing '~' draws the long dash of the original (———) as a 2-row line instead of a glyph.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import font  # noqa: E402

OUT = ROOT / "gfx" / "out" / "prologue"
DASH = 26
# slide -> [(y, text)]; lines sit 21 px apart in the original
SLIDES = {
    0: [(0, "Long ago, the world held"), (21, "just a little magic,")],
    1: [(2, "and just a few witches lived there.")],
    2: [(0, "Even the existence of witches"), (21, "is now forgotten~")],
    3: [(1, "The Seraph, highest of the angels,"), (22, "sought to use the witches' power"),
        (43, "and appointed a witch hunter.")],
    4: [(1, "But thanks to that witch hunter and"), (22, "the witches who joined as friends,"),
        (43, "the plan comes to nothing.")],
    5: [(0, "This story begins a little"), (21, "while after that uproar~")],
}


def width(t):
    return sum(font.ASCII_GLYPHS[c][0] for c in t)


def main():
    for n, lines in SLIDES.items():
        name = f"TalkChara_97_{n:02d}_c00.png"
        img = Image.open(OUT / "jp" / name).convert("RGBA")
        px = img.load()
        for y, text in lines:
            img.paste((0, 0, 0, 0), (0, max(y - 2, 0), img.width, min(y + 13, img.height)))
            dash = text.endswith("~")
            t = text.rstrip("~")
            total = width(t) + (DASH + 1 if dash else 0)
            x = (img.width - total) // 2
            for c in t:
                cw, rows = font.ASCII_GLYPHS[c]
                for yy, r in enumerate(rows):
                    for i, ch in enumerate(r):
                        if ch == "#" and 0 <= x + i < img.width:
                            px[x + i, y + yy] = (255, 255, 255, 255)
                x += cw
            if dash:
                x += 1
                for i in range(DASH):
                    for dy in (5, 6):
                        px[min(x + i, img.width - 1), y + dy] = (255, 255, 255, 255)
            assert total <= img.width, (n, text, total)
        img.save(OUT / name)
        print(name, "ok")


if __name__ == "__main__":
    main()
