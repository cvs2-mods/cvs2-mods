// Active backlog. Models: read this file; completed_ids resolves Done dependencies without archive reads.
// Complete a ticket here, then run: node tools/backlog.mjs sync
window.BACKLOG = {
 "title": "CvS2 mods backlog",
 "phases": [
  {
   "id": "A1",
   "name": "Distribution"
  },
  {
   "id": "A2",
   "name": "Plugins"
  }
 ],
 "completed_ids": [
  "B01"
 ],
 "activities": [
  {
   "id": "B02",
   "order": 2,
   "phase": "A1",
   "size": "S",
   "status": "Backlog",
   "depends": [],
   "read": [
    "scripts/release.py",
    "README.md"
   ],
   "title": "Own Python environment for the release scripts",
   "description": "viewer_data.py and release.py need Pillow with WebP; so far they ran with the decomp's .venv python. Add a documented .venv for this repo (requirements.txt) and make release.py use the decomp's .venv only for the decomp's own commands (viewer_data.py already does).",
   "done_when": "A fresh clone with python3 -m venv .venv && .venv/bin/pip install -r requirements.txt runs release.py --skip-hd against a decomp checkout.",
   "note": ""
  },
  {
   "id": "B03",
   "order": 3,
   "phase": "A2",
   "size": "S",
   "status": "Backlog",
   "depends": [],
   "read": [
    "plugins/cvs2-4k-upscale/plugin.json",
    "index/plugins.json",
    "scripts/release.py",
    "site/index.html",
    "decomp: P199 (docs/plugins.md after it lands)"
   ],
   "title": "Remove the cvs2-4k-upscale plugin (4K becomes a game setting)",
   "description": "User 2026-12-05: plugins must be self-contained; cvs2-4k-upscale is only a plugin.json switching engine features (render_scale fit, texture_filter sprite=nearest,poly=bilinear). Decomp P199 makes render scale and texture filters game settings in the game's own Options menu (VIDEO, with a '4K CRISP' choice equal to the plugin) and retires the render plugin kind: the game, launcher and recomp player refuse render manifests, pointing at Options > VIDEO. Once P199 is Done there: remove plugins/cvs2-4k-upscale, its catalogue entry in index/plugins.json, its handling in scripts/release.py and its mentions in site/index.html, LEGAL.md, plugins/cvs2-hd-pack/README.md and CONTEXT.md; the next release notes say 4K is now set in the game's Options (VIDEO) and the old plugin can be removed. The v2026.12.04 release asset stays as published unless the user decides otherwise.",
   "done_when": "No file in this repo ships or names cvs2-4k-upscale except the release notes' removal line; check.py, the unit tests and a local build_site.py pass; the site lists only cvs2-hd-pack and cvs2-pro.",
   "note": "2026-12-05: waits on decomp P199 (render settings) being Done."
  },
  {
   "id": "B04",
   "order": 4,
   "phase": "A1",
   "size": "S",
   "status": "In progress",
   "depends": [],
   "read": [
    "scripts/viewer_data.py",
    "scripts/release.py",
    "decomp docs/chardata.md \"Frame data schema v1\""
   ],
   "title": "Publish the frame data JSON (schema v1.0.0)",
   "description": "User 2026-12-06: the full frame data JSON is published here, next to the viewer, not in the decomp. Build it from the decomp's `framedata.py export --json --harness try/framedata_measured.json` (measured timings for chained and code-driven moves), ship the schema doc with it, and release it as an asset with a catalogue entry.",
   "done_when": "viewer_data.py writes cvs2-framedata-<schema version>.json reproducibly; release.py ships it and FRAMEDATA.md; the release is published after the user's OK.",
   "note": "opus-5.5 2026-12-06: claimed."
  }
 ]
};
