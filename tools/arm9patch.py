"""ARM9 engine patches and Autoload[2] builder for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ).

Adds a resident Autoload[2] block at 0x02240860 (immediately after static BSS end,
raising OS_GetInitArenaLo at 0x02005FFC past its end) containing:
  1. hook_typewriter_step (hooked at 0x0206496C -> returns to 0x020649EC):
     Steps 1-byte ASCII (+1), 2-byte Shift-JIS 0x81..0x9F/0xE0..0xFF (+2),
     4-byte speed tag 1B 14 1B <spd> (+4), 5-byte var tag 1B 1E 1B <t> <id> (+5),
     and 2-byte 1B xx tags (+2) without ever landing mid-tag.
  2. Default typewriter speed at 0x020646DC changed from 2 -> 1 frame/char so
     1-byte English types at the same reading pace as 2-byte Japanese.
  3. hook_nametag_center (hooked at 0x0206EFDC -> returns to 0x0206F070):
     Centers dialogue speaker name tags (both CharaName.dat and custom names) by
     measuring exact VWF pixel width via NNSi_G2dTextCanvasGetStringWidth (0x020DEDB8)
     around x = 0x35 (53), clamped to x >= 8 inside the nameplate.
  4. Relocated ARM9 .rodata strings (all translated/marked strings from script/arm9.json),
     with every literal-pool / .rodata pointer repointed and vacated original bytes zeroed.
"""
import struct
import capstone
import keystone

ARM9_BASE = 0x02000000
MODULE_PARAMS_OFF = 0x000BA0
ARENA_LO_REF_OFF = 0x005FFC
ORIG_AUTOLOAD_LIST_OFF = 0x123D00
ORIG_AUTOLOAD_LIST_END = 0x123D18
ORIG_BSS_END = 0x02240860

AUTOLOAD2_VA = ORIG_BSS_END  # 0x02240860 (32-byte aligned)

# Exact original bytes at fixed patch sites (verified from YUOJ arm9.bin)
SITE_MSG_SPEED = 0x020646DC
ORIG_MSG_SPEED = bytes.fromhex("0220a0e3")  # mov r2, #2
NEW_MSG_SPEED = bytes.fromhex("0120a0e3")   # mov r2, #1

SITE_TYPEWRITER = 0x0206496C
ORIG_TYPEWRITER = bytes.fromhex("050000ea")  # b #0x02064988
TYPEWRITER_RET = 0x020649EC

SITE_NAMETAG = 0x0206EFDC
ORIG_NAMETAG = bytes.fromhex("480495e5")  # ldr r0, [r5, #0x448]
NAMETAG_RET = 0x0206F070

# Unlock banner (CProcClearSave / ChapterEndSave): switch from manual strlen-centering
# (H_LEFT=0x209, x = center_x - strlen*3) to native NitroSystem H_CENTER (0x411, x = center_x).
SITE_UNLOCK_FLAGS = 0x0203BFB4
ORIG_UNLOCK_FLAGS = bytes.fromhex("820f83e2")  # add r0, r3, #0x208  (-> 0x209 H_LEFT)
NEW_UNLOCK_FLAGS = bytes.fromhex("410e83e2")   # add r0, r3, #0x410  (-> 0x411 H_CENTER)

SITE_UNLOCK_SHIFT = 0x0203BFD0
ORIG_UNLOCK_SHIFT = bytes.fromhex("2211a0e1")  # lsr r1, r2, #2
NEW_UNLOCK_SHIFT = bytes.fromhex("0010a0e3")   # mov r1, #0

# Save-slot row 1 columns (D13): widen col 1 ("Chapter %s", 55 px) from 48 px (+0x0B..+0x3B)
# to 60 px (+0x09..+0x45); col 2 ("Day %s%s", 46 px) is 50 px (+0x45..+0x77); col 3 unchanged.
SITE_SAVE_COL1 = 0x020396A4
ORIG_SAVE_COL1 = bytes.fromhex("0b0086e2")     # add r0, r6, #0x0b
NEW_SAVE_COL1 = bytes.fromhex("090086e2")      # add r0, r6, #0x09

SITE_SAVE_COL2 = 0x020396C8
ORIG_SAVE_COL2 = bytes.fromhex("3b0086e2")     # add r0, r6, #0x3b
NEW_SAVE_COL2 = bytes.fromhex("450086e2")      # add r0, r6, #0x45

