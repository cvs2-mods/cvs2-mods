#!/usr/bin/env python3
"""Build the CvS2 PRO rule module (rules.wasm) from the decomp's port build copies and pro_changes.py.

For each hook TU/function in pro_changes.CHANGES, the vanilla body is taken from the build copy of its TU
(<WASM_BOOT>/src/<TU>.c, made by a decomp port build) with the decomp's rules_module.py extract, the PRO changes are
applied, and the function is renamed to its hook name. Then rules_module.py build compiles the sources into a
side module and checks its imports and hook signatures against that build (--symbols).

  python3 build_rules.py --decomp PATH --wasm-boot DIR -o rules.wasm

PATH is the decomp checkout (its port/tools/rules_module.py is used); DIR is a port build from
`make -C PATH/port bootslice-native WASM_BOOT=DIR NATIVE_BOOT=...`, which needs the user's disc.
"""
import argparse
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pro_changes as pc  # noqa: E402


def generate(decomp, wasm_boot, out):
    """Write one C source per TU to out; returns their paths."""
    tool = decomp / 'port/tools/rules_module.py'
    by_tu = {}
    for tu, name, changes, prelude in pc.CHANGES:
        by_tu.setdefault(tu, []).append((name, changes, prelude))
    files = []
    for tu, items in by_tu.items():
        src = wasm_boot / 'src' / (tu + '.c')
        if not src.is_file():
            raise SystemExit('build_rules: %s not found (make the decomp port build with WASM_BOOT=%s)' % (src, wasm_boot))
        names = [n + '_vanilla' for n, _, _ in items]
        r = subprocess.run([sys.executable, str(tool), 'extract', str(src), *names], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('build_rules: rules_module.py extract %s failed:\n%s' % (tu, r.stderr.strip()))
        text = r.stdout
        preludes = ''.join(p for _, _, p in items)
        for name, changes, _ in items:
            # the definition (not the prototype): last occurrence of the head
            heads = [m.start() for m in re.finditer(r'^[^\n;]*\b%s_vanilla\(' % name, text, re.M)]
            if not heads:
                raise SystemExit('build_rules: %s_vanilla not in %s (is it still a hook in rule_hooks.txt?)' % (name, src))
            h = heads[-1]
            brace = text.index('{', h)
            end = text.index('\n}', brace) + 2
            try:
                body = pc.replace_all(text[brace:end], changes, '%s.%s' % (tu, name))
            except pc.Stale as e:
                raise SystemExit('build_rules: stale change, %s' % e)
            text = text[:h] + text[h:brace].replace(name + '_vanilla(', name + '(', 1) + body + text[end:]
        first = min(m.start() for n, _, _ in items for m in re.finditer(r'^[^\n;]*\b%s\([^;]*$' % n, text, re.M))
        text = text[:first] + preludes + '\n' + text[first:]
        path = out / (tu + '.c')
        path.write_text(text)
        files.append(str(path))
    return files


def build(decomp, wasm_boot, target):
    """Sources go to <target dir>/rules_src (a fixed path, so the module's name section and bytes are reproducible)."""
    tool = decomp / 'port/tools/rules_module.py'
    src = target.parent / 'rules_src'
    src.mkdir(parents=True, exist_ok=True)
    files = generate(decomp, wasm_boot, src)
    cmd = [sys.executable, str(tool), 'build', '-o', str(target),
           '--symbols', str(wasm_boot / 'guest_symbols.txt'), *files]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--decomp', type=pathlib.Path, required=True, help='decomp checkout (Capcom vs SNK 2)')
    ap.add_argument('--wasm-boot', type=pathlib.Path, required=True, help='decomp port build dir (WASM_BOOT)')
    ap.add_argument('-o', '--out', type=pathlib.Path, required=True, help='rules.wasm to write')
    a = ap.parse_args()
    decomp, wasm_boot = a.decomp.resolve(), a.wasm_boot.resolve()
    if not (decomp / 'port/tools/rules_module.py').is_file():
        raise SystemExit('build_rules: %s has no port/tools/rules_module.py' % decomp)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    build(decomp, wasm_boot, a.out.resolve())
    print('build_rules: %s (%d hooks)' % (a.out, len(pc.CHANGES)))


if __name__ == '__main__':
    main()
