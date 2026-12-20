"""Identity build test: unpack then repack with no edits is byte-identical to the dump."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build  # noqa: E402


def test_identity_repack(tmp_path):
    out = tmp_path / "majo_duo_en.nds"
    new = build.build(out=out)
    orig = build.ORIG.read_bytes()
    assert out.read_bytes() == orig
    assert len(new) == len(orig)
