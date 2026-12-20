"""Write a fix TSV that swaps one English form for another in every merged line whose JP has a given term.

    python -X utf8 tools/termfix.py JP OLD NEW --out FILE.tsv   then: python -X utf8 tools/batches.py fix FILE.tsv

For glossary rulings made after lines were merged (e.g. コロムズ Kolmes -> Koronlock). Prints each changed line.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv):
    if len(argv) < 3 or "--out" not in argv:
        print(__doc__)
        return 2
    jp, old, new = argv[:3]
    out = Path(argv[argv.index("--out") + 1])
    rows = []
    for f in sorted((ROOT / "script").rglob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            continue
        for e in data:
            en = e.get("en") or ""
            if jp in e.get("jp", "") and old in en:
                rows.append((e["id"], en.replace(old, new)))
                print(f"{e['id']}: {en.replace(old, new)!r}")
    out.write_text("".join(f"{i}\t{en}\n" for i, en in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} rows -> {out}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
