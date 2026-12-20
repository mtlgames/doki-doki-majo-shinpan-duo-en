"""Event CGs with baked Japanese text (gfx/out/event_cgs/TalkBg_01_NN_m_c00.png, 256x192, 8bpp).

    python -X utf8 tools/gfx_event_cgs.py [NN ...]   # redraw from jp/ (all images when no number given)
then `python -X utf8 tools/gfx.py check gfx/out/event_cgs/*.json`.

Per image: find the Japanese ink with a colour predicate inside a box, inpaint it from the surroundings
(cv2.inpaint), then letter the English with gfx.text_layer, optionally warped onto a quad for the tilted
tablets/pages. Everything is snapped to the image's palette (Source.snap) before saving.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402

OUT = ROOT / "gfx" / "out" / "event_cgs"
_FILES = []


def load(n):
    return Image.open(OUT / "jp" / f"TalkBg_01_{n}_m_c00.png").convert("RGBA")


def save(img, n):
    if not _FILES:
        _FILES.append(gfx.rom_files()[1])
    man = json.loads((OUT / f"TalkBg_01_{n}_m.json").read_text(encoding="utf-8"))
    src = gfx.Source(man, _FILES[0])
    src.snap(0, img).save(OUT / f"TalkBg_01_{n}_m_c00.png")


def grow(mask, n):
    if n <= 0:
        return mask
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))
    return cv2.dilate(mask.astype(np.uint8), k).astype(bool)


def erase(img, box, pred, dil=1, radius=3, fill=None):
    """Remove ink (pixels where pred(r, g, b) is true) inside box=(x0, y0, x1, y1): cv2.inpaint, or a flat colour."""
    x0, y0, x1, y1 = box
    a = np.array(img.convert("RGBA"))
    reg = a[y0:y1, x0:x1, :3].astype(int)
    mask = pred(reg[..., 0], reg[..., 1], reg[..., 2])
    mask = grow(mask, dil)
    if fill is not None:
        a[y0:y1, x0:x1, :3][mask] = fill
    else:
        full = np.zeros(a.shape[:2], np.uint8)
        full[y0:y1, x0:x1][mask] = 255
        rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3]), full, radius, cv2.INPAINT_TELEA)
        a[..., :3] = rgb
    img.paste(Image.fromarray(a), (0, 0))
    return mask


def letter(img, text, style, x, y, w, h, quad=None, align="c"):
    """Render text fitted to w x h and composite it at (x, y); quad = 4 destination points (tl, tr, br, bl) in
    image coordinates to perspective-warp the flat text onto."""
    lay, size = gfx.text_layer(text, style, w, h)
    if quad is None:
        ox = {"c": (w - lay.width) // 2, "l": 0, "r": w - lay.width}[align]
        img.alpha_composite(lay, (x + ox, y + (h - lay.height) // 2))
        return size
    sw, sh = lay.size
    src = np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]])
    M = cv2.getPerspectiveTransform(src, np.float32(quad))
    big = np.array(lay).astype(np.float32)
    big[..., :3] *= big[..., 3:4] / 255.0           # premultiply so edges don't pick up black
    warped = cv2.warpPerspective(big, M, img.size, flags=cv2.INTER_LINEAR)
    al = warped[..., 3:4] / 255.0
    base = np.array(img).astype(np.float32)
    rgb = base[..., :3] * (1 - al) + warped[..., :3]
    out = np.concatenate([rgb, np.full_like(al, 255)], axis=2)
    img.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (0, 0))
    return size


def tiny_layer(lines, col, outline=None, gap=1):
    """RGBA layer of 3x5-font lines (tools/gfx_staff_cards.FONT), centred, optional 1 px outline."""
    import gfx_staff_cards as sc
    pad = 1 if outline else 0
    ws = [sc.tiny_width(t) for t in lines]
    W, H = max(ws) + 2 * pad, len(lines) * (5 + gap) - gap + 2 * pad
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = lay.load()
    for li, t in enumerate(lines):
        x = pad + (max(ws) - ws[li]) // 2
        y = pad + li * (5 + gap)
        for c in t:
            if c == " ":
                x += 3
                continue
            for r, row in enumerate(sc.FONT[c]):
                for i, ch in enumerate(row):
                    if ch == "#":
                        if outline:
                            for dx in (-1, 0, 1):
                                for dy in (-1, 0, 1):
                                    if px[x + i + dx, y + r + dy][3] == 0:
                                        px[x + i + dx, y + r + dy] = tuple(outline) + (255,)
                        px[x + i, y + r] = tuple(col) + (255,)
            x += 4
    # redraw ink over outlines of neighbouring glyphs
    for li, t in enumerate(lines):
        x = pad + (max(ws) - ws[li]) // 2
        y = pad + li * (5 + gap)
        for c in t:
            if c == " ":
                x += 3
                continue
            for r, row in enumerate(sc.FONT[c]):
                for i, ch in enumerate(row):
                    if ch == "#":
                        px[x + i, y + r] = tuple(col) + (255,)
            x += 4
    return lay


def paste_layer(img, lay, cx, cy, rot=0.0):
    """Composite lay centred on (cx, cy), rotated rot degrees (positive = clockwise, nearest-neighbour)."""
    if rot:
        lay = lay.rotate(-rot, expand=True, resample=Image.NEAREST)
    img.alpha_composite(lay, (int(round(cx - lay.width / 2)), int(round(cy - lay.height / 2))))


# ---------------------------------------------------------------- per image
def fill_rows(img, box):
    """Rebuild a smooth scanline background: each row of box is a linear blend of the pixels just outside it."""
    x0, y0, x1, y1 = box
    a = np.array(img.convert("RGBA")).astype(float)
    for y in range(y0, y1):
        l = a[y, x0 - 3:x0, :3].mean(axis=0)
        r = a[y, x1:x1 + 3, :3].mean(axis=0)
        t = (np.arange(x0, x1) - x0 + 0.5) / (x1 - x0)
        a[y, x0:x1, :3] = l[None] * (1 - t[:, None]) + r[None] * t[:, None]
    img.paste(Image.fromarray(a.astype(np.uint8)), (0, 0))


def logo_text(img, text, box, shear=0.28, ext=4, font="sans-b"):
    """English TV-show logo line in the style of the original: italic red letters (orange top, dark red base),
    white outline with a grey lower edge, blue extrusion dropping below. box = (x0, y0, x1, y1) of the letter fill."""
    from PIL import ImageDraw, ImageFont
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    f = ImageFont.truetype(gfx.font_path(font), 100)
    bb = f.getbbox(text)
    m = Image.new("L", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0)
    ImageDraw.Draw(m).text((2 - bb[0], 2 - bb[1]), text, font=f, fill=255)
    # shear to italic, then fit to the box
    sw = int(m.width + shear * m.height)
    m = m.transform((sw, m.height), Image.AFFINE, (1, shear, -shear * m.height, 0, 1, 0), Image.BICUBIC)
    m = m.crop(m.getbbox()).resize((w, h), Image.LANCZOS)
    g = np.array(m) > 110
    pad = 8
    G = np.zeros((h + 2 * pad + ext, w + 2 * pad), bool)
    G[pad:pad + h, pad:pad + w] = g
    ring = grow(G, 2)
    ringlow = np.zeros_like(ring)
    ringlow[1:] = ring[:-1]
    ex = np.zeros_like(ring)
    for k in range(1, ext + 1):
        ex[k:] |= ring[:-k]
    out = np.zeros(G.shape + (4,), np.uint8)
    out[ex] = (49, 74, 197, 255)
    out[ex & ~np.roll(ex, 1, 0)] = (24, 106, 230, 255)
    out[ring] = (255, 255, 255, 255)
    out[ring & ~G & ~np.roll(ring, -1, 0)] = (148, 148, 148, 255)
    ys = np.arange(G.shape[0])[:, None] - pad
    fillc = np.where(ys < h * 0.33, 255, np.where(ys < h * 0.72, 230, 205))
    cols = np.zeros(G.shape + (3,), np.uint8)
    cols[..., 0] = fillc
    cols[..., 1] = np.where(ys < h * 0.33, 90, np.where(ys < h * 0.72, 8, 8))
    cols[..., 2] = np.where(ys < h * 0.33, 32, 0)
    out[G, :3] = cols[G]
    out[G, 3] = 255
    img.alpha_composite(Image.fromarray(out), (x0 - pad, y0 - pad))


def do_53():
    """Ninja Combat TV intro: gold banner and the katakana logo redrawn in English."""
    img = load("53")
    erase(img, (113, 101, 168, 106), lambda r, g, b: (r > 190) & (g > 150) & (b < 60), dil=1, radius=2)
    paste_layer(img, tiny_layer(["NINJA WARS"], (246, 189, 0)), 141, 103.5)
    # katakana logo: red fill, white/grey outline, blue extrusion (the character art behind is blue too, so
    # the mask is the logo's own red/white/grey inside a box and the new, larger lettering covers the rest)
    erase(img, (80, 108, 196, 170),
          lambda r, g, b: ((r > 170) & (g < 110) & (b < 90)) | ((abs(r - g) < 14) & (abs(g - b) < 14) & (r > 120)),
          dil=1, radius=3)
    # small Latin "NINJA COMBAT" line under the logo is now a duplicate: inpaint its grey/white/dark ink
    erase(img, (82, 169, 192, 181),
          lambda r, g, b: ((abs(r - g) < 22) & (abs(g - b) < 22) & (r > 110)) | ((r < 70) & (g < 70) & (b < 90)),
          dil=1, radius=3)
    logo_text(img, "NINJA", (112, 110, 176, 134), ext=3)
    logo_text(img, "COMBAT", (86, 138, 194, 163), ext=4)
    save(img, "53")


def do_54():
    """Ninja Combat TV title card: banner, English logo and the sign-off line."""
    img = load("54")
    img.paste(img.crop((88, 13, 176, 24)), (88, 27))   # clean blue from above (same scanline parity)
    fill_rows(img, (42, 39, 222, 142))
    logo_text(img, "NINJA", (78, 44, 170, 80), ext=5)
    logo_text(img, "COMBAT", (56, 86, 206, 124), ext=6)
    st = {"font": "sans-cond-b", "size": 11, "min_size": 8, "fill": [255, 214, 70], "aa": True}
    letter(img, "WORLD NINJA WARS", st, 92, 26, 80, 12)
    fill_rows(img, (44, 142, 220, 156))                 # drop the small Latin NINJA COMBAT line: the logo says it now
    fill_rows(img, (44, 160, 224, 179))
    st = {"font": "sans", "size": 11, "min_size": 8, "fill": [215, 236, 250], "aa": True}
    letter(img, "See you next week, de gozaru!", st, 46, 161, 176, 16)
    save(img, "54")


def do_28():
    """Sale flyer: title oval, shelf caption, costume tag, flyer blurb, figure caption."""
    img = load("28")
    # title
    erase(img, (66, 11, 176, 33), lambda r, g, b: (r > 120) & (g < 90) & (b < 90), dil=1, radius=3)
    st = {"font": "sans-cond-b", "size": 19, "min_size": 10, "fill": [176, 24, 36], "aa": True}
    letter(img, "COSSHOP MEMENTO", st, 66, 10, 110, 24)
    # shelf strip caption (black on white)
    erase(img, (3, 119, 70, 136), lambda r, g, b: (r < 120) & (g < 120) & (b < 120), dil=1, radius=2)
    paste_layer(img, tiny_layer(["ALL SNK GOODS!", "HUGE SALES SPACE"], (20, 20, 20)), 37, 127.5, rot=2)
    # costume tag (white on black outline, tilted up to the right)
    erase(img, (203, 41, 246, 63), lambda r, g, b: ((r > 200) & (g > 200) & (b > 200)) | ((r < 50) & (g < 50) & (b < 50)),
          dil=1, radius=2)
    paste_layer(img, tiny_layer(["NINJA COMBAT", "COSTUME"], (255, 255, 255), outline=(0, 0, 0)), 224, 52, rot=-15)
    # blurb strip
    erase(img, (194, 85, 252, 101), lambda r, g, b: (r < 110) & (g < 110) & (b < 110), dil=1, radius=2)
    paste_layer(img, tiny_layer(["NINJA GOODS NOW", "BACK IN STOCK!"], (20, 20, 20)), 224, 92, rot=4)
    # figure caption
    erase(img, (99, 159, 140, 173), lambda r, g, b: (r < 90) & (g < 90) & (b < 90) | ((r > 235) & (g > 235) & (b > 235)),
          dil=1, radius=2)
    paste_layer(img, tiny_layer(["BOSS HOWARD", "FIGURE"], (255, 255, 255), outline=(0, 0, 0)), 119, 166, rot=1)
    save(img, "28")


def erase_rows(img, box, pred):
    """Replace ink with the median colour of the non-ink pixels in the same row of the box (striped/scanline art)."""
    x0, y0, x1, y1 = box
    px = img.load()
    for y in range(y0, y1):
        row = [px[x, y] for x in range(x0, x1)]
        ink = [pred(*p[:3]) for p in row]
        keep = sorted((p for p, k in zip(row, ink) if not k), key=lambda p: sum(p[:3]))
        if not keep:
            continue
        m = keep[len(keep) // 2]
        for x, k in zip(range(x0, x1), ink):
            if k:
                px[x, y] = m


def scan_text(img, text, style, x, y, w, h, align="c", dark=0.74, gray_x=126):
    """Letter text on a scanline-striped screen: rows that are gray in the art (sampled at gray_x) get the colour
    multiplied by `dark`."""
    lay, size = gfx.text_layer(text, style, w, h)
    ox = {"c": (w - lay.width) // 2, "l": 0, "r": w - lay.width}[align]
    oy = (h - lay.height) // 2
    px, lp = img.load(), lay.load()
    for j in range(lay.height):
        yy = y + oy + j
        gray = px[gray_x, yy][0] < 215
        for i in range(lay.width):
            r, g, b, a = lp[i, j]
            if a >= 128:
                k = dark if gray else 1.0
                px[x + ox + i, yy] = (int(r * k), int(g * k), int(b * k), 255)
    return size


def do_41_46(n):
    """Francis Zavimond dossier (41 with the hair, 46 bald): heading, name row, sex, age."""
    img = load(n)
    orange = lambda r, g, b: (r > 150) & (r - b > 40)  # noqa: E731
    erase_rows(img, (130, 16, 242, 31), lambda r, g, b: r - b > 12)
    st = {"font": "sans", "size": 13, "min_size": 9, "fill": [255, 180, 82], "aa": False}
    scan_text(img, "FRANCIS ZABIMOND", st, 130, 17, 112, 13)
    erase_rows(img, (150, 33, 207, 44), lambda r, g, b: r - b > 12)
    st = {"font": "sans-cond", "size": 10, "min_size": 7, "fill": [255, 180, 82], "aa": False}
    scan_text(img, "Francis Zabimond", st, 152, 34, 56, 10, align="l")
    erase_rows(img, (226, 33, 246, 44), lambda r, g, b: r - b > 12)
    scan_text(img, "M", dict(st, size=12), 227, 34, 16, 10)
    erase_rows(img, (150, 49, 192, 59), lambda r, g, b: r - b > 12)
    scan_text(img, "48 yrs", dict(st, size=11), 152, 49, 40, 10, align="l")
    save(img, n)


def do_41():
    do_41_46("41")


def do_46():
    do_41_46("46")


def sans_layer(text, style, w, h):
    return gfx.text_layer(text, style, w, h)[0]


def do_57():
    """Manga page: the shout and the speech bubble (vertical text) become short horizontal English."""
    img = load("57")
    ink = lambda r, g, b: (r < 150) & (g < 130)  # noqa: E731
    erase(img, (127, 31, 146, 68), ink, dil=1, radius=3)
    erase(img, (29, 90, 70, 164), ink, dil=1, radius=3)
    st = {"font": "sans-cond-b", "size": 10, "min_size": 7, "fill": [60, 42, 34], "aa": True}
    paste_layer(img, sans_layer("Hayabusa", st, 60, 14), 136, 50, rot=90)
    st = {"font": "sans-cond", "size": 10, "min_size": 7, "fill": [60, 42, 34], "aa": True, "spacing": 0}
    paste_layer(img, sans_layer("M-my chain{nl}mail... please{nl}try it on...", st, 62, 40), 48, 128, rot=-8)
    save(img, "57")


def tiny_text(img, text, col, x, y, outline=None):
    lay = tiny_layer([text], col, outline)
    img.alpha_composite(lay, (x, y))


def fill_lines(img, text, box, y0, pitch, n, col, size=7):
    """Gray placeholder diary lines: `text` repeated and clipped to the box width, n lines from y0."""
    from PIL import ImageDraw, ImageFont
    x0, _, x1, _ = box
    f = ImageFont.truetype(gfx.font_path("sans"), size)
    s = (text + " ") * 12
    for i in range(n):
        lay = Image.new("RGBA", (x1 - x0, 9), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((0, 0), s, font=f, fill=tuple(col) + (255,))
        img.alpha_composite(lay, (x0, y0 + i * pitch))


def do_39():
    """Fan-site page on the PC: logo, tagline, sidebar labels, diary placeholder text, buttons."""
    img = load("39")
    orig = img.copy()
    # logo (red NINCON + blue DOT COM), tagline plate
    erase(img, (14, 0, 170, 22), lambda r, g, b: ((r > 130) & (g < 110)) | ((b > 170) & (r < 110) & (g > 60))
          | (np.minimum(np.minimum(r, g), b) > 110), dil=2, radius=4)
    base = {"font": "sans-b", "size": 24, "min_size": 10, "stroke": [1, [255, 255, 255]], "outline": [1, [110, 110, 120]],
            "aa": True}
    letter(img, "NINCON", dict(base, fill=[238, 24, 24]), 14, 0, 82, 21)
    letter(img, "DOT COM", dict(base, fill=[24, 112, 255]), 98, 0, 70, 21)
    erase(img, (33, 25, 164, 33), lambda r, g, b: r > 120, dil=1, fill=(6, 6, 6))
    st = {"font": "sans-cond", "size": 8, "min_size": 6, "fill": [235, 235, 235], "aa": True}
    letter(img, "Let's think about Joe x Hayabusa", st, 33, 24, 131, 10)
    # sidebar headers on blue plates
    img.paste((115, 156, 246, 255), (37, 64, 73, 74))
    st = {"font": "sans-b", "size": 9, "min_size": 6, "fill": [255, 255, 255], "aa": True}
    letter(img, "Profile", st, 37, 64, 36, 10)
    img.paste((115, 156, 246, 255), (37, 174, 77, 185))
    letter(img, "Feb 2008", st, 37, 174, 40, 11)
    # profile bullets (lines at y 142-148, 149-155, ...)
    erase_rows(img, (24, 141, 92, 170), lambda r, g, b: r < 232 and abs(r - b) < 40 and r > 60)
    gray = [128, 128, 128]
    st = {"font": "sans-cond", "size": 8, "min_size": 6, "fill": gray, "aa": True}
    for y, t in ((141, "Pyokotasu"), (148, "Born on the 1st"), (155, "Type A"), (162, "Joe x Hayabusa (^Y^)b")):
        letter(img, t, st, 26, y, 64, 8, align="l")
    # weekday row (cut off by the bottom edge)
    erase_rows(img, (18, 187, 90, 192), lambda r, g, b: r < 232 and abs(r - b) < 40)
    for cx, ch in zip((21, 32, 43, 54, 64, 75, 85), "SMTWTFS"):
        tiny_text(img, ch, (140, 140, 140), cx - 1, 187)
    # diary titles, body, links, buttons
    pink = (255, 150, 180)
    erase_rows(img, (96, 66, 128, 74), lambda r, g, b: r - g > 20)
    tiny_text(img, "TODAYS DIARY", pink, 98, 67)
    erase_rows(img, (96, 173, 128, 181), lambda r, g, b: r - g > 20)
    tiny_text(img, "TODAYS DIARY", pink, 98, 175)
    body_ink = lambda r, g, b: (r > 150) & (r < 238) & (abs(r - b) < 45)  # noqa: E731
    for box in ((94, 77, 244, 133), (94, 183, 244, 192)):
        erase_rows(img, box, lambda r, g, b: 150 < r < 238 and abs(r - b) < 45)
    fill_lines(img, "The diary text goes here.", (94, 0, 244, 0), 78, 8, 6, (196, 196, 186))
    fill_lines(img, "The diary text goes here.", (94, 0, 244, 0), 126, 8, 1, (196, 196, 186))
    fill_lines(img, "The diary text goes here.", (94, 0, 244, 0), 184, 8, 1, (196, 196, 186))
    img.paste(orig.crop((176, 117, 192, 132)), (176, 117))   # mouse pointer sits on top of the text
    erase_rows(img, (96, 140, 160, 148), lambda r, g, b: r - g > 15)
    tiny_text(img, "LATEST POST!", pink, 98, 141)
    erase_rows(img, (112, 156, 128, 162), lambda r, g, b: r < 200)
    tiny_text(img, "CLAP", (90, 90, 100), 113, 157)
    erase_rows(img, (204, 155, 220, 161), lambda r, g, b: r < 225)
    tiny_text(img, "BY:", (110, 110, 120), 205, 156)
    save(img, "39")


def erase_poly(img, poly, pred, dil=1, radius=3):
    """Inpaint ink (pred true) inside polygon `poly` only."""
    a = np.array(img.convert("RGBA"))
    pm = np.zeros(a.shape[:2], np.uint8)
    cv2.fillPoly(pm, [np.int32(poly)], 255)
    ink = pred(a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)) & (pm > 0)
    ink = grow(ink, dil) & (pm > 0)
    rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3]), ink.astype(np.uint8) * 255, radius, cv2.INPAINT_TELEA)
    a[..., :3] = rgb
    img.paste(Image.fromarray(a), (0, 0))


def slant_line(img, text, p0, p1, h, style, pred):
    """Replace one slanted Japanese line: erase its swath (p0->p1, h px tall), letter English along the same
    baseline slope (vertical shear warp), fitted to the swath."""
    (x0, y0), (x1, y1) = p0, p1
    L = float(np.hypot(x1 - x0, y1 - y0))
    erase_poly(img, [(x0, y0 - 6), (x1, y1 - 6), (x1, y1 + h), (x0, y0 + h)], pred, dil=2)
    lay, size = gfx.text_layer(text, style, int(L), h + 6)
    w, hh = lay.size
    slope = (y1 - y0) / (x1 - x0)
    ex = x0 + w
    ey = y0 + slope * w
    oy = (h - hh) / 2.0
    quad = [(x0, y0 + oy), (ex, ey + oy), (ex, ey + oy + hh), (x0, y0 + oy + hh)]
    sw, sh = lay.size
    src = np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]])
    M = cv2.getPerspectiveTransform(src, np.float32(quad))
    big = np.array(lay).astype(np.float32)
    big[..., :3] *= big[..., 3:4] / 255.0
    warped = cv2.warpPerspective(big, M, img.size, flags=cv2.INTER_LINEAR)
    al = warped[..., 3:4] / 255.0
    base = np.array(img).astype(np.float32)
    rgb = base[..., :3] * (1 - al) + warped[..., :3]
    img.paste(Image.fromarray(np.clip(np.concatenate([rgb, np.full_like(al, 255)], axis=2), 0, 255).astype(np.uint8)), (0, 0))
    return size


def do_32():
    """Chapter-3 tablet: the two readable Japanese lines (the angel script stays)."""
    img = load("32")
    ink = lambda r, g, b: (r < 185) & (b > r)  # noqa: E731
    st = {"font": "sans-cond-b", "size": 10, "min_size": 6, "fill": [44, 72, 120], "aa": True}
    print("32 J1", slant_line(img, "A precious new meeting", (107, 22), (186, 59), 11, st, ink))
    print("32 J2", slant_line(img, "Time to act, finally.", (82, 47), (155, 85), 11, st, ink))
    save(img, "32")


def do_31():
    """Kamome's dossier tablet: only the legible name and 'ability unknown' lines (the rest is angel script)."""
    img = load("31")
    erase(img, (54, 57, 121, 80), lambda r, g, b: (b - r > 40) & (r < 185), dil=1, radius=3)
    st = {"font": "sans-cond-b", "size": 14, "min_size": 7, "fill": [24, 150, 205], "aa": True}
    letter(img, "Kamome Tomozato", st, 0, 0, 70, 14, quad=[(55, 55), (119, 65), (118, 76), (55, 66)])
    st = {"font": "sans-cond", "size": 10, "min_size": 6, "fill": [24, 150, 205], "aa": True}
    letter(img, "Ability unknown", st, 0, 0, 40, 9, quad=[(78, 71), (111, 77), (111, 85), (78, 79)])
    save(img, "31")


