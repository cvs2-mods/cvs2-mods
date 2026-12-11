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
  "B01",
  "B03",
  "B04",
  "B05"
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
  }
 ]
};
