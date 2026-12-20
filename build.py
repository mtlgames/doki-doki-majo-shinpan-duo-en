"""Build the translated ROM: rom/ -> build/majo_duo_en.nds.

    python -X utf8 build.py

Checks the dump against rom.sha1 first. With no edits yet the output is the
input ROM repacked through ndspy and tools/ndsrom.py save(), byte-identical to
the original (the identity build).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import check_rom  # noqa: E402
import ndsrom  # noqa: E402
import ndspy.rom  # noqa: E402

ORIG = ROOT / "rom" / "Doki Doki Majo Shinpan Duo (Japan).nds"
OUT = ROOT / "build" / "majo_duo_en.nds"


def build(out=OUT, orig=ORIG):
    """Rebuild the ROM from orig and write it to out. Returns the new bytes."""
    check_rom.check()
    data = orig.read_bytes()
    rom = ndspy.rom.NintendoDSRom(data)
    new = identity(rom, data)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(new)
    return new


def identity(rom, orig_bytes):
    """Repack with no edits and return the bytes."""
    return ndsrom.save(rom, orig_bytes)


def main():
    new = build()
    print(f"built {OUT.relative_to(ROOT)} ({len(new)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
