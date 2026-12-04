# CvS2 mods

Plugins for the Capcom vs. SNK 2 native port, and a frame data viewer, published on GitHub Pages.

This repository sits next to the decomp (`cvs2-decomp`) and is kept apart from it on purpose: anything made from the
game's art lives here, in release assets, so the decomp stays free of disc-derived files. Data flows one way: the
decomp's tools build things, this repository publishes them. Nothing here is needed to build the decomp.
See [LEGAL.md](LEGAL.md) for what is made from the game and where it lives.

## Credits

- **Capcom vs. SNK 2 PRO** by [Justin Gibbins](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/):
  the `cvs2-pro` plugin is his PRO patch for the native port, redistributed with his permission. The full change list
  and the original PS2 patch are on [his Romhack Plaza page](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/).
- Capcom vs. SNK 2 by Capcom and SNK.

## Layout

| Path | What |
|---|---|
| `plugins/<id>/` | plugin manifests (tracked); pack contents never are |
| `plugins/cvs2-hd-pack/` | HD pack manifest and its scope (see its README: no character sprites) |
| `plugins/cvs2-pro/` | CvS2 PRO by Justin Gibbins: manifest, credit and the builder the release uses |
| `index/plugins.json` | the catalogue: every plugin with its release asset URL, size and sha256 (for the site and the launcher) |
| `viewer/` | the frame data viewer (static page; data from `viewer-data.zip`) |
| `site/` | the landing page; plugin cards are filled in from the catalogue |
| `scripts/` | `viewer_data.py`, `release.py`, `build_site.py`, `check.py` |
| `.github/workflows/pages.yml` | builds and deploys the site on every push to main and every release |

Tracked files are only text we wrote (`scripts/check.py` refuses anything else). The HD pack, the viewer's atlases
and data, and built zips are release assets.

## Making a release

Needs a decomp checkout with its local outputs built: `assets/fd/viewer.json` and `assets/ss/` (decomp:
`python3 tools/viewer_import.py --iso <your disc>`) and, for the HD pack, `assets/hd/pack/`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/release.py --decomp "../Capcom vs SNK 2"
```

It syncs the manifests and the PRO builder from the decomp, builds the PRO pack from the decomp's
`Capcom vs SNK 2 PS2.iso` and `CvS2PRO/Capcom vs SNK 2 Pro.xdelta` (or `--iso`/`--xdelta`; needs `xdelta3`), writes `dist/` (plugin zips and `viewer-data.zip`) and
`index/plugins.json`, then prints the `gh release create` command. Review `dist/`, run that command, then commit
and push `index/plugins.json` and `plugins/`. The push redeploys the site with the new release's viewer data.
`--skip-hd` keeps the last HD pack release (the zip is large); `--skip-viewer` and `--skip-pro` keep the last viewer data and PRO pack.

## Local preview

```bash
python3 scripts/viewer_data.py --decomp "../Capcom vs SNK 2"
python3 scripts/build_site.py --viewer-data build/viewer-data
python3 -m http.server -d _site 8000
```

## Pages setup (once)

Repository Settings > Pages > Source: **GitHub Actions**.
