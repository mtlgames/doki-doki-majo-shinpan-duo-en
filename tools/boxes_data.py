"""Measured Phase 5 box definitions (pixel budgets, max lines, byte limits, proof shots).

Single source of truth shared by tools/extract.py, tools/export_boxes.py,
tools/check_phase5.py, and Phase 6/7 tools/batches.py lint.
Every limit below was measured in-game on the Phase 5 marker/ruler ROM in DeSmuME.
"""

# box_group -> dict(px=max_line_px, lines=max_lines, max_bytes=hard_byte_limit, shot=rel_path, note=str)
BOXES = {
    "script_msg": {
        "px": 210, "lines": 3, "max_bytes": 127,
        "shot": "work/qa/shots/box_script_msg.png",
        "note": "CMsgWindow x=20..230 (4px clear of page-wait arrow at x=234; also fits adv_backlog x=26..248); 3 lines max, 127B buffer",
    },
    "trial_msg": {
        "px": 216, "lines": 2, "max_bytes": 127,
        "shot": "work/qa/shots/box_trial_msg.png",
        "note": "Trial top-screen bottom banner x=20..236 (canvas w=232); 2 lines max, 127B buffer",
    },
    "chara_name": {
        "px": 82, "lines": 1, "max_bytes": 31,
        "shot": "work/qa/shots/box_chara_name.png",
        "note": "Speaker nameplate x=12..94, VWF-centered at x=53 via hook_nametag_center; 1 line, 31B CLogMsg name buffer",
    },
    "script_name": {
        "px": 82, "lines": 1, "max_bytes": 31,
        "shot": "work/qa/shots/box_script_name.png",
        "note": "Custom speaker name in opcode 0x03 (same nameplate & 31B CLogMsg buffer as chara_name)",
    },
    "script_choice": {
        "px": 164, "lines": 1, "max_bytes": 125,
        "shot": "work/qa/shots/box_script_choice.png",
        "note": "Choice bar interior x=46..214; 1 line; combined options of one 0x3A opcode <= 127B in CScriptChoice backlog concat",
    },
    "menu_caption": {
        "px": 999, "lines": 1, "max_bytes": 255,
        "shot": "work/qa/shots/box_menu_caption.png",
        "note": "Scrolling horizontal marquee ticker (adv_menu MenuCaption_00 & option MenuCaption_01); native pixel width via 0x020DEE64",
    },
    "item_caption": {
        "px": 208, "lines": 3, "max_bytes": 255,
        "shot": "work/qa/shots/box_item_caption.png",
        "note": "adv_item bottom box x=6..214 (clears BACK button at x=221); line 1 {c2}title{c1}, lines 2-3 body",
    },
    "extra_title": {
        "px": 154, "lines": 1, "max_bytes": 255,
        "shot": "work/qa/shots/box_extra_title.png",
        "note": "extra_mode episode list bar x=60..218; 1 line",
    },
    "free_battle_member": {
        "px": 94, "lines": 1, "max_bytes": 127,
        "shot": "work/qa/shots/box_free_battle_member.png",
        "note": "Summon Room Free Battle list x=118..216; 1 line (also interpolated into arm9_summon_confirm_fb %s)",
    },
    "examen_member": {
        "px": 78, "lines": 1, "max_bytes": 127,
        "shot": "work/qa/shots/box_examen_member.png",
        "note": "Summon Room Free Witch Check list x=135..216 (right of hat icon); 1 line (also in arm9_summon_confirm %s)",
    },
    "dic_data": {
        "px": 140, "lines": 1, "max_bytes": 127,
        "shot": "work/qa/shots/box_dic_data.png",
        "note": "witch_check top-screen book header, natively H_CENTER at x=128 between pink ribbons (x=56..200); 1 line",
    },
    "word_data": {
        "px": 192, "lines": 1, "max_bytes": 127,
        "shot": "work/qa/shots/box_word_data.png",
        "note": "witch_check top-screen word list x=32..228; 1 line, 127B slot; ASR katakana readings kept Japanese",
    },
    "arm9_yesno": {
        "px": 56, "lines": 1, "max_bytes": 31,
        "shot": "work/qa/shots/box_arm9_yesno.png",
        "note": "Yes/No dialog buttons (natively H_CENTER at button center, ~62px interior); 1 line",
    },
    "arm9_save_slot": {
        "px": 130, "lines": 1, "max_bytes": 35,
        "shot": "work/qa/shots/box_arm9_save_slot.png",
        "note": "Save slot row 1 (D13 0x020396A4/C8: col1 +0x09..+0x45 = 60px span / 57px budget, col2 +0x45..+0x77 = 50px span / 48px budget, col3 AM/PM/After <=60px, Clear/Corrupt <=130px; per-entry max in arm9.json)",
    },
    "arm9_dialog": {
        "px": 204, "lines": 3, "max_bytes": 127,
        "shot": "work/qa/shots/box_arm9_dialog.png",
        "note": "Save/Load/Init/Error/Interrupt/Gallery popups (confirm band x=44..248 = 204px; full-width error 240px); up to 3 lines",
    },
    "arm9_unlock": {
        "px": 192, "lines": 1, "max_bytes": 63,
        "shot": "work/qa/shots/box_arm9_unlock.png",
        "note": "CProcSystemSave unlock banner (202..250px wide, VWF H_CENTER via 0x0203BFB4/D0 patch); 1 line, 63B buffer",
    },
    "arm9_choice_hdr": {
        "px": 180, "lines": 1, "max_bytes": 31,
        "shot": "work/qa/shots/box_arm9_choice_hdr.png",
        "note": "Choice speaker header in adv_backlog (x=14..248); 1 line, 31B CLogMsg name buffer",
    },
    "arm9_bubble": {
        "px": 146, "lines": 1, "max_bytes": 63,
        "shot": "work/qa/shots/box_arm9_bubble.png",
        "note": "Kuro speech bubble in extra_mode (x=93..244 = 151px) & trial_select (x=16..210 = 194px); 1 line",
    },
    "arm9_summon_bubble": {
        "px": 196, "lines": 1, "max_bytes": 63,
        "shot": "work/qa/shots/box_arm9_summon_bubble.png",
        "note": "Summon Room bottom speech bubble (x=16..216 = 200px); 1 line",
    },
    "arm9_summon_confirm": {
        "px": 110, "lines": 1, "max_bytes": 127,
        "shot": "work/qa/shots/box_arm9_summon_confirm.png",
        "note": "Summon Room Free Witch Check confirm bubble (0x020983C8: line 1 '%s' right of hat icon x=135..246 = 111px interior / 110px budget, ExamenMember; line 2 x=116..246 = 128px; 0x80B sprintf buf)",
    },
    "arm9_summon_confirm_fb": {
        "px": 128, "lines": 1, "max_bytes": 127,
        "shot": "work/qa/shots/box_arm9_summon_confirm_fb.png",
        "note": "Summon Room Free Battle confirm bubble (0x020984C8: lines 1-2 x=116..246 = 130px interior / 128px budget, FreeBattleMember; 0x80B sprintf buf)",
    },
}

