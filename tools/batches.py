"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 3500]   work/tl/bNNN.tsv and build/terms_bNNN.txt for untranslated JP
    python -X utf8 tools/batches.py check [bNNN ...] [--overflow-out FILE]   a batch's output; with no batch, all
                                                          shipped English; FILE: only the lines over their box, for
                                                          a fit agent to shorten and `fix` to apply
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS] [--only]   review fixes, id<TAB>English rows
                                                          from any batches: check, then overwrite (--dry: check only);
                                                          --since: skip and list rows whose English changed after that
                                                          pairs file. Each fixed line's D12 copies (same JP, box,
                                                          speaker) still holding its old English get the fix too, and
                                                          copies that already differ are listed; --only: no copies
    python -X utf8 tools/batches.py final [--out work/tl/final]   each batch's shipped English (from script/) as
                                                          bNNN.out.tsv, checked like `check bNNN`; the translators'
                                                          bNNN.out.tsv stay untouched as the review inputs
    python -X utf8 tools/batches.py repeats               D12 repeats whose copies differ (check and lint fail on them;
                                                          a context-bound copy goes in script/repeat_keep.txt "id reason")
    python -X utf8 tools/batches.py lint                  whole script: check, and every JP line has English or a
                                                          script/keep_jp.txt line "id reason" (the one-command check)
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE [--lang2 FIELD]   reviewer pairs file, +-2 context lines;
                                                          --lang2 also lists each entry's FIELD (the existing translation)
    python -X utf8 tools/batches.py chapters [--synopsis docs/synopsis.md] [--out work/qa/story/chapters]
                                                          one story-pass file per chapter, in story order
    python -X utf8 tools/batches.py fit "text" [--box GROUP | --id ID]   width per line against that box's limit;
                                                          --id: that entry's limit and every check, as check runs them
    python -X utf8 tools/batches.py terms                 names and term families in 2+ batches missing from glossary.md
    python -X utf8 tools/batches.py terms-refresh         rewrite build/terms_bNNN.txt of untranslated batches
    python -X utf8 tools/batches.py propagate            copy merged English to identical repeats (same JP, box,
                                                          speaker; split batches only the first copy)

Copied from the skill's assets/batches.py. Fit the ADAPTER section to this game's text format; the rest is shared.
--selftest exercises this game's ADAPTER ({nl}, {var:XXXX}, px max).
Batch TSV: id, speaker, form, limit, JP. Output: work/tl/bNNN.out.tsv, id<TAB>English, every id once, same order
(or bNNN.out.json, one {"id": "English"} object in the same order).
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT  # the real repo (the selftest moves ROOT to a temp dir)
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
STUB = 6  # a multi-line entry's last line shorter than this is an orphaned word
JAPANESE = re.compile(r"[぀-ヿ一-鿿ｦ-ﾟ]")  # kana, kanji, half-width katakana (speaker plates: ｱｸｼﾞ＆ｿﾌｨ)
# full-width letters and digits: visible text the glossary's ASCII ruling turns into English (ＭＡＤＥ　ＩＮ　ＨＥＡＶＥＮ)
FULLWIDTH_TEXT = re.compile(r"[０-９Ａ-Ｚａ-ｚ]")
BLANK = " 　"

# ---- ADAPTER: this game's text format ----
TOKEN = re.compile(r"\{[^}\n]*\}")  # control codes ({nl} {c1} {c2} {c3} {speed:XX} {var:XXXX} {dash_*})
# {nl}: line break. {dash_l}{dash_mid}{dash_r}: segments of a drawn em-dash, which English may use or drop.
# {speed: frees the typewriter-speed argument (the English may also move or drop a speed change).
FREE = {"{nl}", "{dash_l}", "{dash_mid}", "{dash_r}", "{speed:"}
VARIABLE = r"\{var[^}]*\}"  # a number the game draws: "1st" comes out as "1th"
PRINTF = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?[cdiouxXeEfgGs]")  # sprintf'd text: EN keeps JP's conversions in order
# D1: honorifics kept, hyphenated, after a glossary name
HONORIFICS = {"さん": "-san", "くん": "-kun", "君": "-kun", "ちゃん": "-chan", "様": "-sama", "さま": "-sama",
              "先輩": "-senpai", "先生": "-sensei"}
NEWLINE = "{nl}"  # how the script writes a line break inside en
PADS = set()  # codes that draw a blank cell (e.g. "[F4]"): placed freely, and count as blanks in the leading-blank check
WIDTH_UNIT = "px"  # native VWF: pixel widths from tools/font.py (CWDH char_width, hSpace=0)
LISTS = set()  # box groups whose line breaks separate records (place lists, "NAME LVn" rows): EN keeps JP's line count
sys.path.append(str(Path(__file__).resolve().parent))
import boxes_data  # noqa: E402  measured box groups: px, lines, max_bytes
import font  # noqa: E402  VWF advance widths
_WIDTHS = font.char_widths()
# Drawn control tokens verified in ARM9 TagCallback (0x02064BC8..0x02064DF0, docs/re/text.md):
# - {dash_l}/{dash_mid}/{dash_r} each advance X by 12 px (0x02064D50, 0x02064D90, 0x02064DD0)
# - {var:XXXX} prints signed int as full-width digits (12 px/digit at 0x02064C54); reserve 3 digits (36 px)
DASH_TOKEN = re.compile(r"\{dash_(?:l|mid|r)\}")
VAR_TOKEN = re.compile(r"\{var:[0-9A-Fa-f]{4}\}")
VAR_MAX_DIGITS = 3
# ARM9 printf callers: entry_id -> (caller_table_relpath_or_None, fallback_values, sprintf_buf_max_bytes)
# Verified in ARM9: 0x020397C8/0x02039890 (0x24B save-slot buffers), 0x02098364 (ExamenMember, 0x80B), 0x0209846C (FreeBattleMember, 0x80B).
PRINTF_CALLERS = {
    "arm9.bin:0x02112254": (None, ["０"], 35),
    "arm9.bin:0x0211225C": (None, ["０"], 35),
    "arm9.bin:0x0211AB48": ("tables/ExamenMember.json", ["W" * 8], 127),
    "arm9.bin:0x0211AB80": ("tables/FreeBattleMember.json", ["W" * 8], 127),
}
# encoded size of each control token (tbl/jp.tbl, tools/insert.py SCRIPT_CONTROLS)
_TOKEN_BYTES = {"{nl}": 2, "{c1}": 2, "{c2}": 2, "{c3}": 2, "{dash_l}": 2, "{dash_mid}": 2, "{dash_r}": 2}
_TEXT_KINDS = {"item", "caption", "dic", "disp", "member", "title", "arm9"}  # tables: {nl} is 1 byte (0x0A)
# script/*.csv and *.tsv: this game's header name for each field; a file without the id and jp columns
# (a name map, a lookup table) is not script and is skipped.
COLUMNS = {"id": "id", "jp": "jp", "en": "en", "max": "max", "speaker": "speaker", "box": "box", "dup": "dup"}
ENTRIES = "entries"  # script/*.json: a list of entries, or an object holding it under this key ("strings"); an object
# without the key (a width table) is skipped

_KEY = {}  # id(entry) -> (entry, its key): id, or file:id when the id repeats across script files; holding the
# entry keeps its id from being reused by another dict


