"""Unit tests for tools/debug/save.py checksum and double-buffer layout."""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "debug"))
import save  # noqa: E402


def _make_blank_dsv() -> bytearray:
    buf = bytearray(save.RAW_SIZE + 122)
    buf[0:12] = save.MAGIC
    # Write empty valid=0 headers with valid 0 checksums
    for off, bsz in [save.SECTIONS["cfg"], save.SECTIONS["sys"]] + [
        (save.slot_offset(i), save.SLOT_BANK_SIZE) for i in range(save.SLOT_COUNT)
    ]:
        save.write_section(buf, off, bsz, bytes(bsz - 8), valid=0, bank=0)
    # Populate slot 0 as a valid base slot
    p = bytearray(save.SLOT_BANK_SIZE - 8)
    p[0x12DB] = 0
    p[0x12D9] = 1
    save.write_section(buf, save.slot_offset(0), save.SLOT_BANK_SIZE, p, valid=1, bank=0)
    return buf


def test_verify_blank_valid():
    buf = _make_blank_dsv()
    assert save.verify_buf(buf) == []


def test_detects_corrupted_checksum():
    buf = _make_blank_dsv()
    # Flip a byte inside Slot 0 payload without updating checksum
    buf[save.slot_offset(0) + 16 + 0x10] ^= 0xFF
    errs = save.verify_buf(buf)
    assert any("SLOT0: payload checksum mismatch" in e for e in errs)


def test_edit_roundtrip(tmp_path):
    base = tmp_path / "base.dsv"
    out = tmp_path / "edited.dsv"
    base.write_bytes(_make_blank_dsv())
    rc = save.main([
        str(base), "-o", str(out),
        "--slot", "0", "--chapter", "5", "--day", "3", "--time", "2",
        "--items", "1,4,7", "--unlock-all",
    ])
    assert rc == 0
    edited = bytearray(out.read_bytes())
    assert len(edited) == save.RAW_SIZE + 122
    assert save.verify_buf(edited) == []
    slot = save.read_section(edited, save.slot_offset(0), save.SLOT_BANK_SIZE)
    assert slot["valid"] == 1
    assert slot["payload"][0x12DB] == 5
    assert slot["payload"][0x12D9] == 3
    assert slot["payload"][0x12DA] == 2
    assert slot["payload"][0x12D8] == 3
    assert list(slot["payload"][0x01F4:0x01F7]) == [1, 4, 7]
    sys_sec = save.read_section(edited, *save.SECTIONS["sys"])
    assert sys_sec["valid"] == 1
    assert sys_sec["payload"][0x1CC] == 1
    assert sys_sec["payload"][0x26A] == 1
