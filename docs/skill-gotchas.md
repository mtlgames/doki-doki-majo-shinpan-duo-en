# Skill Gotchas

- `references/emulator-qa.md`: Under DeSmuME (`desmume_lib.lua`), calling `joypad.set` / `stylus.set` from `L.on_frame` is overwritten on the next frame by the driver's own `emu.registerbefore` input loop (and `joypad.set` takes a single table argument, not `(1, table)`). Use `L.press(spec, frames)` (or `L.on_before`) from `warp.lua` to queue post-warp inputs, and note `L.press` appends after any `--route`/`--route-str` steps.
