# CvS2 PRO (`cvs2-pro`), build it yourself

A gameplay plugin that plays the CvS2 PRO rules in the native port (not the recomp player). It is not
downloadable: every file in it comes from your disc, and the PRO patch is the PRO team's work, not ours. You build
it on your own machine from two files you already have.

## You need

- Your retail disc image of Capcom vs. SNK 2 (SLUS-20246, Redump dump).
- The CvS2 PRO patch, `Capcom vs SNK 2 Pro.xdelta`, from the PRO team's own release.
- Python 3 and `xdelta3` (macOS: `brew install xdelta`; Debian/Ubuntu: `apt install xdelta3`).

## Build

```bash
python3 plugins/cvs2-pro/build_pro_pack.py --iso "PATH/Capcom vs SNK 2.iso" --xdelta "PATH/Capcom vs SNK 2 Pro.xdelta"
```

The script checks both files' hashes, then writes the plugin straight into the port's plugin folder
(`<save dir>/plugins/cvs2-pro`, on macOS `~/Library/Application Support/cvs2/plugins/cvs2-pro`). Pass `--out DIR` to
put it somewhere else. Then turn it on in `<save dir>/plugins.json` or the launcher.

`build_pro_pack.py` is a copy of the decomp's `tools/plugin_pro_pack.py`, synced by `scripts/release.py`. Fix it there.