FN_GET_STR_WIDTH = 0x020DEDB8  # NNSi_G2dTextCanvasGetStringWidth(pFont, hSpace, str, pPos)
FN_MSG_DRAW = 0x02064B10       # CMsgWindow::Draw(this, x, y, str, sp[0]=screen)
TEXT_CANVAS_SCR1 = 0x0212EFA0  # screen 1 NNSG2dTextCanvas (+4=pFont, +8=hSpace)
NAMETAG_CENTER_X = 0x35        # 53 px
NAMETAG_MIN_X = 8              # nameplate interior left clamp


def arm_branch(src_va, dst_va, link=False):
    """Encode an unconditional ARM B or BL instruction from src_va to dst_va."""
    delta = dst_va - (src_va + 8)
    if delta & 3:
        raise ValueError(f"unaligned branch target {dst_va:#x}")
    imm24 = delta >> 2
    if not (-0x800000 <= imm24 <= 0x7FFFFF):
        raise ValueError(f"branch out of range: {src_va:#x} -> {dst_va:#x}")
    op = 0xEB000000 if link else 0xEA000000
    return struct.pack("<I", op | (imm24 & 0x00FFFFFF))


def _ks_asm(lines, va):
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    enc, _ = ks.asm("\n".join(lines), va)
    return bytes(enc)


