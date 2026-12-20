# Save File Layout (`Doki Doki Majo Shinpan! 2 Duo`, YUOJ)

Verified directly from `arm9.bin` backup I/O (`0x02086990..0x02087700`) and Backup Manager (`0x02051FCC..0x02053700`) plus live game-written `.dsv` verification.

## Container Format
- **Raw backup size:** `0x10000` (65,536 bytes = 64 KiB EEPROM/Flash).
- **DeSmuME `.dsv`:** 65,536 raw bytes followed by DeSmuME's 122-byte footer (`65,658` bytes total). Preserve the trailing footer verbatim when editing `.dsv` files.
- **Checksum (`0x02086C78`):** Simple unsigned 32-bit little-endian sum of all preceding bytes in the block:
  `checksum = sum(data[0:N]) & 0xFFFFFFFF`.

## Top-Level Sections (Offsets in Raw Backup)

| Offset | Size | Section | Notes |
|---|---:|---|---|
| `0x0000` | `0x000C` | Magic Header | ASCII `"-DOKI-MAJO-2"` (12 bytes) |
| `0x000C` | `0x0030` | Config (`OPT`) | Double-buffered (`2 × 0x10` B) |
| `0x003C` | `0x04F8` | System (`SYS`) | Double-buffered (`2 × 0x274` B); global unlocks, gallery, rankings |
| `0x0534` | `0x2608 × 6` | Save Slots `0..5` | 6 slots at `0x0534 + slot * 0x2608`; each double-buffered (`2 × 0x12FC` B) |
| `0xE964` | `0x169C` | Unused tail | Zero-padded to `0x10000` |

## Double-Buffered Section Structure
Every section (`CFG`, `SYS`, and each `SLOT[0..5]`) uses the same wrapper:
1. `+0x00` (8 bytes): **Valid header** — `u32 valid` (`1` = populated, `0` = empty), `u32 checksum(valid_bytes[0:4])`.
2. `+0x08` (8 bytes): **Bank selector** — `u32 active_bank` (`0` or `1`), `u32 checksum(bank_bytes[0:4])`.
3. `+0x10` (`bank_size` bytes): **Bank 0** — `payload[bank_size - 8]`, `u32 valid` (`1`), `u32 checksum(bank[0 : bank_size - 4])`.
4. `+0x10 + bank_size` (`bank_size` bytes): **Bank 1** — identical format.

| Section | Base Offset | `bank_size` | `payload_size` | Checksummed Bytes |
|---|---:|---:|---:|---:|
| Config (`OPT`) | `0x000C` | `0x0010` | `0x0008` | `0x000C` |
| System (`SYS`) | `0x003C` | `0x0274` | `0x026C` | `0x0270` |
| Save Slot `i` (`0..5`) | `0x0534 + i * 0x2608` | `0x12FC` | `0x12F4` | `0x12F8` |

## Payload Field Maps (Match `CGameData` RAM `0x0212C6B8` 1:1)

### Config (`OPT`, `0x08` bytes, RAM `0x0212C6B8`)
- `+0x00` (`u8`): Search touch mode (`0` = Single, `1` = Double)
- `+0x01` (`u8`): Double-touch speed (`0` = Slow, `1` = Normal, `2` = Fast)
- `+0x02` (`u8`): Witch Check display mode (`0` = Split, `1` = Linked)
- `+0x03..+0x07` (`u8[5]`): BGM / SE / Voice / Message sound settings

### System / Unlocks (`SYS`, `0x26C` bytes, RAM `0x0212C6C0`)
- `+0x000..+0x1CB`: Survival & Free Witch Trial high-score tables
- `+0x1CC` (`u8`): Unlock flag 1 (Extra / Gallery menu on title)
- `+0x1CD` (`u8`): Unlock flag 2 (Survival mode on title)
- `+0x1CE` (`u8`): Unlock flag 3 (Free Witch Check on title)
- `+0x1CF` (`u8`): Unlock flag 4 (Free Battle on title)
- `+0x1D0..+0x1ED` (`u8[30]`): Extra Episode unlock flags (`1` = unlocked)
- `+0x1EE..+0x251` (`u8[100]`): Gallery CG unlock flags (`1` = unlocked)
- `+0x252..+0x269` (`u8[24]`): Survival Rank Title unlock flags (`1` = unlocked)
- `+0x26A` (`u8`): Game Clear global flag (`1` = cleared)

### Save Slot (`SLOT`, `0x12F4` bytes, RAM `0x0212C92C`)
- `+0x0000..+0x012B`: Story / event flags array
- `+0x012C` (`u8`): Current room/location ID
- `+0x01F4..+0x0202` (`u8[15]`): Inventory evidence item IDs (`1..34`)
- `+0x02A3..+0x1242`: Scene/character script state flags
- `+0x12D0` (`u64`): Play time ticks
- `+0x12D8` (`u8`): Inventory item count
- `+0x12D9` (`u8`): Day (0-based: `0` = Day 1 / `01日目`, `1` = Day 2 / `02日目`, …)
- `+0x12DA` (`u8`): Time of day (`0` = Morning `午前`, `1` = Afternoon `午後`, `2` = After School `放課後`)
- `+0x12DB` (`u8`): Chapter (0-based: `0` = Ch 1 / `第1話`, …, `7` = Final Ch / `最終話`)
- `+0x12DC` (`u8`): Clear data flag (`1` = `クリアデータ`)
- `+0x12DD` (`u8`): Chapter-end flag (`1` = `終了`)
- `+0x12DE` (`u8`): Sub-chapter / stage index
- `+0x12DF` (`u8`): Current boss ID (`0..16`)
