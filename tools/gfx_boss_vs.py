"""boss_vs: the 'VS <name>' cut-in labels (_Data/Boss/BattleDirectMsg/BossVs_01_NN_KK_m, texture atlases).

Bosses 00-07 (Maho .. Noel): the label is pink, stored turned 90 deg clockwise (reads top to bottom) in file 01 at
x 71..110; no mask file. Bosses 08-16: the label is white with a lavender outline, horizontal across files 00|01
(a 256 px strip, y 193..223), and file 02 (256x256) is the white silhouette of the cut-in whose label band is the
same text as a solid white blob. Both are redrawn from the jp originals.

    python -X utf8 tools/gfx_boss_vs.py
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

OUT = ROOT / "gfx/out/boss_vs"
NAMES = ["Maho Akai", "Maria Abe", "Renge Oda", "Ayame Mido", "Yuma Mochizuki", "Merry Watabiki", "Eve Seiya",
         "Noel Seiya", "Kureha Haori", "Sophy Hiro", "Kamome Tomozato", "Nami & Nagi Futaba", "Rekka Nagisa",
         "Neon Rizumi", "Himeki Sakura", "Koron Seika", "Marlowe-kun"]
STYLES = json.loads((ROOT / "gfx/styles.json").read_text(encoding="utf-8"))


def load(i, k):
    return Image.open(OUT / "jp" / f"BossVs_01_{i:02d}_{k:02d}_m.png").convert("RGBA")


def main():
    _, files = gfx.rom_files()
    srcs = {}

    def src(i, k):
        name = f"BossVs_01_{i:02d}_{k:02d}_m"
        if i not in srcs:
            srcs[i] = {}
        if k not in srcs[i]:
            man = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
            srcs[i][k] = gfx.Source(man, files)
        return srcs[i][k]

    def save(i, k, img):
        s = src(i, k)
        s.snap(0, img).save(OUT / f"BossVs_01_{i:02d}_{k:02d}_m.png")

    bad = 0
    for i, name in enumerate(NAMES):
        text = "VS " + name
        if i < 8:
            im = load(i, 1)
            im.paste((0, 0, 0, 0), (71, 0, 111, 256))
            layer, size = gfx.text_layer(text, STYLES["boss_vs_side"], 250, 38)
            rot = layer.transpose(Image.ROTATE_270)          # 90 deg clockwise: text top -> right, start -> top
            if rot.height > 254 or rot.width > 38:
                print(f"  boss {i:02d}: {rot.size} too big"); bad += 1
            im.alpha_composite(rot, (107 - rot.width, 1))
            save(i, 1, im)
            print(f"boss {i:02d} {text!r} size {size} -> {rot.size}")
        else:
            a, b, m = load(i, 0), load(i, 1), load(i, 2)
            full = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            full.paste(a, (0, 0)); full.paste(b, (128, 0))
            full.paste((0, 0, 0, 0), (0, 193, 256, 224))
            m.paste((0, 0, 0, 0), (0, 193, 256, 224))
            layer, size = gfx.text_layer(text, STYLES["boss_vs_strip"], 244, 30)
            if layer.width > 244 or layer.height > 30:
                print(f"  boss {i:02d}: {layer.size} too big"); bad += 1
            full.alpha_composite(layer, (6, 193))
            sil = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            sp, lp = sil.load(), layer.load()
            for y in range(layer.height):
                for x in range(layer.width):
                    if lp[x, y][3] >= 128:
                        sp[x, y] = (255, 255, 255, 255)
            m.alpha_composite(sil, (6, 193))
            save(i, 0, full.crop((0, 0, 128, 256)))
            save(i, 1, full.crop((128, 0, 256, 256)))
            save(i, 2, m)
            print(f"boss {i:02d} {text!r} size {size} -> {layer.size}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
