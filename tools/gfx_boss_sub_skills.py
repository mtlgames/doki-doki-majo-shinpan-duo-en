"""Boss sub-screen partner skill cards (_Data/Boss/BossSubBg/Interface_04_03_00..07_s).

Each 256x192 cell shows the active partner's 2 or 3 special attacks inside translucent brown bars
(8bpp extended palette slot 2 of _Data/Boss/BossSubObj/Interface_04_00_s.NCLR).
Reconstructs the translucent bar under the Japanese text by horizontal/vertical neighbor inpainting,
then draws the English skill name & description in the game's own VWF font (tools/font.py).

    python -X utf8 tools/gfx_boss_sub_skills.py
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import font  # noqa: E402
import gfx  # noqa: E402

OUT = ROOT / "gfx/out/boss_sub_skills"
NCLR = "_Data/Boss/BossSubObj/Interface_04_00_s.NCLR"
WHITE = (255, 255, 255)
SHADOW = (57, 33, 8)
X0 = 54
MAXW = 180

# index -> [(y_line1, name, description), ...]
SKILLS = {
    0: [
        (47, "Angel Sword", "Deflects semi-physical attacks"),
        (97, "Negative Attack", "Kuro charges toward the target"),
    ],
    1: [
        (47, "Crape Myrtle", "Fires light orbs at the target"),
        (97, "Four Blossoms", "Nullifies all incoming attacks"),
    ],
    2: [
        (47, "Raita", "Raita charges toward the target"),
        (97, "Peroke", "Peroke fires sound waves at target"),
    ],
    3: [
        (34, "Thunder God Jutsu", "Drops lightning on the target spot"),
        (72, "Shuriken", "Deals damage to the target"),
        (110, "Poison Shuriken", "Stops the target's movement"),
    ],
    4: [
        (34, "Ice Shoot", "Bursting ice crystals hit the target"),
        (72, "Ice Crush", "Places an icicle at the target spot"),
        (110, "Snow Scene", "Creates an advantageous field"),
    ],
    5: [
        (47, "Flash Strike", "Cancels out all incoming attacks"),
        (97, "Crimson Lotus", "Fires flames in the slide direction"),
    ],
    6: [
        (47, "Absorb Waltz", "Absorbs non-physical attributes"),
        (97, "Sonic Wave", "Auto-fires sound orbs once charged"),
    ],
    7: [
        (47, "Angel Blaster", "Destroys targets with huge power"),
        (97, "Angel Sweeper", "Fires light orbs at a steady rate"),
    ],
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
                    px[x + i + 1, y + yy + 1] = SHADOW + (255,)
        x += cw
    x -= width(line)
    for c in line:
        cw, rows = font.ASCII_GLYPHS[c]
        for yy, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == "#":
                    px[x + i, y + yy] = WHITE + (255,)
        x += cw


def erase_bar_text(img, x0, y0, x1, y1):
    """Remove white/light-gray Japanese text and its dark drop-shadow inside a translucent bar,
    inpainting from clean background pixels in the same bar."""
    px = img.load()
    # Identify bright text pixels (the brown bar background has R<=185, G<=145, B<=100; white text has B>=130)
    bright = set()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            r, g, b, a = px[x, y]
            if a >= 128 and b >= 115 and r >= 150:
                bright.add((x, y))
    # Dilate by 1 px around bright text to cover anti-aliased edges and drop-shadow pixels
    mask = set(bright)
    for x, y in bright:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if x0 <= nx <= x1 and y0 <= ny <= y1:
                    mask.add((nx, ny))
    # Iterative outward fill from unmasked neighbors inside the bar
    filled = {pt: px[pt] for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if (pt := (x, y)) not in mask}
    pending = set(mask)
    for _ in range(30):
        if not pending:
            break
        nxt = {}
        for x, y in pending:
            nbrs = [filled[p] for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if p in filled]
            if nbrs:
                nxt[(x, y)] = tuple(sum(c[k] for c in nbrs) // len(nbrs) for k in range(4))
        if not nxt:
            break
        filled.update(nxt)
        pending -= set(nxt)
    for (x, y), col in filled.items():
        if (x, y) in mask:
            px[x, y] = col


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "jp").mkdir(parents=True, exist_ok=True)
    _, files = gfx.rom_files()
    bad = 0
    for idx, entries in sorted(SKILLS.items()):
        name = f"Interface_04_03_{idx:02d}_s"
        man = {
            "name": name,
            "char": f"_Data/Boss/BossSubBg/{name}.NCGR",
            "nclr": NCLR,
            "mode": "cells",
            "cells": f"_Data/Boss/BossSubBg/{name}.NCER",
            "ext_pal": True,
        }
        (OUT / f"{name}.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8", newline="\n")
        src = gfx.Source(man, files)
        jp = src.render(0)
        png = f"{name}_c00.png"
        jp.save(OUT / "jp" / png)
        img = jp.copy()
        for y1, title, desc in entries:
            erase_bar_text(img, 50, y1 - 2, 236, y1 + 25)
            for label, yy in ((title, y1), (desc, y1 + 13)):
                w = width(label)
                if w > MAXW:
                    print(f"  {png}: {label!r} is {w} px (> {MAXW})")
                    bad += 1
                draw_line(img, X0, yy, label)
        src.snap(0, img).save(OUT / png)
    print(f"{len(SKILLS)} boss skill cards drawn" + (f", {bad} lines too wide" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