def docs():
    """(path, doc, entries) per script file (JSON list / {"entries": [...]}, or CSV/TSV with COLUMNS);
    entries hold id, jp, en, and optionally speaker, box, max, dup."""
    loaded = []
    for path in sorted((p for ext in ("json", "csv", "tsv") for p in SCRIPT.rglob(f"*.{ext}")), key=story_order):
        if path.suffix == ".json":
            doc = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(doc, dict) and ENTRIES not in doc:  # a config beside the script (yggdra's windows.json)
                continue
            entries = doc[ENTRIES] if isinstance(doc, dict) else doc
        else:
            with open(path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f, **dialect(path))
                doc = {"fields": reader.fieldnames or [], "rows": list(reader)}
            if COLUMNS["id"] not in doc["fields"] or COLUMNS["jp"] not in doc["fields"]:
                continue
            entries = []
            for row in doc["rows"]:
                e = {k: row[c] for k, c in COLUMNS.items() if c in row and row[c] is not None}
                e.setdefault("en", "")
                if "max" in e:
                    e["max"] = int(e["max"]) if e["max"].strip().isdigit() else 0
                e["_row"] = row  # merge writes the English back here
                entries.append(e)
        loaded.append((path, doc, entries))
    files = Counter(i for _, i in {(p.stem, e["id"]) for p, _, es in loaded for e in es})  # files each id is in
    for path, doc, entries in loaded:
        for e in entries:
            _KEY[id(e)] = (e, f"{path.stem}:{e['id']}" if files[e["id"]] > 1 else e["id"])
    yield from loaded


def story_order(path):
    """Batches follow the story: tables and system text, then each chapter (Logue, scenes, character talk), then
    Witch Checks (Examen) and Trials."""
    rel = path.relative_to(SCRIPT).as_posix() if path.is_relative_to(SCRIPT) else path.name
    folder, stem = (rel.split("/", 1) + [""])[:2] if "/" in rel else ("", rel)
    m = re.search(r"(\d+)", stem)
    n = int(m.group(1)) if m else 0
    rank = {"tables": (0, 0), "": (0, 1), "ScriptCommonData": (0, 2), "Logue": (1, 0), "ScriptSceneData": (1, 1),
            "ScriptCharaData": (1, 2), "Examen": (2, 0), "Trial": (3, 0)}.get(folder, (4, 0))
    return (rank[0], n if rank[0] == 1 else 0, rank[1], n, rel)


def dialect(path):
    """TSV is plain tabs: csv's default quoting ate a quote opening a field (guardian: `"I'm starving!" she laughed`
    lost both quotes) and doubled the rest on write. CSV keeps standard quoting."""
    return dict(delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None) if path.suffix == ".tsv" else dict(delimiter=",")


def write_doc(path, doc):
    if path.suffix == ".json":
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, doc["fields"], lineterminator="\n", **dialect(path))
        w.writeheader()
        w.writerows(doc["rows"])


def needs_english(entry):
    """Only JP holding Japanese is "untranslated": codes and blanks ("[color][var][end]", 40 rows in tybo) or text
    already in English ("THE END") would be re-queued forever and fail lint. Add this game's non-text kinds here.
    Full-width Latin ("Ｓｉｒ，Ｙｅｓ　Ｓｉｒ．") and half-width katakana count as untranslated too."""
    jp = TOKEN.sub("", entry.get("jp") or "")
    return (entry.get("status") != "data" and bool(JAPANESE.search(jp) or FULLWIDTH_TEXT.search(jp))
            and not entry.get("en"))


def group_of(entry):
    """Entries with the same value stay in one batch: fragments of one sentence, split around a drawn number."""
    return entry.get("dup") or entry["id"]


def entry_key(entry):
    """id; id@addr when the extractor records one; file:id when the id repeats across script files."""
    if "addr" in entry:
        return f"{entry['id']}@{entry['addr']}"
    known = _KEY.get(id(entry))
    return known[1] if known and known[0] is entry else entry["id"]


def limit_label(entry):
    return f"{entry['max']}" if entry.get("max") else ""


def raw_lines(en):
    """Lines split at NEWLINE with drawn control codes ({dash_*}, {var:*}) preserved for measurement."""
    return en.replace(NEWLINE, "\n").split("\n")


def lines(en):
    """The English as plain text without control codes, one string per line."""
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def printf_values(entry):
    """Actual runtime %s values for an ARM9 printf caller (plus sprintf buffer cap), or fallback."""
    eid = entry.get("id", "")
    spec = PRINTF_CALLERS.get(eid)
    if spec is None:
        if entry.get("box") == "arm9_save_slot":
            return ["０"], 35
        return ["W" * 8], None
    rel, fallback, buf_cap = spec
    if rel:
        p = SCRIPT / rel
        if p.is_file():
            vals = [e.get("en") or e.get("jp") or "" for e in json.loads(p.read_text(encoding="utf-8"))
                    if e.get("status") != "data"]
            if vals:
                return vals, buf_cap
    return fallback, buf_cap


def is_printf_entry(entry):
    """True only for actual sprintf/printf format callers (in PRINTF_CALLERS or whose original JP has conversions)."""
    return entry.get("id", "") in PRINTF_CALLERS or bool(PRINTF.search(entry.get("jp") or ""))


def _expand_drawn_tokens(line):
    """Replace drawing control tokens with exact-width glyphs (12 px per dash segment, 12 px per var digit),
    then strip non-drawing control codes ({c1..c3}, {speed:XX})."""
    s = DASH_TOKEN.sub("―", line)
    s = VAR_TOKEN.sub("０" * VAR_MAX_DIGITS, s)
    return TOKEN.sub("", s)


def width(line, entry):
    """One line's widest drawn width in pixels (native VWF + drawn dashes + widest numeric vars + widest %s)."""
    s = _expand_drawn_tokens(line)
    if is_printf_entry(entry) and PRINTF.search(s):
        vals, _ = printf_values(entry)
        return max(font.text_width(PRINTF.sub(lambda _, v=v: v, s), _WIDTHS) for v in vals)
    return font.text_width(s, _WIDTHS)


def encoded_bytes(entry, en):
    """Size of the English as the build encodes it (ASCII 1 byte, en.tbl symbols 2, control codes per tbl)."""
    table = entry.get("kind") in _TEXT_KINDS
    n = 0
    for part in re.split(r"(\{[^}\n]*\})", en):
        if TOKEN.fullmatch(part):
            if part == "{nl}" and table:
                n += 1
            elif part.startswith("{speed:"):
                n += 4
            elif part.startswith("{var:"):
                n += 5
            else:
                n += _TOKEN_BYTES.get(part, 2)
        else:
            n += sum(1 if c < "\x80" else 2 for c in part)
    return n


