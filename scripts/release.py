#!/usr/bin/env python3
"""Build the release zips from a decomp checkout and this repository, and write index/plugins.json.

  python3 scripts/release.py --decomp "../Capcom vs SNK 2" [--tag v2026.12.04] [--skip-hd] [--skip-viewer] [--skip-framedata] [--skip-pro] [--iso ISO] [--xdelta PATCH] [--wasm-boot DIR]

1. Sync: the decomp's HD pipeline writes assets/hd/pack/plugin.json -> plugins/cvs2-hd-pack/plugin.json.
   The 4K manifest and the PRO builder live here (plugins/), nowhere else.
2. Build dist/ (release assets; gitignored):
     cvs2-4k-upscale-<version>.zip   the manifest folder
     cvs2-hd-pack-<version>.zip      the decomp's assets/hd/pack minus HD_EXCLUDE classes (disc-derived)
     cvs2-pro-<version>.zip          built by plugins/cvs2-pro/build_pro_pack.py from your ISO and the PRO
                                     patch, with rules.wasm from plugins/cvs2-pro/rules/build_rules.py and a
                                     decomp port build (--wasm-boot) (redistributed with the PRO author's
                                     permission; credit.json)
     viewer-data.zip                 build/viewer-data (scripts/viewer_data.py; disc-derived)
     cvs2-framedata-<schema>.json    the decomp's frame data export with its harness timings, written by the same
                                     viewer_data.py run (disc-derived), and FRAMEDATA.md, its schema
3. Write index/plugins.json: the catalogue the site (and the launcher) reads, with each asset's size, sha256 and URL.

It never publishes: it prints the `gh release create` command for you to run."""
import argparse, datetime, hashlib, json, os, pathlib, re, shutil, subprocess, sys, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIST, VIEWER, BUILD = ROOT / 'dist', ROOT / 'build/viewer-data', ROOT / 'build'
SYNC = [('assets/hd/pack/plugin.json', 'plugins/cvs2-hd-pack/plugin.json')]
STORED = {'.png', '.webp', '.zip'}  # already compressed
# HD pack scope (user, 2026-12-04): character sprites are not upscaled; the 4K upscale plugin draws them well
# enough (nearest). Every other catalogue class ships: menu, portrait, stage, hud_font, effect, other.
HD_EXCLUDE = {'char_sprite'}


def repo_slug(given):
    if given:
        return given
    if os.environ.get('GITHUB_REPOSITORY'):
        return os.environ['GITHUB_REPOSITORY']
    url = subprocess.run(['git', '-C', ROOT, 'remote', 'get-url', 'origin'], capture_output=True, text=True).stdout.strip()
    m = re.search(r'github\.com[:/](.+?/.+?)(?:\.git)?$', url)
    return m.group(1) if m else 'OWNER/cvs2-mods'


def sync(decomp):
    for src, dst in SYNC:
        s, d = decomp / src, ROOT / dst
        if not s.exists():
            print(f'  skip {dst}: {s} not found')
            continue
        if d.exists() and d.read_bytes() == s.read_bytes():
            continue
        shutil.copyfile(s, d)
        print(f'  updated {dst}')


def zip_dir(src, out, top):
    """Zip src/** as top/**; deterministic order, no macOS debris."""
    with zipfile.ZipFile(out, 'w') as z:
        for p in sorted(src.rglob('*')):
            if p.is_dir() or p.name == '.DS_Store':
                continue
            kind = zipfile.ZIP_STORED if p.suffix.lower() in STORED else zipfile.ZIP_DEFLATED
            z.write(p, f'{top}/{p.relative_to(src)}' if top else str(p.relative_to(src)), compress_type=kind)
    return out


def zip_hd_pack(pack, manifest_json, out, top):
    """Zip the HD pack with only the in-scope keys: manifest.json and index.json are filtered to match."""
    man = json.loads((pack / 'manifest.json').read_text())
    keep = {k: v for k, v in man['entries'].items() if v.get('class') not in HD_EXCLUDE}
    dropped = len(man['entries']) - len(keep)
    missing = [k for k in keep if not (pack / f'{k}.png').exists()]
    if missing:
        sys.exit(f'{len(missing)} in-scope pack keys have no PNG, first {missing[0]}')
    man = dict(man, entries=keep, count=len(keep), untraced=[])
    idx = json.loads((pack / 'index.json').read_text())
    idx = dict(idx, entries={k: v for k, v in idx['entries'].items() if k in keep})
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr(f'{top}/plugin.json', manifest_json.read_bytes(), zipfile.ZIP_DEFLATED)
        z.writestr(f'{top}/manifest.json', json.dumps(man, indent=1), zipfile.ZIP_DEFLATED)
        z.writestr(f'{top}/index.json', json.dumps(idx), zipfile.ZIP_DEFLATED)
        for k in sorted(keep):
            z.write(pack / f'{k}.png', f'{top}/{k}.png', compress_type=zipfile.ZIP_STORED)
    print(f'  HD pack: {len(keep)} keys, {dropped} left out ({", ".join(sorted(HD_EXCLUDE))})')
    return out