# Exact ARM9 VA -> (box_group, max_px) classification for all 53 translatable ARM9 strings
ARM9_BOX_BY_VA = {
    # Yes/No (3 copies)
    0x021118B8: ("arm9_yesno", 56),
    0x021118C0: ("arm9_yesno", 56),
    0x0211FA80: ("arm9_yesno", 56),
    0x0211FA88: ("arm9_yesno", 56),
    0x021219AC: ("arm9_yesno", 56),
    0x021219B4: ("arm9_yesno", 56),
    # Save slot labels (with exact per-column px limits!)
    0x02112220: ("arm9_save_slot", 130),  # データが壊れています
    0x02112238: ("arm9_save_slot", 130),  # クリアデータ
    0x0211224C: ("arm9_save_slot", 57),   # 最終話 (col 1, D13 +0x09..+0x45 = 60px span / 57px budget)
    0x02112254: ("arm9_save_slot", 57),   # 第%s話 (col 1, D13 +0x09..+0x45 = 60px span / 57px budget)
    0x0211225C: ("arm9_save_slot", 48),   # %s%s日目 (col 2, D13 +0x45..+0x77 = 50px span / 48px budget)
    0x02112268: ("arm9_save_slot", 48),   # 終了 (col 2, D13 +0x45..+0x77 = 50px span / 48px budget)
    0x02112270: ("arm9_save_slot", 60),   # 午前 (col 3)
    0x02112278: ("arm9_save_slot", 60),   # 午後 (col 3)
    0x02112280: ("arm9_save_slot", 60),   # 放課後 (col 3)
    # System/Save/Load/Error/Interrupt/Gallery popups
    0x02111D64: ("arm9_dialog", 240),
    0x02111DAC: ("arm9_dialog", 240),
    0x02111F08: ("arm9_dialog", 204),
    0x02111F9C: ("arm9_dialog", 204),
    0x02111FBC: ("arm9_dialog", 204),
    0x02111FD0: ("arm9_dialog", 204),
    0x02112044: ("arm9_dialog", 204),
    0x02112064: ("arm9_dialog", 204),
    0x02112078: ("arm9_dialog", 204),
    0x021124F0: ("arm9_dialog", 240),
    0x02112538: ("arm9_dialog", 240),
    0x02112680: ("arm9_dialog", 240),
    0x021126C8: ("arm9_dialog", 204),
    0x0211302C: ("arm9_dialog", 240),
    0x0211A5BC: ("arm9_dialog", 204),
    0x0211DA34: ("arm9_dialog", 204),
    0x0211ED7C: ("arm9_dialog", 204),
    # Unlock banners
    0x0211245C: ("arm9_unlock", 192),
    0x02112480: ("arm9_unlock", 236),
    0x021124AC: ("arm9_unlock", 220),
    0x021124D4: ("arm9_unlock", 192),
    # Choice header in backlog
    0x021163E4: ("arm9_choice_hdr", 180),
    # Kuro speech bubbles (extra_mode & trial_select)
    0x02114F58: ("arm9_bubble", 190),
    0x02118EB8: ("arm9_bubble", 146),
    0x02118ED0: ("arm9_bubble", 146),
    0x02118EEC: ("arm9_bubble", 146),
    # Summon Room bottom speech bubbles
    0x0211AA88: ("arm9_summon_bubble", 196),
    0x0211AAAC: ("arm9_summon_bubble", 196),
    0x0211AAD0: ("arm9_summon_bubble", 196),
    0x0211AAF4: ("arm9_summon_bubble", 196),
    0x0211AB08: ("arm9_summon_bubble", 196),
    0x0211AB28: ("arm9_summon_bubble", 196),
    # Summon Room confirmation bubbles (Free Witch Check at x=135/116 vs Free Battle at x=116/116)
    0x0211AB48: ("arm9_summon_confirm", 110),     # %s を (0x020983C8 x=135, ExamenMember)
    0x0211AB50: ("arm9_summon_confirm", 128),     # 呼び出しますですか？ (0x020983D8 x=116)
    0x0211AB68: ("arm9_summon_confirm", 128),     # 呼び出しますですか？ (0x02098440 x=117)
    0x0211AB80: ("arm9_summon_confirm_fb", 128),  # %s で (0x020984C8 x=116, FreeBattleMember)
    0x0211AB88: ("arm9_summon_confirm_fb", 128),  # ございますですか？ (0x020984D8 x=116)
    0x0211AB9C: ("arm9_summon_confirm_fb", 128),  # ございますですか？ (0x02098540 x=117)
}


def classify_entry(entry):
    """Return (box_group, max_px) for any translatable entry in script/*.json."""
    if entry["file"] == "arm9.bin":
        va = entry["va"]
        if va in ARM9_BOX_BY_VA:
            return ARM9_BOX_BY_VA[va]
        return "arm9_dialog", 204
    box = entry["box"]
    if box in ("script_msg", "trial_msg") and entry["file"].startswith("_Data/Script/Trial/"):
        return "trial_msg", BOXES["trial_msg"]["px"]
    return box, BOXES[box]["px"]
