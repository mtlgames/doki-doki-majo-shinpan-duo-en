"""tools/batches.py rules: its --selftest (half-width kana and full-width Latin count as untranslated, D12 repeats
must match and a fix reaches their copies, glossary/Avoid/ordinal checks) plus checks on the real script."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402


def test_selftest():
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "--selftest"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "selftest ok" in r.stdout


def test_detects_halfwidth_kana_and_fullwidth_latin():
    assert batches.needs_english({"jp": "ｱｸｼﾞ＆ｿﾌｨ", "en": ""})
    assert batches.needs_english({"jp": "ＭＡＤＥ\u3000ＩＮ\u3000ＨＥＡＶＥＮ", "en": ""})
    assert not batches.needs_english({"jp": "ｱｸｼﾞ＆ｿﾌｨ", "en": "Akuji & Sophy"})
    assert not batches.needs_english({"jp": "………。", "en": ""})


def test_no_untranslated_visible_text_in_script():
    left = [k for k, e in batches.index().items() if batches.needs_english(e)]
    keep = (ROOT / "script/keep_jp.txt")
    kept = {ln.split()[0] for ln in keep.read_text(encoding="utf-8").splitlines() if ln.strip()} if keep.exists() else set()
    left = [k for k in left if k not in kept]
    assert not left, left[:10]
