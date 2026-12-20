"""Export all translatable strings to work/qa/text.tsv and VWF widths to work/qa/widths.tsv for boxes.py.

    python -X utf8 tools/export_boxes.py

Control codes are stripped as drawn ({nl} -> literal \\n, {dash_*} -> ―, {var:XXXX} -> 99,
printf %s -> widest interpolated value for that box group).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import font  # noqa: E402
import ndspy.rom  # noqa: E402
import scriptio  # noqa: E402

CTRL_STRIP = re.compile(r"\{(?:c[1-3]|speed:[0-9A-Fa-f]+)\}")
DASH_RE = re.compile(r"\{dash_[a-z]+\}")
VAR_RE = re.compile(r"\{var:[0-9A-Fa-f]+\}")


def as_drawn(text, box):
    """Strip non-printing control codes and expand variables to their widest drawn form."""
    if not text:
        return ""
    s = CTRL_STRIP.sub("", text)
    s = DASH_RE.sub("―", s)
    s = VAR_RE.sub("９９", s)
    if box == "arm9_save_slot":
        s = s.replace("%s", "９")
    elif box == "arm9_summon_confirm":
        s = s.replace("%s", "WWWWWWWWWW")  # ~80px placeholder for longest member name
    s = s.replace("{nl}", "\\n").replace("\n", "\\n").replace("\t", " ")
    return s


def export(text_out=ROOT / "work/qa/text.tsv", widths_out=ROOT / "work/qa/widths.tsv", lang="en"):
    text_out = Path(text_out)
    widths_out = Path(widths_out)
    text_out.parent.mkdir(parents=True, exist_ok=True)
    widths_out.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for path in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(path.read_text(encoding="utf-8")):
            if e["status"] == "data":
                continue
            box = e["box"]
            jp = as_drawn(e["jp"], box)
            en = as_drawn(e.get(lang, ""), box)
            rows.append(f"{e['id']}\t{box}\t{jp}\t{en}")
    text_out.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")

    # Export exact patched NFTR CWDH widths for boxes.py --widths
    if scriptio.ROM_PATH.is_file():
        rom = ndspy.rom.NintendoDSRom.fromFile(str(scriptio.ROM_PATH))
        nftr = font.patch_nftr(bytes(rom.files[rom.filenames.idOf("_Data/font/font.NFTR")]))
        widths = font.char_widths(nftr)
    else:
        widths = font.char_widths()
    wlines = [f"{ch}\t{px}" for ch, px in sorted(widths.items()) if ch not in ("\n", "\r", "\t")]
    widths_out.write_text("\n".join(wlines) + "\n", encoding="utf-8", newline="\n")
    return len(rows), len(wlines)


def main():
    nrows, nw = export()
    print(f"exported {nrows} rows -> work/qa/text.tsv, {nw} char widths -> work/qa/widths.tsv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
