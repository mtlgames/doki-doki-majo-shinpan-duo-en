-- Debug warp for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ):
-- From a cold boot, wait for CProcMainTitle (current_proc_id == 0x03), write one scene's RAM,
-- trigger a native CProc transition via [current_proc + 8] = next_proc_id, and optionally
-- send post-warp inputs (buttons/touch) to open submenus or list entries.
--
--   python -X utf8 "$(python tools/skill.py)/scripts/emu.py" rom/Doki*.nds --out work/qa/warp \
--       --script tools/debug/warp.lua --var "SCENE='ch1_card'" --frames 1320 --sheet
--
-- Options, each --var NAME=1:
--   GOD=1    pin player HP in boss battles (CProcBoss / FreeBattle / SurvivalMode)
--   FAST=1   instant dialogue typewriter completion
--   UNLOCK=1 unlock all Extra / Gallery / Survival / Free modes in system RAM
--
-- scene_states.py regen passes SCENE_FLAG / SCENE_VAL (RAM byte proving the scene is reached):
-- this logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>" whenever that check flips.
-- Lua 5.1 safe (DeSmuME).

local function peek(a)
  return memory.readbyte(a)
end
local function poke(a, v)
  memory.writebyte(a, v)
end
local function peek16(a)
  return memory.readword(a)
end
local function poke16(a, v)
  memory.writeword(a, v)
end
local function peek32(a)
  return memory.readdword(a)
end
local function poke32(a, v)
  memory.writedword(a, v)
end

-- Core engine addresses (verified from arm9.bin)
local CUR_PROC_PTR  = 0x0212C6B0  -- CProc* current_proc
local CUR_PROC_ID   = 0x0212C6B4  -- u32 current_proc_id (0x00..0x1D)
local GD_BASE       = 0x0212C6B8  -- CGameData singleton
local SYS_BASE      = 0x0212C6C0  -- System / global unlocks (GD + 0x0008)
local SLOT_BASE     = 0x0212C92C  -- Active save slot data   (GD + 0x0274)

-- Key GameData fields
local GD_SCRIPT_TYPE  = GD_BASE + 0x156C   -- u8  script chara folder id
local GD_SCRIPT_DIR   = GD_BASE + 0x1570   -- u32 script dir / flag
local GD_SCRIPT_SUB   = GD_BASE + 0x1574   -- u8  script sub-index
local GD_LOGUE_ID     = GD_BASE + 0x1575   -- u8  logue script selector (0=opening)
local GD_LOAD_FLAG    = GD_BASE + 0x1588   -- u32 1 = load ScriptCharaData directly
local GD_SCRIPT_ID    = GD_BASE + 0x158C   -- u16 script id
local GD_SCENE_A      = GD_BASE + 0x158E   -- u8  SceneData / ScriptSceneData dir A
local GD_SCENE_B      = GD_BASE + 0x158F   -- u8  SceneData / ScriptSceneData dir B
local GD_SCENE_C      = GD_BASE + 0x1590   -- u8  SceneData / ScriptSceneData file C
local GD_MOVE_AREA    = GD_BASE + 0x1591   -- u8  AdvMove area id (0..6)
local GD_MOVE_ROOM    = GD_BASE + 0x1592   -- u8  AdvMove room id
local GD_TRIAL_CHARA  = GD_BASE + 0x1598   -- u8  Trial character id (0..9)
local GD_WITCH_ID     = GD_BASE + 0x1599   -- u8  WitchCheck id (0..33)
local GD_MAP_CURSOR   = GD_BASE + 0x15A0   -- u8  AdvMapMove cursor area
local GD_PREV_PROC    = GD_BASE + 0x15A4   -- s16 previous proc id

local SLOT_LOC        = SLOT_BASE + 0x012C -- u8  location/room
local SLOT_ITEMS      = SLOT_BASE + 0x01F4 -- u8[..] item flags
local SLOT_DAY        = SLOT_BASE + 0x12D9 -- u8  day
local SLOT_TIME       = SLOT_BASE + 0x12DA -- u8  time of day (0=AM, 1=PM, 2=After School)
local SLOT_CHAPTER    = SLOT_BASE + 0x12DB -- u8  chapter (0..7)
local SLOT_CLEAR_FLG  = SLOT_BASE + 0x12DC -- u8  clear/logue flag
local SLOT_BOSS_ID    = SLOT_BASE + 0x12DF -- u8  boss id (0..16)

