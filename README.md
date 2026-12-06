# CvS2 mods

**[cvs2-mods.github.io/cvs2-mods](https://cvs2-mods.github.io/cvs2-mods/)**: plugin downloads and the frame data viewer.

Plugins and tools for the Capcom vs. SNK 2 native port ([cvs2-decomp](https://github.com/mrbrainz/cvs2-decomp)).
Downloads are on the [releases page](https://github.com/cvs2-mods/cvs2-mods/releases).

## Credits

- **Capcom vs. SNK 2 PRO** by Justin Gibbins ([Romhack Plaza](https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/)),
  redistributed with his permission.
- Capcom vs. SNK 2 by Capcom and SNK. See [LEGAL.md](LEGAL.md).

## Development

| Path | What |
|---|---|
| `plugins/<id>/` | plugin manifests, credits and builders |
| `index/plugins.json` | catalogue read by the site and the launcher |
| `viewer/`, `site/` | frame data viewer and landing page |
| `scripts/` | `release.py`, `viewer_data.py`, `build_site.py`, `check.py` |
| `docs/backlog.html` | to-do board |

Release (needs a set-up decomp checkout and a decomp port build):

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/release.py --decomp "../Capcom vs SNK 2" --wasm-boot DIR
```

Review `dist/`, run the printed `gh release create`, then commit and push `index/plugins.json`.

Local preview:

```bash
python3 scripts/viewer_data.py --decomp "../Capcom vs SNK 2"
python3 scripts/build_site.py --viewer-data build/viewer-data
python3 -m http.server -d _site 8000
```

Contributor and agent rules: [CONTEXT.md](CONTEXT.md).