def assemble_hooks(base_va=AUTOLOAD2_VA):
    """Assemble hook_typewriter_step and hook_nametag_center starting at base_va.

    Returns (code_bytes, labels_dict). Fixed-address branches are encoded by hand
    and the final blob is verified by capstone disassembly.
    """
    # --- Hook 1: hook_typewriter_step ---
    # Entered via `b hook_typewriter_step` from 0x0206496C with r4 = CMsgWindow*.
    # Exits via `b 0x020649EC`.
    tw_va = base_va
    tw_asm = [
        "tw_loop:",
        "  ldr r1, [r4, #0x308]",
        "  ldr r0, [r4, #0x2fc]",
        "  cmp r1, r0",
        "  bhs tw_done",
        "  add r3, r4, r1",
        "  ldrb r2, [r3, #4]",
        "  cmp r2, #0x1b",
        "  bne tw_check_cr",
        "  ldrb r2, [r3, #5]",
        "  cmp r2, #0x14",
        "  addeq r1, r1, #4",
        "  beq tw_store_loop",
        "  cmp r2, #0x1e",
        "  addeq r1, r1, #5",
        "  beq tw_store_loop",
        "  add r1, r1, #2",
        "tw_store_loop:",
        "  str r1, [r4, #0x308]",
        "  b tw_loop",
        "tw_check_cr:",
        "  cmp r2, #0x0d",
        "  addeq r1, r1, #2",
        "  beq tw_store_loop",
        "  cmp r2, #0x0a",
        "  addeq r1, r1, #1",
        "  beq tw_store_loop",
        "  cmp r2, #0x81",
        "  blo tw_step1",
        "  cmp r2, #0x9f",
        "  bls tw_step2",
        "  cmp r2, #0xe0",
        "  bhs tw_step2",
        "tw_step1:",
        "  add r1, r1, #1",
        "  b tw_finish",
        "tw_step2:",
        "  add r1, r1, #2",
        "tw_finish:",
        "  str r1, [r4, #0x308]",
        "tw_done:",
    ]
    tw_body = _ks_asm(tw_asm, tw_va)
    tw_code = tw_body + arm_branch(tw_va + len(tw_body), TYPEWRITER_RET, link=False)

    # --- Hook 2: hook_nametag_center ---
    # Entered via `b hook_nametag_center` from 0x0206EFDC with r5 = CScript*,
    # stack frame from 0x0206EFB4 (`push {r3, r4, r5, lr}` so [sp] is arg5 slot).
    # Exits via `b 0x0206F070`.
    nt_va = tw_va + len(tw_code)
    nt_pre = _ks_asm([
        "  ldr r0, [r5, #0x448]",
        "  cmp r0, #0",
        "  ldrne r4, [r5, #0x44c]",
        "  bne nt_got_str",
        "  ldrb r0, [r5, #0x454]",
        "  ldr r2, [r5, #0x450]",
        "  ldr r4, [r2, r0, lsl #2]",
        "  ldr r4, [r4]",
        "nt_got_str:",
    ], nt_va)
    # Sequence after nt_got_str:
    #   +0x00: ldr r0, [pc, #lit_off]   (loads TEXT_CANVAS_SCR1)
    #   +0x04: ldr r1, [r0, #8]         (hSpace)
    #   +0x08: ldr r0, [r0, #4]         (pFont)
    #   +0x0C: mov r2, r4               (str)
    #   +0x10: mov r3, #0               (pPos = NULL)
    #   +0x14: bl  FN_GET_STR_WIDTH     (pixel width -> r0)
    #   +0x18: mov r1, #NAMETAG_CENTER_X
    #   +0x1C: sub r1, r1, r0, lsr #1
    #   +0x20: cmp r1, #NAMETAG_MIN_X
    #   +0x24: movlt r1, #NAMETAG_MIN_X
    #   +0x28: mov r2, #1
    #   +0x2C: str r2, [sp]
    #   +0x30: add r0, r5, #0x400
    #   +0x34: ldrsh r2, [r0, #0x58]
    #   +0x38: mov r3, r4
    #   +0x3C: add r0, r5, #0x108
    #   +0x40: bl  FN_MSG_DRAW
    #   +0x44: b   NAMETAG_RET
    #   +0x48: .word TEXT_CANVAS_SCR1
    # PC at +0x00 is +0x08, so lit_off = 0x48 - 0x08 = 0x40.
    p_va = nt_va + len(nt_pre)
    nt_mid1 = _ks_asm([
        "  ldr r0, [pc, #0x40]",
        "  ldr r1, [r0, #8]",
        "  ldr r0, [r0, #4]",
        "  mov r2, r4",
        "  mov r3, #0",
    ], p_va)
    assert len(nt_mid1) == 0x14
    nt_bl1 = arm_branch(p_va + 0x14, FN_GET_STR_WIDTH, link=True)
    nt_mid2 = _ks_asm([
        f"  mov r1, #{NAMETAG_CENTER_X}",
        "  sub r1, r1, r0, lsr #1",
        f"  cmp r1, #{NAMETAG_MIN_X}",
        f"  movlt r1, #{NAMETAG_MIN_X}",
        "  mov r2, #1",
        "  str r2, [sp]",
        "  add r0, r5, #0x400",
        "  ldrsh r2, [r0, #0x58]",
        "  mov r3, r4",
        "  add r0, r5, #0x108",
    ], p_va + 0x18)
    assert len(nt_mid2) == 0x28
    nt_bl2 = arm_branch(p_va + 0x40, FN_MSG_DRAW, link=True)
    nt_b_ret = arm_branch(p_va + 0x44, NAMETAG_RET, link=False)
    nt_lit = struct.pack("<I", TEXT_CANVAS_SCR1)
    nt_code = nt_pre + nt_mid1 + nt_bl1 + nt_mid2 + nt_bl2 + nt_b_ret + nt_lit

    blob = tw_code + nt_code
    # Self-verify assembled instructions via capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    code_only = blob[:-4]
    insns = list(md.disasm(code_only, base_va))
    assert len(insns) * 4 == len(code_only), "capstone failed to decode every hook instruction"
    # Verify exact literal target & branches
    by_va = {i.address: i for i in insns}
    assert by_va[p_va].mnemonic == "ldr" and "#0x40" in by_va[p_va].op_str
    assert by_va[p_va + 0x14].mnemonic == "bl" and hex(FN_GET_STR_WIDTH) in by_va[p_va + 0x14].op_str
    assert by_va[p_va + 0x40].mnemonic == "bl" and hex(FN_MSG_DRAW) in by_va[p_va + 0x40].op_str
    assert by_va[p_va + 0x44].mnemonic == "b" and hex(NAMETAG_RET) in by_va[p_va + 0x44].op_str
    assert by_va[tw_va + len(tw_body)].mnemonic == "b" and hex(TYPEWRITER_RET) in by_va[tw_va + len(tw_body)].op_str

    return blob, {
        "hook_typewriter_step": tw_va,
        "hook_nametag_center": nt_va,
        "code_end": base_va + len(blob),
    }


def check_hook_branch_safety(arm9_orig):
    """Assert no B/BL within +/-8 KB lands strictly inside any replaced hook span."""
    spans = [
        ("hook_typewriter", SITE_TYPEWRITER, TYPEWRITER_RET),
        ("hook_nametag", SITE_NAMETAG, NAMETAG_RET),
    ]
    for name, start, end in spans:
        lo = max(0, start - ARM9_BASE - 0x2000)
        hi = min(0x108000, end - ARM9_BASE + 0x2000)
        for off in range(lo, hi, 4):
            va = ARM9_BASE + off
            if start <= va < end:
                continue
            w = struct.unpack_from("<I", arm9_orig, off)[0]
            if (w & 0x0E000000) == 0x0A000000:
                imm24 = w & 0x00FFFFFF
                if imm24 & 0x00800000:
                    imm24 -= 0x01000000
                dest = (va + 8 + (imm24 << 2)) & 0xFFFFFFFF
                if start < dest < end:
                    raise AssertionError(f"branch at {va:#x} lands strictly inside {name} ({dest:#x})")


