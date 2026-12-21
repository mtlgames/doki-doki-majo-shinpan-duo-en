-- In-game String Viewer for Doki Doki Majo Shinpan! 2 Duo (NDS, YUOJ):
-- Boots cold into CProcAdvTalk, waits for the native dialogue box to open, then displays
-- every entry from VIEW_LIST (TSV: id<TAB>chara_id<TAB>hex_bytes) through the game's own
-- CMsgWindow / NNS_G2dTextCanvas renderer + TagCallback (0x02064BC8), logging "TEXT <id>"
-- for textcover.py and saving one screenshot per string.
--
-- Usage:
--   python -X utf8 tools/debug/viewer.py --rom rom/Doki*.nds --out work/qa/viewer --ids 0,1,2,3,4,5
-- Or directly via emu.py:
--   emu.py ROM --out DIR --script tools/debug/viewer.lua --var "VIEW_LIST='path/to/list.tsv'" --frames 3000
-- Lua 5.1 safe (DeSmuME).

local function peek(a) return memory.readbyte(a) end
local function poke(a, v) memory.writebyte(a, v) end
local function peek32(a) return memory.readdword(a) end
local function poke32(a, v) memory.writedword(a, v) end
local function poke16(a, v) memory.writeword(a, v) end

local CUR_PROC_PTR   = 0x0212C6B0
local CUR_PROC_ID    = 0x0212C6B4
local GD_BASE        = 0x0212C6B8
local SLOT_BASE      = 0x0212C92C
local CANVAS_DIRTY   = 0x02119FD8  -- 0x02119FD4 + 4: continuous canvas clear+draw+flush flag (0x02087F68)

local PROC_MAIN_TITLE = 0x03
local PROC_ADV_TALK   = 0x04

