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
  "B04"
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
   "id": "B05",
   "order": 5,
   "phase": "A1",
   "size": "S",
   "status": "In progress",
   "depends": [],
   "read": [
    "scripts/viewer_data.py",
    "viewer/index.html"
   ],
   "title": "Projectile moves and projectiles in the frame data viewer",
   "description": "Hadouken, Sonic Boom, Psycho Crusher and other projectile moves are missing from the viewer, and most projectiles too: the decomp export (tools/fd_timing.py frame_numbers, 'if not act') drops any animation whose own records have no attack box, and proj entries are not linked to the move that throws them. Depends on a decomp ticket (raised by the user there): export the throwing animations without attack boxes, and every projectile's animation and boxes with a link to its spawning move. Then rebuild the viewer data and draw the linked projectile with the move in the viewer.",
   "done_when": "Ryu's Hadouken, Guile's Sonic Boom and Bison's Psycho Crusher play in the viewer with their projectile and its attack box, from a rebuilt viewer-data.zip.",
   "note": "2026-12-10: decomp export schema 1.3.0 links projectiles to their throwers (projectiles[], spawned_by[]), gives each projectile its own boxes (same origin as its sprite) and a spawn position (projectiles[].pos). The viewer draws the projectile in the scene at that position, synced from its spawn frame through its chain; the data has no speed, so it stays where it spawns. Checked in the browser: Hadouken and Sonic Boom line up, Psycho Crusher (no projectile) plays its own boxes. Left: release the rebuilt viewer-data.zip and framedata 1.3.0."
  }
 ]
};
