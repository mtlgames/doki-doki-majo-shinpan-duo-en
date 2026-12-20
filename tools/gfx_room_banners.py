"""room_banners: same job as area_banners (erase the Japanese label, inpaint, draw English from gfx/room_banners.tsv).
Usage: python -X utf8 tools/gfx_room_banners.py   (after `gfx.py export` of the 69 TalkBg_*_s screens)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx_area_banners  # noqa: E402

if __name__ == "__main__":
    sys.exit(gfx_area_banners.run("room_banners"))
