"""boss_sub extras the TSV can't express: Claudia's hint bubbles (_Data/Boss/BossSubObj/Interface_04_0[12]_*_s).
Run after `python -X utf8 tools/gfx.py draw boss_sub` (that one does the name plates).

Each bubble is a 256x56 cell: a cat portrait on the left and a purple panel with soft diagonal stripes holding
three lines of white pixel text. The old text is replaced by the panel as it looks without text (per pixel, the
commonest non-text colour across all 18 bubbles; the panel art is identical in all of them) and the English is drawn
with the game's own VWF font (tools/font.py), 11 px tall, white, lines 13 px apart.

    python -X utf8 tools/gfx_boss_sub.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import font  # noqa: E402
import gfx  # noqa: E402
from PIL import Image  # noqa: E402

OUT = ROOT / "gfx/out/boss_sub"
WHITE = (255, 255, 255)
X0, PITCH = 74, 13          # text left edge (clear of the speech-bubble tail) and line pitch
MAXW = 172                  # widest allowed line, px

# file -> (text of cell 0, text of cell 1); '|' = line break
HINTS = {
    "04_01_00": ("Servant-sama's old servant and|his current servant... A dream|match, if I may say so!",
                 "Let us show them our full|power, if you please...!|Heh heh... all out... heh..."),
    "04_02_00": ("Light orbs the target fires can|be knocked back by slashing|them with the Angel Sword.",
                 "Begging your pardon, but if|need be, I will make a|suicide charge myself..."),
    "04_02_01": ("Please leave dealing with that|annoying parrot to Kureha-san,|if I may be so bold.",
                 "Servant-sama's Angel Sword can|skewer the lion too...|Heh heh... skewered... heh..."),
    "04_02_02": ("The Back-Arch rule: strike|before you get struck, if you|please...!",
                 "Shuriken can be cut down with|the Angel Sword... but beware|the different-colored ones!"),
    "04_02_03": ("Icicles can be broken by|attacking them again and again,|if I may say so...",
                 "While it is snowing, our attacks|are hard to land, I am|afraid..."),
    "04_02_04": ("With Nami-san's Snow Scene, our|fire attacks will not reach|her, I am afraid.",
                 "Her sword attacks are a pain, so|once she readies, aim carefully|and strike, I humbly say..."),
    "04_02_05": ("The sound waves are a pain, but|Rekka-san's blade makes them|nothing to fear, I humbly say.",
                 "Physical attacks like Raita-san's|seem unable to get through,|I am afraid."),
    "04_02_06": ("As for defense, let us leave|it to Neon-san...",
                 "Once she readies, she can't|move, so keep hammering her|with attacks, if you please...!"),
    "04_02_07": ("To bring Koron-san back to|normal, Servant-sama... steel|your heart and fight...!",
                 "If I may be so bold, begging|your pardon... I shall go|with you, too...!"),
}


def width(line):
    return sum(font.ASCII_GLYPHS[c][0] for c in line)


def draw_line(img, x, y, line):
    px = img.load()
    for c in line:
        cw, rows = font.ASCII_GLYPHS[c]
        for yy, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == "#":
                    px[x + i, y + yy] = WHITE + (255,)
        x += cw


def main():
    _, files = gfx.rom_files()
    jobs = []
    for fid in HINTS:
        man = json.loads((OUT / f"Interface_{fid}_s.json").read_text(encoding="utf-8"))
        src = gfx.Source(man, files)
        for cell in (0, 1):
            png = f"Interface_{fid}_s_c{cell:02d}.png"
            jobs.append((fid, cell, png, src, cell, Image.open(OUT / "jp" / png).convert("RGBA")))
    W, H = jobs[0][5].size
    # per-pixel panel colour without text
    model = {}
    for x in range(W):
        for y in range(H):
            c = Counter(j[5].getpixel((x, y)) for j in jobs)
            c.pop(WHITE + (255,), None)
            model[(x, y)] = c.most_common(1)[0][0] if c else (0, 0, 0, 0)
    # text area: every pixel white in any bubble, right of the portrait
    # (panel interior: x 70..248, y 12..50; the white frame lines at y 8 / y 51 / x 251 stay)
    area = [(x, y) for x in range(70, 249) for y in range(12, 51)]
    ty = min(y for j in jobs for x, y in area if j[5].getpixel((x, y)) == WHITE + (255,))
    print(f"text rows start at y={ty}")
    bad = 0
    for fid, cell, png, src, idx, jp in jobs:
        img = jp.copy()
        px = img.load()
        for x, y in area:
            px[x, y] = model[(x, y)]       # anything in the panel interior that isn't panel is old text (or its shadow)
        lines = HINTS[fid][cell].split("|")
        for k, ln in enumerate(lines):
            if width(ln) > MAXW:
                print(f"  {png}: line {k + 1} is {width(ln)} px (> {MAXW}): {ln!r}")
                bad += 1
            draw_line(img, X0, ty + k * PITCH, ln)
        src.snap(idx, img).save(OUT / png)
    print(f"{len(jobs)} bubbles drawn" + (f", {bad} lines too wide" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
