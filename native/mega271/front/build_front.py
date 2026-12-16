"""AliLauncher by AliHashemYT. 2.71 frontend (eboot.bin): the plain-language launcher.

From the 2.67 frontend link: ui/ replaces the screens, navigation and messages; patches.py edits platform.cpp and
store.cpp; ../services/services_jar.py builds the launcher service in the jar, and session.o pins the new jar. handoff.o is the
2.67 one. LcUi and LcInstance changed size, so every object that includes ui.h or uses the store is compiled again
from one complete source tree.
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, bind, output, report, run
sys.path.insert(0, str(HERE))
import patches
sys.path.insert(0, str(HERE.parent / 'services'))
import services_jar

REBUILT = ('ui_layout', 'store', 'ui', 'platform', 'services', 'catalog_ui', 'account', 'r4_bridge', 'ali_actions', 'native_ui')



def store_names(tree):
    return set(re.findall(r'\b(?:lc_\w+|Lc[A-Z]\w*)', (tree / 'core/store.h').read_text(encoding='utf8')))


def main():
    f253 = json.loads((ROOT / 'artifacts/frontend253.json').read_text(encoding='utf8'))
    f267 = json.loads((ROOT / 'artifacts/frontend267.json').read_text(encoding='utf8'))
    assert bind(f267['executable']['path']) == f267['executable'] and bind(f267['jar']['path']) == f267['jar']
    base, last = Path(f253['outputDirectory']), Path(f267['outputDirectory'])
    commands = {Path(c['log']['path']).stem: c['command'] for c in f253['commands']}
    link = list({Path(c['log']['path']).stem: c['command'] for c in f267['commands']}['link-C1-267'])
    old_tree = base / 'frontend-source'
    out = output('alilauncher-frontend271')
    print(out, flush=True)
    tree = out / 'frontend-source'
    for part in ('core', 'input', 'auth', 'third_party'):
        if (old_tree / part).is_dir():
            shutil.copytree(old_tree / part, tree / part)
    (tree / 'core/platform.cpp').write_text(patches.platform((last / 'platform/platform.cpp').read_text(encoding='utf8')), encoding='utf8')
    (tree / 'core/store.cpp').write_text(patches.store((last / 'store/store.cpp').read_text(encoding='utf8')), encoding='utf8')
    (tree / 'auth/native_ui.cpp').write_text(patches.native_ui((tree / 'auth/native_ui.cpp').read_text(encoding='utf8')), encoding='utf8')
    (tree / 'core/store.h').write_text(patches.store_header((tree / 'core/store.h').read_text(encoding='utf8')), encoding='utf8')
    for p in sorted((HERE / 'ui').iterdir()):
        shutil.copyfile(p, tree / 'core' / p.name)
    for name in ('r4_bridge.cpp', 'r4_bridge.h'):     # an older copy that must never be picked up
        (tree / 'input' / name).unlink()
    users = {p.stem for p in tree.rglob('*.cpp') if any('"' + h + '"' in p.read_text(encoding='utf8', errors='replace')
             for h in ('ui.h', 'ui_layout.h', 'r4_bridge.h', 'services.h')) and 'native-frontend-' + p.stem in commands}
    assert users <= set(REBUILT), users - set(REBUILT)
    # LcInstance and LcStore grew: an object that is not compiled again may only use lc_atomic from store.h.
    for p in sorted(tree.rglob('*.cpp')):
        text = p.read_text(encoding='utf8', errors='replace')
        if '"store.h"' in text and 'native-frontend-' + p.stem in commands and p.stem not in REBUILT:
            names = set(re.findall(r'\b(?:lc_\w+|Lc[A-Z]\w*)', text)) & store_names(tree)
            assert names <= {'lc_atomic'}, (p.name, names)

    steps, replacements = [], {}
    jar, jar_changed = services_jar.build(f267['jar']['path'], out, steps)
    labels = {Path(c['log']['path']).stem: c['command'] for c in f267['commands']}
    sess = out / 'session'
    shutil.copytree(last / 'session', sess)
    header = (sess / 'minecraft_inputs.h').read_text(encoding='utf8')
    pattern = r'("[^"]*/ps4-real-minecraft-launch\.jar",\s*)' + str(f267['jar']['bytes']) + r'ULL,\s*"' + f267['jar']['sha256'] + '"'
    header, n = re.subn(pattern, lambda m: m.group(1) + str(jar['bytes']) + 'ULL,"' + jar['sha256'] + '"', header)
    assert n == 1 and f267['jar']['sha256'] not in header
    (sess / 'minecraft_inputs.h').write_text(header, encoding='utf8')
    cmd = [a.replace(str(last / 'session'), str(sess)) for a in labels['compile-session-267']]
    old_session = str(last / 'session.o')
    cmd[cmd.index('-o') + 1] = str(out / 'session.o')
    steps.append(run(cmd, out, 'compile-session-271'))
    assert link.count(old_session) == 1, old_session
    link[link.index(old_session)] = str(out / 'session.o')
    replacements[old_session] = str(out / 'session.o')
    for name in REBUILT + ('plain_text',):
        like = 'ui' if name == 'plain_text' else name
        cmd = [a.replace(str(old_tree), str(tree)) for a in commands['native-frontend-' + like]]
        obj = out / ('frontend-' + name + '.o')
        cmd[cmd.index('-c') + 1] = str(tree / ('auth' if name == 'native_ui' else 'core') / (name + '.cpp'))
        cmd[cmd.index('-o') + 1] = str(obj)
        row = run(cmd, out, 'compile-' + name + '-271')
        steps.append(row)
        if name != 'plain_text':
            old = [a for a in link if Path(a).name == obj.name]
            assert len(old) == 1, old
            link[link.index(old[0])] = str(obj)
            replacements[old[0]] = str(obj)
    ui = link.index(str(out / 'frontend-ui.o'))
    link.insert(ui + 1, str(out / 'frontend-plain_text.o'))
    elf = out / 'launcher271.elf'
    link[link.index('-o') + 1] = str(elf)
    steps.append(run(link, out, 'link-C1-271'))
    data = elf.read_bytes()
    assert jar['sha256'].encode() in data and f267['jar']['sha256'].encode() not in data
    for need in (b'/app0/game25.bin', b'/app0/game263.bin', b'/app0/game-c2.bin', b'port25-instance.ini',
                 b'port263-instance.ini', b'Which Minecraft do you want?', b'Version 2.71', b'port17-instance.ini',
                 b'/app0/runtime/generic17/versions.ini', b'/app0/game25/contract.ini', b'/app0/runtime/fabric/smooth-1.20.1', b'game.install'):
        assert need in data, need
    for gone in (b'recoverable Trash', b'Preparing Fabulously Optimized', b'fabulously-optimized-5.2.8'):
        assert gone not in data, gone
    report('frontend271.json', dict(schema=1, status='frontend_plain_language_linked', outputDirectory=str(out),
        base=bind(ROOT / 'artifacts/frontend267.json'), executable=bind(elf), jar=jar, baseJar=f267['jar'], jarChanged=jar_changed,
        replacements=replacements, added=[str(out / 'frontend-plain_text.o')],
        objects={Path(v).name: bind(v) for v in [*replacements.values(), str(out / 'frontend-plain_text.o')]},
        sources=[bind(p) for p in [HERE / 'patches.py', Path(services_jar.__file__), *sorted(Path(services_jar.__file__).parent.glob('java/*.java')), *sorted((HERE / 'ui').iterdir())]],
        builder=bind(__file__), commands=steps, physicalPS4Tested=False))


if __name__ == '__main__':
    main()
