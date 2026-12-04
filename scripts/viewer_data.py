#!/usr/bin/env python3
"""Build the frame data viewer's data from a decomp checkout.

  python3 scripts/viewer_data.py --decomp "../Capcom vs SNK 2" [--out build/viewer-data]

The decomp checkout must be set up (its README "Setup": disc/ extracted, .venv with splat for the move labels).
This script runs the decomp's own tools in that checkout:
  tools/framedata.py export --json   the frame data export (moves, boxes, labels; decomp docs/chardata.md)
  tools/ss.py dump SET DIR           sprite frames into the checkout's assets/ss/<set>/ (frames/NNNN.png, frames.txt)

Writes <out>/:
  index.json            {"meta", "characters": [{id, code, name, sprite_set, file}]}
  chars/<CODE>.json     one character; sprites[spr] = [w, h, ox, oy, page, ax, ay]
                        (ox, oy: PNG top-left relative to the character position; page/ax/ay: where it sits in the atlas)
  atlas/<set>-<page>.webp  lossless atlases holding only the sprites the moves use

Everything written is disc-derived; it ships as the viewer-data.zip release asset (too many binary files for git).
Needs Pillow with WebP (pip install -r requirements.txt)."""
import argparse, json, pathlib, re, shutil, subprocess, sys, tempfile

try:
    from PIL import Image, features
except ImportError:
    sys.exit('Pillow is missing: pip install -r requirements.txt')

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


def viewer_doc(decomp, tmp):
    """The decomp's frame data export plus each character's sprite set and the origin of every sprite its moves
    use. Runs the checkout's own commands (framedata.py export, ss.py dump) from its root."""
    py = decomp_python(decomp)
    export = tmp / 'export.json'
    subprocess.run([py, 'tools/framedata.py', 'export', '--json', str(export)], cwd=decomp, check=True)
    doc = json.loads(export.read_text())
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
            atlases[page].paste(im.convert('RGBA'), (x, y))
        w, h, ox, oy = c['sprites'][str(spr)]
        sprites[str(spr)] = [w, h, ox, oy, page, x, y]
    for page, im in enumerate(atlases):
        im.save(out / 'atlas' / f'{c["sprite_set"]}-{page}.webp', 'WEBP', lossless=True, method=6)
    char = dict(c, sprites=sprites, atlas_pages=len(atlases))
    (out / 'chars' / f'{c["code"]}.json').write_text(json.dumps(char, separators=(',', ':')))
    return len(sprites), len(atlases), missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--decomp', type=pathlib.Path, required=True, help='decomp checkout with assets/fd and assets/ss')
    ap.add_argument('--out', type=pathlib.Path, default=pathlib.Path('build/viewer-data'))
    a = ap.parse_args()
    if not features.check('webp'):
        sys.exit('this Pillow has no WebP support')
    decomp = a.decomp.resolve()
    out = a.out.resolve()
    if not (decomp / 'tools/framedata.py').exists() or not (decomp / 'disc').exists():
        sys.exit(f'{decomp}: not a set-up decomp checkout (needs tools/fd_export.py and disc/; see its README "Setup")')
    with tempfile.TemporaryDirectory() as tmp:
        data = viewer_doc(decomp, pathlib.Path(tmp))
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
