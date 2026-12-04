#!/usr/bin/env python3
"""Build the frame data viewer's data from a decomp checkout's local (gitignored) outputs.

  python3 scripts/viewer_data.py --decomp "../Capcom vs SNK 2" [--out build/viewer-data]

Reads, in the decomp checkout (made there by `python3 tools/viewer_import.py --iso <your disc>`):
  assets/fd/viewer.json            frame data + sprite origins (tools/framedata.py viewer)
  assets/ss/<set>/frames/NNNN.png  sprite frames (tools/ss.py dump)

Writes <out>/:
  index.json            {"meta", "characters": [{id, code, name, sprite_set, file}]}
  chars/<CODE>.json     one character; sprites[spr] = [w, h, ox, oy, page, ax, ay]
                        (ox, oy: PNG top-left relative to the character position; page/ax/ay: where it sits in the atlas)
  atlas/<set>-<page>.webp  lossless atlases holding only the sprites the moves use

Everything written is disc-derived: it ships as the viewer-data.zip release asset, never in git.
Needs Pillow with WebP (pip install -r requirements.txt)."""
import argparse, json, pathlib, shutil, sys

try:
    from PIL import Image, features
except ImportError:
    sys.exit('Pillow is missing: pip install -r requirements.txt')

ATLAS_W, PAGE_H, PAD = 2048, 4096, 1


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
    src = a.decomp / 'assets/fd/viewer.json'
    if not src.exists():
        sys.exit(f'{src} is missing: run  python3 tools/viewer_import.py --iso "PATH/your disc.iso"  in the decomp checkout')
    data = json.loads(src.read_text())
    if a.out.exists():
        shutil.rmtree(a.out)
    (a.out / 'chars').mkdir(parents=True)
    (a.out / 'atlas').mkdir()
    index = []
    for c in data['characters']:
        n, pages, missing = build_char(c, a.decomp / 'assets/ss', a.out)
        index.append({k: c[k] for k in ('id', 'code', 'name', 'sprite_set')} | {'file': f'chars/{c["code"]}.json'})
        print(f'{c["code"]:>4}: {n} sprites, {pages} atlas page(s)' + (f', {missing} frames missing' if missing else ''))
    (a.out / 'index.json').write_text(json.dumps({'meta': data['meta'], 'characters': index}, separators=(',', ':')))
    size = sum(p.stat().st_size for p in a.out.rglob('*') if p.is_file())
    print(f'{len(index)} characters, {size / 2**20:.1f} MiB in {a.out}')


if __name__ == '__main__':
    main()
