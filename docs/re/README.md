# Reverse-engineering notes

One file per subsystem. Every finding is marked **verified** (with how it was proven) or **guess** (with why).
Addresses are for the clean Japanese dump in `rom.sha1` (`DOKIMAJO2` / `YUOJ`, 256 MiB, SHA-1 in `rom.sha1`).

| File | Covers | State |
|---|---|---|
| [rom-and-memory.md](rom-and-memory.md) | Prior work, NDS header, NitroFS layout, ARM9 memory map, free space, `CProc*` game states | verified |
| [text.md](text.md) | Encoding, `font.NFTR` & VWF, typewriter stepper, `0x1B` control codes, script bytecode (197 opcodes), `PackScript`, `.dat` text tables, ARM9 strings | verified |
| [graphics.md](graphics.md) | Graphics formats (`.NCGR`/`.NCBR`/`.NSCR`/`.NCER`/`.NCLR`/`.dat`) and full graphics-text survey | verified |
