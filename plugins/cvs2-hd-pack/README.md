# CvS2 HD textures (`cvs2-hd-pack`)

A texture pack at 4x: menus, portraits, stages and backgrounds, HUD and font, the shared 3D effects, and the
textures whose loader is not identified yet. It is built in the decomp by the HD pipeline (`assets/hd/pack`,
docs/hd-pipeline.md); `scripts/release.py` zips it as a release asset.

## Scope: no character sprites (user decision, 2026-12-04)

Character and game sprites (catalogue class `char_sprite`, the fighters' sprite sets, which also hold their shells
and effects) are not upscaled. The game's own 4K CRISP setting (Options > VIDEO) draws them at the display's whole
multiple with nearest filtering, which is good enough. `HD_EXCLUDE` in `scripts/release.py` leaves that class out of the zip,
including any sprite keys still in the local pack, and filters `manifest.json` and `index.json` to match.

Use the two together: 4K CRISP in the game's Options plus `cvs2-hd-pack`.
