# CvS2 mods

Plugins for the Capcom vs. SNK 2 native port, and a frame data viewer, published on GitHub Pages.

A separate project from the decomp ([mrbrainz/cvs2-decomp](https://github.com/mrbrainz/cvs2-decomp)). The decomp is an
input: the release scripts take a path to a set-up decomp checkout and run its tools (frame data export, sprite
dump) or read its local outputs (the HD pack). The decomp does not know about this project. Unlike the decomp, this
repository may hold files made from the game; see [LEGAL.md](LEGAL.md). Rules for people and models: [CONTEXT.md](CONTEXT.md).

## Credits

- **Capcom vs. SNK 2 PRO** by [Justin Gibbins](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/):
  the `cvs2-pro` plugin is his PRO patch for the native port, redistributed with his permission. The full change list
  and the original PS2 patch are on [his Romhack Plaza page](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/).
- Capcom vs. SNK 2 by Capcom and SNK.

## Layout

| Path | What |
|---|---|
| `plugins/<id>/` | plugin manifests, credits and builders (master copies) |
| `plugins/cvs2-hd-pack/` | HD pack manifest (synced from the decomp's HD pipeline) and its scope: no character sprites |
| `plugins/cvs2-pro/` | CvS2 PRO by Justin Gibbins: manifest, credit and its pack builder |
| `index/plugins.json` | the catalogue: every plugin with its release asset URL, size and sha256 (for the site and the launcher) |
| `viewer/` | the frame data viewer (static page; data from `viewer-data.zip`) |
| `site/` | the landing page; plugin cards are filled in from the catalogue |
| `scripts/` | `viewer_data.py`, `release.py`, `build_site.py`, `check.py`; tests in `tests/` |
| `docs/backlog.js` | every to-do (board: `docs/backlog.html`, CLI: `node tools/backlog.mjs`) |
| `.github/workflows/pages.yml` | builds and deploys the site on every push to main and every release |

Large files (the HD pack, the viewer data, plugin zips) ship as release assets; `inputs/` (your ISO, the PRO xdelta) stays local.

## Making a release

Needs a set-up decomp checkout (its README "Setup": `disc/` extracted, `.venv` with splat) and, for the HD pack,
its `assets/hd/pack/`. The PRO build needs your retail ISO and the PRO xdelta (default `inputs/`, else the decomp's
`Capcom vs SNK 2 PS2.iso` and `CvS2PRO/`) and `xdelta3`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/release.py --decomp "../Capcom vs SNK 2"
```

It copies the HD pack manifest from the decomp, builds the PRO pack, builds the viewer data with the decomp's tools,
writes `dist/` (plugin zips and `viewer-data.zip`) and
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
