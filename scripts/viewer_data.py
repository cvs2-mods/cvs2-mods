#!/usr/bin/env python3
"""Build the frame data viewer's data from a decomp checkout.

  python3 scripts/viewer_data.py --decomp "../Capcom vs SNK 2" [--out build/viewer-data] [--framedata build]
                                 [--harness try/framedata_measured.json | --no-harness] [--framedata-only]

The decomp checkout must be set up (its README "Setup": disc/ extracted, .venv with splat for the move labels).
This script runs the decomp's own tools in that checkout:
  tools/framedata.py export --json OUT --harness H
                                     the frame data export (moves, boxes, labels; schema: FRAMEDATA.md). --harness
                                     (default the checkout's try/framedata_measured.json, the native-port harness
                                     record) gives chained and code-driven moves their measured timings
  tools/ss.py dump SET DIR           sprite frames into the checkout's assets/ss/<set>/ (frames/NNNN.png, frames.txt)

Writes <framedata>/cvs2-framedata-<meta.schema.version>.json, the export as the decomp wrote it (the published
frame data; release.py ships it). --framedata-only stops there (no Pillow needed).

Writes <out>/:
  index.json            {"meta", "characters": [{id, code, name, sprite_set, file}]}
  chars/<CODE>.json     one character; sprites[spr] = [w, h, ox, oy, page, ax, ay]
                        (ox, oy: PNG top-left relative to the character position; page/ax/ay: where it sits in the atlas)
  atlas/<set>-<page>.webp  lossless atlases holding only the sprites the moves use

Everything written is disc-derived; it ships as the viewer-data.zip release asset (too many binary files for git).
Needs Pillow with WebP (pip install -r requirements.txt)."""
import argparse, json, pathlib, re, shutil, subprocess, sys

try:
    from PIL import Image, ImageStat, features
except ImportError:
    Image = ImageStat = features = None

ATLAS_W, PAGE_H, PAD = 2048, 4096, 1


def sprite_set(ch):
    """AFS02 sprite set of a character: pl_pak_tbl 0x3CC150 = 349 + 3 x chr_id (decomp docs/assets.md)."""
    return 349 + 3 * ch


def sprite_origins(ss_dir):
    """frames.txt of one ss.py dump -> {frame: [w, h, origin_x, origin_y]}; the frame position (0, 0)
    sits at (-origin_x, -origin_y) from the PNG's top-left."""
    out = {}
    for line in (ss_dir / 'frames.txt').read_text().splitlines():
        m = re.fullmatch(r'(\d+) (\d+)x(\d+) origin (-?\d+),(-?\d+)', line)
        if not m:
            raise ValueError(f'{ss_dir}/frames.txt: unexpected line {line!r}')
        n, w, h, ox, oy = map(int, m.groups())
        out[n] = [w, h, ox, oy]
    return out


def decomp_python(decomp):
    """The checkout's .venv python (splat for the move labels), else this one."""
    v = decomp / '.venv/bin/python'
    return str(v) if v.exists() else sys.executable


HARNESS = 'try/framedata_measured.json'  # in the decomp checkout: tools/framedata.py measure output


def export_framedata(decomp, harness, out_dir):
    """Run the decomp's frame data export (with the harness record unless harness is None) and keep it as
    out_dir/cvs2-framedata-<schema version>.json, byte for byte. Returns (path, parsed doc)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / 'cvs2-framedata.tmp.json'
    cmd = [decomp_python(decomp), 'tools/framedata.py', 'export', '--json', str(tmp)]
    if harness is not None:
        if not (decomp / harness).exists():
            sys.exit(f'{decomp / harness} not found: run the decomp\'s harness measure, pass --harness, or --no-harness')
        cmd += ['--harness', str(harness)]
    subprocess.run(cmd, cwd=decomp, check=True)
    doc = json.loads(tmp.read_text())
    ver = doc['meta']['schema']['version']
    if doc['meta']['schema'].get('name') != 'cvs2-framedata' or not re.fullmatch(r'\d+\.\d+\.\d+', ver):
        sys.exit(f'unexpected export schema {doc["meta"]["schema"]}')
    out = out_dir / f'cvs2-framedata-{ver}.json'
    tmp.replace(out)
    return out, doc


def viewer_doc(decomp, doc):
    """The frame data export plus each character's sprite set and the origin of every sprite its moves use.
    Runs the checkout's ss.py dump from its root where a sprite set is not dumped yet."""
    py = decomp_python(decomp)
    for c in doc['characters']:
        st = sprite_set(c['id'])
        d = decomp / 'assets/ss' / str(st)
        if not (d / 'frames.txt').exists():
            subprocess.run([py, 'tools/ss.py', 'dump', str(st), str(d.relative_to(decomp))], cwd=decomp, check=True)
        org = sprite_origins(d)
        sprs = {r['spr'] for m in c['moves'] for r in m['geometry']['records'] if r['spr'] >= 0}
        c['sprite_set'] = st
        c['sprites'] = {str(n): org[n] for n in sorted(sprs) if n in org}
    return doc


