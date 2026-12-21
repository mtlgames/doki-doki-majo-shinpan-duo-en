"""survival_rank extras the TSV can't express. Run after `python -X utf8 tools/gfx.py draw survival_rank`.

1. Interface_07_01_01_s_c09 (two-line rank title): its two sprites overlap in columns 56..63, and the engine
   only lets us write the top one, so old Japanese pixels of the lower sprite would show through wherever the new
   text is transparent. Those pixels are painted with the outline colour (they sit inside the outline blob).
2. Interface_07_00_01_s (BG screen): the title bar 称号一覧 -> "Title List". The background behind it is
   diagonal soft stripes, so the old lettering is replaced by a row-wise gradient between the clean pixels on
   either side, then the new lettering is drawn.

    python -X utf8 tools/gfx_survival_rank.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
from PIL import Image  # noqa: E402

OUT = ROOT / "gfx/out/survival_rank"
STROKE = (255, 82, 197)


def sources():
    _, files = gfx.rom_files()
    own = {}
    for m in OUT.glob("*.json"):
        man = json.loads(m.read_text(encoding="utf-8"))
        src = gfx.Source(man, files)
        for i, png in enumerate(src.images()):
            own[png] = (src, i)
    return own


def fix_overlap(own):
    png = "Interface_07_01_01_s_c09.png"
    src, i = own[png]
    img = Image.open(OUT / png).convert("RGBA")
    # what the game would show for the new image: re-render through a throwaway import
    px = img.load()
    layers = {}
    W, H, pts = src.layout(i)
    for x, y, layer, row, transp, (off, p) in pts:
        layers.setdefault((x, y), []).append((layer, src.char.get(off, p)))
    n = 0
    for (x, y), ls in layers.items():
        if len(ls) < 2 or x >= img.width or y >= img.height:
            continue
        # overlap pixel: the lower sprite still holds an old Japanese pixel that shows where the new image is transparent
        lower = max(ls)[1]
        if lower != 0 and px[x, y][3] < 128:
            px[x, y] = STROKE + (255,)
            n += 1
    src.snap(i, img).save(OUT / png)
    print(f"{png}: {n} overlap pixels filled")


def title_bar(own):
    png = "Interface_07_00_01_s.png"
    src, i = own[png]
    img = Image.open(OUT / "jp" / png).convert("RGBA")
    px = img.load()
    x0, x1, y0, y1 = 95, 163, 2, 21           # old lettering lives inside this box
    for y in range(y0, y1):
        l, r = px[x0 - 1, y], px[x1, y]
        for x in range(x0, x1):
            t = (x - x0 + 1) / (x1 - x0 + 1)
            px[x, y] = tuple(round(l[k] + (r[k] - l[k]) * t) for k in range(3)) + (255,)
    st = json.loads((ROOT / "gfx/styles.json").read_text(encoding="utf-8"))["srs_bar"]
    layer, _ = gfx.text_layer("Title List", st, x1 - x0, y1 - y0)
    img.alpha_composite(layer, (x0 + (x1 - x0 - layer.width) // 2, y0 + (y1 - y0 - layer.height) // 2))
    src.snap(i, img).save(OUT / png)
    print(f"{png}: title bar redrawn ({layer.width}x{layer.height})")


def center_c09(own):
    """Draw c09 cleanly centered in the 16 px orange pill (y=4..19 inside its 88x32 canvas) with all
    other rows fully transparent so zero remnants of the old 2-line JP text show above/below."""
    png = "Interface_07_01_01_s_c09.png"
    src, i = own[png]
    st = json.loads((ROOT / "gfx/styles.json").read_text(encoding="utf-8"))["srs_cell"]
    img = Image.new("RGBA", (88, 32), (0, 0, 0, 0))
    layer, _ = gfx.text_layer("Miracle Bad Boy", st, 82, 16)
    img.alpha_composite(layer, ((88 - layer.width) // 2, 4 + (16 - layer.height) // 2))
    src.snap(i, img).save(OUT / png)
    print(f"{png}: centered 1-line title ({layer.width}x{layer.height})")


if __name__ == "__main__":
    own = sources()
    center_c09(own)
    title_bar(own)