local function hex_to_bytes(hex)
  local t = {}
  for b in hex:gmatch("%x%x") do
    t[#t + 1] = tonumber(b, 16)
  end
  return t
end

local function load_list(path)
  local items = {}
  local f = assert(io.open(path, "r"), "viewer.lua: cannot open VIEW_LIST: " .. tostring(path))
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and not line:match("^#") then
      local id, cid, hex = line:match("^([^\t]+)\t([^\t]+)\t(.*)$")
      if not id then error("viewer.lua: bad TSV line: " .. line) end
      items[#items + 1] = {
        id = id,
        chara_id = tonumber(cid) or 0,
        bytes = hex_to_bytes(hex),
      }
    end
  end
  f:close()
  return items
end

if not VIEW_LIST or VIEW_LIST == "" then
  error("viewer.lua: VIEW_LIST global is required")
end
local ITEMS = load_list(VIEW_LIST)
if #ITEMS == 0 then
  error("viewer.lua: VIEW_LIST has 0 items")
end

local SETTLE_FRAMES = tonumber(VIEW_SETTLE) or 4
local NOSHOT = tonumber(VIEW_NOSHOT) or 0
local SHOT_EVERY = tonumber(VIEW_SHOT_EVERY) or 1
local state = "boot"
local title_wait = 0
local talk_wait = 0
local cur_idx = 0
local wait_draw = 0

local function show_item(cur_proc, item)
  local script_obj = cur_proc + 0x210
  local msg_obj = cur_proc + 0x318
  local b = item.bytes
  local len = #b
  if len > 127 then len = 127 end

  -- Clear source (0x04..0x83) and display (0x84..0x103) buffers
  for i = 0, 127 do
    poke(msg_obj + 0x04 + i, 0)
    poke(msg_obj + 0x84 + i, 0)
  end

  -- Write bytes and count lines (0x1B 0x01)
  local lines = 1
  for i = 1, len do
    poke(msg_obj + 0x04 + i - 1, b[i])
    poke(msg_obj + 0x84 + i - 1, b[i])
    if i < len and b[i] == 0x1B and b[i + 1] == 0x01 then
      lines = lines + 1
    end
  end

  -- Clear em-dash segment array (0x104..0x2FB, 0x2A entries x 12 bytes)
  for k = 0, 0x29 do
    poke32(msg_obj + 0x10C + k * 12, 0)
  end

  -- Mark message active and fully typed
  poke32(msg_obj + 0x00, 1)
  poke32(msg_obj + 0x2FC, len)
  poke32(msg_obj + 0x308, len)
  poke32(msg_obj + 0x30C, 1)
  poke(msg_obj + 0x32E, lines)

  -- Show dialogue window and configure speaker name tag
  poke32(script_obj + 0x438, 1)
  if item.chara_id > 0 then
    poke32(script_obj + 0x43C, 1)
    poke(script_obj + 0x454, item.chara_id - 1)
  else
    poke32(script_obj + 0x43C, 0)
  end

  -- Trigger Nitro2D text canvas clear + redraw on the next frame
  poke32(CANVAS_DIRTY, 1)
end

L.on_frame(function(n)
  local pid = peek(CUR_PROC_ID)
  if state == "boot" then
    if pid == PROC_MAIN_TITLE then
      title_wait = title_wait + 1
      if title_wait >= 30 then
        -- Warp cleanly into Chapter 00 AdvTalk (01_0_000.dat) to open the real dialogue box
        poke(SLOT_BASE + 0x12DB, 0)       -- SLOT_CHAPTER = 0
        poke(SLOT_BASE + 0x12D9, 0)       -- SLOT_DAY = 0
        poke(SLOT_BASE + 0x12DA, 0)       -- SLOT_TIME = 0
        poke(GD_BASE + 0x156C, 0)         -- GD_SCRIPT_TYPE = 0
        poke(SLOT_BASE + 0x012C, 1)       -- SLOT_LOC = 1
        poke(GD_BASE + 0x1574, 0)         -- GD_SCRIPT_SUB = 0
        poke(GD_BASE + 0x158E, 0)
        poke(GD_BASE + 0x158F, 0)
        poke(GD_BASE + 0x1590, 0)
        poke32(GD_BASE + 0x1570, 0)
        poke32(GD_BASE + 0x1588, 1)       -- GD_LOAD_FLAG = 1
        poke16(GD_BASE + 0x158C, 0)       -- GD_SCRIPT_ID = 0
        local cur = peek32(CUR_PROC_PTR)
        if cur ~= 0 then poke32(cur + 8, PROC_ADV_TALK) end
        state = "wait_talk"
        L.log("VIEWER_WARP frame " .. n)
      end
    end
  elseif state == "wait_talk" then
    if pid == PROC_ADV_TALK then
      talk_wait = talk_wait + 1
      local cur = peek32(CUR_PROC_PTR)
      if cur ~= 0 and talk_wait >= 140 then
        local msg_obj = cur + 0x318
        if peek32(msg_obj + 0x30C) == 1 then
          state = "show"
          cur_idx = 1
          show_item(cur, ITEMS[cur_idx])
          wait_draw = SETTLE_FRAMES
          L.log("VIEWER_READY frame " .. n)
        end
      end
    end
  elseif state == "show" then
    wait_draw = wait_draw - 1
    if wait_draw <= 0 then
      local item = ITEMS[cur_idx]
      local safe = item.id:gsub("[^%w_%-]", "_")
      L.log("TEXT " .. item.id)
      if NOSHOT == 0 and (SHOT_EVERY <= 1 or ((cur_idx - 1) % SHOT_EVERY == 0)) then
        L.shot(string.format("v%05d_%s.png", cur_idx, safe))
      end
      cur_idx = cur_idx + 1
      if cur_idx > #ITEMS then
        L.log("VIEWER_DONE " .. #ITEMS .. " frame " .. n)
        state = "done"
        L.stop()
      else
        local cur = peek32(CUR_PROC_PTR)
        show_item(cur, ITEMS[cur_idx])
        wait_draw = SETTLE_FRAMES
      end
    end
  end
end)