def pack(sizes):
    """Shelf-pack {spr: (w, h)} tallest first; returns {spr: (page, x, y)} and the height of each page."""
    out, pages = {}, []
    page, x, y, shelf = 0, 0, 0, 0
    for spr, (w, h) in sorted(sizes.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0])):
        if w > ATLAS_W or h > PAGE_H:
            sys.exit(f'sprite {spr} is {w}x{h}, bigger than an atlas page')
        if x + w > ATLAS_W:
            x, y, shelf = 0, y + shelf + PAD, 0
        if y + h > PAGE_H:
            pages.append(y)
            page, x, y, shelf = page + 1, 0, 0, 0
        out[spr] = (page, x, y)
        x += w + PAD
        shelf = max(shelf, h)
    pages.append(y + shelf)
    return out, pages


def swap_red_blue(im):
    """The decomp's ss.py dump reads the sprite palettes with red and blue swapped; swap them back."""
    r, g, b, a = im.convert('RGBA').split()
    return Image.merge('RGBA', (b, g, r, a))


def check_skin(atlas):
    """Ryu's atlas must hold more red than blue (skin). Stops the build if ss.py's channel order changes."""
    red, _, blue = ImageStat.Stat(atlas.convert('RGB'), atlas.getchannel('A').point(lambda v: 255 if v else 0)).mean
    if red <= blue:
        sys.exit('Ryu has blue skin: ss.py no longer swaps red and blue, so drop swap_red_blue()')


def build_char(c, ss_dir, out):
    frames = ss_dir / str(c['sprite_set']) / 'frames'
    used = {r['spr'] for m in c['moves'] for r in m['geometry']['records'] if r['spr'] >= 0}
    sprites, sizes, missing = {}, {}, 0
    for key, (w, h, ox, oy) in c['sprites'].items():
        spr = int(key)
        png = frames / f'{spr:04d}.png'
        if spr not in used:
            continue
        if not png.exists():
            missing += 1
            continue
        sizes[spr] = (w, h)
    place, heights = pack(sizes)
    atlases = [Image.new('RGBA', (ATLAS_W, h), (0, 0, 0, 0)) for h in heights]
    for spr, (page, x, y) in place.items():
        with Image.open(frames / f'{spr:04d}.png') as im:
            if im.size != sizes[spr]:
                sys.exit(f'{c["code"]}: frame {spr} is {im.size}, viewer.json says {sizes[spr]}')
            atlases[page].paste(swap_red_blue(im), (x, y))
        w, h, ox, oy = c['sprites'][str(spr)]
        sprites[str(spr)] = [w, h, ox, oy, page, x, y]
    if c['code'] == 'RYU':
        check_skin(atlases[0])
    for page, im in enumerate(atlases):
        im.save(out / 'atlas' / f'{c["sprite_set"]}-{page}.webp', 'WEBP', lossless=True, method=6)
    char = dict(c, sprites=sprites, atlas_pages=len(atlases))
    (out / 'chars' / f'{c["code"]}.json').write_text(json.dumps(char, separators=(',', ':')))
    return len(sprites), len(atlases), missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--decomp', type=pathlib.Path, required=True, help='decomp checkout with assets/fd and assets/ss')
    ap.add_argument('--out', type=pathlib.Path, default=pathlib.Path('build/viewer-data'))
    ap.add_argument('--framedata', type=pathlib.Path, default=pathlib.Path('build'),
                    help='directory for cvs2-framedata-<version>.json (default build/)')
    ap.add_argument('--harness', type=pathlib.Path, default=pathlib.Path(HARNESS),
                    help=f'harness record, relative to the decomp checkout (default {HARNESS})')
    ap.add_argument('--no-harness', action='store_true', help='disc numbers only (no measured timings)')
    ap.add_argument('--framedata-only', action='store_true', help='write the frame data JSON, skip the viewer data')
    a = ap.parse_args()
    decomp = a.decomp.resolve()
    out = a.out.resolve()
    if not (decomp / 'tools/framedata.py').exists() or not (decomp / 'disc').exists():
        sys.exit(f'{decomp}: not a set-up decomp checkout (needs tools/framedata.py and disc/; see its README "Setup")')
    if not a.framedata_only and (features is None or not features.check('webp')):
        sys.exit('Pillow with WebP is missing: pip install -r requirements.txt')
    fd, doc = export_framedata(decomp, None if a.no_harness else a.harness, a.framedata.resolve())
    m = doc['meta']
    print(f'{fd}: schema {m["schema"]["version"]}, decomp {(m.get("build") or {}).get("git", "?")}, '
          f'{sum(len(c["moves"]) for c in doc["characters"])} moves')
    if a.framedata_only:
        return
    data = viewer_doc(decomp, doc)
    a.out = out
    if a.out.exists():
        shutil.rmtree(a.out)
    (a.out / 'chars').mkdir(parents=True)
    (a.out / 'atlas').mkdir()
    index = []
    for c in data['characters']:
        n, pages, missing = build_char(c, decomp / 'assets/ss', a.out)
        index.append({k: c[k] for k in ('id', 'code', 'name', 'sprite_set')} | {'file': f'chars/{c["code"]}.json'})
        print(f'{c["code"]:>4}: {n} sprites, {pages} atlas page(s)' + (f', {missing} frames missing' if missing else ''))
    (a.out / 'index.json').write_text(json.dumps({'meta': data['meta'], 'characters': index}, separators=(',', ':')))
    size = sum(p.stat().st_size for p in a.out.rglob('*') if p.is_file())
    print(f'{len(index)} characters, {size / 2**20:.1f} MiB in {a.out}')


if __name__ == '__main__':
    main()