def do_36():
    """Himeki's dossier tablet: the name plate (the body lines are mostly angel script)."""
    img = load("36")
    from PIL import ImageDraw
    ImageDraw.Draw(img).polygon([(141, 38), (182, 49), (178, 65), (139, 55)], fill=(232, 238, 248, 255))
    st = {"font": "sans-b", "size": 12, "min_size": 7, "fill": [40, 66, 118], "aa": True}
    letter(img, "Himeki", st, 0, 0, 34, 12, quad=[(143, 43), (178, 52), (177, 63), (142, 54)])
    ink = lambda r, g, b: (r < 150) & (b > r)  # noqa: E731
    st = {"font": "sans-cond-b", "size": 10, "min_size": 6, "fill": [48, 76, 122], "aa": True}
    for text, p0, p1 in (("Suspect", (105, 22), (141, 38)),
                         ("Posing as a reporter at the academy", (77, 42), (196, 110)),
                         ("Infiltrated. She may be a witch,", (54, 69), (172, 130)),
                         ("so use caution when capturing her.", (27, 91), (160, 142))):
        print("36", text, slant_line(img, text, p0, p1, 11, st, ink))
    # tail of the last Japanese line (捕える) that sits below the English line
    erase_poly(img, [(79, 125), (108, 135), (108, 141), (79, 132)], ink, dil=1)
    save(img, "36")


