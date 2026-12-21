"""Graphics text: export Nitro images to PNG, re-import edited PNGs through the build (docs/re/graphics.md).

    python -X utf8 tools/gfx.py export BASE --out DIR [--pal N] [--nclr PATH] [--name NAME]
    python -X utf8 tools/gfx.py draw GROUP                   gfx/GROUP.tsv + gfx/styles.json -> gfx/out/GROUP/*.png
    python -X utf8 tools/gfx.py check DIR/NAME.json          import into memory, report changed/mismatched pixels
    python -X utf8 tools/gfx.py apply-all [--out-rom ROM]    what the build does (insert.apply_all calls apply_all)
    python -X utf8 tools/gfx.py vwf "Text" --out PNG [--fg R,G,B] [--shadow R,G,B] [--scale N]
                                                             the game's own VWF font (tools/font.py) as RGBA

BASE is a ROM path without extension, e.g. _Data/MainTitle/OBJData/MainTitleObject_01. Found next to it:
  tiles   BASE.NCGR (8x8 tiled) or BASE.NCBR (linear bitmap); palette BASE.NCLR (or --nclr);
  BASE.NCER -> one PNG per cell (OBJ sprites);  BASE.NSCR -> one PNG of the screen (BG);  neither -> the whole
  sheet as one PNG (texture atlas, _m.NCBR + .dat).
export writes DIR/NAME.json (manifest), DIR/jp/<png> (original render, never edit) and DIR/<png> (copy to edit).
Edit the copies as RGB(A): transparent (alpha < 128) = index 0 (OBJ); other colours map to the nearest colour of
that tile's palette row (exact palette colours recommended; `check` counts inexact ones).
Only pixels that differ from jp/<png> are written, each to the topmost sprite/tile covering it. `check` then
re-renders and fails when the result differs from your PNG (a tile shared with another place, a pixel no sprite
covers, a colour not in the row).
The build applies every gfx/out/**/*.json manifest to the original files (start from the ROM, so it's repeatable).
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM_PATH = ROOT / "rom" / "Doki Doki Majo Shinpan Duo (Japan).nds"
OUT = ROOT / "gfx" / "out"

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def sections(d):
    hs, n = struct.unpack_from("<HH", d, 12)
    out, off = {}, hs
    for _ in range(n):
        out[bytes(d[off:off + 4])] = off
        off += struct.unpack_from("<I", d, off + 4)[0]
    return out


class Char:
    """RGCN tile data: tiled (fmt 0) or linear (fmt 1)."""

    def __init__(self, d):
        o = sections(d)[b"RAHC"]
        self.h, self.w, bpp, self.mapping, self.fmt, size, off = struct.unpack_from("<HHIIIII", d, o + 8)
        self.bpp = 8 if bpp == 4 else 4
        self.start = o + 8 + off
        self.size = size
        self.data = bytearray(d[self.start:self.start + size])

    def get(self, off, px):
        """Pixel px of the run starting at byte off (4bpp: 2 px per byte, low nibble first)."""
        if self.bpp == 8:
            return self.data[off + px]
        b = self.data[off + px // 2]
        return (b >> 4) if px & 1 else (b & 15)

    def put(self, off, px, v):
        if self.bpp == 8:
            self.data[off + px] = v
            return
        i = off + px // 2
        b = self.data[i]
        self.data[i] = (b & 0x0F) | (v << 4) if px & 1 else (b & 0xF0) | v

    def addr(self, base, w, x, y, linear):
        """(byte offset, px) of pixel x,y in a w-wide block at base, tiled or linear."""
        if linear:
            return base, y * w + x
        tile = (y // 8) * (w // 8) + x // 8
        return base + tile * (8 * self.bpp), (y % 8) * 8 + x % 8


def palette(d):
    o = sections(d)[b"TTLP"]
    _, _, size, off = struct.unpack_from("<IIII", d, o + 8)
    raw = d[o + 8 + off:o + 8 + off + size]
    cols = []
    for i in range(0, len(raw) - 1, 2):
        c = struct.unpack_from("<H", raw, i)[0]
        cols.append(((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31))
    return cols


def cells(d):
    o = sections(d)[b"KBEC"]
    n, attr, cdo, mapping = struct.unpack_from("<HHII", d, o + 8)
    csize = 16 if attr == 1 else 8
    base = o + 8 + cdo
    oam0 = base + n * csize
    out = []
    for i in range(n):
        noam, _, ooff = struct.unpack_from("<HHI", d, base + i * csize)
        objs = []
        for k in range(noam):
            a0, a1, a2 = struct.unpack_from("<HHH", d, oam0 + ooff + k * 6)
            y = a0 & 0xFF
            y = y - 256 if y >= 128 else y
            x = a1 & 0x1FF
            x = x - 512 if x >= 256 else x
            w, h = SIZES[(a0 >> 14, a1 >> 14)]
            objs.append(dict(x=x, y=y, w=w, h=h, tile=a2 & 0x3FF, pal=a2 >> 12, bpp8=bool(a0 & 0x2000),
                             hf=bool(a1 & 0x1000) and not a0 & 0x100, vf=bool(a1 & 0x2000) and not a0 & 0x100))
        out.append(objs)
    return out, mapping


def screen(d):
    o = sections(d)[b"NRCS"]
    w, h, _, size = struct.unpack_from("<HHII", d, o + 8)
    ents = struct.unpack_from(f"<{size // 2}H", d, o + 20)
    return w, h, ents


class Source:
    """One exported image set: knows how to render each image and map its pixels to (char offset, px)."""

    def __init__(self, man, files):
        self.man = man
        self.char = Char(files(man["char"]))
        self.pal = palette(files(man["nclr"]))
        self.linear = self.char.fmt == 1
        self.mode = man["mode"]
        if self.mode == "cells":
            self.cells, mapping = cells(files(man["cells"]))
            self.shift = 5 + (mapping & 0xF if mapping < 4 else 0)
        elif self.mode == "screen":
            self.sw, self.sh, self.ents = screen(files(man["screen"]))

    def images(self):
        if self.mode == "cells":
            return [f"{self.man['name']}_c{i:02d}.png" for i in range(len(self.cells))]
        return [f"{self.man['name']}.png"]

    def layout(self, idx):
        """(width, height, [(x, y, layer, colour_row_base, transparent0, (off, px))...]) for image idx."""
        pts = []
        if self.mode == "cells":
            objs = self.cells[idx]
            if not objs:
                return 1, 1, []
            minx, miny = min(o["x"] for o in objs), min(o["y"] for o in objs)
            W = max(o["x"] + o["w"] for o in objs) - minx
            H = max(o["y"] + o["h"] for o in objs) - miny
            for layer, o in enumerate(objs):
                bpp = 8 if o["bpp8"] else self.char.bpp
                base = o["tile"] << self.shift
                row = (o["pal"] * 256 if self.man.get("ext_pal") else 0) if bpp == 8 else o["pal"] * 16
                for yy in range(o["h"]):
                    for xx in range(o["w"]):
                        sx = o["w"] - 1 - xx if o["hf"] else xx
                        sy = o["h"] - 1 - yy if o["vf"] else yy
                        pts.append((o["x"] - minx + xx, o["y"] - miny + yy, layer, row, True,
                                    self.char.addr(base, o["w"], sx, sy, self.linear)))
            return W, H, pts
        if self.mode == "screen":
            tw = self.sw // 8
            tb = 8 * self.char.bpp
            for i, e in enumerate(self.ents):
                tx, ty = (i % tw) * 8, (i // tw) * 8
                t, hf, vf, pal = e & 0x3FF, e & 0x400, e & 0x800, e >> 12
                row = 0 if self.char.bpp == 8 else pal * 16
                for yy in range(8):
                    for xx in range(8):
                        sx = 7 - xx if hf else xx
                        sy = 7 - yy if vf else yy
                        pts.append((tx + xx, ty + yy, 0, row, False, (t * tb, sy * 8 + sx)))
            return self.sw, self.sh, pts
        W, H = self.char.w * 8, self.char.h * 8
        row = self.man.get("pal", 0) * 16 if self.char.bpp == 4 else 0
        for y in range(H):
            for x in range(W):
                pts.append((x, y, 0, row, self.man.get("transparent", True), self.char.addr(0, W, x, y, self.linear)))
        return W, H, pts

    def render(self, idx):
        from PIL import Image
        W, H, pts = self.layout(idx)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        px = img.load()
        top = {}
        for x, y, layer, row, transp, (off, p) in pts:
            if off + (p if self.char.bpp == 8 else p // 2) >= len(self.char.data):
                continue
            v = self.char.get(off, p)
            if v == 0 and transp:
                continue
            if (x, y) in top and top[(x, y)] <= layer:
                continue
            top[(x, y)] = layer
            c = self.pal[(row + v) % len(self.pal)]
            px[x, y] = c + (255,)
        return img

    def import_image(self, idx, img):
        """Write the pixels of img that differ from the original render. Returns (changed, inexact, conflicts)."""
        orig = self.render(idx).load()
        img = img.convert("RGBA")
        new = img.load()
        W, H, pts = self.layout(idx)
        topmost = {}
        all_at = {}
        for x, y, layer, row, transp, addr in pts:
            all_at.setdefault((x, y), []).append((layer, transp, addr))
            if (x, y) not in topmost or layer < topmost[(x, y)][0]:
                topmost[(x, y)] = (layer, row, transp, addr)
        writes, inexact, uncovered = {}, 0, 0
        for y in range(min(H, img.height)):
            for x in range(min(W, img.width)):
                a, b = orig[x, y], new[x, y]
                if a == b or (a[3] < 128 and b[3] < 128):
                    continue
                if (x, y) not in topmost:
                    uncovered += 1
                    continue
                _, row, transp, addr = topmost[(x, y)]
                n = 256 if self.char.bpp == 8 else 16
                if b[3] < 128:
                    for _, ltransp, laddr in all_at[(x, y)]:
                        if ltransp and laddr not in writes:
                            writes[laddr] = 0
                    continue
                else:
                    cands = range(1 if transp else 0, n)
                    v = min(cands, key=lambda i: sum((p - q) ** 2 for p, q in zip(self.pal[(row + i) % len(self.pal)], b[:3])))
                    inexact += self.pal[(row + v) % len(self.pal)] != b[:3]
                if writes.get(addr, v) != v:
                    uncovered += 1
                writes[addr] = v
        for (off, p), v in writes.items():
            self.char.put(off, p, v)
        return len(writes), inexact, uncovered


    def snap(self, idx, img):
        """img with every pixel that differs from the original render snapped to a colour that pixel can show."""
        orig = self.render(idx).load()
        img = img.convert("RGBA")
        px = img.load()
        W, H, pts = self.layout(idx)
        topmost = {}
        for x, y, layer, row, transp, _ in pts:
            if (x, y) not in topmost or layer < topmost[(x, y)][0]:
                topmost[(x, y)] = (layer, row, transp)
        n = 256 if self.char.bpp == 8 else 16
        for y in range(min(H, img.height)):
            for x in range(min(W, img.width)):
                a, b = orig[x, y], px[x, y]
                if a == b or (x, y) not in topmost:
                    continue
                _, row, transp = topmost[(x, y)]
                if b[3] < 128 and transp:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                v = min(range(1 if transp else 0, n),
                        key=lambda i: sum((p - q) ** 2 for p, q in zip(self.pal[(row + i) % len(self.pal)], b[:3])))
                px[x, y] = self.pal[(row + v) % len(self.pal)] + (255,)
        return img


def font_path(name):
    sys.path.append(str(Path(__file__).resolve().parent))
    from skill import SKILL
    sys.path.append(str(Path(SKILL) / "scripts"))
    import typeset
    p = ROOT / "fonts" / typeset.FONTS.get(name, name)
    if not p.exists():
        sys.exit(f"font {name!r}: {p} missing (fonts/ holds the licensed fonts, docs/fonts.md)")
    return str(p)


def text_layer(text, st, w, h):
    """English label as RGBA, fitted into w x h. Style keys: font, size (max; shrinks to fit), min_size, fill,
    stroke [width, rgb], outline [width, rgb] (second, outer stroke), shadow [dx, dy, rgb], xscale, aa (bool),
    spacing (line gap px), tracking (px between letters)."""
    from PIL import Image, ImageDraw, ImageFont
    lines = text.split("{nl}")
    s1 = st.get("stroke", [0, None])
    s2 = st.get("outline", [0, None])
    sw = s1[0] + s2[0]
    sh = st.get("shadow")
    size = st.get("size", h)
    while True:
        f = ImageFont.truetype(font_path(st.get("font", "sans-b")), size)
        tr = st.get("tracking", 0)
        widths = [f.getlength(ln) + tr * max(len(ln) - 1, 0) for ln in lines]
        asc, desc = f.getmetrics()
        lh = asc + desc + st.get("spacing", 0)
        W = int(max(widths) + 2 * sw + 4)
        H = int(lh * len(lines) - st.get("spacing", 0) + 2 * sw + 4)
        tw = int(W * st.get("xscale", 1.0))
        if (tw <= w and H <= h) or size <= st.get("min_size", 6):
            break
        size -= 1
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    passes = []
    if s2[0]:
        passes.append((tuple(s2[1]), sw, tuple(s2[1])))
    if s1[0]:
        passes.append((tuple(s1[1]), s1[0], tuple(s1[1])))
    passes.append((tuple(st.get("fill", [255, 255, 255])), 0, None))
    for fill, width, sfill in passes:
        d = ImageDraw.Draw(layer)
        if not st.get("aa", False):
            d.fontmode = "1"
        for i, ln in enumerate(lines):
            x0 = (max(widths) - widths[i]) / 2 + sw + 2
            y0 = i * lh + sw + 2
            if tr:
                for c in ln:
                    d.text((x0, y0), c, font=f, fill=fill, stroke_width=width, stroke_fill=sfill)
                    x0 += f.getlength(c) + tr
            else:
                d.text((x0, y0), ln, font=f, fill=fill, stroke_width=width, stroke_fill=sfill)
    bbox = layer.getbbox()
    if bbox:
        layer = layer.crop(bbox)
    if st.get("xscale", 1.0) != 1.0:
        layer = layer.resize((max(1, round(layer.width * st["xscale"])), layer.height),
                             Image.LANCZOS if st.get("aa") else Image.NEAREST)
    if sh:
        out = Image.new("RGBA", (layer.width + abs(sh[0]), layer.height + abs(sh[1])), (0, 0, 0, 0))
        shadow = Image.new("RGBA", layer.size, tuple(sh[2]) + (255,))
        out.paste(shadow, (max(sh[0], 0), max(sh[1], 0)), layer)
        out.alpha_composite(layer, (max(-sh[0], 0), max(-sh[1], 0)))
        layer = out
    return layer, size


def draw(group):
    """gfx/<group>.tsv rows: png, rect x,y,w,h, English ({nl} = new line), style (gfx/styles.json name, or
    mask:<png>:r,g,b = silhouette of that drawn png's rect in one colour). Starts each png from jp/<png>."""
    from PIL import Image
    gdir = OUT / group
    styles = json.loads((ROOT / "gfx/styles.json").read_text(encoding="utf-8"))
    owner = {}
    _, files = rom_files()
    for m in gdir.glob("*.json"):
        man = json.loads(m.read_text(encoding="utf-8"))
        src = Source(man, files)
        for i, png in enumerate(src.images()):
            owner[png] = (src, i)
    rows = [ln.split("\t") for ln in (ROOT / f"gfx/{group}.tsv").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]
    imgs = {}
    problems = 0
    for r in rows:
        if len(r) < 4:
            sys.exit(f"gfx/{group}.tsv: row needs png, rect, text, style: {r}")
        png, rect, text, style = r[:4]
        if png not in owner:
            sys.exit(f"{png}: not in any manifest under {gdir}")
        img = imgs.setdefault(png, Image.open(gdir / "jp" / png).convert("RGBA"))
        x, y, w, h = (int(v) for v in rect.split(","))
        if style.startswith("mask:"):
            _, srcpng, col = style.split(":")
            src_img = imgs[srcpng]
            col = rgb(col)
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    a = src_img.getpixel((xx, yy))
                    img.putpixel((xx, yy), col + (255,) if a[3] >= 128 else (0, 0, 0, 0))
            continue
        st = styles[style]
        clear = st.get("clear", "transparent")
        if clear == "transparent":
            img.paste((0, 0, 0, 0), (x, y, x + w, y + h))
        elif isinstance(clear, list):
            img.paste(tuple(clear) + (255,), (x, y, x + w, y + h))
        layer, size = text_layer(text, st, w, h)
        if layer.width > w or layer.height > h:
            print(f"  {png} {rect}: {text!r} is {layer.width}x{layer.height} at size {size}, over {w}x{h}")
            problems += 1
        al, va = st.get("align", "c"), st.get("valign", "m")
        px = x + {"l": 0, "c": (w - layer.width) // 2, "r": w - layer.width}[al]
        py = y + {"t": 0, "m": (h - layer.height) // 2, "b": h - layer.height}[va] + st.get("dy", 0)
        img.alpha_composite(layer, (max(px, 0), max(py, 0)))
    for png, img in imgs.items():
        src, i = owner[png]
        src.snap(i, img).save(gdir / png)
    print(f"gfx/{group}.tsv: {len(rows)} rows, {len(imgs)} images -> {gdir}" + (f", {problems} over size" if problems else ""))
    return 1 if problems else 0


def rom_files():
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM_PATH))
    return rom, (lambda p: bytes(rom.getFileByName(p)))


def find(base, rom):
    names = set()
    for ext in ("NCGR", "NCBR", "NCLR", "NCER", "NSCR"):
        try:
            rom.getFileByName(f"{base}.{ext}")
            names.add(ext)
        except Exception:
            pass
    return names


def export(base, out, pal=None, nclr=None, name=None):
    from PIL import Image  # noqa: F401
    rom, files = rom_files()
    have = find(base, rom)
    char = f"{base}.NCGR" if "NCGR" in have else f"{base}.NCBR"
    if not have & {"NCGR", "NCBR"}:
        sys.exit(f"{base}: no NCGR/NCBR")
    man = {"name": name or Path(base).name, "char": char,
           "nclr": nclr or f"{base}.NCLR",
           "mode": "cells" if "NCER" in have else "screen" if "NSCR" in have else "sheet"}
    if man["mode"] == "cells":
        man["cells"] = f"{base}.NCER"
    if man["mode"] == "screen":
        man["screen"] = f"{base}.NSCR"
    if pal is not None:
        man["pal"] = pal
    src = Source(man, files)
    out = Path(out)
    (out / "jp").mkdir(parents=True, exist_ok=True)
    for i, png in enumerate(src.images()):
        img = src.render(i)
        img.save(out / "jp" / png)
        if not (out / png).exists():
            img.save(out / png)
    (out / f"{man['name']}.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(f"{out / (man['name'] + '.json')}: {man['mode']}, {len(src.images())} image(s), "
          f"{src.char.bpp}bpp {'linear' if src.linear else 'tiled'}")


# Explicitly accounted cells inside multi-cell manifests that contain no Japanese text (icons, frames,
# digits, portraits, animation frames) and are intentionally left untouched in English.
INTENTIONALLY_UNTOUCHED = {
    ("adv_hud", "Interface_00_02_m"): (
        {21, 22, 23, 25, 26, 27, 28, 29, 30},
        "Options slider bars, checkboxes, arrows, audio icons (no JP text)",
    ),
    ("adv_hud", "Interface_00_03_m"): (
        set(range(0, 17)),
        "Reverse Panda / Usamaru sprites and counter frames (no JP text)",
    ),
    ("boss_sub", "Interface_04_00_s"): (
        set(range(0, 24)) | set(range(33, 45)),
        "Boss sub-screen portraits, HP gauges, arrows (cells 24..32 hold the 9 character name plates)",
    ),
    **{
        ("boss_vs", f"BossVs_01_{i:02d}_00_m"): (
            {0},
            f"Boss {i:02d} left-half portrait texture (JP 'VS' label is in BossVs_01_{i:02d}_01_m)",
        )
        for i in range(8)
    },
    ("modes", "Interface_05_00_s"): (
        set(range(0, 4)) | set(range(8, 71)),
        "Game Over animation frames and non-text sprites (cells 4..7 hold giggle SFX, 71..73 hold comic SFX)",
    ),
    ("modes", "Interface_09_02_00_s"): ({1}, "Extra Mode decorative frame (no JP text)"),
    ("modes", "Interface_10_01_01_s"): ({1}, "Doki-Doki Checker decorative frame (no JP text)"),
    ("modes", "Interface_10_02_m"): (
        set(range(0, 12)),
        "Witch Check non-text cursor/button icons (cells 12..17 hold Yes/No)",
    ),
    ("modes", "Interface_11_01_s"): (
        set(range(1, 13)) | {15, 16},
        "Dictionary screen arrows/scrollbars/icons (cells 0, 13, 14 hold JP headers/tabs)",
    ),
    ("survival_rank", "Interface_07_01_00_s"): (
        set(range(0, 15)) | {16, 17} | set(range(19, 37)),
        "Survival Rank digits 0..9, icons, frames (cells 15, 18 hold JP labels)",
    ),
    ("survival_rank", "Interface_07_01_01_s"): ({0}, "Blank/locked placeholder title bar (no JP text)"),
    ("title_menu", "MainTitleObject_01"): (
        {16, 17, 18},
        "Main title cursor/star sprites (cells 0..15 hold the 8 menu labels x normal/glow)",
    ),
    ("ui_misc", "Interface_02_00_s"): (
        set(range(0, 24)),
        "Search screen character portraits/icons (cells 24..32 hold the 9 character name plates)",
    ),
}


def expected_outputs(gfx_dir=None):
    """Return {group: set(png_filenames)} of every redrawn image required by gfx/*.tsv and tools/gfx_*.py."""
    groot = Path(gfx_dir) if gfx_dir is not None else ROOT / "gfx"
    sys.path.insert(0, str(ROOT / "tools"))
    import gfx_boss_sub
    import gfx_boss_sub_skills
    import gfx_boss_vs
    import gfx_dayinfo
    import gfx_event_cgs
    import gfx_extra_cards
    import gfx_prologue

    exp = {}
    for tsv in sorted(groot.glob("*.tsv")):
        rows = [ln.split("\t") for ln in tsv.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#")]
        exp.setdefault(tsv.stem, set()).update(r[0] for r in rows)

    gen = {
        "adv_hud": {f"{gfx_dayinfo.NAME}.png"},
        "boss_sub": {f"Interface_{fid}_s_c{c:02d}.png" for fid in gfx_boss_sub.HINTS for c in (0, 1)},
        "boss_sub_skills": {f"Interface_04_03_{i:02d}_s_c00.png" for i in gfx_boss_sub_skills.SKILLS},
        "boss_vs": (
            {f"BossVs_01_{i:02d}_01_m.png" for i in range(8)}
            | {f"BossVs_01_{i:02d}_{k:02d}_m.png" for i in range(8, len(gfx_boss_vs.NAMES)) for k in (0, 1, 2)}
        ),
        "event_cgs": {f"TalkBg_01_{n}_m_c00.png" for n in gfx_event_cgs.ALL},
        "extra_cards": {f"Interface_09_02_{i:02d}_s_c00.png" for i in gfx_extra_cards.CARDS},
        "prologue": {f"TalkChara_97_{n:02d}_c00.png" for n in gfx_prologue.SLIDES},
        "staff_cards": {"StaffImage_15.png", "TalkChara_99_01_c00.png", "TalkChara_99_26_c00.png"},
        "survival_rank": {"Interface_07_00_01_s.png", "Interface_07_01_01_s_c09.png"},
    }
    for group, pngs in gen.items():
        exp.setdefault(group, set()).update(pngs)
    return exp


def apply_manifest(path, files, report=True, required=None, untouched=None):
    """Returns (char path, new file bytes or None if unchanged, problems).

    When `required` is given (set of PNG filenames owned by this manifest that must be redrawn),
    missing required PNGs or required PNGs that make 0 pixel changes are reported as problems.
    When `untouched` is also given (set of cell indices intentionally left unedited), any cell
    neither in `required` nor in `untouched` is reported as an unaccounted cell.
    """
    from PIL import Image
    path = Path(path)
    man = json.loads(path.read_text(encoding="utf-8"))
    src = Source(man, files)
    imgs = src.images()
    req = set(required) if required is not None else set()
    unt = set(untouched) if untouched is not None else None
    problems = []
    unknown_req = sorted(req - set(imgs))
    for png in unknown_req:
        problems.append(f"{png}: required image is not in manifest {path.name}")
    orig_src = None
    total = 0
    for i, png in enumerate(imgs):
        p = path.parent / png
        if png in req:
            if not p.exists():
                problems.append(f"{png}: required redrawn image is missing")
                continue
        else:
            if unt is not None and i not in unt:
                problems.append(f"{png}: cell {i} is neither required nor listed in INTENTIONALLY_UNTOUCHED")
            if not p.exists():
                continue
        img = Image.open(p)
        changed, inexact, bad = src.import_image(i, img)
        total += changed
        if png in req and changed == 0:
            # Shared-tile pairs (e.g., normal+glow or color+mask cells) may have 0 new writes after
            # their sibling cell ran; verify the cell actually differs from the original ROM.
            if orig_src is None:
                orig_src = Source(man, files)
            if src.render(i).tobytes() == orig_src.render(i).tobytes():
                problems.append(f"{png}: required redrawn image is identical to original ROM")
        if inexact:
            problems.append(f"{png}: {inexact} pixels not an exact palette colour (nearest used)")
        if bad:
            problems.append(f"{png}: {bad} pixels no sprite/tile can show (uncovered or conflicting)")
    # verify: re-render every present image and compare with the PNG (catches shared tiles changing other images)
    for i, png in enumerate(imgs):
        p = path.parent / png
        if not p.exists():
            continue
        want = Image.open(p).convert("RGBA").load()
        got = src.render(i).load()
        W, H, _ = src.layout(i)
        diff = sum(1 for y in range(H) for x in range(W)
                   if (want[x, y][3] >= 128 or got[x, y][3] >= 128) and want[x, y] != got[x, y])
        if diff:
            problems.append(f"{png}: {diff} pixels differ after import (shared tile or inexact colour)")
    if report:
        print(f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: {total} pixels written"
              + "".join(f"\n  {p}" for p in problems))
    if not total:
        return man["char"], None, problems
    d = bytearray(files(man["char"]))
    d[src.char.start:src.char.start + src.char.size] = src.char.data
    return man["char"], bytes(d), problems


def apply_all(rom, report=False, strict=True, out_dir=None):
    """Apply every gfx/out/**/*.json manifest to rom (ndspy NintendoDSRom). Manifests on the same file stack.
    When strict=True (default), requires every image named by gfx/*.tsv and tools/gfx_*.py to exist and
    change pixels, accounts for every cell via INTENTIONALLY_UNTOUCHED, and raises ValueError on any problem."""
    base_out = Path(out_dir) if out_dir is not None else OUT
    patched = {}

    def files(p):
        return patched.get(p) or bytes(rom.getFileByName(p))

    exp_by_group = expected_outputs() if strict else {}
    seen_required = {g: set() for g in exp_by_group}
    n = 0
    all_problems = []
    for man in sorted(base_out.rglob("*.json")):
        group = man.parent.name
        man_obj = json.loads(man.read_text(encoding="utf-8"))
        src_imgs = set(Source(man_obj, files).images())
        if strict:
            req = src_imgs & exp_by_group.get(group, set())
            seen_required.setdefault(group, set()).update(req)
            unt_entry = INTENTIONALLY_UNTOUCHED.get((group, man.stem))
            unt = unt_entry[0] if unt_entry else set()
        else:
            req, unt = None, None
        char, data, problems = apply_manifest(man, files, report=report, required=req, untouched=unt)
        if problems:
            label = man.relative_to(ROOT).as_posix() if man.is_relative_to(ROOT) else str(man)
            all_problems.append((label, problems))
        if data is not None:
            patched[char] = data
            n += 1
    if strict:
        for group, req_pngs in sorted(exp_by_group.items()):
            unowned = sorted(req_pngs - seen_required.get(group, set()))
            if unowned:
                all_problems.append((f"gfx/out/{group}", [f"no manifest owns expected output(s): {unowned[:5]}"]))
    if strict and all_problems:
        msg = "; ".join(f"{m}: {p}" for m, p in all_problems[:5])
        raise ValueError(f"{len(all_problems)} graphics manifest(s) failed check: {msg}")
    for p, data in patched.items():
        rom.setFileByName(p, data)
    return n


def vwf(text, out, fg=(255, 255, 255), shadow=None, scale=1):
    sys.path.append(str(ROOT / "tools"))
    import font
    from PIL import Image
    W = sum(font.ASCII_GLYPHS[c][0] for c in text) + (1 if shadow else 0)
    img = Image.new("RGBA", (max(W, 1), font.CELL_H + (1 if shadow else 0)), (0, 0, 0, 0))
    px = img.load()
    x = 0
    for c in text:
        cw, rows = font.ASCII_GLYPHS[c]
        for y, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == "#":
                    if shadow and px[x + i + 1, y + 1][3] == 0:
                        px[x + i + 1, y + 1] = tuple(shadow) + (255,)
                    px[x + i, y] = tuple(fg) + (255,)
        x += cw
    if scale > 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(out)
    print(f"{out}: {img.width}x{img.height}")


def rgb(s):
    return tuple(int(v) for v in s.split(","))


def opt(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "export":
        p = opt(argv, "--pal")
        export(argv[1], opt(argv, "--out"), int(p) if p is not None else None, opt(argv, "--nclr"), opt(argv, "--name"))
        return 0
    if cmd == "check":
        _, files = rom_files()
        exp = expected_outputs()
        bad = 0
        for m in argv[1:]:
            mp = Path(m).resolve()
            group = mp.parent.name
            src_imgs = set(Source(json.loads(mp.read_text(encoding="utf-8")), files).images())
            req = src_imgs & exp.get(group, set())
            unt_entry = INTENTIONALLY_UNTOUCHED.get((group, mp.stem))
            unt = unt_entry[0] if unt_entry else set()
            _, _, problems = apply_manifest(mp, files, required=req, untouched=unt)
            bad += len(problems)
        return 1 if bad else 0
    if cmd == "draw":
        return draw(argv[1])
    if cmd == "apply-all":
        import ndspy.rom
        rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM_PATH))
        print(f"{apply_all(rom, report=True)} files patched")
        return 0
    if cmd == "vwf":
        sh = opt(argv, "--shadow")
        vwf(argv[1], opt(argv, "--out"), rgb(opt(argv, "--fg", "255,255,255")), rgb(sh) if sh else None,
            int(opt(argv, "--scale", "1")))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
