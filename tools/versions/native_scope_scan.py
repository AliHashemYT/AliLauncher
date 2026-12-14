"""Which native function names a Minecraft version makes LWJGL resolve, against the Orbis scope tables.

LWJGL 3 resolves every function of a binding in its `$Functions` class initializer (by name, through the
library's lookup). On Orbis the SDL3, freetype, shaderc and spirv-cross libraries are statically linked and
looked up through generated name tables (static-modules-game.c -> *-scope.c / sdl343-symbols.c). A binding
the 26.3 client never used can therefore reference names no table has: 2.63's review found 26.4's
PipelineValidator using SPIRV-Tools (`SPV`) through the shaderc scope. This scan lists, per version, every
binding class the client references and every name its `$Functions` would look up that the scope table
lacks. OpenAL (alcGetProcAddress) and Vulkan (vkGetInstanceProcAddr) resolve dynamically and are skipped.

usage: python native_scope_scan.py 26.3 26.4 [--scope-dir DIR ...]
"""
import argparse, json, re, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CACHE
from classfile import parse

PROVIDERS = Path(r'G:/OrbisCraft-Builds/minecraft263-providers/run-20261102T192440586197Z')
SDL = Path(r'G:/OrbisCraft-Builds/lwjgl343-sdl-link/run-20261101T223106729618Z/sdl343-symbols.c')
# LWJGL module -> scope table source; None = resolved dynamically / not a name-table scope.
MODULES = {'lwjgl-sdl': [SDL], 'lwjgl-freetype': [PROVIDERS / 'freetype-scope.c'],
           'lwjgl-shaderc': [PROVIDERS / 'shaderc-scope.c'], 'lwjgl-spvc': [PROVIDERS / 'spvc-scope.c']}


def table(paths):
    names = set()
    for p in paths:
        text = Path(p).read_text(encoding='utf8', errors='replace')
        names |= set(re.findall(r'__asm__\("([A-Za-z_][A-Za-z0-9_]*)"\)', text))
        names |= set(re.findall(r'\{"([A-Za-z_][A-Za-z0-9_]*)",', text))
    return names


def scan(version, tables):
    meta = json.loads((CACHE / f'versions/{version}/{version}.json').read_text())
    client = CACHE / f'versions/{version}/{version}.jar'
    refs = set()
    with zipfile.ZipFile(client) as z:
        for n in z.namelist():
            if n.endswith('.class'):
                ci = parse(z.read(n), members=False)
                refs |= {c for c in ci.class_refs if c.startswith('org/lwjgl/')}
                refs |= {m[0] for m in ci.member_refs if m[0].startswith('org/lwjgl/')}
    report = {}
    for lib in meta['libraries']:
        parts = lib['name'].split(':')
        if len(parts) != 3 or parts[0] != 'org.lwjgl' or parts[1] not in tables:
            continue
        jar = CACHE / 'libraries' / lib['downloads']['artifact']['path']
        with zipfile.ZipFile(jar) as z:
            for n in z.namelist():
                if not n.endswith('$Functions.class'):
                    continue
                outer = n[:-len('$Functions.class')]
                if outer not in refs:
                    continue
                ci = parse(z.read(n), members=False)
                names = {s for s in ci.strings if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', s) and not s.startswith(('org', 'java'))}
                missing = sorted(names - tables[parts[1]])
                report[outer] = dict(module=parts[1], names=len(names), missing=missing)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('versions', nargs='+')
    ap.add_argument('--extra', action='append', default=[], help='module=path.c: an extra scope table source')
    a = ap.parse_args()
    tables = {m: table(p) for m, p in MODULES.items()}
    for e in a.extra:
        m, p = e.split('=', 1)
        tables[m] = tables.get(m, set()) | table([p])
    out = {}
    for v in a.versions:
        out[v] = scan(v, tables)
        for cls, row in sorted(out[v].items()):
            flag = 'MISSING %d' % len(row['missing']) if row['missing'] else 'ok'
            print(f'{v} {cls} [{row["module"]}] names={row["names"]} {flag}')
            if row['missing']:
                print('    ' + ' '.join(row['missing'][:80]))
    print(json.dumps({v: {c: len(r['missing']) for c, r in out[v].items()} for v in out}))


if __name__ == '__main__':
    main()
