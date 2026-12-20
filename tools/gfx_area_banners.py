"""area_banners / room_banners: erase the Japanese label (inpaint the artwork behind it), draw the English one.
Reads gfx/<group>.tsv (png, rect, English, style); run after `gfx.py export` (and `gfx.py draw` is not needed).
Usage: python -X utf8 tools/gfx_area_banners.py [group]   (group defaults to area_banners)"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402


def text_mask(a, rect):
    """Pixels of the original label: white, lavender stroke and its anti-aliased blends."""
    x, y, w, h = rect
    r, g, b = (a[..., i].astype(int) for i in range(3))
    white = (r > 235) & (g > 235) & (b > 235)
    lav = (b > 245) & (r > 110) & (r < 215) & (g > 90) & (g < 215) & (b - g > 25) & (b - r > 25)
    m = white | lav
    box = np.zeros_like(m)
    box[y:y + h, x:x + w] = True
    return m & box


def run(group="area_banners"):
    styles = json.loads((ROOT / "gfx/styles.json").read_text(encoding="utf-8"))
    rows = [ln.split("\t") for ln in (ROOT / f"gfx/{group}.tsv").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]
    gdir = ROOT / "gfx/out" / group
    bad = 0
    _, files = gfx.rom_files()
    owner = {}
    for mf in gdir.glob("*.json"):
        src = gfx.Source(json.loads(mf.read_text(encoding="utf-8")), files)
        for i, name in enumerate(src.images()):
            owner[name] = (src, i)
    for png, rect, text, style, *extra in rows:
        x, y, w, h = (int(v) for v in rect.split(","))
        # optional 5th column: where the Japanese label is (default: the draw rect, widened)
        er = tuple(int(v) for v in extra[0].split(",")) if extra else (x - 10, y, w + 20, h)
        im = Image.open(gdir / "jp" / png).convert("RGB")
        a = np.array(im)
        m = text_mask(a, er).astype(np.uint8)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        bgr = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
        # sources must be artwork, not the star frame: also treat star-yellow near the label as unknown, then
        # take the filled values only where the label was
        r, g, b = (a[..., k].astype(int) for k in range(3))
        star = ((r > 190) & (g > 120) & (b < 140)).astype(np.uint8)
        near = cv2.dilate(m, np.ones((13, 13), np.uint8))
        wide = cv2.bitwise_or(m, cv2.bitwise_and(star, near))
        filled = cv2.inpaint(bgr, wide, 5, cv2.INPAINT_TELEA)
        # the frame is left-right symmetric: where the label crossed a wing tip, copy the other wing
        mirror = np.zeros_like(m)
        mirror[:, :62] = 1
        mirror[:, 194:] = 1
        mir = bgr[:, ::-1]
        mir_m = m[:, ::-1]
        use = (m > 0) & (mirror > 0) & (mir_m == 0)
        filled = np.where(use[..., None], mir, filled)
        bgr = np.where(m[..., None] > 0, filled, bgr)
        out = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        st = styles[style]
        layer, size = gfx.text_layer(text, st, w, h)
        if layer.width > w or layer.height > h:
            print(f"  {png}: {text!r} {layer.width}x{layer.height} over {w}x{h}")
            bad += 1
        px = x + (w - layer.width) // 2
        py = y + (h - layer.height) // 2 + st.get("dy", 0)
        out.alpha_composite(layer, (px, py))
        src, i = owner[png]
        src.snap(i, out).save(gdir / png)
    print(f"{group}: {len(rows)} rows, {bad} over size")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run(*sys.argv[1:]))
