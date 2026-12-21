"""Build the translated ROM: rom/ -> build/majo_duo_en.nds.

    python -X utf8 build.py
    python -X utf8 build.py --marker
    python -X utf8 build.py --identity
    python -X utf8 build.py --override ID=TEXT --out work/qa/test.nds

Checks the dump against rom.sha1 first.
Modes:
  translate (default): applies VWF font, ARM9 hooks/Autoload[2], and script/*.json target text.
  marker:              like translate, replacing every untranslated line with '[id] marker text'.
  identity:            repacks with no edits (byte-identical to the original dump).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import check_rom  # noqa: E402
import insert  # noqa: E402
import ndsrom  # noqa: E402
import ndspy.rom  # noqa: E402

ORIG = ROOT / "rom" / "Doki Doki Majo Shinpan Duo (Japan).nds"
OUT = ROOT / "build" / "majo_duo_en.nds"


def identity(rom, orig_bytes):
    """Repack with no edits and return the bytes."""
    return ndsrom.save(rom, orig_bytes)


def write_strings_tsv(path):
    """Write build/strings.tsv (id<TAB>hex_id) for all non-data entries for textcover.py and qa_gate.py."""
    rows = []
    idx = 1
    for p in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(p.read_text(encoding="utf-8")):
            if e.get("status") == "data":
                continue
            rows.append(f"{e['id']}\t{idx:06X}\n")
            idx += 1
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(rows), encoding="utf-8", newline="\n")
    return len(rows)


def build(out=None, orig=ORIG, lang="en", mode="translate", overrides=None, writes_log=None, strings_out=None):
    """Rebuild the ROM from orig and write it to out. Returns (new_bytes, stats)."""
    check_rom.check()
    if out is None:
        if mode == "marker":
            out = ROOT / "build" / "majo_duo_marker.nds"
        else:
            out = ROOT / "build" / f"majo_duo_{lang}.nds"
    out = Path(out)
    data = orig.read_bytes()
    rom = ndspy.rom.NintendoDSRom(data)
    stats = {}
    if mode == "identity":
        new = identity(rom, data)
    elif mode in ("translate", "marker"):
        stats = insert.apply_all(
            rom,
            lang=lang,
            marker=(mode == "marker"),
            overrides=overrides,
            apply_engine=True,
        )
        new = ndsrom.save(rom, data)
        if writes_log and stats.get("arm9_writes"):
            Path(writes_log).parent.mkdir(parents=True, exist_ok=True)
            Path(writes_log).write_text("\n".join(stats["arm9_writes"]) + "\n", encoding="utf-8", newline="\n")
    else:
        raise ValueError(f"unknown build mode: {mode!r}")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(new)
    if strings_out and mode == "translate":
        write_strings_tsv(strings_out)
    return new, stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", default="en", help="target language code (default: en)")
    ap.add_argument("--out", help="output .nds path")
    ap.add_argument("--marker", action="store_true", help="build Phase 5 marker ROM")
    ap.add_argument("--identity", action="store_true", help="identity repack with no edits")
    ap.add_argument("--override", action="append", default=[], metavar="ID=TEXT",
                    help="override one string id for torture/box-measuring builds (repeatable)")
    ap.add_argument("--overrides-file", help="JSON dict {id: text} of string overrides")
    ap.add_argument("--writes-log", default=str(ROOT / "build" / "arm9_writes.txt"),
                    help="write ARM9 patch log here (default: build/arm9_writes.txt)")
    ap.add_argument("--strings-out", default=str(ROOT / "build" / "strings.tsv"),
                    help="write textcover strings.tsv here (default: build/strings.tsv)")
    a = ap.parse_args(argv)

    mode = "identity" if a.identity else ("marker" if a.marker else "translate")
    overrides = {}
    if a.overrides_file:
        overrides.update(json.loads(Path(a.overrides_file).read_text(encoding="utf-8")))
    for item in a.override:
        if "=" not in item:
            ap.error(f"--override must be ID=TEXT, got {item!r}")
        k, v = item.split("=", 1)
        overrides[k] = v

    out_path = Path(a.out) if a.out else None
    new, stats = build(
        out=out_path,
        lang=a.lang,
        mode=mode,
        overrides=overrides,
        writes_log=None if mode == "identity" else a.writes_log,
        strings_out=a.strings_out if mode == "translate" and not overrides else None,
    )
    final_out = out_path or (ROOT / "build" / ("majo_duo_marker.nds" if mode == "marker" else f"majo_duo_{a.lang}.nds"))
    sha = hashlib.sha1(new).hexdigest()
    rel = final_out.relative_to(ROOT) if final_out.is_relative_to(ROOT) else final_out
    print(f"built {rel} ({len(new)} bytes, sha1={sha}, mode={mode})")
    if stats:
        print(
            f"  patched: {stats['replaced_entries']} entries "
            f"({stats['scripts_patched']} scripts, {stats['tables_patched']} tables, "
            f"{stats['arm9_strings_relocated']} arm9), nftr={stats['nftr_patched']}, "
            f"autoload2={stats['arm9_info'].get('autoload2_size', 0)}B"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
