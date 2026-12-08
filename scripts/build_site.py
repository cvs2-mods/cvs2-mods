#!/usr/bin/env python3
"""Build the GitHub Pages site into _site/.

  python3 scripts/build_site.py [--viewer-data build/viewer-data] [--out _site]

  site/*            -> _site/            (index.html gets the plugin cards and the frame data JSON link
                                          from index/plugins.json)
  viewer/*          -> _site/viewer/
  index/plugins.json -> _site/plugins.json  (the catalogue, for the launcher)
  --viewer-data DIR -> _site/viewer/data/  (in CI: the unzipped viewer-data.zip release asset)

Stdlib only, so CI needs no installs. Preview: python3 -m http.server -d _site"""
import argparse, html, json, pathlib, shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
KIND = {'texture-pack': 'Texture pack', 'gameplay': 'Gameplay'}


def size(n):
    return f'{n / 2**30:.1f} GB' if n >= 2**30 else f'{n / 2**20:.1f} MB' if n >= 2**20 else f'{max(1, round(n / 1024))} KB'


def card(p, repo):
    e = html.escape
    tags = [KIND.get(p['kind'], p['kind']), 'v' + p['version']]
    if p.get('disc_derived'):
        tags.append('disc-derived')
    if p['kind'] == 'gameplay':
        tags.append('native port only')
    if p['distribution'] == 'release' and p.get('url'):
        action = (f'<a class="btn" href="{e(p["url"])}">Download · {size(p["size"])}</a>'
                  f'<div class="sha">sha256 {e(p["sha256"][:16])}…</div>')
    elif p['distribution'] == 'recipe':
        action = (f'<a class="btn ghost" href="https://github.com/{e(repo)}/blob/main/{e(p["recipe"])}">'
                  'Build it from your disc</a>')
    else:
        action = '<span class="small">not released yet</span>'
    c = p.get('credit')
    credit = (f'<div class="credit">by <a href="{e(c["url"])}">{e(c["name"])}</a></div>' if c and c.get('url')
              else f'<div class="credit">by {e(c["name"])}</div>' if c else '')
    art = (f'<img class="art" src="art/{e(p["id"])}.webp" alt="" loading="lazy">'
           if (ROOT / f'site/art/{p["id"]}.webp').exists() else '')
    return (f'<article class="card" id="{e(p["id"])}">{art}<h3>{e(p["name"])}</h3>{credit}'
            f'<div class="tags">{"".join(f"<span>{e(t)}</span>" for t in tags)}</div>'
            f'<p>{e(p.get("description", ""))}</p><code>{e(p["id"])}</code>{action}</article>')


def framedata(f, repo):
    """Download line for the frame data JSON (release asset) and its schema doc."""
    if not f or not f.get('url'):
        return ''
    e = html.escape
    doc = f.get('doc') or f'https://github.com/{repo}/blob/main/FRAMEDATA.md'
    return (f'<p class="small">All the data as one JSON file: <a href="{e(f["url"])}">{e(f["asset"])}</a> '
            f'({size(f["size"])}, schema v{e(f["schema"])}, sha256 {e(f["sha256"][:16])}…) · '
            f'<a href="{e(doc)}">schema and field notes</a></p>')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--viewer-data', type=pathlib.Path)
    ap.add_argument('--out', type=pathlib.Path, default=ROOT / '_site')
    a = ap.parse_args()
    index = json.loads((ROOT / 'index/plugins.json').read_text())
    if a.out.exists():
        shutil.rmtree(a.out)
    shutil.copytree(ROOT / 'site', a.out)
    shutil.copytree(ROOT / 'viewer', a.out / 'viewer')
    shutil.copyfile(ROOT / 'index/plugins.json', a.out / 'plugins.json')
    if a.viewer_data and (a.viewer_data / 'index.json').exists():
        shutil.copytree(a.viewer_data, a.out / 'viewer/data')
        viewer = 'ok'
    else:
        viewer = 'missing'
    page = a.out / 'index.html'
    cards = '\n'.join(card(p, index['repo']) for p in index['plugins']) or '<p class="small">No plugins yet.</p>'
    page.write_text(page.read_text()
                    .replace('<!--PLUGINS-->', cards)
                    .replace('<!--FRAMEDATA-->', framedata(index.get('framedata'), index['repo']))
                    .replace('{{REPO}}', html.escape(index['repo']))
                    .replace('{{RELEASE}}', html.escape(index.get('release') or 'unreleased'))
                    .replace('{{VIEWER}}', viewer))
    (a.out / '.nojekyll').write_text('')
    print(f'{a.out}: {len(index["plugins"])} plugins, viewer data {viewer}')


if __name__ == '__main__':
    main()