-- Process IDs (0x02072CA8 switch table)
local PROC = {
  BOOT_LOAD     = 0x00,
  BACKUP_INIT   = 0x01,
  LOGO          = 0x02,
  MAIN_TITLE    = 0x03,
  ADV_TALK      = 0x04,
  ADV_MAP_MOVE  = 0x05,
  ADV_MOVE      = 0x06,
  BOSS          = 0x07,
  TRIAL         = 0x08,
  SAVE          = 0x09,
  CH_END_SAVE   = 0x0A,
  LOAD          = 0x0B,
  TITLE_LOAD    = 0x0C,
  LOGUE         = 0x0D,
  CHAPTER_TITLE = 0x0E,
  GAME_OVER     = 0x0F,
  TRIAL_SELECT  = 0x10,
  SURVIVAL_RANK = 0x11,
  EXTRA_MODE    = 0x12,
  SURVIVAL_MODE = 0x13,
  SYSTEM_SAVE   = 0x14,
  STAFF_ROLL    = 0x15,
  CLEAR_SAVE    = 0x16,
  WITCH_CHECK   = 0x17,
  GALLERY       = 0x18,
  FREE_TRIAL    = 0x19,
  FREE_BATTLE   = 0x1A,
  SURVIVAL_SAVE = 0x1B,
  TRIAL_SAVE    = 0x1C,
  OPTION        = 0x1D,
}

-- PROJECT 1: Safe screen = CProcMainTitle (0x03) after boot/logos finish
local SAFE_ADDR, SAFE_VAL = CUR_PROC_ID, PROC.MAIN_TITLE

local function unlock_all_sys()
  poke(SYS_BASE + 0x1CC, 1)
  poke(SYS_BASE + 0x1CD, 1)
  poke(SYS_BASE + 0x1CE, 1)
  poke(SYS_BASE + 0x1CF, 1)
  for i = 0, 0x1D do poke(SYS_BASE + 0x1D0 + i, 1) end  -- Extra episodes
  for i = 0, 0x63 do poke(SYS_BASE + 0x1EE + i, 1) end  -- Gallery CGs
  for i = 0, 0x17 do poke(SYS_BASE + 0x252 + i, 1) end  -- Survival rank titles
  poke(SYS_BASE + 0x26A, 1)
end

local function give_sample_items()
  -- Give evidence items (ids 1..8) so Item/Evidence menu & descriptions are populated
  for i = 0, 7 do poke(SLOT_ITEMS + i, i + 1) end
  poke(SLOT_BASE + 0x12D8, 8)
end

