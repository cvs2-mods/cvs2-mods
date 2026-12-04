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
 "completed_ids": [],
 "activities": [
  {
   "id": "B01",
   "order": 1,
   "phase": "A2",
   "size": "L",
   "status": "Done",
   "depends": [],
   "read": [
    "plugins/cvs2-pro/README.md",
    "decomp: P188, docs/pro-rules.md (Native runtime), port/tools/pro_rules.py, docs/plugins.md (Gameplay plugins)"
   ],
   "title": "Move the PRO rules code into the cvs2-pro plugin",
   "description": "User 2026-12-04: the PRO rules belong with the PRO plugin, not in the decomp. Today the native port builds them in: the decomp's port/tools/pro_rules.py rewrites 13 functions of src/ into vanilla/PRO variants switched by port_rules_pro(), because plugins are data only (decomp TD-112 retired native plugin libraries). Blocked on decomp P188 (gameplay plugins carry their own rule code; the decomp then drops its built-in PRO variants). Then: build the PRO rules module here from the PRO change list, ship it inside cvs2-pro, and have the decomp drop its built-in PRO rules.",
   "done_when": "cvs2-pro carries its own rule code; a native port built without any PRO code plays PRO rules with the plugin on (boot line shows the plugin's rules; Sagat near stand HP startup 7 -> 9, damage 1,680 -> 1,596 as in decomp P184) and vanilla with it off.",
   "note": "2026-12-04: rules/pro_changes.py + rules/build_rules.py build rules.wasm (13 hooks) from a decomp port build; pack v1.1 min_engine 2. fd_harness on a decomp-main build: Sagat 5HP 9/1,596 with, 7/1,680 without; Vice 1,433; boot line shows rules.wasm. Not yet released."
  },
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
