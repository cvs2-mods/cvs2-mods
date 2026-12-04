"""build_pro_pack on synthetic inputs (AFS entry diff, ELF data diff, code-in-data cut, patch encoding,
ISO9660 walk). The real build needs the user's ISO and the PRO xdelta and is not run here."""
import struct
import unittest

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'plugins/cvs2-pro'))
import build_pro_pack as pp  # noqa: E402


def afs(entries):
    head = 8 + 8 * len(entries)
    off = (head + 0x7FF) & ~0x7FF
    toc, body = bytearray(b'AFS\0' + struct.pack('<I', len(entries))), bytearray()
    for e in entries:
        toc += struct.pack('<II', off + len(body), len(e))
        body += e + b'\0' * (-len(e) % 0x800)
    return bytes(toc + b'\0' * (off - len(toc)) + body)


def elf(vaddr, payload):
    """One PT_LOAD at file offset 0x100."""
    hdr = bytearray(0x100)
    hdr[:4] = b'\x7fELF'
    struct.pack_into('<I', hdr, 0x1C, 0x34)
    struct.pack_into('<H', hdr, 0x2C, 1)
    struct.pack_into('<IIIIIIII', hdr, 0x34, 1, 0x100, vaddr, vaddr, len(payload), len(payload), 5, 0x10)
    return bytes(hdr + payload)


def iso(files):
    """Minimal ISO9660: root directory with one subdirectory per path component; files: {'/A/B': bytes}."""
    S = pp.SECTOR
    img = bytearray(S * 18)
    tree = {}
    for path, data in files.items():
        parts = path.strip('/').split('/')
        node = tree
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = data

    def rec(name, lsn, size, is_dir):
        n = name.encode()
        r = bytearray(33 + len(n) + (len(n) + 1) % 2)
        r[0] = len(r)
        struct.pack_into('<I', r, 2, lsn)
        struct.pack_into('<I', r, 10, size)
        r[25] = 2 if is_dir else 0
        r[32] = len(n)
        r[33:33 + len(n)] = n
        return bytes(r)

    def place(node):
        lsn = len(img) // S
        img.extend(bytes(S))
        recs = [rec('\0', lsn, S, True), rec('\1', lsn, S, True)]
        for name, val in sorted(node.items()):
            if isinstance(val, dict):
                sub = place(val)
                recs.append(rec(name, sub, S, True))
            else:
                at = len(img) // S
                img.extend(val + bytes(-len(val) % S))
                recs.append(rec(name + ';1', at, len(val), False))
        blob = b''.join(recs)
        img[lsn * S:lsn * S + len(blob)] = blob
        return lsn

    root = place(tree)
    img[16 * S:16 * S + 6] = b'\x01CD001'
    img[16 * S + 156:16 * S + 190] = rec('\0', root, S, True)
    return bytes(img)


class ProPackTest(unittest.TestCase):
    def test_changed_entries_ignore_moves(self):
        a = afs([b'one', b'two' * 900, b'three'])
        b = afs([b'one', b'TWO' * 1000, b'three'])  # entry 1 grows: entry 2 moves
        self.assertEqual(pp.changed_entries(a, b), {1: b'TWO' * 1000})

    def test_elf_diff_merges_close_runs(self):
        base = bytes(range(256)) * 4
        pro = bytearray(base)
        pro[10] ^= 1
        pro[14] ^= 1   # within 16 bytes: one run
        pro[200] ^= 1  # separate run
        runs = pp.elf_diff(elf(0x400000, base), elf(0x400000, bytes(pro)))
        self.assertEqual([(a, len(d)) for a, d in runs], [(0x40000A, 5), (0x4000C8, 1)])

    def test_split_data_drops_code_and_cuts_cave(self):
        runs = [(0x200000, b'code'),                       # below the data block
                (0x37D2F0, b'A' * 0x20),                   # straddles the cave start 0x37D300
                (0x3D0060, bytes(range(16))),              # covers the jump-table word 0x3D0068
                (0x3D05D0, b'gauge')]
        self.assertEqual(pp.split_data(runs), [
            (0x37D2F0, b'A' * 0x10),
            (0x3D0060, bytes(range(8))), (0x3D006C, bytes(range(12, 16))),
            (0x3D05D0, b'gauge')])

    def test_patch_roundtrip(self):
        patches = [(0x3813D3, b'\x02'), (0x39BA14, b'abcdef'), (0x3D2AA8, b'x' * 8)]
        blob = pp.encode_patches(patches)
        self.assertEqual(blob[:8], pp.PATCH_MAGIC)
        self.assertEqual(len(blob) % 4, 0)
        self.assertEqual(pp.decode_patches(blob), patches)
        with self.assertRaises(ValueError):
            pp.decode_patches(blob + b'\0')

    def test_iso_files(self):
        img = iso({'/SLUS_202.46': b'elf' * 10, '/PS2/AFS02.AFS': b'afs' * 1000})
        files = pp.iso_files(img)
        self.assertEqual(sorted(files), ['/PS2/AFS02.AFS', '/SLUS_202.46'])
        lsn, size = files['/PS2/AFS02.AFS']
        self.assertEqual(img[lsn * pp.SECTOR:lsn * pp.SECTOR + size], b'afs' * 1000)

    def test_manifest(self):
        m = pp.manifest({513: b'', 6: b''})
        self.assertEqual((m['kind'], m['id'], m['min_engine'], m['gameplay']['rules']),
                         ('gameplay', 'cvs2-pro', 2, 'rules.wasm'))
        self.assertEqual(m['gameplay']['afs'], [{'archive': 2, 'dir': 'afs02', 'entries': [6, 513]}])


if __name__ == '__main__':
    unittest.main()
