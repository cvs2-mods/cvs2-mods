# CvS2 PRO (`cvs2-pro`)

**Capcom vs. SNK 2 PRO is the work of [Justin Gibbins](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/).**
It back-ports the key fixes of CvS2 EO to the PS2 version, builds roll cancelling into the system instead of removing
it, fixes outstanding bugs and cleans up the text. This plugin brings it to the Capcom vs. SNK 2 native port, and is
redistributed with the author's permission. For the full change list and the original PS2 patch, see
[the PRO page on Romhack Plaza](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/).

## Install

1. Download `cvs2-pro-<version>.zip` from the [latest release](https://github.com/cvs2-mods/cvs2-mods/releases/latest) and unzip it. It holds one
   folder, `cvs2-pro`.
2. Move that folder into the port's plugin folder, `<save dir>/plugins/` (macOS:
   `~/Library/Application Support/cvs2/plugins/`).
3. Turn it on in the launcher, or in `<save dir>/plugins.json`: `{"format": 1, "enabled": ["cvs2-pro"]}`.

It is a gameplay plugin: it runs in the native port, not the recomp player. `game.log` shows
`[boot] gameplay plugin cvs2-pro, rules rules.wasm (13 hooks), 78 data patches` when it is active. The plugin
carries the PRO game logic as a rule module (`rules.wasm`, 13 game functions) and the PRO data (41 AFS02 entries
and the ELF data patches). It needs a port with rule-module support (`min_engine` 2).

## How the release is built

`scripts/release.py` builds `rules.wasm` with `rules/build_rules.py` (the PRO edits in `rules/pro_changes.py`,
applied to the vanilla functions of a decomp port build), then runs `build_pro_pack.py` on a retail SLUS-20246
image and the PRO xdelta, checks both hashes, and zips the result. You can run it yourself instead of downloading:

```bash
make -C "PATH/Capcom vs SNK 2/port" bootslice-native WASM_BOOT=WASM_DIR NATIVE_BOOT=NATIVE_DIR
python3 plugins/cvs2-pro/rules/build_rules.py --decomp "PATH/Capcom vs SNK 2" --wasm-boot WASM_DIR -o rules.wasm
python3 plugins/cvs2-pro/build_pro_pack.py --iso "PATH/Capcom vs SNK 2.iso" --xdelta "PATH/Capcom vs SNK 2 Pro.xdelta" --rules rules.wasm
```

The module links game functions and data by name. A newer port keeps loading it unless one of those names changes;
then the port refuses it and names the symbol, and `rules.wasm` must be rebuilt.