-- PROJECT 2: Scene definitions
-- Each entry:
--   proc   = target PROC.* id
--   writes = { [addr] = byte_val, ... }
--   fn     = optional setup function (for 16/32-bit writes or loops)
--   inputs = optional list of { start_dt, end_dt, keys = {A=true,...}, touch = {x, y} }
--            where dt = frames elapsed since WARP
local SCENES = {
  -- Title & System Menus
  title = {
    proc = PROC.MAIN_TITLE,
    fn = function() unlock_all_sys() end,
  },
  option = {
    proc = PROC.OPTION,
  },
  option_sound = {
    proc = PROC.OPTION,
    route = { { 180, "-" }, { 8, "t184,34" }, { 60, "-" } },
  },
  title_load = {
    proc = PROC.TITLE_LOAD,
  },
  save_menu = {
    proc = PROC.SAVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0 },
  },
  load_menu = {
    proc = PROC.LOAD,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0 },
  },
  ch_end_save = {
    proc = PROC.CH_END_SAVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 2 },
  },
  clear_save = {
    proc = PROC.CLEAR_SAVE,
    writes = { [SLOT_CHAPTER] = 7, [SLOT_CLEAR_FLG] = 1 },
  },

  -- Prologue & Chapter Title Cards (all 8 chapters: 0..7)
  prologue = {
    proc = PROC.LOGUE,
    writes = { [SLOT_CHAPTER] = 0, [GD_LOGUE_ID] = 0 },
  },
  ch1_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 0 } },
  ch2_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 1 } },
  ch3_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 2 } },
  ch4_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 3 } },
  ch5_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 4 } },
  ch6_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 5 } },
  ch7_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 6 } },
  ch8_card = { proc = PROC.CHAPTER_TITLE, writes = { [SLOT_CHAPTER] = 7 } },

  -- Adventure Dialogue, Choice Box, Backlog, Room Search, Area Map, Room Move & Submenus
  adv_talk = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 1, [GD_SCRIPT_SUB] = 0,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 0, [GD_SCENE_C] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 1)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 150, "-" }, { 6, "a" }, { 90, "-" } },
  },
  adv_choice = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 14, [GD_SCRIPT_SUB] = 3,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 0, [GD_SCENE_C] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 1)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = {
      { 220, "-" }, { 6, "a" }, { 60, "-" },
    },
  },
  adv_backlog = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 1, [GD_SCRIPT_SUB] = 0,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 0, [GD_SCENE_C] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 1)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 150, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" }, { 6, "start" }, { 60, "-" } },
  },
  adv_search = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 1, [GD_SCRIPT_SUB] = 0,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 2, [GD_SCENE_C] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 0)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 180, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" } },
  },
  adv_map = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 0 },
    fn = function() give_sample_items() end,
  },
  -- area map entered on day 12 in the afternoon / after school: the day banner's two layouts (tools/gfx_dayinfo.py)
  day_am = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 12, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 0 },
  },
  day_pm = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 12, [SLOT_TIME] = 1, [GD_MAP_CURSOR] = 0 },
  },
  day_after = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 12, [SLOT_TIME] = 2, [GD_MAP_CURSOR] = 0 },
  },
  adv_menu = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 0 },
    fn = function() give_sample_items() end,
    route = { { 200, "-" }, { 8, "t238,176" }, { 60, "-" } },
  },
  adv_item = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 0 },
    fn = function() give_sample_items() end,
    route = { { 200, "-" }, { 8, "t238,176" }, { 60, "-" }, { 8, "t184,62" }, { 90, "-" } },
  },
  adv_move = {
    proc = PROC.ADV_MOVE,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_MOVE_AREA] = 0, [GD_MOVE_ROOM] = 0,
    },
    fn = function() give_sample_items() end,
  },

  -- Core Gameplay Modes
  witch_check = {
    proc = PROC.WITCH_CHECK,
    writes = { [SLOT_CHAPTER] = 0, [GD_WITCH_ID] = 0 },
  },
  trial = {
    proc = PROC.TRIAL,
    writes = { [SLOT_CHAPTER] = 0, [GD_TRIAL_CHARA] = 0 },
    fn = function() give_sample_items() end,
  },
  trial_select = {
    proc = PROC.TRIAL_SELECT,
    fn = function() unlock_all_sys() end,
  },
  boss = {
    proc = PROC.BOSS,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_BOSS_ID] = 0 },
    fn = function() poke16(GD_PREV_PROC, PROC.ADV_TALK) end,
  },

  -- Extras, Gallery, Survival, Free Modes, Game Over, Credits
  extra_mode = {
    proc = PROC.EXTRA_MODE,
    fn = function() unlock_all_sys() end,
  },
  extra_entry = {
    proc = PROC.EXTRA_MODE,
    fn = function() unlock_all_sys() end,
    route = { { 200, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 120, "-" } },
  },
  gallery = {
    proc = PROC.GALLERY,
    fn = function() unlock_all_sys() end,
  },
  gallery_entry = {
    proc = PROC.GALLERY,
    fn = function() unlock_all_sys() end,
    route = { { 200, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" } },
  },
  free_trial = {
    proc = PROC.FREE_TRIAL,
    writes = { [GD_TRIAL_CHARA] = 0 },
    fn = function() unlock_all_sys() end,
  },
  free_battle = {
    proc = PROC.FREE_BATTLE,
    writes = { [SLOT_BOSS_ID] = 0 },
    fn = function() unlock_all_sys() end,
  },
  survival_mode = {
    proc = PROC.SURVIVAL_MODE,
    writes = { [SLOT_BOSS_ID] = 0 },
    fn = function() unlock_all_sys() end,
  },
  survival_rank = {
    proc = PROC.SURVIVAL_RANK,
    fn = function() unlock_all_sys() end,
  },
  survival_titles = {
    proc = PROC.SURVIVAL_RANK,
    fn = function() unlock_all_sys() end,
    route = { { 200, "-" }, { 6, "r" }, { 60, "-" } },
  },
  gameover = {
    proc = PROC.GAME_OVER,
    fn = function() poke16(GD_PREV_PROC, PROC.BOSS) end,
  },
  credits = {
    proc = PROC.STAFF_ROLL,
    writes = { [SLOT_CHAPTER] = 7 },
  },

  -- Phase 5 box-measuring / UI popup scenes
  save_confirm = {
    proc = PROC.SAVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0 },
    route = { { 180, "-" }, { 6, "a" }, { 90, "-" } },
  },
  system_unlock = {
    proc = PROC.SYSTEM_SAVE,
    writes = { [SLOT_CHAPTER] = 7, [SLOT_CLEAR_FLG] = 1 },
    unlock_flag_off = 0xC53C,
  },
  trial_msg = {
    proc = PROC.TRIAL,
    writes = { [SLOT_CHAPTER] = 0, [GD_TRIAL_CHARA] = 0 },
    fn = function() give_sample_items() end,
    route = {
      { 220, "-" },
      { 8, "t46,176" }, { 20, "-" },
      { 8, "t128,70" }, { 40, "-" },
      { 8, "t128,120" }, { 40, "-" },
      { 8, "t16,176" }, { 20, "-" },
      { 30, "t128,100" }, { 40, "-" },
    },
  },
  summon_examen = {
    proc = PROC.ADV_MOVE,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_MOVE_AREA] = 5, [GD_MOVE_ROOM] = 0,
    },
    fn = function() unlock_all_sys() end,
  },
  summon_battle = {
    proc = PROC.ADV_MOVE,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_MOVE_AREA] = 6, [GD_MOVE_ROOM] = 0,
    },
    fn = function() unlock_all_sys() end,
  },
  adv_choice_backlog = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 14, [GD_SCRIPT_SUB] = 3,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 0, [GD_SCENE_C] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 1)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = {
      { 220, "-" }, { 6, "a" }, { 60, "-" },
      { 6, "down" }, { 20, "-" }, { 6, "a" }, { 60, "-" },
      { 6, "a" }, { 60, "-" }, { 6, "start" }, { 60, "-" },
    },
  },
  free_battle_select = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 3,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 90, [GD_SCRIPT_SUB] = 3,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 0, [GD_SCENE_C] = 0,
    },
    fn = function()
      unlock_all_sys()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 1)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 240, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 90, "-" } },
  },
  examen_select = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 3,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 91, [GD_SCRIPT_SUB] = 3,
      [GD_SCENE_A] = 0, [GD_SCENE_B] = 0, [GD_SCENE_C] = 0,
    },
    fn = function()
      unlock_all_sys()
      poke32(GD_SCRIPT_DIR, 0)
      poke32(GD_LOAD_FLAG, 1)
      poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 240, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 90, "-" } },
  },
  prologue_custom = {
    proc = PROC.LOGUE,
    writes = { [SLOT_CHAPTER] = 0, [GD_LOGUE_ID] = 0 },
    route = {
      { 260, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" },
      { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" },
    },
  },

  -- Phase 8 graphics-survey & flow coverage scenes (all 28 redrawn graphics rows)
  adv_data = {
    proc = PROC.ADV_MAP_MOVE,
    writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 0 },
    fn = function() give_sample_items() end,
    route = { { 200, "-" }, { 8, "t238,176" }, { 60, "-" }, { 8, "t72,62" }, { 90, "-" } },
  },
  trial_item = {
    proc = PROC.TRIAL,
    writes = { [SLOT_CHAPTER] = 0, [GD_TRIAL_CHARA] = 0 },
    fn = function() give_sample_items() end,
    route = { { 220, "-" }, { 8, "t144,176" }, { 90, "-" } },
  },
  adv_map_1 = { proc = PROC.ADV_MAP_MOVE, writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 1 } },
  adv_map_2 = { proc = PROC.ADV_MAP_MOVE, writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 2 } },
  adv_map_3 = { proc = PROC.ADV_MAP_MOVE, writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 3 } },
  adv_map_4 = { proc = PROC.ADV_MAP_MOVE, writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 4 } },
  adv_map_5 = { proc = PROC.ADV_MAP_MOVE, writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 5 } },
  adv_map_6 = { proc = PROC.ADV_MAP_MOVE, writes = { [SLOT_CHAPTER] = 0, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MAP_CURSOR] = 6 } },
  adv_move_a1 = { proc = PROC.ADV_MOVE, writes = { [SLOT_CHAPTER] = 1, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MOVE_AREA] = 1, [GD_MOVE_ROOM] = 0 } },
  adv_move_a2 = { proc = PROC.ADV_MOVE, writes = { [SLOT_CHAPTER] = 2, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MOVE_AREA] = 2, [GD_MOVE_ROOM] = 0 } },
  adv_move_a3 = { proc = PROC.ADV_MOVE, writes = { [SLOT_CHAPTER] = 3, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MOVE_AREA] = 3, [GD_MOVE_ROOM] = 0 } },
  adv_move_a4 = { proc = PROC.ADV_MOVE, writes = { [SLOT_CHAPTER] = 4, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MOVE_AREA] = 4, [GD_MOVE_ROOM] = 0 } },
  adv_move_a5 = { proc = PROC.ADV_MOVE, writes = { [SLOT_CHAPTER] = 5, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MOVE_AREA] = 5, [GD_MOVE_ROOM] = 0 } },
  adv_move_a6 = { proc = PROC.ADV_MOVE, writes = { [SLOT_CHAPTER] = 6, [SLOT_DAY] = 1, [SLOT_TIME] = 0, [GD_MOVE_AREA] = 6, [GD_MOVE_ROOM] = 0 } },
  boss_sophy = {
    proc = PROC.BOSS,
    writes = { [SLOT_CHAPTER] = 1, [SLOT_BOSS_ID] = 1 },
    fn = function() poke16(GD_PREV_PROC, PROC.ADV_TALK) end,
  },
  boss_kamome = {
    proc = PROC.BOSS,
    writes = { [SLOT_CHAPTER] = 2, [SLOT_BOSS_ID] = 2 },
    fn = function() poke16(GD_PREV_PROC, PROC.ADV_TALK) end,
  },
  boss_nami = {
    proc = PROC.BOSS,
    writes = { [SLOT_CHAPTER] = 3, [SLOT_BOSS_ID] = 3 },
    fn = function() poke16(GD_PREV_PROC, PROC.ADV_TALK) end,
  },
  boss_rekka = {
    proc = PROC.BOSS,
    writes = { [SLOT_CHAPTER] = 4, [SLOT_BOSS_ID] = 4 },
    fn = function() poke16(GD_PREV_PROC, PROC.ADV_TALK) end,
  },
  cg_53 = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 7, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 99, [SLOT_LOC] = 0, [GD_SCRIPT_SUB] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0); poke32(GD_LOAD_FLAG, 1); poke16(GD_SCRIPT_ID, 32)
    end,
    route = { { 180, "-" }, { 6, "a" }, { 60, "-" }, { 6, "a" }, { 60, "-" } },
  },
  cg_28 = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 8, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 13, [SLOT_LOC] = 0, [GD_SCRIPT_SUB] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0); poke32(GD_LOAD_FLAG, 1); poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 180, "-" }, { 6, "a" }, { 45, "-" }, { 6, "a" }, { 45, "-" }, { 6, "a" }, { 60, "-" } },
  },
  cg_57 = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 4, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 19, [GD_SCRIPT_SUB] = 3,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0); poke32(GD_LOAD_FLAG, 1); poke16(GD_SCRIPT_ID, 0)
    end,
    route = { { 180, "-" }, { 6, "a" }, { 45, "-" }, { 6, "a" }, { 45, "-" }, { 6, "a" }, { 60, "-" } },
  },
  cg_33_50 = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 2, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 14, [SLOT_LOC] = 1, [GD_SCRIPT_SUB] = 0,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0); poke32(GD_LOAD_FLAG, 1); poke16(GD_SCRIPT_ID, 0)
    end,
    route = {
      { 180, "-" },
      { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" },
      { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" },
      { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" },
      { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" }, { 6, "a" }, { 35, "-" },
      { 6, "a" }, { 60, "-" },
    },
  },
  item_card_99_26 = {
    proc = PROC.ADV_TALK,
    writes = {
      [SLOT_CHAPTER] = 6, [SLOT_DAY] = 1, [SLOT_TIME] = 0,
      [GD_SCRIPT_TYPE] = 0, [SLOT_LOC] = 12, [GD_SCRIPT_SUB] = 3,
    },
    fn = function()
      poke32(GD_SCRIPT_DIR, 0); poke32(GD_LOAD_FLAG, 1); poke16(GD_SCRIPT_ID, 0)
    end,
    route = {
      { 180, "-" },
      { 6, "a" }, { 45, "-" }, { 6, "a" }, { 45, "-" },
      { 6, "a" }, { 45, "-" }, { 6, "a" }, { 60, "-" },
    },
  },
  witch_check_yesno = {
    proc = PROC.WITCH_CHECK,
    writes = { [SLOT_CHAPTER] = 0, [GD_WITCH_ID] = 0 },
    route = {
      { 220, "-" }, { 6, "a" }, { 90, "-" }, { 6, "a" }, { 90, "-" }, { 6, "a" }, { 90, "-" },
    },
  },
}

-- PROJECT 3: Trigger a clean native CProc transition
local function trigger(target_proc)
  local cur = peek32(CUR_PROC_PTR)
  if cur ~= 0 then
    poke32(cur + 8, target_proc)
  end
end

-- PROJECT 4: Opt-in cheats applied every frame
local function cheats()
  if UNLOCK then
    unlock_all_sys()
  end
  if FAST then
    local pid = peek(CUR_PROC_ID)
    if pid == PROC.ADV_TALK or pid == PROC.LOGUE then
      local cur = peek32(CUR_PROC_PTR)
      if cur ~= 0 then
        local msg = cur + 0x318
        local src_len = peek32(msg + 0x2FC)
        local done = peek32(msg + 0x30C)
        if src_len > 0 and src_len < 128 and done == 0 then
          for i = 0, src_len do
            poke(msg + 0x84 + i, peek(msg + 0x04 + i))
          end
          poke32(msg + 0x308, src_len)
          poke32(msg + 0x30C, 1)
          poke32(0x02119FD8, 1) -- force Nitro2D canvas redraw after instant-type completion
        end
      end
    end
  end
  if GOD then
    local pid = peek(CUR_PROC_ID)
    if pid == PROC.BOSS or pid == PROC.FREE_BATTLE or pid == PROC.SURVIVAL_MODE then
      local cur = peek32(CUR_PROC_PTR)
      if cur ~= 0 then
        -- CProcBoss + 0x0C -> CBossInfo; pin Akuji HP if initialized
        local info = peek32(cur + 0x0C)
        if info >= 0x02000000 and info < 0x02400000 then
          local max_hp = peek16(info + 0x6A)
          if max_hp > 0 and max_hp < 10000 then
            poke16(info + 0x68, max_hp)
          end
        end
      end
    end
  end
end

local warped = SCENE == nil or SCENE == ""
if not warped and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local warp_frame = nil
local last
local last_pid = -1
local wait_title_settle = 0
local unlock_poked = false

L.on_frame(function(n)
  cheats()
  local pid = peek(CUR_PROC_ID)
  if pid ~= last_pid then
    L.log(string.format("PROC 0x%02X frame %d", pid, n))
    last_pid = pid
  end
  if warped and not unlock_poked and SCENE and SCENES[SCENE] and SCENES[SCENE].unlock_flag_off then
    if pid == SCENES[SCENE].proc then
      local cur = peek32(CUR_PROC_PTR)
      if cur ~= 0 then
        poke32(cur + SCENES[SCENE].unlock_flag_off, 1)
        unlock_poked = true
      end
    end
  end
  if not warped and pid == SAFE_VAL then
    wait_title_settle = wait_title_settle + 1
    if wait_title_settle >= 30 then
      local s = SCENES[SCENE]
      if s.writes then
        for a, v in pairs(s.writes) do poke(a, v) end
      end
      if s.fn then s.fn() end
      if s.proc ~= nil and (s.proc ~= PROC.MAIN_TITLE or SCENE == "title") then
        trigger(s.proc)
      end
      if s.route then
        for _, step in ipairs(s.route) do
          L.press(step[2], step[1])
        end
      end
      warped = true
      warp_frame = n
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
