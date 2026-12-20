"""Staff cards: the credits line (StaffImage_15) and the two item close-ups (TalkChara_99_01, 99_26).

    python -X utf8 tools/gfx_staff_cards.py     # writes gfx/out/staff_cards/*.png from jp/
then `python -X utf8 tools/gfx.py check gfx/out/staff_cards/*.json`.
Tiny print uses a 3x5 pixel font defined here (the originals' small lines are 4-5 px tall).
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402

OUT = ROOT / "gfx" / "out" / "staff_cards"

_ROWS = """
A .#. #.# ### #.# #.#
B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##
D ##. #.# #.# #.# ##.
E ### #.. ##. #.. ###
F ### #.. ##. #.. #..
G .## #.. #.# #.# .##
H #.# #.# ### #.# #.#
I ### .#. .#. .#. ###
J ..# ..# ..# #.# .#.
K #.# #.# ##. #.# #.#
L #.. #.. #.. #.. ###
M #.# ### ### #.# #.#
N ##. #.# #.# #.# #.#
O .#. #.# #.# #.# .#.
P ##. #.# ##. #.. #..
Q .#. #.# #.# ##. .##
R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.
T ### .#. .#. .#. .#.
U #.# #.# #.# #.# ###
V #.# #.# #.# #.# .#.
W #.# #.# ### ### #.#
X #.# #.# .#. #.# #.#
Y #.# #.# .#. .#. .#.
Z ### ..# .#. #.. ###
0 ### #.# #.# #.# ###
1 .#. ##. .#. .#. ###
2 ##. ..# .#. #.. ###
3 ##. ..# .#. ..# ##.
4 #.# #.# ### ..# ..#
5 ### #.. ##. ..# ##.
6 .## #.. ### #.# ###
7 ### ..# .#. .#. .#.
8 ### #.# ### #.# ###
9 ### #.# ### ..# ##.
. ... ... ... ... .#.
- ... ... ### ... ...
: ... .#. ... .#. ...
! .#. .#. .#. ... .#.
' .#. .#. ... ... ...
"""
FONT = {}
for _ln in _ROWS.strip().splitlines():
    _p = _ln.split(" ")
    FONT[_p[0]] = _p[1:]


_FILES = []


def save(img, base, png):
    """Snap to the palette (as `gfx.py draw` does) and write gfx/out/staff_cards/<png>."""
    import json
    if not _FILES:
        _FILES.append(gfx.rom_files()[1])
    src = gfx.Source(json.loads((OUT / f"{base}.json").read_text(encoding="utf-8")), _FILES[0])
    src.snap(0, img).save(OUT / png)


def tiny_width(t):
    return sum(4 if c != " " else 3 for c in t) - 1


def tiny(img, x, y, text, col, right=False):
    """Draw text in the 3x5 font with its top-left at (x, y); right=True ends at x."""
    w = tiny_width(text)
    if right:
        x -= w - 1
    px = img.load()
    for c in text:
        if c == " ":
            x += 3
            continue
        for r, row in enumerate(FONT[c]):
            for i, ch in enumerate(row):
                if ch == "#":
                    px[x + i, y + r] = tuple(col) + (255,)
        x += 4


def wipe(img, box, is_ink):
    """Replace ink pixels in box with the row's median of its non-ink pixels."""
    px = img.load()
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        keep = [px[x, y] for x in range(x0, x1) if not is_ink(px[x, y])]
        if not keep:
            continue
        keep.sort(key=lambda p: sum(p[:3]))
        m = keep[len(keep) // 2]
        for x in range(x0, x1):
            if is_ink(px[x, y]):
                px[x, y] = m


def layer(img, text, st, rect):
    x, y, w, h = rect
    lay, _ = gfx.text_layer(text, st, w, h)
    img.alpha_composite(lay, (x + (w - lay.width) // 2 if st.get("align", "c") == "c" else x, y + (h - lay.height) // 2))


def staff_image():
    img = Image.open(OUT / "jp" / "StaffImage_15.png").convert("RGBA")
    img.paste((0, 0, 0, 0), (55, 148, 201, 163))
    st = {"font": "sans-b", "size": 11, "min_size": 8, "fill": [255, 255, 255], "shadow": [1, 1, [74, 65, 106]], "aa": True}
    lay, size = gfx.text_layer("ALL KIMI NO YUUSHA STAFF", st, 250, 20)
    img.alpha_composite(lay, ((256 - lay.width) // 2, 148 + (13 - lay.height) // 2))
    save(img, "StaffImage_15", "StaffImage_15.png")
    print("StaffImage_15 size", size, lay.size)


def card_member():
    img = Image.open(OUT / "jp" / "TalkChara_99_01_c00.png").convert("RGBA")
    red = lambda p: p[0] > 200 and p[1] < 190 and p[1] < p[0] - 30  # noqa: E731
    wipe(img, (14, 60, 69, 78), red)
    red_text = (222, 74, 74)
    tiny(img, 16, 61, "KUREHA HAORI", red_text)
    tiny(img, 16, 67, "SAMA FAN CLUB", red_text)
    tiny(img, 16, 73, "MEMBERSHIP CARD", red_text)
    pink = lambda p: p[0] > 225 and p[2] < p[0] + 6  # noqa: E731
    wipe(img, (14, 79, 67, 93), pink)
    pk = (246, 139, 139)
    tiny(img, 16, 79, "MEMBER", pk)
    st = {"font": "sans-cond", "size": 11, "min_size": 7, "fill": list(pk), "aa": True, "align": "l"}
    lay, size = gfx.text_layer("NO.440", st, 52, 16)
    img.alpha_composite(lay, (16, 84))
    save(img, "TalkChara_99_01", "TalkChara_99_01_c00.png")
    print("member card", size, lay.size)


def card_sakura():
    img = Image.open(OUT / "jp" / "TalkChara_99_26_c00.png").convert("RGBA")
    paper = (255, 246, 255, 255)
    ink = lambda p: min(p[0], p[1], p[2]) < 236  # noqa: E731

    def clear(box):
        x0, y0, x1, y1 = box
        px = img.load()
        for y in range(y0, y1):
            for x in range(x0, x1):
                if ink(px[x, y]):
                    px[x, y] = paper

    clear((22, 36, 100, 50))
    gcol = (95, 95, 95)
    tiny(img, 24, 38, "GUARDING THE TOWN!", gcol)
    tiny(img, 24, 45, "REPORTER OF JUSTICE", gcol)
    clear((24, 56, 48, 67))
    tiny(img, 47, 60, "WRITER", (131, 131, 131), right=True)
    clear((48, 51, 99, 71))
    st = {"font": "serif-b", "size": 12, "min_size": 8, "fill": [123, 16, 16], "aa": True, "spacing": -4}
    lay, size = gfx.text_layer("Himeki{nl}Sakura", st, 48, 34)
    img.alpha_composite(lay, (50 + (46 - lay.width) // 2, 50 + (22 - lay.height) // 2))
    print("sakura name", size, lay.size)
    clear((60, 70, 88, 88))
    wipe(img, (88, 70, 102, 82), lambda p: p[0] > 150 and p[1] < 140)
    tiny(img, 62, 71, "FREELANCE", (172, 65, 65))
    tiny(img, 62, 77, "REPORTER", (172, 65, 65))
    tiny(img, 62, 83, "ID 0123", (230, 148, 148))
    save(img, "TalkChara_99_26", "TalkChara_99_26_c00.png")


if __name__ == "__main__":
    staff_image()
    card_member()
    card_sakura()