def patch_arm9(arm9_orig, relocated_strings=None, zero_vacated=True):
    """Apply all ARM9 hooks + Autoload[2] + relocated ARM9 strings.

    relocated_strings: dict mapping orig_va -> (new_raw_bytes, refs_list, orig_len)
      where new_raw_bytes has NO trailing NUL (NUL is appended automatically).
    Returns (new_arm9_bytes, writes, info).
    """
    check_hook_branch_safety(arm9_orig)
    relocated_strings = relocated_strings or {}

    # Verify clean original layout
    assert len(arm9_orig) == ORIG_AUTOLOAD_LIST_END, f"unexpected arm9 len {len(arm9_orig):#x}"
    mp = struct.unpack_from("<5I", arm9_orig, MODULE_PARAMS_OFF)
    assert mp[0] == ARM9_BASE + ORIG_AUTOLOAD_LIST_OFF
    assert mp[1] == ARM9_BASE + ORIG_AUTOLOAD_LIST_END
    assert mp[4] == ORIG_BSS_END
    assert struct.unpack_from("<I", arm9_orig, ARENA_LO_REF_OFF)[0] == ORIG_BSS_END

    buf = bytearray(arm9_orig)
    writes = []

    def put(off, data, label):
        orig_slice = arm9_orig[off:off + len(data)]
        if len(orig_slice) < len(data):
            orig_slice = orig_slice.ljust(len(data), b"\xff")
        writes.append(f"{off:X} {orig_slice.hex()} {data.hex()} {label}")
        buf[off:off + len(data)] = data

    # Assemble hooks and build Autoload[2] payload
    hook_code, labels = assemble_hooks(AUTOLOAD2_VA)
    al2 = bytearray(hook_code)
    while len(al2) & 3:
        al2.append(0)

    # Append relocated strings into Autoload[2]
    reloc_map = {}
    for orig_va in sorted(relocated_strings):
        new_raw, refs, orig_len = relocated_strings[orig_va]
        new_va = AUTOLOAD2_VA + len(al2)
        al2.extend(new_raw)
        al2.append(0)
        while len(al2) & 3:
            al2.append(0)
        reloc_map[orig_va] = new_va

    # Align Autoload[2] size to 32 bytes (clean cache line & arena-lo alignment)
    while len(al2) & 31:
        al2.append(0)
    al2_size = len(al2)
    new_arena_lo = AUTOLOAD2_VA + al2_size

    # Patch fixed hook sites (asserting original bytes first)
    def assert_and_put(va, expect, repl, label):
        off = va - ARM9_BASE
        got = arm9_orig[off:off + len(expect)]
        assert got == expect, f"{label} at {va:#x}: expected {expect.hex()}, got {got.hex()}"
        put(off, repl, label)

    assert_and_put(SITE_MSG_SPEED, ORIG_MSG_SPEED, NEW_MSG_SPEED, "arm9:msg_speed")
    assert_and_put(
        SITE_TYPEWRITER,
        ORIG_TYPEWRITER,
        arm_branch(SITE_TYPEWRITER, labels["hook_typewriter_step"], link=False),
        "arm9:hook_typewriter",
    )
    assert_and_put(
        SITE_NAMETAG,
        ORIG_NAMETAG,
        arm_branch(SITE_NAMETAG, labels["hook_nametag_center"], link=False),
        "arm9:hook_nametag",
    )
    assert_and_put(SITE_UNLOCK_FLAGS, ORIG_UNLOCK_FLAGS, NEW_UNLOCK_FLAGS, "arm9:unlock_hcenter_flags")
    assert_and_put(SITE_UNLOCK_SHIFT, ORIG_UNLOCK_SHIFT, NEW_UNLOCK_SHIFT, "arm9:unlock_hcenter_shift")
    assert_and_put(SITE_SAVE_COL1, ORIG_SAVE_COL1, NEW_SAVE_COL1, "arm9:save_col1_x")
    assert_and_put(SITE_SAVE_COL2, ORIG_SAVE_COL2, NEW_SAVE_COL2, "arm9:save_col2_x")
    # Day banner layout tables (English cells "Day 01 Morning"; tools/gfx_dayinfo.py, gfx/dayinfo.json)
    import gfx_dayinfo
    if gfx_dayinfo.DATA.exists():
        for va, orig, new, label in gfx_dayinfo.arm9_writes():
            assert_and_put(va, orig, new, label)

    # Repoint all ARM9 string references and zero vacated .rodata bytes
    # First check that no 4-aligned word in arm9 points strictly inside any vacated string
    vacated_ranges = []
    for orig_va in sorted(relocated_strings):
        _new_raw, refs, orig_len = relocated_strings[orig_va]
        new_va = reloc_map[orig_va]
        expect_word = struct.pack("<I", orig_va)
        new_word = struct.pack("<I", new_va)
        assert refs, f"no refs for {orig_va:#x}"
        for ref_va in refs:
            assert_and_put(ref_va, expect_word, new_word, f"arm9:repoint:{orig_va:#x}")
        vacated_ranges.append((orig_va, orig_va + orig_len))

    if zero_vacated and vacated_ranges:
        # Verify no pointer in arm9 lands inside (start, end]
        all_words = set(struct.unpack_from(f"<{len(arm9_orig) // 4}I", arm9_orig, 0))
        for start_va, end_va in vacated_ranges:
            for inner in range(start_va + 1, end_va + 1):
                if inner in all_words:
                    raise AssertionError(f"pointer into middle of vacated string {start_va:#x}..{end_va:#x}: {inner:#x}")
            off = start_va - ARM9_BASE
            put(off, b"\x00" * (end_va - start_va), f"arm9:zero_vacated:{start_va:#x}")

    # Rebuild tail of arm9.bin:
    #   0x123D00 .. 0x123D00 + al2_size: Autoload[2] payload
    #   +al2_size .. +al2_size + 36:     3-entry autoload_list (old 2 entries + Autoload[2])
    orig_list = arm9_orig[ORIG_AUTOLOAD_LIST_OFF:ORIG_AUTOLOAD_LIST_END]
    al2_entry = struct.pack("<3I", AUTOLOAD2_VA, al2_size, 0)
    new_list_off = ORIG_AUTOLOAD_LIST_OFF + al2_size
    new_list_va = ARM9_BASE + new_list_off
    new_list_end_va = new_list_va + len(orig_list) + len(al2_entry)

    # Extend buffer and write Autoload[2] + new autoload_list
    tail_data = bytes(al2) + orig_list + al2_entry
    buf[ORIG_AUTOLOAD_LIST_OFF:] = tail_data
    pad_orig = arm9_orig[ORIG_AUTOLOAD_LIST_OFF:].ljust(len(tail_data), b"\xff")
    writes.append(f"{ORIG_AUTOLOAD_LIST_OFF:X} {pad_orig.hex()} {tail_data.hex()} arm9:autoload2")

    # Update ModuleParams.auto_list_start / auto_list_end and OS_GetInitArenaLo
    assert_and_put(
        ARM9_BASE + MODULE_PARAMS_OFF,
        struct.pack("<2I", ARM9_BASE + ORIG_AUTOLOAD_LIST_OFF, ARM9_BASE + ORIG_AUTOLOAD_LIST_END),
        struct.pack("<2I", new_list_va, new_list_end_va),
        "arm9:module_params_autoload",
    )
    assert_and_put(
        ARM9_BASE + ARENA_LO_REF_OFF,
        struct.pack("<I", ORIG_BSS_END),
        struct.pack("<I", new_arena_lo),
        "arm9:arena_lo",
    )

    return bytes(buf), writes, {
        "labels": labels,
        "autoload2_va": AUTOLOAD2_VA,
        "autoload2_size": al2_size,
        "new_arena_lo": new_arena_lo,
        "reloc_map": reloc_map,
    }


if __name__ == "__main__":
    code, lbls = assemble_hooks()
    print("Assembled hooks:", {k: hex(v) for k, v in lbls.items()}, f"({len(code)} bytes)")
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    for ins in md.disasm(code[:-4], AUTOLOAD2_VA):
        print(f"  {ins.address:08X}: {ins.mnemonic:8s} {ins.op_str}")
    print(f"  {AUTOLOAD2_VA + len(code) - 4:08X}: .word    {struct.unpack_from('<I', code, len(code)-4)[0]:#010x}")
