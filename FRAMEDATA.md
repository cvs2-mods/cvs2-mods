# CvS2 frame data JSON — schema v1

`cvs2-framedata-1.0.0.json` (release asset) is the full frame data of Capcom vs. SNK 2 (PS2, SLUS-20246):
48 characters, every move animation, with timing, advantage, damage, stun, meter and the hit/hurt box geometry.
It is the data behind the [frame data viewer](https://cvs2-mods.github.io/cvs2-mods/viewer/).

It is built by the CvS2 decompilation project ([github.com/mrbrainz/cvs2-decomp](https://github.com/mrbrainz/cvs2-decomp),
`tools/framedata.py export --json OUT --harness try/framedata_measured.json`); this repository runs that export
(`scripts/viewer_data.py`, `scripts/release.py`). `meta.build.git` is the decomp commit it came from; the decomp's
`docs/chardata.md` has the research notes behind each field. Every value is read from the game's own data and code,
so the file is derived from the game disc.

## Versioning and units
- `meta.schema.version` is semver: **major** = a field removed or its meaning changed, **minor** = fields added,
  **patch** = values fixed. `meta.schema.name` is `cvs2-framedata`.
- Frames are 1/59.94 s game updates (turbo off).
- `startup` counts the first active frame (1-based, from the frame the animation is set); `startup_community`
  is the frames before it (`startup − 1`, the SuperCombo wiki convention).
- Advantage assumes the first active frame connects, standing.

## How values were checked
Each field below says how far it was checked:
- **live**: compared with the running game in an emulator (a Ryu timing sample; stun, meter and the damage column).
- **harness**: every move with a decoded input was played on the decomp's native port (which runs the decompiled
  game code) against Kyo as a training dummy: 1,750 hit and 1,197 block cases. Moves the record alone gets wrong
  (chained animations, code-driven moves) take the measured numbers; `timing_source` marks them.
- **derived**: computed from the game's code and tables only; UNVERIFIED where a field says so.

## Top level
| field | meaning |
|---|---|
| `meta.schema` | `name`, `version`, `doc` (the decomp's doc section) |
| `meta.game` | `title`, `platform`, `serial` |
| `meta.source`, `meta.notes[]` | the export command; definitions, one string each (read these) |
| `meta.harness` | `file`, `moves`, `source`, `sha256` of the measured record the timings came from |
| `meta.build.git` | the decomp commit the file was built from |
| `characters[]` | `id` (0..47, the game's character number), `code`, `name`, `stun_threshold` (live), `moves[]` |

## Per move
One entry per animation. `kind`: 2 special/super, 3 normal, 0/1 shared and system, `proj` projectile animations.

| field | meaning | checked |
|---|---|---|
| `kind`, `no` | animation list and number in the character file | derived |
| `label` | label of the code that starts the move (`special N name [handler] L`); null if no code starts it | derived |
| `alias_of` | `kind/no` of the labelled animation whose records this entry shares | derived |
| `name`, `name_source` | readable name; source `game` (command list), `community` (SuperCombo names, normals) or `code` | derived |
| `input`, `input_checked` | numpad input; `input_checked` = the steps the game's command table really requires | harness (every measured move was started from it) |
| `startup` | first active frame, 1-based | live (Ryu), harness |
| `startup_community` | frames before it (`startup − 1`) | as `startup` |
| `active`, `recovery`, `total` | attack-box frames first to last; frames after them to the end; whole move including the exit frames | live (Ryu), harness |
| `str`, `hitstun`, `blockstun` | hit strength and the stun lengths it gives | derived |
| `adv_hit`, `adv_block`, `adv_counter` | frame advantage if the first active frame connects, standing (counter: counter hit); knockdowns: the minimum over the 48 defenders | harness (vs Kyo); knockdown chains also against the original game code |
| `hits`, `adv_hit_last`, `adv_block_last` | number of separate hits; advantage after the last one when every hit connects | derived; UNVERIFIED where later hits juggle (see `adv_*_harness`) |
| `boxes[]` | per attack-box change: `frame`, `atk` (attack box index), `str`, `new_hit`, `adv_hit`, `adv_block`, `hitstop_played` | derived |
| `hitstop_played` | attacker frames that still step during hitstop {hit, block} | harness |
| `knockdown` | reaction type (`dm_down`, `dm_down0`, `dm_ashi`, `dm_dfire`, `dm_dpsy`, `dm_guru`, `dm_sleep`, `dm_tobi`), `def_0x187`, `launch`, `ground_time`, `adv_hit_last` {min, max, by_defender}, `safe_fall`, `tactical_recovery`, `assumes`, `box_frame` | original game code per defender, harness vs Kyo |
| `adv_hit_last_safe_fall`, `adv_hit_last_tactical_recovery` | the same options on the last hit of the super-freeze moves | derived |
| `freeze` | Yuri / Orochi Iori super-freeze record (set/release ticks, opponent hold and resume) | derived |
| `code` | why the timing comes from the move's code instead of its frame records (DP arcs, hops) | harness where measured |
| `input_paths` | Kyo follow-up timings by the frame the input was accepted | derived |
| `timing_source` | `harness` when the timing and advantages came from the harness | harness |
| `disc` | the record-based numbers those replaced (`startup`, `startup_community`, `active`, `recovery`, `total`, `adv_hit`, `adv_block`) | as above |
| `harness` | `sides` taken, `why` per side (`chain` / `own animation`), `hit`/`block` as measured (with `chain` and `gap`), `handlers` (game functions that set each chained animation, with addresses), `steps`, `source` | harness |
| `adv_hit_harness`, `adv_block_harness` | measured advantage where the timing agrees but the definition-based values do not (later hits juggling, a later frame at the harness gap) | harness; causes UNVERIFIED |
| `atk_kind` | class of the first attack box (0/1/2: damage scaling and K-groove class) | derived |
| `damage` | `level` (damage table row), `col16` (damage a human player deals, ×100), `min`/`max` (CPU difficulty columns) | live (column 16) |
| `stun`, `stun_counter` | stun points on hit, and on a counter hit (×120%) | live |
| `guard_damage` | guard-bar loss on a standing guard, no groove modifier; null = none | live |
| `meter`, `meter_start` | gauge units {hit_first [L, M, H], hit_combo, guard}; gain on starting the special | live |
| `projectiles[]` | (1.2.0) the projectiles this animation throws: `proj` (the `proj` animation the projectile starts in), `frame` (this animation's frame, 1-based like `startup`, on which the projectile first exists), `chain` [[proj no, frames after the spawn], …] (every `proj` animation it plays, e.g. its disappearing animation; timings measured with the dummy 200 units away); (1.3.0) `pos` [x, y]: where the projectile first exists, in this animation's box coordinates (x < 0 in front, y up), `turned` true when it faces the other way from the thrower | harness |
| `shell_table` | (1.3.0, `proj` entries only) where the projectile's boxes come from: `source` `measured`, `type 0` (no measured move throws it: the game's first table, an assumption) or `none` (the character has no projectile box tables: no boxes); `variants` = how many attack tables were seen (e.g. one per super level: same boxes, other damage) | harness / disc |
| `spawned_by[]` | (1.2.0, `proj` entries only) the animations that throw this projectile: `kind`, `no`, `frame` (as in `projectiles[]`), `step` (its place in the chain, 0 = the projectile starts in it), `after` (frames from the spawn); empty where no measured move throws it | harness |
| `geometry` | the animation's records as stored: `records[]` (frame, t, flags, spr, hurt boxes, attack box), `end` (hold, loop, cut), `loop_to` | derived |

## Projectiles (since 1.2.0)
- Every `proj` animation is in the file with its records and attack boxes, and so is every move that throws one,
  even when the move's own records have no attack box (Hadouken, Sonic Boom).
- To play a move with its projectile: take `projectiles[]` on the move, start the `proj` animation `proj` on the
  move's frame `frame`, then switch to each later `chain` entry after its frame count. `spawned_by[]` on the
  projectile gives the same links the other way.
- A move with no attack box of its own has `startup` = the frame its projectile appears, `active` null, `recovery`
  = `total` − `startup`. Its hit and block advantage stay null: they depend on when the projectile connects.
- Moves whose records loop (Psycho Crusher: Bison's own attack boxes, no projectile) and the projectile animations
  have record-based numbers: `startup` = the first attack box's frame (for a projectile, counted from its spawn),
  `active` and `recovery` null, `total` null for a loop, `boxes[]` with null advantages.
- The links were measured by playing every special and super on the decomp's native port. Moves it could not
  start (no decoded input) have no `projectiles[]`, so some projectiles have an empty `spawned_by[]`.

## Projectile boxes (since 1.3.0)
- Boxes are `[x, y, w, h]`: centre and half-sizes from the object's position, y up, x < 0 in front, x mirrored when
  it faces the other way. Box units are sprite pixels: a sprite frame's (0, 0) is the same position, with y down.
- A projectile's boxes and its sprite are measured from the same point, the projectile's position; no offset is
  needed between them. Before 1.3.0 the `proj` boxes were read from the character's own tables, so they looked like
  a standing character's (Hadouken attack box `[-33, 86, 18, 8]`); they now come from the projectile's own tables
  (Hadouken: hurtbox `[14, 0, 24, 16]`, attack boxes `[27, -5, 32, 5]` then `[0, -5, 5, 5]`).
- A projectile has one hurtbox, under `hurt.head`: the box projectile clashes use.
- To place a projectile next to its thrower: add `projectiles[].pos` to the thrower's position the way a box offset
  is added (mirrored with the thrower). Hadouken starts at `[-87, 64]` (87 ahead, 64 up), Sonic Boom at `[-64, 60]`.

## Not covered in v1
- Moves the harness could not start keep the record-based numbers: no decoded input, CPU-only moves, Kim,
  Shin Akuma and God Rugal.
- Moves longer than the harness's 200-frame record have no measured `total`.
- Measured advantages are against Kyo only, at the harness gap.
- Jump normals give the advantage of the deepest hit (last airborne frame).

## Licence
The data is derived from the game disc; see [LEGAL.md](LEGAL.md).
