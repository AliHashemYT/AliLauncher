"""AliLauncher - created and maintained by AliHashemYT. 2.74: game25.bin, game263.bin and game-c2.bin.

- All three get the graphics driver of driver/, which no longer reads the command lists packet by packet from write-combined memory.
- game25.bin and game263.bin get the Java 25 image of image/ (more Java libraries): its size and hash are compiled in, the gate
  of the VM knows the new size, and the contract for new Minecraft versions lists the new classes.
- game-c2.bin gets the launcher objects and the jar of front/, which it shares with eboot.bin.
Everything else is linked with the recorded commands of 2.72 and 2.73.  usage: python build_games.py"""
from pathlib import Path
import hashlib, json, re, shutil, sys, zipfile
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'native/mega271/game25')]
import build_contract  # first: it loads tools/versions/common.py, which has the same name as ours
sys.path[:0] = [str(ROOT / 'native/mega271/image'), str(ROOT / 'native/launcher-v251'), str(HERE)]
import vm, sources
from common import LLVM, bind, output, report, run
load = lambda n: json.loads((ROOT / 'artifacts' / n).read_text(encoding='utf8'))
vm.image = lambda: load('desktop274.json')
PACKAGE = 'org/alilauncher/port263/'
CHANGED = ('OptionsGuard',)
LINKED = ('26.4', '26.4.1-rc-3')


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def command(rows, label): return list(next(c['command'] for c in rows if Path(c['log']['path']).stem == label))


def swap(link, old, new):
    assert link.count(old) == 1, old; link[link.index(old)] = str(new)


def driver(link, kind):
    d = load('driver274.json')['archives'][kind]
    for row in (d['old'], d['new']): assert bind(row['path']) == row
    swap(link, d['old']['path'], d['new']['path'])


