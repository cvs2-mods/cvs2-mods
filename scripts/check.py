#!/usr/bin/env python3
"""Checks run in CI and before a commit: plugin manifests and the catalogue.

  python3 scripts/check.py"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ID = re.compile(r'^[a-z0-9._-]+$')
KINDS = {'render', 'texture-pack', 'gameplay'}
errors = []


def err(msg):
    errors.append(msg)


for d in sorted((ROOT / 'plugins').iterdir()):
    if not d.is_dir():
        continue
    mf = d / 'plugin.json'
    if not mf.exists():
        if not (d / 'build_pro_pack.py').exists():
            err(f'{d.name}: no plugin.json')
        continue
    m = json.loads(mf.read_text())
    for k in ('format', 'game', 'id', 'name', 'version', 'kind', 'min_engine'):
        if k not in m:
            err(f'{d.name}: plugin.json has no "{k}"')
    if m.get('id') != d.name:
        err(f'{d.name}: id {m.get("id")!r} must equal the folder name')
    if not ID.match(str(m.get('id', ''))):
        err(f'{d.name}: id must be lower-case letters, digits, . _ -')
    if m.get('game') != 'SLUS-20246':
        err(f'{d.name}: game must be SLUS-20246')
    if m.get('kind') not in KINDS:
        err(f'{d.name}: unknown kind {m.get("kind")!r}')

idx = json.loads((ROOT / 'index/plugins.json').read_text())
for p in idx.get('plugins', []):
    if p.get('distribution') == 'release' and p.get('url') and not re.fullmatch(r'[0-9a-f]{64}', p.get('sha256', '')):
        err(f'index: {p["id"]} has a URL but no sha256')
    if p.get('distribution') == 'recipe' and not (ROOT / p.get('recipe', '')).exists():
        err(f'index: {p["id"]} recipe {p.get("recipe")} is missing')

fd = idx.get('framedata')
if fd:
    if not re.fullmatch(r'[0-9a-f]{64}', fd.get('sha256', '')) or not re.fullmatch(r'\d+\.\d+\.\d+', fd.get('schema', '')):
        err('index: framedata needs a sha256 and a schema version')
    if fd.get('asset') != f'cvs2-framedata-{fd.get("schema")}.json':
        err(f'index: framedata asset {fd.get("asset")!r} must be cvs2-framedata-<schema>.json')
if not (ROOT / 'FRAMEDATA.md').exists():
    err('FRAMEDATA.md (the frame data schema) is missing')

print('\n'.join(errors) or 'OK')
sys.exit(1 if errors else 0)