def width_problems(entry, en):
    """Over the box's measured pixel width, line count, or the engine's byte buffer (including formatted %s)."""
    out = []
    rlines = raw_lines(en)
    has_pf = is_printf_entry(entry) and bool(PRINTF.search(en))
    if entry.get("max"):
        worst_w, worst_val = 0, None
        vals, _ = printf_values(entry) if has_pf else ([None], None)
        for line in rlines:
            s = _expand_drawn_tokens(line)
            if has_pf and PRINTF.search(s):
                for v in vals:
                    w = font.text_width(PRINTF.sub(lambda _, v=v: v, s), _WIDTHS)
                    if w > worst_w:
                        worst_w, worst_val = w, v
            else:
                w = font.text_width(s, _WIDTHS)
                if w > worst_w:
                    worst_w, worst_val = w, None
        if worst_w > entry["max"]:
            detail = f" with {worst_val!r}" if worst_val is not None else ""
            out.append(f"over the {entry['max']} px limit ({worst_w} px{detail})")
    box = boxes_data.BOXES.get(entry.get("box"))
    if box:
        if len(rlines) > box["lines"]:
            out.append(f"{len(rlines)} lines, box holds {box['lines']}")
        cap = 125 if entry.get("box") == "script_choice" else box["max_bytes"]
        if (b := encoded_bytes(entry, en)) > cap:
            out.append(f"{b} bytes, engine buffer holds {cap}")
    if has_pf:
        vals, buf_cap = printf_values(entry)
        if buf_cap is not None:
            worst_b, worst_v = 0, None
            for v in vals:
                b = encoded_bytes(entry, PRINTF.sub(lambda _, v=v: v, en))
                if b > worst_b:
                    worst_b, worst_v = b, v
            if worst_b > buf_cap:
                out.append(f"formatted {worst_b} bytes with {worst_v!r}, sprintf buffer holds {buf_cap}")
    return out


def group_problems(rows, entries):
    """A choice opcode's options together: the backlog concat buffer holds 127 bytes (tools/insert.py)."""
    by = {}
    for eid, en in rows:
        e = entries.get(eid)
        if e and e.get("box") == "script_choice" and e.get("dup") and en:
            by.setdefault(e["dup"], []).append((eid, encoded_bytes(e, en)))
    out = []
    for dup, opts in by.items():
        total = sum(b + 2 for _, b in opts) + 2 * (len(opts) - 1)
        if total > 127:
            out.append(f"{opts[0][0]}: choice group {dup} is {total} bytes together, buffer holds 127")
    return out


MUTUAL_BRANCHES = {
    "Script/ScriptCharaData/Chapter07/00/20_3_000.dat": "STAGE 2: CONFRONTATION — MUTUALLY EXCLUSIVE BRANCH A (standard route)",
    "Script/ScriptCharaData/Chapter07/00/20_3_001.dat": "STAGE 2: CONFRONTATION — MUTUALLY EXCLUSIVE BRANCH B (alternate route with Masaru/extra allies)",
    "Script/ScriptCharaData/Chapter07/00/17_3_006.dat": "STAGE 2: MAIN STORY — MUTUALLY EXCLUSIVE VARIANT A",
    "Script/ScriptCharaData/Chapter07/00/17_3_007.dat": "STAGE 2: MAIN STORY — MUTUALLY EXCLUSIVE VARIANT B",
    "Script/ScriptCharaData/Chapter01/00/16_3_035.dat": "STAGE 2: MAIN STORY — VARIANT A",
    "Script/ScriptCharaData/Chapter01/00/16_3_036.dat": "STAGE 2: MAIN STORY — VARIANT B",
    "Script/ScriptCharaData/Chapter01/00/18_3_000.dat": "STAGE 2: MAIN STORY — VARIANT A",
    "Script/ScriptCharaData/Chapter01/00/18_3_020.dat": "STAGE 2: MAIN STORY — VARIANT B",
}


def scene_label(src_file, file_entries):
    """Human-readable progression/branch header for a source script file in story-pass chapters."""
    if src_file in MUTUAL_BRANCHES:
        return f"{MUTUAL_BRANCHES[src_file]} ({src_file})"
    parts = src_file.split("/")
    fn = parts[-1]
    if "/Logue/" in src_file:
        if fn.startswith("00_"):
            return f"STAGE 1: OPENING CUTSCENE ({src_file})"
        if fn.startswith("10_"):
            return f"STAGE 3: CLOSING CUTSCENE, POST-TRIAL ({src_file})"
        return f"LOGUE ({src_file})"
    if "/ScriptCharaData/" in src_file and len(parts) >= 5:
        ch, subdir = parts[2], parts[3]
        if ch == "Chapter08":
            return f"OPTIONAL BONUS SKIT — dir {subdir} ({src_file})"
        if subdir == "00":
            m = re.search(r"_(\d{3})\.dat$", fn)
            num = int(m.group(1)) if m else 0
            if num == 77:
                return f"STAGE 2: OPTIONAL PA/RADIO BROADCAST ({src_file})"
            if 200 <= num < 600:
                return f"STAGE 2: OPTIONAL REVERSE PANDA / HIDDEN HOTSPOT ({src_file})"
            return f"STAGE 2: MAIN STORY — INVESTIGATION & CONFRONTATION ({src_file})"
        if subdir == "99":
            spks = sorted({e.get("speaker", "") for e in file_entries if e.get("speaker")})
            cast = ", ".join(spks[:5]) or "narration"
            return f"STAGE 4: MUTUALLY EXCLUSIVE CHARACTER ENDING BRANCH ({src_file}; cast: {cast})"
        return f"OPTIONAL CHARACTER SUB-EVENT — playable in any order during chapter, dir {subdir} ({src_file})"
    if "/ScriptSceneData/" in src_file and len(parts) >= 5:
        ch, room = parts[2], parts[3]
        if ch == "Chapter08":
            return f"OPTIONAL BONUS SCENE — room {room} ({src_file})"
        return f"OPTIONAL EXPLORATION — room examine / touch scene, any order, room {room} ({src_file})"
    return src_file


def _split_at_boundary(name, entries, limit, key_fn):
    """Split entries into parts of ~limit entries, only cutting where key_fn(e) changes."""
    if len(entries) <= limit:
        return [(name, entries)]
    parts, chunk, k = [], [], 1
    for i, e in enumerate(entries):
        chunk.append(e)
        end = i + 1 == len(entries) or key_fn(entries[i + 1]) != key_fn(e)
        if len(chunk) >= limit and end:
            parts.append((f"{name} part {k:02d}", chunk))
            chunk, k = [], k + 1
    if chunk:
        parts.append((f"{name} part {k:02d}", chunk))
    return parts


def story(synopsis):
    """[(part_name, [entries in progression order])]: reads `## heading` and `scripts:` from synopsis.
    For story chapters (Chapters 0-7, having Logue), orders Opening (Logue/00_*) -> Main Story (CharaData/00/*)
    -> Closing (Logue/10_*) -> Chapter 7 Mutually Exclusive Endings (CharaData/99/*) into ONE continuous main_story
    file per chapter, followed by Optional Character Sub-Events (CharaData/01..52/*) and Optional Exploration
    (ScriptSceneData/*) split at room boundaries."""
    out = []
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and line.lower().startswith("scripts:"):
            for g in line.split(":", 1)[1].split():
                for path in sorted(SCRIPT.glob(g)):
                    doc = json.loads(path.read_text(encoding="utf-8"))
                    out[-1][1].extend(doc[ENTRIES] if isinstance(doc, dict) else doc)
    parts = []
    for name, entries in out:
        has_logue = any("/Logue/" in e["id"] for e in entries)
        if has_logue:
            opening, main00, closing, endings99, opt_chara, explore, other = [], [], [], [], [], [], []
            for e in entries:
                f = e["id"].split(":")[0]
                p = f.split("/")
                if "/Logue/" in f:
                    (closing if p[-1].startswith("10_") else opening).append(e)
                elif "/ScriptCharaData/" in f and len(p) >= 5:
                    if p[3] == "00":
                        main00.append(e)
                    elif p[3] == "99":
                        endings99.append(e)
                    else:
                        opt_chara.append(e)
                elif "/ScriptSceneData/" in f:
                    explore.append(e)
                else:
                    other.append(e)
            # Keep every chapter's complete main arc (Opening -> Investigation -> Confrontation -> Closing
            # -> Ch7 Endings) in one continuous file with zero splits.
            main_arc = opening + main00 + closing + endings99 + other
            parts.append((f"{name} - main story", main_arc))
            if opt_chara:
                parts.append((f"{name} - optional events", opt_chara))
            if explore:
                parts.extend(_split_at_boundary(
                    f"{name} - exploration", explore, EXPLORE_PART,
                    lambda e: "/".join(e["id"].split(":")[0].split("/")[:4]),
                ))
        else:
            parts.extend(_split_at_boundary(name, entries, STORY_PART, lambda e: e["id"].split(":")[0]))
    return parts