def boot_jar(out, base, steps):
    """The 2.73 jar with the changed classes; everything else is byte-identical."""
    old_jar = base['bootJar']['path']
    with zipfile.ZipFile(old_jar) as z: old = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    work, fresh = out / 'boot25-classes', out / 'new-classes'; fresh.mkdir()
    with zipfile.ZipFile(old_jar) as z: z.extractall(work)
    cmd = command(base['commands'], 'compile-boot25'); cp = cmd[cmd.index('-cp') + 1].split(';')
    cmd = [*cmd[:cmd.index('-cp')], '-cp', ';'.join([str(work), *cp[1:]]), '-d', str(fresh), *map(str, sorted((HERE / 'game25').glob('*.java')))]
    steps.append(run(cmd, out, 'compile-boot25'))
    built = {p.relative_to(fresh).as_posix(): p.read_bytes() for p in fresh.rglob('*.class')}
    assert set(built) <= set(old) and all(n[len(PACKAGE):-6].split('$')[0] in CHANGED for n in built), sorted(built)
    final = old | built; print('boot jar: changed', sorted(n for n in old if final[n] != old[n]))
    jar = out / 'boot25.jar'
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(final):
            info = zipfile.ZipInfo(name, (2026, 12, 16, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, final[name])
    for version in LINKED: steps.append(run([sys.executable, ROOT / 'tools/versions/boot_link_check.py', jar, version], out, 'boot-link-check-' + version))
    return bind(jar)


def symbols(elf, out, label):
    text = Path(run([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, label)['log']['path']).read_text()
    return {n for n in re.findall(r'\b[TtWwDdBb] (\S+)$', text, re.M) if not re.search(r'cold|\.llvm\.|lambda|^\$|^\.L', n)}


def same(old, new, out, label, more=()):
    a, b = symbols(old, out, label + '-symbols-before'), symbols(new, out, label + '-symbols')
    extra = {n for n in b - a if not any(m in n for m in more)}
    assert not a - b and not extra, (sorted(a - b)[:20], sorted(extra)[:20])


def java25(top, name, receipt, link, labels, steps, jar=False):
    out = top / name; out.mkdir(); base = load(receipt); assert bind(base['executable']['path']) == base['executable']
    before = Path(base['outputDirectory']); boot = boot_jar(out, base, steps) if jar else None
    digest = hashlib.sha256(base['buildId'].encode())
    for p in (Path(__file__), Path(vm.image()['image']['path']), Path(load('driver274.json')['archives']['vulkan']['new']['path']), *([Path(boot['path'])] if jar else [])): digest.update(p.read_bytes())
    identity = re.sub(r'v27\d-[0-9a-f]+$', 'v274-', base['buildId']) + digest.hexdigest()[:16]; assert 'v274' in identity
    for p in before.iterdir():
        if p.suffix in ('.h', '.hpp', '.c', '.cpp') and p.is_file(): shutil.copyfile(p, out / p.name)
    ident = once((before / 'java25_identity.h').read_text(encoding='utf8'), base['buildId'], identity)
    ident, preflight = vm.pins(ident, base['preflight'])
    if jar:
        row = lambda b: f'{{"/app0/game25/boot.jar",{b["bytes"]}ULL,"{b["sha256"]}"}}'
        ident = once(ident, row(base['bootJar']), row(boot)); preflight = [dict(r, file=boot) if r['target'] == '/app0/game25/boot.jar' else r for r in preflight]
    (out / 'java25_identity.h').write_text(ident, encoding='utf8')
    (out / 'sdl_probe_identity.h').write_text(once((before / 'sdl_probe_identity.h').read_text(encoding='utf8'), base['buildId'], identity), encoding='utf8')
    vm.build(out, link, (out / 'game_main.cpp').read_text(encoding='utf8'), steps)
    for label, obj in labels:
        cmd = [a.replace(str(before), str(out)) for a in command(base['commands'], label)]; assert cmd[cmd.index('-I') + 1] == str(out), label
        steps.append(run(cmd, out, label)); hits = [a for a in link if a.endswith('\\' + obj)]; assert len(hits) == 1, hits; swap(link, hits[0], out / obj)
    driver(link, 'vulkan')
    elf = out / f'{name}.elf'; swap(link, base['executable']['path'], elf); steps.append(run(link, out, 'link-' + name))
    data = elf.read_bytes(); old_image = vm.image()['base']['sha256'].encode()
    assert identity.encode() in data and base['buildId'].encode() not in data and vm.image()['image']['sha256'].encode() in data and old_image not in data
    if jar: assert boot['sha256'].encode() in data and base['bootJar']['sha256'].encode() not in data
    same(base['executable']['path'], elf, out, name, ('orbis_stream', 'orbis_ib_', 'orbis_copy')); vm.linked(out, elf)
    row = dict(base, executable=bind(elf), base=base['executable'], outputDirectory=str(out), recipe=bind(__file__), buildId=identity, preflight=preflight, commands=steps, physicalTested=False)
    if jar:
        files = {'game25/' + n: bind(p) for n, p in sources.sources().items()} | {k: v for k, v in base['sources'].items() if not k.endswith('.java')}
        row.update(bootJar=boot, sources=files)
        nm = run([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, 'final-symbols')
        contract = build_contract.main(row, Path(nm['log']['path']), base['shadercScope']['path'], write=False)
        row['contract'] = dict(contractId=contract['contractId'], files=contract['files']); report('game25-contract274.json', contract)
    return row


def java17(out, steps):
    base, front, old = load('game-c2-273.json'), load('frontend274.json'), load('frontend271.json')
    assert bind(base['executable']['path']) == base['executable']; link = list(base['link']['command']); swapped = {}
    for a, b in front['replacements'].items():
        if 'libvulkan' in a: continue
        assert bind(b); swap(link, a, b); swapped[a] = b
    driver(link, 'opengl'); left = [a for a in link if old['outputDirectory'] in a]; assert not left, left
    elf = out / 'game-c2.elf'; o = link.index('-o') + 1; link[o] = str(elf); step = run(link, out, 'link-game-c2'); steps.append(step)
    data = elf.read_bytes(); assert b'2.71' not in data and b'2.73' not in data and b'Version 2.74\0' in data and front['jar']['sha256'].encode() in data and old['jar']['sha256'].encode() not in data
    same(base['executable']['path'], elf, out, 'c2', ('orbis_stream', 'orbis_ib_', 'orbis_copy', 'ali_notice', 'ali_qr', 'ALI_'))
    replaced = {k: swapped.get(v, v) for k, v in base['replacements'].items()} | swapped
    return dict(base, executable=bind(elf), base=base['executable'], link=step, replacements=replaced, recipe=bind(__file__), physicalTested=False)


def main():
    out = output('alilauncher-games274'); print(out, flush=True); steps = []
    two = load('games272.json')['commands']
    link = command(load('game25-273.json')['commands'], 'link-game25')
    game25 = java25(out, 'game25', 'game25-273.json', link, (('compile-game-main-25', 'game-main.o'), ('compile-game-graphics-25', 'game-graphics.o')), steps, jar=True)
    game263 = java25(out, 'game263', 'minecraft263-game272.json', command(two, 'link-game263'), (('compile-game-main', 'game-main.o'), ('compile-game-graphics', 'game-graphics.o')), steps)
    c2 = java17(out, steps)
    report('game25-274.json', game25); report('minecraft263-game274.json', game263); report('game-c2-274.json', c2); print('GAMES274_BUILT')


if __name__ == '__main__': main()
