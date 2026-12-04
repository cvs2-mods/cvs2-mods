#!/usr/bin/env python3
"""Build the CvS2 PRO gameplay plugin (P147) from the user's retail ISO and the PRO xdelta.

The pack is derived from the disc, so it is written only to the local plugin folder (default
<save dir>/plugins/cvs2-pro), never into the repository. Needs xdelta3 on PATH.

  python3 plugins/cvs2-pro/build_pro_pack.py --iso "Capcom vs SNK 2 PS2.iso" --rules rules.wasm [--xdelta PATH] [--out DIR]

--rules is the rule module from rules/build_rules.py (the PRO game logic, for the decomp's port, min_engine 2).

Output (format: the decomp's docs/plugins.md, "Rule modules"):
  plugin.json        kind gameplay, min_engine 2, gameplay.rules "rules.wasm"
  rules.wasm         the rule module (copied from --rules)
  afs02/<fid>.bin    the PRO bytes of each AFS02 entry whose content changed
  data_patches.bin   ELF data changes by PS2 address ("CVS2DP\\x01\\x00", u32 count, {u32 addr, u32 len, bytes, pad4})
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]  # repository root
SECTOR = 2048
RETAIL_SHA256 = '61d80f0729e40ac9d598fcd3d9adadd6edbbb385b7c11defb109e076b889a7b8'  # retail SLUS-20246 (Redump)
PRO_SHA256 = 'e2b2118b7b6fce7dafe3a56f141c0059406f23d77450d2ece8250e0077b24cfa'
ELF_PATH, AFS_PATH = '/SLUS_202.46', '/PS2/AFS02.AFS'
DATA_START = 0x37C780  # guest image block (decomp docs/native-port.md, P152); below it is code
# Code changes inside the data block: handled by rules.wasm (rules/pro_changes.py), not patched.
CODE_IN_DATA = [(0x37D300, 0x37D640), (0x3D0068, 0x3D006C)]
PATCH_MAGIC = b'CVS2DP\x01\x00'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def iso_files(img):
    """ISO9660 path -> (lsn, size) for every file (img: bytes-like of the whole image)."""
    pvd = img[16 * SECTOR:17 * SECTOR]
    if pvd[1:6] != b'CD001':
        raise ValueError('not an ISO9660 image')
    out = {}

    def walk(lsn, size, path):
        d = img[lsn * SECTOR:lsn * SECTOR + size]
        i = 0
        while i < len(d):
            n = d[i]
            if n == 0:
                i = (i // SECTOR + 1) * SECTOR
                continue
            rec = d[i:i + n]
            ext, sz, flags, nl = struct.unpack_from('<I', rec, 2)[0], struct.unpack_from('<I', rec, 10)[0], rec[25], rec[32]
            name = rec[33:33 + nl]
            if name not in (b'\0', b'\1'):
                name = name.decode('ascii').split(';')[0]
                if flags & 2:
                    walk(ext, sz, path + name + '/')
                else:
                    out[path + name] = (ext, sz)
            i += n

    root = pvd[156:190]
    walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '/')
    return out


def afs_entries(data):
    if data[:4] != b'AFS\0':
        raise ValueError('not an AFS archive')
    n = struct.unpack_from('<I', data, 4)[0]
    return [bytes(data[o:o + s]) for o, s in (struct.unpack_from('<II', data, 8 + 8 * i) for i in range(n))]


def changed_entries(vanilla, pro):
    a, b = afs_entries(vanilla), afs_entries(pro)
    if len(a) != len(b):
        raise ValueError('AFS entry count differs: %d vs %d' % (len(a), len(b)))
    return {i: y for i, (x, y) in enumerate(zip(a, b)) if x != y}


def elf_loads(elf):
    phoff, phnum = struct.unpack_from('<I', elf, 0x1C)[0], struct.unpack_from('<H', elf, 0x2C)[0]
    out = []
    for i in range(phnum):
        p_type, off, vaddr, _, filesz = struct.unpack_from('<IIIII', elf, phoff + 32 * i)
        if p_type == 1:
            out.append((off, vaddr, filesz))
    return out


def elf_diff(vanilla, pro, gap=16):
    """[(vaddr, pro_bytes)] runs of differing loaded bytes; runs closer than `gap` merge."""
    if len(vanilla) != len(pro):
        raise ValueError('ELF size differs')
    runs = []
    for off, vaddr, size in elf_loads(vanilla):
        i, end = off, off + size
        while i < end:
            if vanilla[i] != pro[i]:
                j = i + 1
                while j < end and (vanilla[j] != pro[j] or vanilla[j:min(j + gap, end)] != pro[j:min(j + gap, end)]):
                    j += 1
                runs.append((vaddr + i - off, bytes(pro[i:j])))
                i = j
            else:
                i += 1
    return runs


def split_data(runs):
    """Data patches: runs in the data block, minus the code-in-data ranges (cut at their edges)."""
    out = []
    for addr, data in runs:
        if addr < DATA_START:
            continue
        pieces = [(addr, data)]
        for lo, hi in CODE_IN_DATA:
            nxt = []
            for a, d in pieces:
                e = a + len(d)
                if e <= lo or a >= hi:
                    nxt.append((a, d))
                    continue
                if a < lo:
                    nxt.append((a, d[:lo - a]))
                if e > hi:
                    nxt.append((hi, d[hi - a:]))
            pieces = nxt
        out += [p for p in pieces if p[1]]
    return out


def encode_patches(patches):
    blob = bytearray(PATCH_MAGIC + struct.pack('<I', len(patches)))
    for addr, data in patches:
        blob += struct.pack('<II', addr, len(data)) + data
        blob += b'\0' * (-len(data) % 4)
    return bytes(blob)


def decode_patches(blob):
    if blob[:8] != PATCH_MAGIC:
        raise ValueError('bad data_patches magic')
    n, i, out = struct.unpack_from('<I', blob, 8)[0], 12, []
    for _ in range(n):
        addr, size = struct.unpack_from('<II', blob, i)
        out.append((addr, bytes(blob[i + 8:i + 8 + size])))
        i += 8 + size + (-size % 4)
    if i != len(blob):
        raise ValueError('trailing bytes in data_patches')
    return out


def manifest(changed):
    return {
        'format': 1, 'game': 'SLUS-20246', 'id': 'cvs2-pro', 'name': 'Capcom vs SNK 2 PRO', 'version': '1.1',
        'kind': 'gameplay', 'min_engine': 2,
        'author': 'Justin Gibbins', 'url': 'https://romhackplaza.org/romhacks/capcom-vs-snk-2-pro-playstation-2/',
        'description': 'Capcom vs. SNK 2 PRO by Justin Gibbins: EO fixes, roll cancelling, balance and text. Native port only.',
        'gameplay': {'rules': 'rules.wasm', 'afs': [{'archive': 2, 'dir': 'afs02', 'entries': sorted(changed)}],
                     'data_patches': 'data_patches.bin'},
    }


def save_dir():
    if os.environ.get('PORT_SAVE_DIR'):
        return pathlib.Path(os.environ['PORT_SAVE_DIR'])
    home = pathlib.Path.home()
    if sys.platform == 'darwin':
        return home / 'Library/Application Support/cvs2'
    if sys.platform == 'win32':
        return pathlib.Path(os.environ.get('APPDATA', home)) / 'cvs2'
    return pathlib.Path(os.environ.get('XDG_DATA_HOME', home / '.local/share')) / 'cvs2'


def build(iso, xdelta, out, rules, check_hashes=True):
    if check_hashes and sha256(iso) != RETAIL_SHA256:
        raise SystemExit('%s is not the retail SLUS-20246 image (Redump, SHA-256 %s...)' % (iso, RETAIL_SHA256[:16]))
    if not shutil.which('xdelta3'):
        raise SystemExit('xdelta3 not found (macOS: brew install xdelta)')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        pro_iso = pathlib.Path(tmp) / 'pro.iso'
        subprocess.run(['xdelta3', '-d', '-f', '-s', str(iso), str(xdelta), str(pro_iso)], check=True)
        if check_hashes and sha256(pro_iso) != PRO_SHA256:
            raise SystemExit('the patched image is not the known PRO build (SHA-256 %s...)' % PRO_SHA256[:16])
        a, b = iso.read_bytes(), pro_iso.read_bytes()
    fa, fb = iso_files(a), iso_files(b)
    if fa != fb:
        raise SystemExit('PRO moved or resized disc files; this tool expects the same layout')
    for path, (lsn, size) in fa.items():
        same = a[lsn * SECTOR:lsn * SECTOR + size] == b[lsn * SECTOR:lsn * SECTOR + size]
        if not same and path not in (ELF_PATH, AFS_PATH):
            raise SystemExit('PRO changes %s; this tool expects only %s and %s' % (path, ELF_PATH, AFS_PATH))

    def body(img, path):
        lsn, size = fa[path]
        return img[lsn * SECTOR:lsn * SECTOR + size]

    changed = changed_entries(body(a, AFS_PATH), body(b, AFS_PATH))
    patches = split_data(elf_diff(body(a, ELF_PATH), body(b, ELF_PATH)))
    if out.exists():
        shutil.rmtree(out)
    (out / 'afs02').mkdir(parents=True)
    for fid, data in changed.items():
        (out / 'afs02' / ('%d.bin' % fid)).write_bytes(data)
    (out / 'data_patches.bin').write_bytes(encode_patches(patches))
    shutil.copyfile(rules, out / 'rules.wasm')
    (out / 'plugin.json').write_text(json.dumps(manifest(changed), indent=2) + '\n')
    return changed, patches


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', type=pathlib.Path, required=True, help='retail SLUS-20246 ISO (Redump)')
    ap.add_argument('--xdelta', type=pathlib.Path, default=ROOT / 'inputs/Capcom vs SNK 2 Pro.xdelta')
    ap.add_argument('--rules', type=pathlib.Path, required=True, help='rule module rules.wasm (rules/build_rules.py)')
    ap.add_argument('--out', type=pathlib.Path, help='plugin folder (default <save dir>/plugins/cvs2-pro)')
    a = ap.parse_args()
    out = (a.out or save_dir() / 'plugins/cvs2-pro').resolve()
    changed, patches = build(a.iso.resolve(), a.xdelta.resolve(), out, a.rules.resolve())
    print('%s: %d AFS02 entries, %d data patches (%d bytes)' % (out, len(changed), len(patches),
                                                              sum(len(d) for _, d in patches)))
    print('enable it by adding "cvs2-pro" to %s ("enabled" list) or with the launcher' % (out.parent.parent / 'plugins.json'))


if __name__ == '__main__':
    main()
