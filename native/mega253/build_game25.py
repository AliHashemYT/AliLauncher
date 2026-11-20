"""AliLauncher by AliHashemYT. Link the Java 25 Unix socket dispatcher into the actual game."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'native/launcher-v251'))
from common import LLVM, SDK, bind, output, report, run


def receipt(name):
    return json.loads((ROOT / 'artifacts' / name).read_text(encoding='utf8'))


def compile_source(command, source, target):
    c = list(command)
    c[c.index('-c') + 1] = str(source)
    c[c.index('-o') + 1] = str(target)
    return c


def build():
    game = receipt('minecraft263-game-build-v251.json')
    net = receipt('minecraft263-network-components-v245.json')
    previous = receipt('minecraft263-game-build-v246.json')
    out = output('minecraft263-game253')
    original = Path(game['outputDirectory'])
    steps = []
    source_tree = ROOT / '.deps/openjdk25-freebsd'
    rel = 'src/java.base/unix/native/libnio/ch/UnixDispatcher.c'
    source = source_tree / rel
    archive = net['sourceArchive']
    assert bind(archive['path']) == archive
    with tarfile.open(archive['path'], 'r|gz') as tar:
        member = next(m for m in tar if m.isfile() and m.name.split('/',1)[-1] == rel)
        upstream = tar.extractfile(member).read()
    assert source.read_bytes().replace(b'\r\n', b'\n') == upstream.replace(b'\r\n', b'\n')
    c_flags = next(r['command'] for r in net['commands'] if '-c' in r['command'])
    dispatcher = out / 'UnixDispatcher.o'
    steps.append(run(compile_source(c_flags, source, dispatcher), out, 'build-openjdk25-dispatcher'))
    exports = subprocess.check_output([LLVM/'llvm-nm.exe', '--defined-only', '--extern-only', dispatcher], text=True)
    new_symbols = sorted(re.findall(r'\bT (Java_sun_nio_ch_UnixDispatcher_\w+)', exports))
    assert new_symbols == ['Java_sun_nio_ch_UnixDispatcher_' + s for s in ('close0', 'init', 'preClose0')]
    table = next(r for r in game['sources'] if Path(r['path']).name == 'builtin-table.cpp')
    assert table == bind(table['path'])
    entries = re.findall(r'__asm__\("([^"]+)"\)', Path(table['path']).read_text())
    assert entries == sorted(set(entries)) and not set(entries).intersection(new_symbols)
    entries = sorted(entries + new_symbols)
    declarations = [f'extern "C" void f{i}() __asm__("{name}");' for i,name in enumerate(entries)]
    rows = ['{"%s",&f%d},' % (name,i) for i,name in enumerate(entries)]
    generated = out / 'builtin-table.cpp'
    generated.write_text('\n'.join(['#include "orbis_builtin_java.h"', *declarations,
        'static const Ps4jvmBuiltinSymbol symbols[]={', *rows, '};',
        'extern "C" int ps4jvm_register_compiled_java(){return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0]));}']), encoding='utf8')
    cmd = next(r['command'] for r in previous['commands'] if '-c' in r['command'] and table['path'] in r['command'])
    link = list(game['linkCommand'])
    old_object = cmd[cmd.index('-o')+1]
    assert link.count(old_object) == 1
    link[link.index(old_object):link.index(old_object)+1] = [str(out/'builtin-table.o'), str(dispatcher)]
    steps.append(run(compile_source(cmd, generated, out/'builtin-table.o'), out, 'compile-sorted-jni-table'))
    identity = 'alilauncher-minecraft263-v253-' + hashlib.sha256(
        (bind(source)['sha256'] + table['sha256'] + bind(__file__)['sha256']).encode()).hexdigest()[:16]
    for name in ('java25_identity.h','sdl_probe_identity.h','early.h'):
        text = (original/name).read_text(encoding='utf8').replace(game['buildId'], identity)
        (out/name).write_text(text, encoding='utf8')
    for row in game['commands']:
        c = row['command']
        if '-c' not in c:
            continue
        src = Path(c[c.index('-c')+1])
        dest = Path(c[c.index('-o')+1])
        assert dest.parent == original and src.parent == original
        shutil.copyfile(src, out/src.name)
        c = compile_source(c, out/src.name, out/dest.name)
        c[1:1] = ['-I', str(out)]
        steps.append(run(c, out, 'compile-' + dest.stem))
        assert link.count(str(dest)) == 1
        link[link.index(str(dest))] = str(out/dest.name)
    elf = out/'game263.elf'
    link[link.index('-o')+1] = str(elf)
    link = [s for s in link if not s.startswith('--Map=')]
    assert '--no-undefined' in link
    steps.append(run(link, out, 'strict-link-actual-game'))
    data = elf.read_bytes()
    assert identity.encode() in data and game['buildId'].encode() not in data
    for name in new_symbols:
        assert name.encode() in data
    report('minecraft263-game253.json',dict(buildId=identity,executable=bind(elf),source=bind(source),
        recipe=bind(__file__),upstream=net['upstreamPin'],registryEntries=len(entries),added=new_symbols,
        preflight=game['preflight'],previous=game['buildId'],commands=steps,physicalTested=False))


if __name__ == '__main__':
    build()
