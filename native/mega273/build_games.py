"""AliLauncher - created and maintained by AliHashemYT. 2.73 game25.bin, on top of the 2.72 one.

26.4 with Fabric ended on the PS4 (run 2891690417) when the controller settings of Controlify were opened: YACL shows
animated help pictures there, and they need java.awt.Image, which this Java does not have. The start classes now leave such
a picture out (game25/PictureFix.java, KnotHooks.picture). boot.jar is the only new content; its size and hash are
compiled into game25.bin, so game_main and game-graphics are compiled again with the recorded commands. eboot.bin and
game-c2.bin get the version number and nothing else; game263.bin is the one of 2.72.
usage: python build_games.py"""
from pathlib import Path
import hashlib, json, re, shutil, sys, zipfile
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'native/launcher-v251'), str(HERE)]
from common import LLVM, bind, output, report, run
import sources
JDK25 = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
PACKAGE = 'org/alilauncher/port263/'
ZIP_TIME = (2026, 12, 13, 0, 0, 0)
LINKED = ('26.4', '26.4.1-rc-3')
load = lambda n: json.loads((ROOT / 'artifacts' / n).read_text(encoding='utf8'))


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def command(rows, label): return list(next(c['command'] for c in rows if Path(c['log']['path']).stem == label))


def boot_jar(out, base, steps):
    """The 2.72 jar with the changed classes; everything else is byte-identical."""
    old_jar = base['bootJar']['path']
    with zipfile.ZipFile(old_jar) as z: old = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    work = out / 'boot25-classes'; fresh = out / 'new-classes'; fresh.mkdir()
    with zipfile.ZipFile(old_jar) as z: z.extractall(work)
    cmd = command(base['commands'], 'compile-boot25'); cp = cmd[cmd.index('-cp') + 1].split(';')
    cmd = [*cmd[:cmd.index('-cp')], '-cp', ';'.join([str(work), *cp[1:]]), '-d', str(fresh), *map(str, sorted((HERE / 'game25').glob('*.java')))]
    steps.append(run(cmd, out, 'compile-boot25'))
    built = {p.relative_to(fresh).as_posix(): p.read_bytes() for p in fresh.rglob('*.class')}
    assert all(n.startswith(PACKAGE) and n[len(PACKAGE):-6].split('$')[0] in ('KnotHooks', 'PictureFix') for n in built), sorted(built)
    final = {n: b for n, b in old.items() if not re.match(PACKAGE + r'(KnotHooks|PictureFix)[$.]', n)} | built
    assert set(old) <= set(final); print('boot jar: new', sorted(set(final) - set(old)), 'changed', sorted(n for n in old if final[n] != old[n]))
    jar = out / 'boot25.jar'
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(final):
            info = zipfile.ZipInfo(name, ZIP_TIME); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, final[name])
    for version in LINKED: steps.append(run([sys.executable, ROOT / 'tools/versions/boot_link_check.py', jar, version], out, 'boot-link-check-' + version))
    return bind(jar)


def symbols(elf, out, label):
    text = Path(run([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, label)['log']['path']).read_text()
    return {n for n in re.findall(r'\b[TtWwDdBb] (\S+)$', text, re.M) if not re.search(r'cold|\.llvm\.|lambda|^\$|^\.L', n)}


def game25(out, steps):
    base = load('game25-272.json')
    for key in ('executable', 'bootJar'): assert bind(base[key]['path']) == base[key], key
    before = Path(base['outputDirectory']); boot = boot_jar(out, base, steps)
    identity = 'alilauncher-game25-v273-' + hashlib.sha256(Path(boot['path']).read_bytes() + Path(__file__).read_bytes() + base['buildId'].encode()).hexdigest()[:16]
    for name in ('early.h', 'startup_notice.h', 'receipt25.hpp', 'ali_splash.h', 'font.h', 'game_main.cpp', 'game-graphics.c'): shutil.copyfile(before / name, out / name)
    row = lambda b: f'{{"/app0/game25/boot.jar",{b["bytes"]}ULL,"{b["sha256"]}"}}'
    ident = once(once((before / 'java25_identity.h').read_text(encoding='utf8'), base['buildId'], identity), row(base['bootJar']), row(boot))
    (out / 'java25_identity.h').write_text(ident, encoding='utf8')
    (out / 'sdl_probe_identity.h').write_text(once((before / 'sdl_probe_identity.h').read_text(encoding='utf8'), base['buildId'], identity), encoding='utf8')
    link = command(load('games272.json')['commands'], 'link-game25')
    for label, obj in (('compile-game-main-25', 'game-main.o'), ('compile-game-graphics-25', 'game-graphics.o')):
        cmd = [a.replace(str(before), str(out)) for a in command(base['commands'], label)]; assert cmd[cmd.index('-I') + 1] == str(out)
        steps.append(run(cmd, out, label)); i = link.index(str(before / obj)); link[i] = str(out / obj)
    elf = out / 'game25.elf'; link[link.index(base['executable']['path'])] = str(elf)
    steps.append(run(link, out, 'link-game25'))
    data = elf.read_bytes()
    assert identity.encode() in data and base['buildId'].encode() not in data and boot['sha256'].encode() in data and base['bootJar']['sha256'].encode() not in data
    a, b = symbols(base['executable']['path'], out, 'symbols-272'), symbols(elf, out, 'symbols-273'); assert a == b, sorted(a ^ b)[:20]
    files = {'game25/' + n: bind(p) for n, p in sources.sources().items()} | {k: v for k, v in base['sources'].items() if not k.endswith('.java')}
    preflight = [dict(r, file=boot) if r['target'] == '/app0/game25/boot.jar' else r for r in base['preflight']]
    # The launcher's contract describes classes, natives and Java of this program; none of them changed.
    # The PC checks read the recorded compile commands from here.
    report('game25-273.json', dict(base, executable=bind(elf), base=base['executable'], outputDirectory=str(out), recipe=bind(__file__), buildId=identity, bootJar=boot, preflight=preflight,
                                   sources=files, commands=steps, physicalTested=False))


def version(path, dest):
    data = Path(path).read_bytes(); assert data.count(b'2.72') == 2 and data.count(b'Version 2.72\0') == 1, data.count(b'2.72')
    dest.write_bytes(data.replace(b'2.72', b'2.73')); return bind(dest)


def main():
    out = output('alilauncher-games273'); print(out, flush=True); steps = []
    game25(out, steps)
    (out / 'front').mkdir()
    for name, file in (('game-c2-272.json', 'game-c2.elf'), ('frontend272.json', 'eboot.elf')):
        row = load(name); assert bind(row['executable']['path']) == row['executable']
        report(name.replace('272', '273'), dict(row, executable=version(row['executable']['path'], out / 'front' / file), base=row['executable'], recipe=bind(__file__)))
    print('GAMES273_BUILT')


if __name__ == '__main__': main()
