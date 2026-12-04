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
`[boot] gameplay plugin cvs2-pro, rules pro, 78 data patches` when it is active. The PRO rules themselves are built
into the native port; the plugin holds the PRO data (41 AFS02 entries and the ELF data patches) and switches them on.

## How the release is built

`scripts/release.py` runs `build_pro_pack.py` (a copy of the decomp's `tools/plugin_pro_pack.py`, synced by the
release; fix it there) on a retail SLUS-20246 image and the PRO xdelta, checks both hashes, and zips the result.
You can run it yourself instead of downloading:

```bash
python3 plugins/cvs2-pro/build_pro_pack.py --iso "PATH/Capcom vs SNK 2.iso" --xdelta "PATH/Capcom vs SNK 2 Pro.xdelta"
```
