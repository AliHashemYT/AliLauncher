"""AliLauncher by AliHashemYT. 2.67 frontend: the 2.63 recipe (native/mega263/build_front.py) plus one store change.

The "Fabric Custom 1.20.1" template (lc_create_template kind 2) used to make a Fabric instance with an empty
mods folder. It now makes the instance exactly like the Fabulously Optimized template (createFo: Fabric 1.20.1
with the packaged Sodium/Iris/Controlify set the launcher jar's compatibility checks are pinned to), under the
name the user chose. Nothing else changes: the launcher jar is rebuilt by the 2.63 recipe and must be
byte-identical to the 2.63 one, so session.o pins the same jar hash.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
M263 = ROOT / 'native/mega263'
source = M263 / 'build_front.py'
text = source.read_text(encoding='utf8')

KIND_OLD = ' if(kind==1)return createFo(s,name,out,nullptr);\n'
KIND_NEW = (' /* 2.67: Fabric Custom 1.20.1 gets the same mods as Fabulously Optimized, under the chosen name. */\n'
            ' if(kind==1||kind==2)return createFo(s,name,out,nullptr);\n')


def store267(t):
    assert t.count(KIND_OLD) == 1, KIND_OLD
    return t.replace(KIND_OLD, KIND_NEW)


def once(a, b):
    global text
    assert text.count(a) == 1, a
    text = text.replace(a, b)


once("\nHERE = Path(__file__).resolve().parent\n", "\nHERE = Path(" + repr(str(M263)) + ")\n")
once("'store': ('core/store.cpp', store)", "'store': ('core/store.cpp', lambda body: store267(store(body)))")
once("output('alilauncher-frontend263')", "output('alilauncher-frontend267')")
once("'compile-launcher-jar-263'", "'compile-launcher-jar-267'")
once("'compile-' + key + '-263'", "'compile-' + key + '-267'")
once("'compile-platform-263'", "'compile-platform-267'")
once("'compile-session-263'", "'compile-session-267'")
once("'link-C1-263'", "'link-C1-267'")
once("out / 'launcher263.elf'", "out / 'launcher267.elf'")
once("report('frontend263.json', dict(schema=1, status='frontend_game25_route_linked',",
     "report('frontend267.json', dict(schema=1, status='frontend_fabric_custom_as_fo_linked', recipe=bind(source), "
     "storePatch=dict(old=KIND_OLD, new=KIND_NEW),")
once("builder=bind(__file__)", "builder=[bind(source), bind(OWN)]")
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source), 'source': source,
                                          'store267': store267, 'KIND_OLD': KIND_OLD, 'KIND_NEW': KIND_NEW,
                                          'OWN': Path(__file__).resolve()})

# Gates against the shipped 2.63 frontend: the same jar, the patch in store.cpp, and only store.o differing in code.
f263 = json.loads((ROOT / 'artifacts/frontend263.json').read_text(encoding='utf8'))
f267 = json.loads((ROOT / 'artifacts/frontend267.json').read_text(encoding='utf8'))
assert f267['jar']['sha256'] == f263['jar']['sha256'] and f267['jar']['bytes'] == f263['jar']['bytes'], 'launcher jar changed'
assert sorted(f267['objects']) == sorted(f263['objects'])
store_src = Path(f267['outputDirectory']) / 'store/store.cpp'
old_src = Path(f263['outputDirectory']) / 'store/store.cpp'
new_body, old_body = store_src.read_text(encoding='utf8'), old_src.read_text(encoding='utf8')
assert new_body == old_body.replace(KIND_OLD, KIND_NEW) and new_body != old_body
assert f267['objects']['frontend-store.o']['sha256'] != f263['objects']['frontend-store.o']['sha256']
# -g embeds the output folder; with it mapped back, the other three objects must equal the 2.63 ones byte for byte.
A, B = Path(f263['outputDirectory']), Path(f267['outputDirectory'])
for name in ('frontend-handoff.o', 'frontend-platform.o', 'session.o'):
    x, y = (A / name).read_bytes(), (B / name).read_bytes()
    for b, a in ((str(B), str(A)), (str(B).replace(chr(92), '/'), str(A).replace(chr(92), '/')), (B.name, A.name), ('frontend267', 'frontend263')):
        y = y.replace(b.encode(), a.encode())
    assert x == y, name + ' differs from 2.63 beyond its output path'
print('handoff/platform/session objects equal 2.63 (path-normalised); jar identical; store.cpp differs only by the kind-2 patch', flush=True)