def do_33():
    """Tablet with the blood-red brush word アカイ -> AKAI (same tilt, splatters stay)."""
    img = load("33")
    erase(img, (58, 36, 180, 140), lambda r, g, b: (r > 120) & (g < 100) & (b < 100) & (r - g > 60), dil=2, radius=4)
    st = {"font": "sans-b", "size": 70, "min_size": 20, "fill": [186, 28, 36], "stroke": [2, [186, 28, 36]], "aa": True}
    letter(img, "AKAI", st, 0, 0, 120, 78, quad=[(80, 44), (186, 66), (166, 138), (62, 114)])
    save(img, "33")


def do_50():
    """Karaoke: two white subtitle lines on black below the picture."""
    img = load("50")
    img.paste((0, 0, 0, 255), (0, 156, 256, 192))
    st = {"font": "sans", "size": 14, "min_size": 9, "fill": [255, 255, 255], "aa": True}
    letter(img, "Fire!Fire! Psycho Soldier", st, 14, 157, 200, 17, align="l")
    letter(img, "Fire!Fire! Psycho Soldier", st, 40, 174, 214, 17, align="l")
    save(img, "50")


def do_55():
    """Tabloid TV: headline over the idol picture."""
    img = load("55")
    erase(img, (22, 18, 124, 58), lambda r, g, b: (r > 190) & (g > 175) & (b > 190), dil=2)
    st = {"font": "sans-b", "size": 13, "min_size": 9, "fill": [240, 228, 240], "stroke": [1, [140, 50, 120]], "aa": True}
    letter(img, "Neon Rizumi", st, 26, 20, 96, 17, align="l")
    letter(img, "Lover Revealed?!", st, 26, 38, 96, 19, align="l")
    save(img, "55")


ALL = {"28": do_28, "31": do_31, "32": do_32, "33": do_33, "36": do_36, "39": do_39, "41": do_41, "46": do_46, "50": do_50, "53": do_53, "54": do_54, "55": do_55, "57": do_57}

if __name__ == "__main__":
    for n in (sys.argv[1:] or sorted(ALL)):
        ALL[n]()
        print("drawn", n)
