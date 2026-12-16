"""AliLauncher - created and maintained by AliHashemYT. 2.71 game263.bin (Minecraft 26.3): the 2.62 process
(artifacts/minecraft263-game262.json) with the start screen of splash/ and the Java 25 parts of image/ (both programs use one image). Its recorded compile and link
commands run again; game-main.o, game-graphics.o (build id), video_trace.o and the two objects of image/vm.py are new."""
from pathlib import Path
import hashlib, json, re, shutil, sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / 'splash'), str(HERE / 'image')]
import splash_build as splash
import vm
from splash_build import ROOT, bind, run, once, at
from common import LLVM, output, report
START = 'event("splash-start",ali_splash_start("Minecraft 26.3","/data/ps4java/port263/last-start-26.3.ini",0));'


def main():
    base = json.loads((ROOT / 'artifacts/minecraft263-game262.json').read_text(encoding='utf8'))
    assert bind(base['executable']['path']) == base['executable']
    base_out = Path(base['outputDirectory'])
    commands = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    out = output('minecraft263-game271'); print(out, flush=True)
    steps = []
    moved = lambda label: [a.replace(str(base_out), str(out)) for a in commands[label]]
    digest = hashlib.sha256(base['buildId'].encode())
    for part in (*(HERE / 'splash' / n for n in splash.SOURCES), HERE / 'splash/splash_build.py', HERE / 'image/vm.py', HERE / 'image/vm_metadata_policy.h', Path(vm.image()['image']['path']), Path(__file__)): digest.update(part.read_bytes())
    identity = 'alilauncher-minecraft263-v271-' + digest.hexdigest()[:16]
    preflight = None
    for name in ('java25_identity.h', 'sdl_probe_identity.h'):
        text = once((base_out / name).read_text(encoding='utf8'), base['buildId'], identity)
        if name == 'java25_identity.h': text, preflight = vm.pins(text, base['preflight'])
        (out / name).write_text(text, encoding='utf8')
    shutil.copyfile(base_out / 'early.h', out / 'early.h')
    shutil.copyfile(base_out / 'game-graphics.c', out / 'game-graphics.c')
    t = (base_out / 'game_main.cpp').read_text(encoding='utf8')
    t = once(t, 'event("real-game-input-index",int(index));event("real-game-input-hash-failed",code);goto done;}++index;}',
             'event("real-game-input-index",int(index));event("real-game-input-hash-failed",code);goto done;}++index;ali_splash_files(index,unsigned(sizeof(game_inputs)/sizeof(game_inputs[0])));}')
    t = splash.main_edits(t, START)
    (out / 'game_main.cpp').write_text(t, encoding='utf8')

    link = list(commands['link-game263'])
    vm.build(out, link, t, steps)
    splash.objects(out, moved('compile-game-graphics'), steps)
    for label, obj in (('compile-game-main', 'game-main.o'), ('compile-game-graphics', 'game-graphics.o')):
        cmd = moved(label); steps.append(run(cmd, out, label)); at(link, f'minecraft263-game262/{base_out.name}/{obj}', out / obj)
    deps = moved('compile-game-main'); o = deps.index('-o'); del deps[o:o + 2]; deps[deps.index('-c')] = '-M'
    found = Path(run(deps, out, 'game-main-headers')['log']['path']).read_text(errors='replace').replace('\\\n', ' ').split()
    for header in ('java25_identity.h', 'early.h', 'ali_splash.h'):
        hits = [d for d in found if d.replace('\\', '/').endswith('/' + header)]
        assert len(hits) == 1 and Path(hits[0]).parent == out, (header, hits)
    splash.link_objects(link, out)
    elf = out / 'game263.elf'; at(link, base_out.name + '/game263.elf', elf)
    print('from 2.62:', [Path(a).name for a in link if base_out.name in a])
    steps.append(run(link, out, 'link-game263'))

    data = elf.read_bytes(); old = Path(base['executable']['path']).read_bytes()
    assert identity.encode() in data and base['buildId'].encode() not in data
    for need in (*splash.NEED, b'/data/ps4java/port263/last-start-26.3.ini', b'/app0/game263/boot.jar', b'/app0/game263.bin', b'port263-instance.ini', b'/data/ps4java/port263/last-game-error.ini',
                 b'/data/ps4java/port263/content/versions/26.3/client.jar'): assert need in data, need
    for row in preflight:
        if row['target'] == vm.MODULES: assert row['file']['sha256'].encode() in data; continue
        sha = row['file']['sha256'].encode(); assert (sha in old) == (sha in data), row['target']
    def symbols(path, label): return re.findall(r'\b[TtWw] (\S+)$', Path(run([LLVM / 'llvm-nm.exe', '--defined-only', path], out, label)['log']['path']).read_text(), re.M)
    now = symbols(elf, 'final-symbols'); lost = sorted(set(symbols(base['executable']['path'], 'symbols-262')) - set(now))
    print('symbols lost:', lost, 'new:', len(set(now) - set(symbols(base['executable']['path'], 'symbols-262')))); assert len(lost) < 5, lost
    for name in splash.SYMBOLS: assert now.count(name) == 1, name
    vm.linked(out, elf)
    report('minecraft263-game271.json', dict(base, executable=bind(elf), outputDirectory=str(out), recipe=bind(__file__), buildId=identity, base=base['executable'], preflight=preflight, commands=steps,
           splash=splash.sources(), physicalTested=False))


if __name__ == '__main__': main()