STORY_PART = 1500
EXPLORE_PART = 2000


TABLES = ["tbl/en.tbl"]  # the project's .tbl files (HEX=glyph lines), relative to the repo: their glyphs count as encodable
_glyphs = None


def encodable(char):
    """ASCII, or a glyph in TABLES (a heart, "‼"); replace for an encoding a .tbl doesn't describe."""
    global _glyphs
    if _glyphs is None:
        _glyphs = {line.split("=", 1)[1] for t in TABLES for line in (REPO / t).read_text(encoding="utf-8").splitlines()
                   if "=" in line and not line.startswith("#")}
    return " " <= char <= "~" or char in _glyphs
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング, くも isn't in ぼくも.
    Nicknames ending in ちゃん (e.g. アクちゃん) still match before hiragana particles (に, が, の, は, と...)."""
    jp = jp.replace(" / ", "")
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        left_ok = a == 0 or kind(jp[a - 1]) != kind(term[0])
        right_ok = (b == len(jp) or kind(jp[b]) != kind(term[-1])
                    or (term == "アクちゃん" and jp[b] in "がのにをはともへでだよねっ"))
        if left_ok and right_ok:
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables. The
    "## Phrasing (from play)" table (| Avoid | Prefer | why | from |, humanqa.py rule) gives ([], [prefer], avoid):
    no JP form, so its Avoid applies to every line."""
    rows = []
    if not GLOSSARY.exists():
        return rows
    phrasing = False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            phrasing = line.strip() == "## Phrasing (from play)"
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if phrasing:
            if line.startswith("|") and cells[0] not in ("Avoid", "") and not set(cells[0]) <= set("-: "):
                rows.append(([], [cells[1]] if len(cells) > 1 and cells[1] else [],
                             [x.strip() for x in cells[0].split("/") if x.strip()]))
            continue
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            # commas too: "Bran, Plann" read as one form never matched, so the Avoid check passed silently
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    return rows


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"] if TOKEN.sub("", jp).strip(BLANK) else []  # blank padding stays blank
    out = []
    plain = TOKEN.sub("", en)
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n" and not JAPANESE.match(c)}):
        out.append(f"unencodable characters {bad}")
    padded = [TOKEN.sub(lambda m: " " if m[0] in PADS else m[0], t) for t in (jp, en)]
    # PADS count only as leading: a centring pad code; trailing pads of a fixed-width field are the build's job
    for side, cut, (j, e) in (("leading", str.lstrip, padded), ("trailing", str.rstrip, (jp, en))):
        if cut(j, BLANK) != j and cut(e, BLANK) == e:  # a pad the layout needs was lost; an added one centres
            out.append(f"{side} blank differs from the JP")
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en:
        out.append("escape sequence or tab in the English")
    # beet: descs padded with spaces to a measured wrap of 36 split words in a box that wraps at 38
    if re.search(r" {3,}", plain.strip(BLANK)) and not re.search(f"[{BLANK}]{{2,}}", jp):
        out.append("run of spaces inside the English (padding to force a wrap? use the line-break code)")
    want = Counter(t.lower() for t in TOKEN.findall(jp) if not free(t))  # [color 0f] == [color 0F]
    have = Counter(t.lower() for t in TOKEN.findall(en) if not free(t))
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    # only where the JP has conversions: elsewhere an English "100%" is plain text (guardian, printed by shot)
    if (fmt := [c[-1] for c in PRINTF.findall(jp)]) and fmt != [c[-1] for c in PRINTF.findall(en)]:
        out.append(f"printf conversions differ: JP {fmt} EN {[c[-1] for c in PRINTF.findall(en)]}")
    if re.search(VARIABLE + r"(st|nd|rd|th)\b", en):
        out.append('ordinal suffix after a variable (write "No. [var]")')
    jp_plain = TOKEN.sub("", jp)
    en_terms = " ".join(TOKEN.sub(lambda m: " " if free(m[0]) else m[0], en).replace(NEWLINE, " ").split()).lower()
    for jps, ens, avoid in terms:
        hit = any(has_term(jp_plain, j) for j in jps)
        if hit and not any(" ".join(e.split()).lower() in en_terms for e in ens):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        # only where the JP names the term: "Gang" the English word is no misspelt Gangr (gloria-union-en)
        if not jps:  # a Phrasing rule from play: any case, phrases that start or end in punctuation too
            out += [f"phrasing Avoid: {a}" + (f" (prefer {ens[0]})" if ens else "") for a in avoid
                    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", en, re.I)]
            continue
        out += [f"glossary Avoid: {a}" for a in avoid if (hit or not any(jps)) and re.search(rf"\b{re.escape(a)}\b", en)]
    # only right after a glossary name: お疲れさん, みなさん, 許さん are no honorifics (52 false hits on guardian);
    # a glossary row for name + honorific (a title: 海賊王様 | Pirate King) rules that pair itself
    names = [j for jps, _, _ in terms for j in jps]
    for jp_form, en_form in HONORIFICS.items():
        if any(n + jp_form in jp_plain and n + jp_form not in names for n in names) and en_form.lower() not in en.lower():
            out.append(f"honorific {jp_form} needs {en_form}")
    if entry.get("box") in LISTS and len(lines(en)) != len(lines(jp)):  # a reflow joined records: blank rows in game
        out.append(f"list has {len(lines(en))} lines, JP {len(lines(jp))}")
        return out + width_problems(entry, en)
    return out + width_problems(entry, en) + stub(en, jp)


def free(token):
    return token == NEWLINE or token in FREE or token in PADS or any(f.endswith(":") and token.startswith(f) for f in FREE)


def stub(en, jp=""):
    """An orphaned last word of a wrapped paragraph ("vũ / trụ."). Not one: a line holding a variable (it draws a
    name or number), punctuation only ("...."), a line after a finished sentence, one not starting lowercase (a cry
    "Huh?", a name, a line under a speaker label), or a fixed layout whose JP last line is as short ("Attack / up")."""
    shown = [line.strip() for line in lines(re.sub(VARIABLE, "\0", en)) if line.strip()]
    if len(shown) < 2 or len(shown[-1]) >= STUB:
        return []
    jp_shown = [line.strip(BLANK) for line in lines(jp) if line.strip(BLANK)]
    if len(jp_shown) > 1 and len(jp_shown[-1]) <= STUB:
        return []
    last, prev = shown[-1], shown[-2]
    if "\0" in last or not re.search(r"\w", last) or prev[-1] in ".!?…‼:" or not last[0].islower():
        return []
    return [f"stub last line {last!r}"]


def index():
    result = {}
    for _, _, entries in docs():
        for e in entries:
            key = entry_key(e)
            if key in result:
                raise ValueError(f"duplicate batch key {key!r}: repeated within one file: supply a unique addr or adapt entry_key")
            result[key] = e
    return result


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    index()  # reject ambiguous ids before writing any batches
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups = {}
    # repeats of an identical line (same JP, box and speaker) are translated once and copied by `propagate`
    seen = {same_key(e) for _, _, entries in docs() for e in entries if e.get("en")}
    seen |= {same_key(e) for k, e in index().items() if k in taken}
    for _, _, entries in docs():
        for e in entries:
            if needs_english(e) and entry_key(e) not in taken:
                if not e.get("dup") and same_key(e) in seen:
                    continue
                seen.add(same_key(e))
                groups.setdefault(group_of(e), []).append(e)
    batches, cur, chars = [], [], 0
    for group in groups.values():
        c = sum(len(TOKEN.sub("", e["jp"])) for e in group)
        if cur and (chars + c > size or len(cur) + len(group) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        cur += group
        chars += c
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{entry_key(e)}\t{e.get('speaker', '')}\t{e.get('box', '')}\t{limit_label(e)}\t{e['jp']}" for e in batch]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        write_terms(name, [e["jp"] for e in batch] + [e.get("speaker", "") for e in batch], terms)
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def refresh_terms():
    """Rewrite build/terms_bNNN.txt of every batch not yet translated from the current glossary."""
    terms, n = glossary(), 0
    for p in existing():
        if not (TL / f"{p.stem}.out.tsv").exists():
            rows = read_tsv(p)
            write_terms(p.stem, [r[-1] for r in rows] + [r[1] for r in rows if len(r) > 1], terms)
            n += 1
    print(f"{n} terms files rewritten")
    return 0


def write_terms(name, jp_texts, terms):
    jps = " ".join(TOKEN.sub("", j) for j in jp_texts)
    used = [(j, ens[0]) for jpl, ens, _ in terms for j in jpl if has_term(jps, j)]
    # the user's phrasing rulings (glossary Phrasing table): every batch, checked by check
    never = [f"never write\t{a}" + (f"  (write: {ens[0]})" if ens else "") for jpl, ens, av in terms if not jpl
             for a in av]
    (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                  + "".join(f"{x}\n" for x in never)
                                                  or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")


def same_key(entry):
    """Lines that are the same line wherever they occur: one translation serves every copy."""
    return entry.get("jp"), entry.get("box"), entry.get("speaker", "")


def propagate():
    """Copy English to untranslated repeats of a translated line (same JP, box and speaker); choice options excluded
    (their group shares one byte budget). Prints how many entries were filled."""
    known = {}
    for _, _, entries in docs():
        for e in entries:
            if e.get("en") and not e.get("dup"):
                known.setdefault(same_key(e), e["en"])
    new = {entry_key(e): known[same_key(e)] for _, _, entries in docs() for e in entries
           if needs_english(e) and not e.get("dup") and same_key(e) in known}
    if new:
        merge(new, False)
    print(f"propagated: {len(new)} repeats filled")
    return 0


REPEAT_KEEP = "repeat_keep.txt"  # script/repeat_keep.txt: "id reason": a repeat whose context needs its own English


def repeat_keep():
    path = SCRIPT / REPEAT_KEEP
    rows = [ln.split(None, 1) for ln in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    return {r[0]: (r[1] if len(r) > 1 else "") for r in rows if r and not r[0].startswith("#")}


def is_repeat(entry):
    """Takes part in D12 (one English per same_key group): text with Japanese, not a choice option (a choice
    group shares one byte budget, so its options are translated per group)."""
    return (not entry.get("dup") and entry.get("box") != "script_choice" and entry.get("status") != "data"
            and bool(JAPANESE.search(TOKEN.sub("", entry.get("jp") or "")) or
                     FULLWIDTH_TEXT.search(TOKEN.sub("", entry.get("jp") or ""))))


def repeat_groups(entries):
    """same_key -> [key] of the repeats D12 ties together (keep-listed copies left out)."""
    keep, groups = repeat_keep(), {}
    for k, e in entries.items():
        if is_repeat(e) and k not in keep and e["id"] not in keep:
            groups.setdefault(same_key(e), []).append(k)
    return groups


def repeat_problems(entries):
    """D12: every copy of a repeated line carries the same English, unless script/repeat_keep.txt lists it."""
    bad = []
    keep = repeat_keep()
    bad += [f"{REPEAT_KEEP}: {k}: no reason" for k, r in keep.items() if not r.strip()]
    bad += [f"{REPEAT_KEEP}: {k}: unknown id" for k in keep if k not in entries]
    for ks in repeat_groups(entries).values():
        ens = {entries[k].get("en", "") for k in ks}
        if len(ens) > 1:
            bad.append(f"{ks[0]}: repeat with {len(ens)} different translations over {len(ks)} copies (D12; same "
                       f"English everywhere, or list a context-bound copy in script/{REPEAT_KEEP}): "
                       + " | ".join(f"{k}={entries[k].get('en', '')!r}" for k in ks))
    return bad


def copies(rows, entries):
    """The D12 copies of each fixed line that still hold its old English ([(id, new English, fixed id)]), and the
    copies that already differ, for comparison ([(id, fixed id, their English)])."""
    groups = repeat_groups(entries)
    fixed = dict(rows)
    extra, differ = [], []
    for i, en in rows:
        e = entries.get(i)
        if not e or not is_repeat(e):
            continue
        for k in groups.get(same_key(e), []):
            if k == i or k in fixed:
                continue
            if entries[k].get("en", "") == e.get("en", ""):
                extra.append((k, en, i))
                fixed[k] = en
            elif entries[k].get("en", "") != en:
                differ.append((k, i, entries[k].get("en", "")))
    return extra, differ


def read_out(batch):
    """[(id, English)] from bNNN.out.tsv, else bNNN.out.json ({"id": "English"}); [] when neither exists."""
    tsv, js = TL / f"{batch}.out.tsv", TL / f"{batch}.out.json"
    if tsv.exists():
        return [(r[0], "\t".join(r[1:])) for r in read_tsv(tsv)]
    if not js.exists():
        return []
    rows = list(json.loads(js.read_text(encoding="utf-8")).items())
    if bad := [k for k, v in rows if not isinstance(v, str)]:
        sys.exit(f"{js}: values must be strings: {bad[:8]}")
    return rows


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = read_out(batch)
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    for eid, en in rows:
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    bad += group_problems(rows, entries)
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written. One writer at a time
    (work/.merge.lock): background review-fix runs and merges share script/."""
    import os
    import time
    lock = ROOT / "work/.merge.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(600):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.time() - lock.stat().st_mtime > 600:  # a writer that died holding it
                lock.unlink(missing_ok=True)
            time.sleep(1)
    else:
        sys.exit(f"{lock} held for 10 minutes")
    try:
        _KEY.clear()
        return _merge(new, overwrite)
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)


def _merge(new, overwrite):
    if not overwrite:
        for _, _, entries in docs():
            for e in entries:
                if entry_key(e) in new and e.get("en") and e["en"] != new[entry_key(e)]:
                    sys.exit(f"{e['id']} would lose {e['en']!r}: pass --overwrite if that is meant")
    changed = 0
    for path, doc, entries in docs():
        touched = False
        for e in entries:
            if entry_key(e) in new and e.get("en") != new[entry_key(e)]:
                if "_row" in e:
                    e["_row"][COLUMNS["en"]] = new[entry_key(e)]
                else:
                    e["en"] = new[entry_key(e)]
                    if "status" in e:  # a format without the field doesn't get one per merged entry
                        e["status"] = "done"
                touched = True
                changed += 1
        if touched:
            write_doc(path, doc)
    print(f"merged: {changed} entries changed")


def check_all(entries, terms, strict):
    """All shipped text (en falling back to jp for non-data entries); strict (lint) also fails JP with no English
    unless script/keep_jp.txt lists it."""
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") for p in problems(e, e["en"], terms)]
    bad += [f"{i}: {p}: {e['jp']!r}" for i, e in entries.items()
            if e.get("status") != "data" and not e.get("en") for p in width_problems(e, e.get("jp", ""))]
    shipped = [(i, e.get("en") or e.get("jp", "")) for i, e in entries.items()
               if e.get("status") != "data" and (e.get("en") or e.get("jp"))]
    bad += group_problems(shipped, entries)
    bad += repeat_problems(entries)
    if strict:
        path = SCRIPT / "keep_jp.txt"
        rows = [line.split(None, 1) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        keep = {r[0] for r in rows if r and not r[0].startswith("#")}
        bad += [f"keep_jp.txt: {r[0]}: no reason" for r in rows if len(r) == 1 and not r[0].startswith("#")]
        bad += [f"{i}: no English (if meant, add `{i} <reason>` to script/keep_jp.txt)" for i, e in entries.items()
                if needs_english(e) and i not in keep and e["id"] not in keep]
    print(f"{len(entries)} entries, {len(bad)} problems")
    print("\n".join(bad[:200]))
    return 1 if bad else 0


def final(out):
    """bNNN.out.tsv per batch from the merged script (out/), every batch checked as `check bNNN` would: the
    translators' work/tl/bNNN.out.tsv stay as the review inputs they were, and these show the English that ships."""
    entries, terms_ = index(), glossary()
    out.mkdir(parents=True, exist_ok=True)
    bad = []
    for p in existing():
        rows = [(r[0], entries[r[0]].get("en", "")) for r in read_tsv(p) if r[0] in entries]
        (out / f"{p.stem}.out.tsv").write_text("".join(f"{i}\t{e}\n" for i, e in rows), encoding="utf-8", newline="\n")
        bad += [f"{p.stem}: {i}: {pr}: {en!r}" for i, en in rows for pr in problems(entries[i], en, terms_)]
        bad += [f"{p.stem}: {b}" for b in group_problems(rows, entries)]
    print(f"{len(existing())} final batch outputs in {out}, {len(bad)} problems" + "".join(f"\n  {b}" for b in bad[:100]))
    return 1 if bad else 0


def overflow(path, rows, entries):
    """id, limit, problem, JP, English for each line over its box: the fit agent's whole input, nothing that fits."""
    out = [f"{i}\t{limit_label(entries[i])}\t{'; '.join(w)}\t{entries[i]['jp']}\t{en}" for i, en in rows
           if i in entries and en and (w := width_problems(entries[i], en))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines over their box to {path}")


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the pairs file `since` was written (script first, else the batch output it
    showed), and the fresh rest; a row the pairs file didn't cover counts as fresh."""
    seen = dict(r[:2] for r in read_tsv(ROOT / f"{since}.hashes"))
    now = {k: v for p in existing() for k, v in read_out(p.stem)}
    now.update((k, e["en"]) for k, e in index().items() if e.get("en"))
    old = [r for r in rows if r[0] in seen and now.get(r[0], "") != r[1] and digest(now.get(r[0], "")) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def reviewed(name):
    """The pairs file a fix file's name points to (fix_b012.tsv -> work/review/b012.txt), or None: story, polish and
    term fixes come from no pairs file and are never held back."""
    stems = [p.name[:-len(".txt.hashes")] for p in (ROOT / "work/review").glob("*.txt.hashes")]
    hits = [s for s in stems if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9-])", Path(name).stem)]
    return f"work/review/{max(hits, key=len)}.txt" if hits else None


def pairs(names, out, lang2=None):
    """Reviewer pairs file: `>> id | JP` / EN for each batch entry, neighbours within 2 lines as context."""
    want, new = set(), {}
    for b in names:
        want |= {r[0] for r in read_tsv(TL / f"{b}.tsv")}
        new.update(read_out(b))
    text, entries_by_key = [], {}
    for path, _, entries in docs():
        keys = [entry_key(e) for e in entries]
        entries_by_key.update((k, e.get("en", "")) for k, e in zip(keys, entries))
        show = sorted({j for n, k in enumerate(keys) if k in want for j in range(max(0, n - 2), min(len(keys), n + 3))})
        if show:
            text.append(f"## {path.relative_to(SCRIPT).as_posix()}")
        for j, n in enumerate(show):
            if j and n != show[j - 1] + 1:
                text.append("   ...")
            e, k = entries[n], keys[n]
            text.append(f"{'>>' if k in want else '  '} {k} | {e.get('speaker') or '-'} | {e['jp']}")
            text.append(f"   {new.get(k, e.get('en', ''))}")
            if lang2:
                text.append(f"   [{lang2}] {e.get(lang2, '')}")
    text.append(f"## END - {len(want)} entries")  # reviewers stop after one Read pass; this tells them they did
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    # the English each reviewed line had, so `fix --since` won't put a fix over a line edited after the review
    shown = {k: new.get(k, entries_by_key.get(k, "")) for k in want}
    (out.parent / f"{out.name}.hashes").write_text("".join(f"{k}\t{digest(v)}\n" for k, v in sorted(shown.items())),
                                                   encoding="utf-8", newline="\n")
    print(f"{len(want)} entries to {out}")
    return 0


def chapters(synopsis, out):
    """One file per chapter part for the story pass, `>> id | speaker | JP` / EN in progression order with
    `### [...]` stage and branch headers (story() orders and splits them)."""
    out.mkdir(parents=True, exist_ok=True)
    placed, written = set(), set()
    for n, (name, entries) in enumerate(story(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "chapter"
        path = out / f"{n:02d}_{slug}.txt"
        # Group contiguous entries by source file so each file gets its progression/branch header.
        lines_out = [f"# {name}\n"]
        i, count = 0, 0
        while i < len(entries):
            src = entries[i]["id"].split(":")[0]
            j = i + 1
            while j < len(entries) and entries[j]["id"].split(":")[0] == src:
                j += 1
            group = [e for e in entries[i:j] if e.get("jp")]
            if group:
                lines_out.append(f"### [{scene_label(src, group)}]\n")
                for e in group:
                    lines_out.append(f">> {entry_key(e)} | {e.get('speaker', '')} | {e['jp']}\n   {e.get('en', '')}\n")
                    count += 1
            i = j
        path.write_text("".join(lines_out) + f"## END - {count} entries\n", encoding="utf-8", newline="\n")
        placed |= {entry_key(e) for e in entries}
        written.add(path.name)
    lost = [k for k, e in index().items() if e.get("jp") and k not in placed]
    stray = sorted(p for p in out.glob("*.txt") if p.name not in written)
    for p in stray:
        p.unlink()
    print(f"{len(written)} chapters in {out}" + (f" (removed {len(stray)} old files)" if stray else ""))
    if lost:
        print(f"{len(lost)} entries in no chapter (add `scripts:` globs to {synopsis}): {lost[:8]}")
    return 1 if lost or not written else 0


def fit(text, box=None, key=None):
    """Dry run for translators: width per line against the limit of an entry in that box; with key, that entry's
    own limit and every check problems() runs (codes, glossary, stub against its JP), as check would see it."""
    entry = index().get(key) if key else next((e for e in index().values() if e.get("box") == box), None) if box else {}
    if entry is None:
        sys.exit(f"no entry {key!r}" if key else f"no entry has box {box!r}")
    for line in raw_lines(text):
        print(f"{width(line, entry):5}  {line}")
    bad = problems(entry, text, glossary()) if key else width_problems(entry, text) + stub(text)
    print(f"limit {entry.get('max') or 'none'}: " + ("; ".join(bad) or "OK"))
    return 1 if bad else 0


def terms():
    """Katakana runs, 『』/「」 names and 弱/中/強, 小/中/大 families in 2+ batches that glossary.md lacks."""
    known = {j for jps, _, _ in glossary() for j in jps}
    seen, tiers = {}, {}
    for p in existing():
        jp = "\n".join(r[-1] for r in read_tsv(p))
        found = {t.strip("・") for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}", jp)}
        found |= {a or b for a, b in re.findall(r"『([^』\n]{1,12})』|「([^」。、！？…\n]{1,12})」", jp)}
        for t in found - known:
            seen.setdefault(t, set()).add(p.stem)
        for stem, tier in re.findall(r"([ァ-ヺー]{2,}|[一-鿿]{2,})([弱中強小大])", jp):
            tiers.setdefault(stem, {}).setdefault(tier, set()).add(p.stem)
    for stem, by in tiers.items():
        for family in ("弱中強", "小中大"):
            got = [t for t in family if t in by]
            if len(got) > 1 and not any(stem in j for j in known):
                seen[f"{stem}{'/'.join(got)}"] = set().union(*(by[t] for t in got))
    rows = sorted(((len(b), t, sorted(b)) for t, b in seen.items() if len(b) > 1), key=lambda r: (-r[0], r[1]))
    for n, t, b in rows:
        print(f"{t}\t{n} batches\t{' '.join(b[:6])}")
    print(f"{len(rows)} terms in 2+ batches missing from {GLOSSARY.name}")
    return 0


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if "-h" in argv or "--help" in argv:  # also `batches.py split --help`: never run a subcommand by accident
        print(__doc__)
        return 0
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        return split(int(args[args.index("--size") + 1]) if "--size" in args else 3500)
    if cmd == "terms":
        return terms()
    if cmd == "propagate":
        return propagate()
    if cmd == "final":
        return final(ROOT / opt(args, "--out", "work/tl/final"))
    if cmd == "repeats":
        bad = repeat_problems(index())
        print(f"{len(bad)} repeats differ" + "".join(f"\n{b}" for b in bad))
        return 1 if bad else 0
    if cmd == "terms-refresh":
        return refresh_terms()
    if cmd == "fit":
        box, key = opt(args, "--box"), opt(args, "--id")
        return fit(" ".join(args), box, key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--synopsis", "docs/synopsis.md"), ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out, lang2 = opt(args, "--out"), opt(args, "--lang2")
        if not out or not args:
            sys.exit(__doc__)
        return pairs(args, ROOT / out, lang2)
    if cmd == "fix":  # a reviewer's corrections across batches: merge takes only whole batches
        dry, since, only = "--dry" in args, opt(args, "--since"), "--only" in args
        names = [a for a in args if a not in ("--dry", "--only")]
        if len(names) != 1:
            sys.exit(__doc__)
        rows = [(r[0], "\t".join(r[1:])) for r in read_tsv(ROOT / names[0])]
        since = since or reviewed(names[0])
        if since and since != "none":
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, English changed since {since} was reviewed (review them again; "
                      "--since none writes them anyway):")
                print("\n".join(f"  {i}" for i, _ in old))
        entries, terms_ = index(), glossary()
        if not only:  # D12: a fixed line's copies change with it (choices and repeat_keep.txt copies excepted)
            extra, differ = copies(rows, entries)
            if extra:
                print(f"{len(extra)} D12 copies get the same fix:")
                print("\n".join(f"  {k} (copy of {i})" for k, _, i in extra))
                rows = rows + [(k, en) for k, en, _ in extra]
            if differ:
                print(f"{len(differ)} D12 copies already differ (compare them; lint fails until they match or "
                      f"script/{REPEAT_KEEP} lists them):")
                print("\n".join(f"  {k} (copy of {i}): {en!r}" for k, i, en in differ))
        bad = [f"{i}: {p}: {en!r}" for i, en in rows
               for p in (problems(entries[i], en, terms_) if i in entries else ["unknown id"])]
        print(f"{names[0]}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if not bad and not dry:
            merge(dict(rows), True)
        return 1 if bad else 0
    overwrite = "--overwrite" in args
    over = opt(args, "--overflow-out")
    names = [a for a in args if a != "--overwrite"]
    entries, terms_ = index(), glossary()
    if over:
        overflow(ROOT / over, [r for b in names for r in read_out(b)] if names else
                 [(i, e.get("en") or e.get("jp", "")) for i, e in entries.items() if e.get("status") != "data"],
                 entries)
    if cmd == "lint" or cmd == "check" and not names:
        return check_all(entries, terms_, cmd == "lint")
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed = 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms_)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if cmd == "merge" and not bad:
            merge(rows, overwrite)
    return 1 if failed else 0


def _selftest():
    import tempfile
    global ROOT, TL, SCRIPT, GLOSSARY
    with tempfile.TemporaryDirectory() as d:
        ROOT = Path(d)
        TL, SCRIPT, GLOSSARY = ROOT / "work/tl", ROOT / "script", ROOT / "glossary.md"
        SCRIPT.mkdir()
        GLOSSARY.write_text("| JP | EN | max | notes | Avoid |\n|---|---|---|---|---|\n| ミン | Min | | | Mynn, Minn |\n", encoding="utf-8")
        script = [{"id": "a", "jp": "ミンが来た{nl}", "en": "", "max": 200}, {"id": "b", "jp": "タイミング", "en": ""},
                  {"id": "c", "jp": "", "en": ""}, {"id": "d", "jp": "{var:0001}番", "en": "", "max": 60}]
        (SCRIPT / "s.json").write_text(json.dumps(script), encoding="utf-8")
        assert main(["split"]) is None
        assert [r[0] for r in read_tsv(TL / "b001.tsv")] == ["a", "b", "d"]  # c has no JP
        assert "ミン\tMin" in (ROOT / "build/terms_b001.txt").read_text(encoding="utf-8")
        split(3500)
        assert len(existing()) == 1  # a repeat run makes no duplicate batch
        out = TL / "b001.out.tsv"
        out.write_text("a\tHe came\nb\tTiming\n", encoding="utf-8")
        assert main(["check", "b001"]) == 1  # d missing, a lacks the glossary term
        out.write_text("a\tMin came\nb\tTiming\nd\t{var:0001}th\n", encoding="utf-8")
        assert main(["merge", "b001"]) == 1  # ordinal after a variable: nothing written
        assert index()["a"]["en"] == ""
        out.write_text("a\tMinn and Min came\nb\tTiming\nd\tNo. {var:0001}\n", encoding="utf-8")
        assert main(["check", "b001"]) == 1  # the Avoid spelling
        out.write_text("a\tMin came\nb\tThe timing\nd\tNo. {var:0001}\n", encoding="utf-8")
        assert main(["merge", "b001"]) == 0 and index()["b"]["en"] == "The timing" and "status" not in index()["b"]
        assert main(["check"]) == 0
        assert main(["check", "--overflow-out", "work/over.tsv"]) == 0 and not (ROOT / "work/over.tsv").read_text()
        out.write_text("a\tMin came\nb\tThe timing\nd\tNumber {var:0001} of many\n", encoding="utf-8")
        assert main(["check", "b001", "--overflow-out", "work/over.tsv"]) == 1
        assert (ROOT / "work/over.tsv").read_text(encoding="utf-8").startswith("d\t60\tover the 60 px limit")
        out.write_text("a\tMin arrived\nb\tThe timing\nd\tNo. {var:0001}\n", encoding="utf-8")
        try:
            main(["merge", "b001"])
            raise AssertionError("merge replaced English")
        except SystemExit:
            pass
        assert main(["merge", "b001", "--overwrite"]) == 0 and index()["a"]["en"] == "Min arrived"
        assert main(["pairs", "b001", "--out", "work/review/b001.txt"]) == 0
        (ROOT / "edit.tsv").write_text("b\tThe right timing\n", encoding="utf-8")
        assert main(["fix", "edit.tsv"]) == 0  # someone edits b after the review
        (ROOT / "review.tsv").write_text("a\tMin came back\nb\tTiming!\n", encoding="utf-8")
        assert main(["fix", "review.tsv", "--since", "work/review/b001.txt"]) == 0
        assert index()["a"]["en"] == "Min came back" and index()["b"]["en"] == "The right timing"  # b skipped
        # a phrasing ruling from play (humanqa.py rule): any line, any case, never read as a name row
        GLOSSARY.write_text(GLOSSARY.read_text(encoding="utf-8") + "\n## Phrasing (from play)\n\n"
                            "| Avoid | Prefer | why | from |\n|---|---|---|---|\n"
                            "| thou art / ye | you are | plain modern speech | human QA 003 |\n", encoding="utf-8")
        t = glossary()
        assert ([], ["you are"], ["thou art", "ye"]) in t and not any("Avoid" in j for j, _, _ in t)
        assert problems({"jp": "タイミング"}, "Thou art late", t) == ["phrasing Avoid: thou art (prefer you are)"]
        assert problems({"jp": "タイミング"}, "Yes, you are late", t) == []  # 'ye' only as a word
        # half-width katakana and full-width Latin are untranslated text; punctuation alone is not
        assert needs_english({"jp": "ｱｸｼﾞ＆ｿﾌｨ"}) and needs_english({"jp": "Ｓｉｒ，Ｙｅｓ　Ｓｉｒ．"})
        assert needs_english({"jp": "{c2}ＳＩＯ！！{c1}"}) and not needs_english({"jp": "？？？"})
        assert not needs_english({"jp": "０", "status": "data"})
        assert "Japanese left in the English" in problems({"jp": "ｱｸｼﾞ"}, "ｱｸｼﾞ", [])
        # D12 repeats: a fix reaches the copies holding the old English; differing copies fail check
        rep = [{"id": "r1", "jp": "ミンだ", "en": "It's Min", "box": "m"},
               {"id": "r2", "jp": "ミンだ", "en": "It's Min", "box": "m"},
               {"id": "r3", "jp": "ミンだ", "en": "That's Min", "box": "m"},
               {"id": "r4", "jp": "ミンだ", "en": "Min!", "box": "script_choice"}]
        (SCRIPT / "t.json").write_text(json.dumps(rep), encoding="utf-8")
        assert main(["repeats"]) == 1 and main(["check"]) == 1  # r3 differs (r4 is a choice: exempt)
        (SCRIPT / REPEAT_KEEP).write_text("r3 replies to a different line\n", encoding="utf-8")
        assert main(["repeats"]) == 0
        (ROOT / "rfix.tsv").write_text("r1\tMin's here\n", encoding="utf-8")
        assert main(["fix", "rfix.tsv"]) == 0
        i = index()
        assert [i[k]["en"] for k in ("r1", "r2", "r3", "r4")] == ["Min's here", "Min's here", "That's Min", "Min!"]
        (SCRIPT / REPEAT_KEEP).write_text("", encoding="utf-8")
        (ROOT / "rfix.tsv").write_text("r1\tMin, here\n", encoding="utf-8")
        assert main(["fix", "rfix.tsv", "--only"]) == 0 and index()["r2"]["en"] == "Min's here"
        assert main(["repeats"]) == 1
        # Drawn control tokens ({dash_*} = 12 px each, {var:XXXX} = 36 px) and prose after a dash
        dash_entry = {"id": "dash_reg", "jp": "テスト{dash_l}{dash_mid}{dash_r}後", "max": 210, "box": "script_msg"}
        over_dash = "sorts of people{dash_l}{dash_mid}{dash_r}taking turns, one after"
        assert width(over_dash, dash_entry) == 228
        assert any("over the 210 px limit (228 px)" in p for p in width_problems(dash_entry, over_dash))
        ok_dash = "sorts of people--taking turns, one after"
        assert width(ok_dash, dash_entry) <= 210 and not width_problems(dash_entry, ok_dash)
        var_entry = {"id": "var_reg", "jp": "{var:0118}点", "max": 100, "box": "script_msg"}
        assert width("Score: {var:0118} pts", var_entry) == font.text_width("Score: ０００ pts", _WIDTHS)
        assert any("over the 100 px limit" in p for p in width_problems(var_entry, "Your Life Score: {var:0118}"))
        # Printf caller table expansion (pixel width + sprintf byte buffer)
        (SCRIPT / "tables").mkdir(exist_ok=True)
        (SCRIPT / "tables/ExamenMember.json").write_text(json.dumps([
            {"id": "m1", "jp": "西村アクジ", "en": "Akuji Nishimura", "status": "done"},
        ]), encoding="utf-8")
        pf_entry = {"id": "arm9.bin:0x0211AB48", "jp": "%s を", "max": 110, "box": "arm9_summon_confirm", "kind": "arm9"}
        assert width("Summon %s", pf_entry) == 122
        assert any("122 px with 'Akuji Nishimura'" in p for p in width_problems(pf_entry, "Summon %s"))
        assert width("%s,", pf_entry) == 81 and not width_problems(pf_entry, "%s,")
        (SCRIPT / "tables/ExamenMember.json").write_text(json.dumps([
            {"id": "m1", "jp": "西村アクジ", "en": "A" * 125, "status": "done"},
        ]), encoding="utf-8")
        assert any("sprintf buffer holds 127" in p for p in width_problems(pf_entry, "%s, ok"))
        # Retained non-data entry with empty en still gets width/line/byte checked on its shipped jp fallback
        (SCRIPT / "ellip.json").write_text(json.dumps([
            {"id": "ell18", "jp": "…" * 18, "en": "", "max": 210, "box": "script_msg", "status": "todo"},
        ]), encoding="utf-8")
        assert check_all(index(), [], False) == 1
        (SCRIPT / "ellip.json").unlink()
        # Literal percent signs in non-printf dialogue must NOT expand as %o / %f format conversions
        pct_entry = {"id": "pct:1", "jp": "今日は20％オフ！", "max": 210, "box": "script_msg"}
        pct_off = "20% off. That's why everyone's"
        assert width(pct_off, pct_entry) == font.text_width(pct_off, _WIDTHS) == 157
        pct_fruit = "Nothing beats 100% fruit juice"
        assert width(pct_fruit, pct_entry) == font.text_width(pct_fruit, _WIDTHS)
    print("selftest ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
    else:
        sys.exit(main(sys.argv[1:]))
