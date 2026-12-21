"""Day banner ("01日目 午前" -> "Day 01 Morning") on the adventure sub screen: redraw + layout data.

    python -X utf8 tools/gfx_dayinfo.py          draw gfx/out/adv_hud/Interface_00_04_m.png, write gfx/dayinfo.json

The banner is composed at run time from atlas cells (docs/re/graphics.md §Day banner):
  digits: cell d (back, pal 1) + d+10 (front, pal 3); 日目: cells 25, 26 (+7 front); time of day: 3 cells per time
  from the arm9 table 0x021078BC (back b, front b+7); each cell is drawn CENTRED at an x from the arm9 table
  0x021078C8 (7 x s32 per layout: [digit1, digit2, 日, 目, t1, t2, t3]; layout 1 = time 2 (放課後), else 0).
English: cell 25 = "Day" (moved left of the digits by the x table), 26 = blank, time cells 20..24 =
"Morn" "ing" "After" "noon" "School"; times: 0 [Morn ing -], 1 [After noon -], 2 [After School -].
Cells that share a slot are padded (transparent) to the same width so their left edges line up.
The build (tools/insert.py) rewrites the .dat rects of cells 20..33 and the two arm9 tables from gfx/dayinfo.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

OUT = ROOT / "gfx/out/adv_hud"
NAME = "Interface_00_04_m"
DATA = ROOT / "gfx/dayinfo.json"
# the kanji's own fill / outline: indices 11 / 1. Export with --pal 1 (the back layer's palette): in palette 0
# indices 3..15 are all black, so a "black" fill snaps to index 3 (lavender in game) instead of 11 (white).
FILL, EDGE = (255, 255, 255), (131, 115, 255)
STYLE = {"font": "sans-cond-b", "size": 25, "min_size": 25, "fill": list(FILL), "stroke": [2, list(EDGE)], "aa": False}
CELL_H = 32
# word -> (atlas slot x, y, max width): free atlas areas (the kanji column 184..255 x 128..255 is cleared first)
SLOTS = {
    "Morn": (40, 224, 72), "After": (112, 224, 72),
    "School": (184, 128, 72), "noon": (184, 160, 72), "ing": (184, 192, 72), "Day": (184, 224, 56),
}
BLANK = (248, 248, 255, 255)  # x0, y0, x1, y1 (inclusive) of a transparent patch
CELLS = {20: "Morn", 21: "ing", 22: "After", 23: "noon", 24: "School", 25: "Day", 26: None}
TIMES = [[20, 21, 26], [22, 23, 26], [22, 24, 26], [0, 0, 0]]  # time 3 is never shown: original bytes
DIGIT_PITCH = 19  # original centre-to-centre distance of the two digits
GAP_DAY, GAP_TIME, GAP_WORD = 7, 8, 7  # px between "Day" and the digits, digits and time, After and School
JOIN = 3  # px the second half of a split word (ing, noon) overlaps the first (outline over outline)


XSCALES = {"ing": 1.08, "noon": 0.88}


def render(word):
    """One word on a fixed canvas, same baseline for every word (gfx.text_layer crops to the ink, losing it)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(gfx.font_path(STYLE["font"]), STYLE["size"])
    sw = STYLE["stroke"][0]
    img = Image.new("RGBA", (200, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.text((4, 4), word, font=f, fill=tuple(EDGE), stroke_width=sw, stroke_fill=tuple(EDGE))
    d.text((4, 4), word, font=f, fill=tuple(FILL))
    xs = XSCALES.get(word, 1.0)
    if xs != 1.0:
        x0, y0, x1, y1 = img.getbbox()
        crop = img.crop((x0, 0, x1, img.height))
        crop = crop.resize((max(1, round(crop.width * xs)), crop.height), Image.NEAREST)
        out = Image.new("RGBA", (200, 60), (0, 0, 0, 0))
        out.paste(crop, (4, 0))
        img = out
    return img


def word_layers():
    from PIL import Image
    layers = {w: render(w) for w in SLOTS}
    # one vertical crop for all words, so they share a baseline
    top = min(lay.getbbox()[1] for lay in layers.values())
    bot = max(lay.getbbox()[3] for lay in layers.values())
    assert bot - top <= CELL_H, f"words are {bot - top} px tall, cell is {CELL_H}"
    pad = (CELL_H - (bot - top)) // 2
    out = {}
    for w, lay in layers.items():
        x0, _, x1, _ = lay.getbbox()
        img = Image.new("RGBA", (x1 - x0, CELL_H), (0, 0, 0, 0))
        img.paste(lay.crop((x0, top, x1, bot)), (0, pad))
        px = img.load()  # snap to the two palette colours (the stroke pass leaves blended pixels)
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = px[x, y]
                if a < 128:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    near = min((FILL, EDGE), key=lambda c: sum((u - v) ** 2 for u, v in zip(c, (r, g, b))))
                    px[x, y] = near + (255,)
        out[w] = img
    return out


def draw():
    from PIL import Image
    src = Image.open(OUT / "jp" / f"{NAME}.png").convert("RGBA")
    img = src.copy()
    img.paste((0, 0, 0, 0), (184, 128, 256, 256))  # the seven kanji cells
    words = word_layers()
    width = {w: im.width for w, im in words.items()}
    # shared slots: Morn/After (t1 of layout 0), ing/noon (t2 of layout 0)
    for a, b in (("Morn", "After"), ("ing", "noon")):
        width[a] = width[b] = max(width[a], width[b])
    rects = {}
    for w, (x, y, maxw) in SLOTS.items():
        assert width[w] <= maxw, f"{w}: {width[w]} px wide, slot holds {maxw}"
        assert src.crop((x, y, x + width[w], y + CELL_H)).getbbox() is None or x >= 184, f"{w}: slot not empty"
        img.paste(words[w], (x, y), words[w])
        rects[w] = (x, y, x + width[w] - 1, y + CELL_H - 1)
    img.save(OUT / f"{NAME}.png")

    # layout: "Day" d1 d2 <gap> t1 t2 (t3 blank); centred on the 256 px screen
    ink = {w: words[w].getbbox()[2] for w in words}  # text width without the padding
    digits_w = DIGIT_PITCH + 24 - 4  # two 24 px cells, ~2 px empty margin each side
    xs = []
    for layout, (t1, t2) in enumerate((("Morn", "ing"), ("After", "School"))):
        gap2 = 0 if layout == 0 else GAP_WORD
        t1w = ink["Morn"] + ink["ing"] if layout == 0 else ink[t1]
        total = ink["Day"] + GAP_DAY + digits_w + GAP_TIME + t1w + gap2 + (ink[t2] if layout else 0)
        if layout == 0:
            morn_w = ink["Morn"] + ink["ing"] - JOIN
            aft_w = ink["After"] + ink["noon"] - JOIN
            total = ink["Day"] + GAP_DAY + digits_w + GAP_TIME + (morn_w + aft_w) // 2
        left = (256 - total) // 2
        day_c = left + width["Day"] / 2
        d1 = left + ink["Day"] + GAP_DAY + 10
        d2 = d1 + DIGIT_PITCH
        t_left = d2 + 10 + GAP_TIME
        c1 = t_left + width[t1] / 2
        if layout == 0:  # ing / noon start where Morn / After end (same widths: Morn == After padded)
            c2 = t_left + ink["Morn"] - JOIN + width["ing"] / 2  # outlines overlap: reads as one word
        else:
            c2 = t_left + ink["After"] + GAP_WORD + width["School"] / 2
        c3 = 512 if layout == 0 else 512
        xs.append([round(d1), round(d2), round(day_c), 512, round(c1), round(c2), c3])
    data = {
        "_doc": "written by tools/gfx_dayinfo.py; applied by tools/insert.py (dat rects) and tools/arm9patch.py (tables)",
        "rects": {str(c): list(rects[w]) if w else list(BLANK) for c, w in CELLS.items()},
        "times": TIMES,
        "x": xs,
        "ink": ink,
    }
    DATA.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(data))


DAT = "_Data/AdvMove/DayInfo/Interface_00_04_m.dat"
TIMES_VA, X_VA = 0x021078BC, 0x021078C8
ORIG_TIMES = bytes([20, 21, 0, 20, 24, 0, 22, 23, 24, 0, 0, 0])
ORIG_X = [[52, 71, 94, 121, 172, 199, 512], [38, 57, 80, 107, 157, 185, 213]]


def patch_dat(data):
    """Original .dat bytes -> rects of cells 20..26 (pal 1) and their front twins 27..33 (pal 3) from DATA."""
    rects = json.loads(DATA.read_text(encoding="utf-8"))["rects"]
    out = bytearray(data)
    assert out[0] == 50, "DayInfo .dat: expected 50 rects"
    for cell, r in rects.items():
        for c, pal in ((int(cell), 1), (int(cell) + 7, 3)):
            off = 1 + 5 * c
            assert out[off + 4] == pal, f"DayInfo .dat cell {c}: palette {out[off + 4]}, expected {pal}"
            out[off:off + 4] = bytes(r)
    return bytes(out)


def arm9_writes():
    """[(va, original bytes, new bytes, label)] for the glyph and x-position tables."""
    import struct
    d = json.loads(DATA.read_text(encoding="utf-8"))
    times = bytes(b for t in d["times"] for b in t)
    xs = b"".join(struct.pack("<7i", *row) for row in d["x"])
    orig_x = b"".join(struct.pack("<7i", *row) for row in ORIG_X)
    return [(TIMES_VA, ORIG_TIMES, times, "arm9:dayinfo_times"), (X_VA, orig_x, xs, "arm9:dayinfo_x")]


def apply(rom):
    """Build step (tools/insert.py): the .dat rects. The arm9 tables go through tools/arm9patch.py."""
    if DATA.exists():
        rom.setFileByName(DAT, patch_dat(bytes(rom.getFileByName(DAT))))


if __name__ == "__main__":
    draw()
