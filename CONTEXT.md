# CvS2 mods

Plugins for the Capcom vs. SNK 2 native port (4K upscale, HD textures, CvS2 PRO) and the frame data viewer,
published on GitHub Pages (https://cvs2-mods.github.io/cvs2-mods/) with the plugins as release downloads.

## Layout
- `plugins/<id>/` — plugin manifests, credits and builders (`cvs2-pro/build_pro_pack.py`); master copies.
- `viewer/` — frame data viewer (static page); `site/` — landing page; `index/plugins.json` — the catalogue.
- `scripts/` — `viewer_data.py`, `release.py`, `build_site.py`, `check.py`; `tests/` — unit tests.
- `docs/backlog.js` — every to-do, as tickets. Board: `docs/backlog.html`. `tools/backlog.mjs` — backlog CLI.
- `.github/workflows/pages.yml` — check, test, build and deploy the site on push and release.

## Relationship to the decomp
- This is a separate project. The decomp (`~/Sites/Capcom vs SNK 2`, github.com/mrbrainz/cvs2-decomp) is an **input**:
  scripts take `--decomp PATH` and run its tools (`framedata.py export`, `ss.py dump`) or read its local outputs
  (`assets/hd/pack` from its HD pipeline, its `disc/`). Link one way only: this repo may name the decomp;
  **never add anything to the decomp that names, links or depends on this project.**
- Engine features (plugin loading, texture packs, the PRO rules code) live in the decomp. A change that needs the
  engine is a decomp ticket, raised by the user there; record the dependency here in the ticket's `description`.

## Rules
- Disc-derived files are allowed here (images, game data, packs). Large ones ship as release assets
  (GitHub's 100 MB file limit); `inputs/` (your ISO, the PRO xdelta) stays local.
- Credit third-party work in the plugin's `credit.json`, README, LEGAL and the release notes (CvS2 PRO: Justin
  Gibbins, https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/, redistributed with his permission).
- Releases: `scripts/release.py --decomp PATH --wasm-boot DIR` (a decomp port build, for the PRO rule module) → review `dist/` → bump the version of any plugin whose content
  changed → run the printed `gh release create` → commit and push `index/plugins.json`. Ask the user before
  publishing a release or pushing.
- Verify: `python3 scripts/check.py`, `python3 -m unittest discover tests`, and a local `scripts/build_site.py` build.
- Every to-do lives in `docs/backlog.js`, nowhere else (not in code comments or this file). New work = new ticket.
- Ticket fields, in order: `id, order, phase, size, status, depends, read, title, description, done_when` (+ optional `note`).
  Status: Backlog, Ready, In progress, Blocked, Done, Won't fix. Size: XS <1h, S half day, M 1–2 days, L several days, XL split it.
- Limit prose and non-relevant current work context specifics when completing tickets
- Don't read `docs/archive/` unless you need a closed ticket's detail.
- Keep this file short: rules and current state only. History belongs in ticket `note`s and git log, not here.

## Working lean with tokens
- Read only what the ticket needs: its `read` refs and the files you'll change. No exploratory sweeps of the repo.
- Read large files with offset/limit or grep for the part you need; never re-read a file you just wrote or edited.
- Keep command output small: `| tail -n 5`, `grep -c`, `--quiet`/`-q` flags. Never dump whole logs, JSON blobs or HTML responses; print status codes or one matching line.
- Batch independent tool calls in one message; chain related shell steps in one command.
- Prefer small targeted edits over rewriting whole files.
- No subagents unless the user asks.
- Keep replies short: what changed, how it was verified, what's next. No restating the plan or the code.
- Ticket `note`s: 1–3 sentences (what changed, how verified, limits). No narration.

## Status (max 3 lines; replace, never append)
- Release v2026.12.04 live: cvs2-4k-upscale 1.1.0, cvs2-hd-pack 0.1.0 (no character sprites), cvs2-pro 1.0, viewer data.
- cvs2-pro 1.1 (rules.wasm, min_engine 2) built and verified, not yet released; release needs `--wasm-boot`.