def asset_entry(path, repo, tag):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return {'asset': path.name, 'size': path.stat().st_size, 'sha256': h.hexdigest(),
            'url': f'https://github.com/{repo}/releases/download/{tag}/{path.name}'}


def manifest_fields(m):
    return {k: m[k] for k in ('id', 'name', 'version', 'kind', 'min_engine', 'description') if k in m}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--decomp', type=pathlib.Path, required=True)
    ap.add_argument('--tag', default='v' + datetime.date.today().strftime('%Y.%m.%d'))
    ap.add_argument('--repo', help='OWNER/NAME on GitHub (default: origin remote)')
    ap.add_argument('--skip-hd', action='store_true', help='keep the HD pack entry of the current catalogue')
    ap.add_argument('--skip-viewer', action='store_true', help='do not rebuild or zip the viewer data')
    ap.add_argument('--skip-framedata', action='store_true', help='keep the frame data JSON entry of the current catalogue')
    ap.add_argument('--skip-pro', action='store_true', help='keep the PRO entry of the current catalogue')
    ap.add_argument('--iso', type=pathlib.Path, help='retail SLUS-20246 image for the PRO build (default <decomp>/Capcom vs SNK 2 PS2.iso)')
    ap.add_argument('--xdelta', type=pathlib.Path, help='the PRO patch (default inputs/, else <decomp>/CvS2PRO/)')
    ap.add_argument('--wasm-boot', type=pathlib.Path, help='decomp port build dir (WASM_BOOT) for the PRO rule module (rules.wasm)')
    a = ap.parse_args()
    repo, decomp = repo_slug(a.repo), a.decomp.resolve()
    old_index = json.loads((ROOT / 'index/plugins.json').read_text()) if (ROOT / 'index/plugins.json').exists() else {}
    old = {p['id']: p for p in old_index.get('plugins') or []}

    print('sync from', decomp)
    sync(decomp)
    DIST.mkdir(exist_ok=True)
    plugins, assets = [], []

    m = json.loads((ROOT / 'plugins/cvs2-4k-upscale/plugin.json').read_text())
    z = zip_dir(ROOT / 'plugins/cvs2-4k-upscale', DIST / f'{m["id"]}-{m["version"]}.zip', m['id'])
    plugins.append(manifest_fields(m) | {'distribution': 'release', 'disc_derived': False} | asset_entry(z, repo, a.tag))
    assets.append(z)

    m = json.loads((ROOT / 'plugins/cvs2-hd-pack/plugin.json').read_text())
    if a.skip_hd:
        keep = old.get(m['id']) or manifest_fields(m) | {'distribution': 'release', 'disc_derived': True}
        plugins.append(keep)
        print('  HD pack: kept', keep.get('asset', '(not released yet)'))
    else:
        pack = decomp / 'assets/hd/pack'
        if not (pack / 'manifest.json').exists():
            sys.exit(f'{pack} has no manifest.json: build the HD pack in the decomp first (docs/hd-pipeline.md)')
        print('  zipping HD pack (large) ...')
        z = zip_hd_pack(pack, ROOT / 'plugins/cvs2-hd-pack/plugin.json', DIST / f'{m["id"]}-{m["version"]}.zip', m['id'])
        plugins.append(manifest_fields(m) | {'distribution': 'release', 'disc_derived': True} | asset_entry(z, repo, a.tag))
        assets.append(z)

    m = json.loads((ROOT / 'plugins/cvs2-pro/plugin.json').read_text()) if (ROOT / 'plugins/cvs2-pro/plugin.json').exists() else {'id': 'cvs2-pro'}
    if a.skip_pro:
        keep = old.get('cvs2-pro')
        if keep:
            plugins.append(keep)
        print('  PRO: kept', (keep or {}).get('asset', '(not released yet)'))
    else:
        iso = a.iso or decomp / 'Capcom vs SNK 2 PS2.iso'
        xdelta = a.xdelta or next((p for p in (ROOT / 'inputs/Capcom vs SNK 2 Pro.xdelta',
                                               decomp / 'CvS2PRO/Capcom vs SNK 2 Pro.xdelta') if p.exists()),
                                  ROOT / 'inputs/Capcom vs SNK 2 Pro.xdelta')
        for f, what in ((iso, '--iso (your retail SLUS-20246 image)'), (xdelta, '--xdelta (the PRO patch)')):
            if not f.exists():
                sys.exit(f'{f} not found: pass {what}, or --skip-pro')
        if not a.wasm_boot or not (a.wasm_boot / 'guest_symbols.txt').exists():
            sys.exit('pass --wasm-boot DIR, a decomp port build (make -C port bootslice-native WASM_BOOT=DIR NATIVE_BOOT=...), '
                     'for the PRO rule module, or --skip-pro')
        out = ROOT / 'build/cvs2-pro'
        if out.exists():
            shutil.rmtree(out)
        print('  building PRO rule module ...')
        rules = ROOT / 'build/cvs2-pro-rules/rules.wasm'
        rules.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, ROOT / 'plugins/cvs2-pro/rules/build_rules.py', '--decomp', decomp,
                        '--wasm-boot', a.wasm_boot, '-o', rules], check=True)
        print('  building PRO pack ...')
        subprocess.run([sys.executable, ROOT / 'plugins/cvs2-pro/build_pro_pack.py', '--iso', iso, '--xdelta', xdelta,
                        '--rules', rules, '--out', out], check=True)
        # The built plugin.json is the source of truth (its AFS entry list depends on the patch); keep a tracked copy.
        shutil.copyfile(out / 'plugin.json', ROOT / 'plugins/cvs2-pro/plugin.json')
        m = json.loads((out / 'plugin.json').read_text())
        z = zip_dir(out, DIST / f'{m["id"]}-{m["version"]}.zip', m['id'])
        plugins.append(manifest_fields(m) | {'distribution': 'release', 'disc_derived': True} | asset_entry(z, repo, a.tag))
        assets.append(z)

    viewer = framedata = None
    if not (a.skip_viewer and a.skip_framedata):
        for old_fd in BUILD.glob('cvs2-framedata-*.json'):
            old_fd.unlink()
        subprocess.run([sys.executable, ROOT / 'scripts/viewer_data.py', '--decomp', decomp, '--out', VIEWER,
                        '--framedata', BUILD] + (['--framedata-only'] if a.skip_viewer else []), check=True)
    if not a.skip_viewer:
        z = zip_dir(VIEWER, DIST / 'viewer-data.zip', '')
        viewer = asset_entry(z, repo, a.tag)
        assets.append(z)
    else:
        viewer = old_index.get('viewer')
    if not a.skip_framedata:
        for old_fd in DIST.glob('cvs2-framedata-*.json'):
            old_fd.unlink()
        fd = next(BUILD.glob('cvs2-framedata-*.json'))
        meta = json.loads(fd.read_text())['meta']
        shutil.copyfile(fd, DIST / fd.name)
        shutil.copyfile(ROOT / 'FRAMEDATA.md', DIST / 'FRAMEDATA.md')
        framedata = asset_entry(DIST / fd.name, repo, a.tag) | {
            'schema': meta['schema']['version'], 'decomp_git': (meta.get('build') or {}).get('git'),
            'doc': f'https://github.com/{repo}/blob/main/FRAMEDATA.md'}
        assets += [DIST / fd.name, DIST / 'FRAMEDATA.md']
    else:
        framedata = old_index.get('framedata')

    for p in plugins:  # credit.json: who made a plugin we redistribute (shown on the site and in release notes)
        c = ROOT / 'plugins' / p['id'] / 'credit.json'
        if c.exists():
            p['credit'] = json.loads(c.read_text())
    index = {'format': 1, 'game': 'SLUS-20246', 'repo': repo, 'release': a.tag,
             'generated': datetime.date.today().isoformat(), 'plugins': plugins, 'viewer': viewer,
             'framedata': framedata}
    (ROOT / 'index/plugins.json').write_text(json.dumps(index, indent=2) + '\n')
    print('wrote index/plugins.json')
    for p in assets:
        print(f'  {p.relative_to(ROOT)}  {p.stat().st_size / 2**20:.1f} MiB')
    print('\nTo publish (review first):')
    print(f'  gh release create {a.tag} --repo {repo} --title "{a.tag}" ' + ' '.join(str(p.relative_to(ROOT)) for p in assets))
    print('  git add index/plugins.json plugins && git commit -m "release ' + a.tag + '" && git push')


if __name__ == '__main__':
    main()
