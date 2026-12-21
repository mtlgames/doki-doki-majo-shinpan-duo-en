"""Extra Mode character preview cards (_Data/ExtraMode/OBJData/Interface_09_02_01..08_s).

Each 128x96 cell is a character portrait inside a pink photo frame with the character's name
baked in white with a lavender (#8373FF) outline across the bottom-left (y=71..90).
Uses 8bpp extended OBJ palettes (slots 1..8 of _Data/ExtraMode/OBJData/Interface_09_02_00_s.NCLR).

    python -X utf8 tools/gfx_extra_cards.py
"""
import json
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

OUT = ROOT / "gfx/out/extra_cards"
NCLR = "_Data/ExtraMode/OBJData/Interface_09_02_00_s.NCLR"
STYLE = {
    "font": "sans-cond-b",
    "size": 15,
    "min_size": 11,
    "fill": [255, 255, 255],
    "stroke": [2, [131, 115, 255]],
    "aa": False,
}

# file index -> (English name, jp_text_x1_bound)
CARDS = {
    1: ("Koron Seika", 90),
    2: ("Kureha Haori", 114),
    3: ("Sophy Hiro", 82),
    4: ("Kamome Tomozato", 86),
    5: ("Nami & Nagi Futaba", 115),
    6: ("Rekka Nagisa", 60),
    7: ("Neon Rizumi", 88),
    8: ("Himeki Sakura", 72),
}


def erase_jp_name(img, x0, y0, x1, y1):
    """Remove the lavender-outlined white Japanese name inside (x0..x1, y0..y1) and inpaint cleanly."""
    px = img.load()
    # 1. Seed lavender/blue outline pixels of the Japanese name
    outline = set()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            r, g, b, a = px[x, y]
            if a >= 128 and b >= 190 and b > g + 35 and b > r + 20:
                outline.add((x, y))
    # 2. Flood-fill white/near-white glyph interiors enclosed by the outline (only white pixels NOT reachable from box border)
    border_white = set()
    q = deque()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x in (x0, x1) or y in (y0, y1)) and (x, y) not in outline:
                r, g, b, a = px[x, y]
                if a >= 128 and r >= 230 and g >= 230 and b >= 230:
                    border_white.add((x, y))
                    q.append((x, y))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if x0 <= nx <= x1 and y0 <= ny <= y1 and (nx, ny) not in border_white and (nx, ny) not in outline:
                r, g, b, a = px[nx, ny]
                if a >= 128 and r >= 230 and g >= 230 and b >= 230:
                    border_white.add((nx, ny))
                    q.append((nx, ny))
    # Any bright white pixel inside the box NOT reachable from the outer white margin is glyph fill
    mask = set(outline)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x, y) not in border_white:
                r, g, b, a = px[x, y]
                if a >= 128 and r >= 220 and g >= 220 and b >= 220:
                    mask.add((x, y))
    # Dilate by 1 px to clean anti-aliased fringe
    full_mask = set(mask)
    for x, y in mask:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if x0 <= nx <= x1 and y0 <= ny <= y1:
                    full_mask.add((nx, ny))
    # Iterative inward fill from unmasked neighbors
    filled = {pt: px[pt] for y in range(y0 - 2, y1 + 3) for x in range(x0 - 2, x1 + 3)
              if 0 <= x < img.width and 0 <= y < img.height and (pt := (x, y)) not in full_mask}
    pending = set(full_mask)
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
        if (x, y) in full_mask:
            px[x, y] = col


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "jp").mkdir(parents=True, exist_ok=True)
    _, files = gfx.rom_files()
    for idx, (label, x1) in sorted(CARDS.items()):
        name = f"Interface_09_02_{idx:02d}_s"
        man = {
            "name": name,
            "char": f"_Data/ExtraMode/OBJData/{name}.NCGR",
            "nclr": NCLR,
            "mode": "cells",
            "cells": f"_Data/ExtraMode/OBJData/{name}.NCER",
            "ext_pal": True,
        }
        (OUT / f"{name}.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8", newline="\n")
        src = gfx.Source(man, files)
        jp = src.render(0)
        png = f"{name}_c00.png"
        jp.save(OUT / "jp" / png)
        img = jp.copy()
        erase_jp_name(img, 6, 70, min(121, x1), 90)
        lay, _ = gfx.text_layer(label, STYLE, 104, 18)
        tx = max(18, 122 - lay.width)
        ty = 90 - lay.height
        img.alpha_composite(lay, (tx, ty))
        src.snap(0, img).save(OUT / png)
    print(f"{len(CARDS)} extra mode preview cards drawn")
    return 0


if __name__ == "__main__":
    sys.exit(main())
