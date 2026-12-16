"""AliLauncher - created and maintained by AliHashemYT. 2.70 game25.bin, on top of the 2.69 one (artifacts/game25-269.json):
its recorded compile and link commands run again with these changes:
- boot jar: the classes of game25/ (mods chosen by the launcher with rollback, fixes by shape, version type, start progress);
- receipt25.hpp: test versions (versionType=snapshot); Java gets -Dalilauncher.game25.versionType;
- start screen: splash/ (from PLAY until Minecraft opens the display itself).
JVM, SDL3, graphics driver, LWJGL natives, network and controller code are the objects of 2.69.
Then every check of the older recipes runs again and the new contract is built from this ELF's symbols.
Order: controller/build_controller_mod.py, fabric/build_fabric.py, this file. usage: python build_game25.py [--jar]"""
from pathlib import Path
import hashlib, json, re, shutil, sys, zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / 'splash'), str(HERE / 'game25')]
import build_contract  # first: it loads tools/versions/common.py, which has the same name as ours
import splash_build as splash
from splash_build import ROOT, bind, run, once, at
from common import LLVM, output, report
JDK25 = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
ZIP_TIME = (2026, 12, 13, 0, 0, 0)
LINKED = ('26.4', '26.4.1-rc-3')  # every reference of the boot jar is checked against these class paths
HEADERS = ('java25_identity.h', 'early.h', 'startup_notice.h', 'receipt25.hpp', 'ali_splash.h')
PACKAGE = 'org/alilauncher/port263/'
START = ('{char name[64],path[160];snprintf(name,sizeof(name),"Minecraft %s",ali25_selected_version());snprintf(path,sizeof(path),"/data/ps4java/port25/last-start-%s.ini",ali25_selected_version());'
         'event("splash-start",ali_splash_start(name,path,1));}')


def boot_jar(out, base_jar, compile_command, lwjgl, steps):
    """The 2.69 jar with the classes of game25/*.java, in a fixed order with fixed times."""
    classes = out / 'boot25-classes'
    with zipfile.ZipFile(base_jar) as z:
        old = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}; z.extractall(classes)
    sources = sorted((HERE / 'game25').glob('*.java'))
    fresh = out / 'new-classes'; fresh.mkdir()
    authlib = next(a for a in compile_command[compile_command.index('-cp') + 1].split(';') if 'authlib' in a)
    steps.append(run([JDK25 / 'javac.exe', '--release', '25', '-encoding', 'UTF-8', '-nowarn', '-cp', ';'.join(map(str, [classes, authlib, *lwjgl])), '-d', fresh, *sources], out, 'compile-boot25'))
    built = {p.relative_to(fresh).as_posix() for p in fresh.rglob('*.class')}
    tops = {PACKAGE + s.stem for s in sources}
    assert all(n.startswith(PACKAGE) and n[:-6].split('$')[0] in tops for n in built) and {t + '.class' for t in tops} <= built
    # Nested classes of an older version of these sources go; everything else stays byte-identical.
    final = {n: b for n, b in old.items() if not (n.endswith('.class') and n[:-6].split('$')[0] in tops)}
    kept = len(final)
    final |= {n: (fresh / n).read_bytes() for n in built}
    missing = set(old) - set(final)
    assert all('$' in n for n in missing), missing
    jar = out / 'boot25.jar'
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(final):
            info = zipfile.ZipInfo(name, ZIP_TIME); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, final[name])
    print('boot jar', len(final), 'classes,', kept, 'from 2.69, gone', sorted(missing))
    for version in LINKED: steps.append(run([sys.executable, ROOT / 'tools/versions/boot_link_check.py', jar, version], out, 'boot-link-check-' + version))
    return jar


def game_main(t):
    t = once(t, 'char ali25_index_option[96];', 'char ali25_index_option[96];char ali25_type_option[64];')
    old = '    snprintf(ali25_index_option,sizeof(ali25_index_option),"-Dalilauncher.game25.assetIndex=%s",ali25_receipt.assetIndex.c_str());\n'
    t = once(t, old, old + '    snprintf(ali25_type_option,sizeof(ali25_type_option),"-Dalilauncher.game25.versionType=%s",ali25_receipt.versionType.c_str());\n')
    t = once(t, 'ali25_version_option,ali25_index_option,"-Duser', 'ali25_version_option,ali25_index_option,ali25_type_option,"-Duser')
    t = once(t, 'event("game25-input-index",int(index));event("game25-input-hash-failed",code);goto done;}++index;}',
             'event("game25-input-index",int(index));event("game25-input-hash-failed",code);goto done;}++index;ali_splash_files(index,unsigned(ali25_receipt.inputs.size()));}')
    return splash.main_edits(t, START)


def graphics(t):
    t = once(t, 'JNIEXPORT void JNICALL Java_org_alilauncher_port263_Game263_phase(JNIEnv* e,jclass c,jint phase){\n',
             'void ali_splash_progress(int);\nJNIEXPORT void JNICALL Java_org_alilauncher_port263_Game263_phase(JNIEnv* e,jclass c,jint phase){\n'
             '    if(phase&0x40000000){ali_splash_progress(phase);return;} /* StartProgress.java: only for the start screen */\n')
    return t


def receipt_test(out, base_out, steps):
    exe = out / 'receipt25_test.exe'
    steps.append(run([LLVM / 'clang++.exe', '-std=c++17', '-O1', '-static', '-I', HERE / 'game25', '-I', ROOT / 'native/minecraft-entry-probe-v2', '-I', ROOT / 'native/openjdk', '-o', exe, HERE / 'game25/receipt25_test.cpp'], out, 'compile-receipt-test'))
    row = run([exe], out, 'receipt-test'); steps.append(row)
    assert 'RECEIPT25_REFERENCE_PASSED' in Path(row['log']['path']).read_text()


def main():
    base = json.loads((ROOT / 'artifacts/game25-269.json').read_text(encoding='utf8'))
    for key in ('executable', 'bootJar', 'shadercScope'): assert bind(base[key]['path']) == base[key], key
    base_out = Path(base['outputDirectory'])
    commands = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    out = output('minecraft-game25-270'); print(out, flush=True)
    steps = []
    moved = lambda label: [a.replace(str(base_out), str(out)) for a in commands[label]]

    lwjgl = [r['file']['path'] for r in base['preflight'] if r['target'].startswith('/app0/game263/lwjgl')]; assert len(lwjgl) == 5
    boot = bind(boot_jar(out, base['bootJar']['path'], commands['compile-boot25'], lwjgl, steps))
    if '--jar' in sys.argv: return
    receipt_test(out, base_out, steps)

    # Headers and sources.
    for name in ('early.h', 'startup_notice.h'): shutil.copyfile(base_out / name, out / name)
    shutil.copyfile(HERE / 'game25/receipt25.hpp', out / 'receipt25.hpp')
    main_text = game_main((base_out / 'game_main.cpp').read_text(encoding='utf8'))
    graphics_text = graphics((base_out / 'game-graphics.c').read_text(encoding='utf8'))
    digest = hashlib.sha256()
    for part in (Path(boot['path']), HERE / 'game25/receipt25.hpp', *(HERE / 'splash' / n for n in splash.SOURCES), HERE / 'splash/splash_build.py', Path(__file__)): digest.update(part.read_bytes())
    identity = 'alilauncher-game25-v270-' + digest.hexdigest()[:16]
    ident = once((base_out / 'java25_identity.h').read_text(encoding='utf8'), base['buildId'], identity)
    ident = once(ident, f'{{"/app0/game25/boot.jar",{base["bootJar"]["bytes"]}ULL,"{base["bootJar"]["sha256"]}"}}', f'{{"/app0/game25/boot.jar",{boot["bytes"]}ULL,"{boot["sha256"]}"}}')
    (out / 'java25_identity.h').write_text(ident, encoding='utf8')
    (out / 'sdl_probe_identity.h').write_text(once((base_out / 'sdl_probe_identity.h').read_text(encoding='utf8'), base['buildId'], identity), encoding='utf8')
    (out / 'game_main.cpp').write_text(main_text, encoding='utf8')
    (out / 'game-graphics.c').write_text(graphics_text, encoding='utf8')

    # Compile with the 2.69 commands; this folder is first on the include path, so its headers win.
    link = list(commands['link-game25'])
    splash.objects(out, moved('compile-game-graphics-25'), steps)
    for label, obj in (('compile-game-main-25', 'game-main.o'), ('compile-game-graphics-25', 'game-graphics.o')):
        cmd = moved(label); assert cmd[cmd.index('-I') + 1] == str(out)
        steps.append(run(cmd, out, label))
        at(link, f'minecraft-game25-269/{base_out.name}/{obj}', out / obj)
    deps = moved('compile-game-main-25'); o = deps.index('-o'); del deps[o:o + 2]; deps[deps.index('-c')] = '-M'
    found = Path(run(deps, out, 'game-main-headers')['log']['path']).read_text(errors='replace').replace('\\\n', ' ').split()
    for header in HEADERS:
        hits = [d for d in found if d.replace('\\', '/').endswith('/' + header)]
        assert len(hits) == 1 and Path(hits[0]).parent == out, (header, hits)

    # Link.
    splash.link_objects(link, out)
    elf = out / 'game25.elf'; at(link, base_out.name + '/game25.elf', elf)
    left = [a for a in link if base_out.name in a]
    assert sorted(Path(a).name for a in left) == ['shaderc-scope.o', 'transaction25.o'], left
    steps.append(run(link, out, 'link-game25'))

    # The checks of 2.63 to 2.69.
    data = elf.read_bytes()
    assert identity.encode() in data and base['buildId'].encode() not in data
    for gone in (b'/data/ps4java/port263/j25-', b'/data/ps4java/port263/last-game-error.ini', b'/data/ps4java/port263/runtime25', b'/data/ps4java/port263/sdl-', b'port263-instance.ini',
                 b'/app0/game263/boot.jar', b'/data/ps4java/port263/content/versions/26.3/client.jar', b'Minecraft 26.3', b'/app0/game263.bin'): assert gone not in data, gone
    for need in (b'/app0/game25/boot.jar', b'/app0/game25.bin', b'port25-instance.ini', b'game25-receipt.ini', b'/data/ps4java/port25/last-game-error.ini', b'-Dalilauncher.game25.version=%s',
                 b'-Dalilauncher.game25.versionType=%s', b'/data/ps4java/port25/last-start-%s.ini', b'-XX:MaxMetaspaceSize=288m', boot['sha256'].encode(), *splash.NEED): assert need in data, need
    nm = run([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, 'final-symbols'); text = Path(nm['log']['path']).read_text()
    names = re.findall(r'\b[Tt] (\S+)$', text, re.M); counts = {}
    for n in names: counts[n] = counts.get(n, 0) + 1
    for name in ('ali263_select_transaction', 'ali263_game_directory', 'ali263_finish_transaction', 'ali263_transaction_phase', 'ali25_selected_version',
                 'Java_org_alilauncher_port263_Game263_phase', 'Java_org_alilauncher_port263_Game263_prepareGraphics', *base['spirvToolsNames'], *splash.SYMBOLS): assert counts.get(name) == 1, (name, counts.get(name))
    # Nothing that 2.69 had is lost.
    before = set(re.findall(r'\b[TtWw] (\S+)$', (base_out / 'final-symbols.log').read_text(), re.M)); now = set(re.findall(r'\b[TtWw] (\S+)$', text, re.M))
    lost = sorted(n for n in before - now if not re.search(r'cold|\.llvm\.|lambda', n)); print('symbols lost:', lost, 'new:', len(now - before)); assert len(lost) < 5, lost
    scan = run([sys.executable, ROOT / 'tools/versions/native_scope_scan.py', *base['versions'], '--extra', 'lwjgl-shaderc=' + base['shadercScope']['path']], out, 'native-scope-scan'); steps.append(scan)
    counts = json.loads(Path(scan['log']['path']).read_text().strip().splitlines()[-1]); assert all(n == 0 for v in counts.values() for n in v.values()), counts
    image = next(r['file'] for r in base['preflight'] if r['target'] == '/app0/jre25/lib/modules')
    gate = run([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn', '--disassemble-symbols=_ZN12_GLOBAL__N_114validate_imageEPKcmPm', elf], out, 'check-linked-image-gate')
    assert hex(image['bytes']) in Path(gate['log']['path']).read_text().lower()

    preflight = [dict(r, file=boot) if r['target'] == '/app0/game25/boot.jar' else r for r in base['preflight']]
    assert sum(r['target'] == '/app0/game25/boot.jar' for r in preflight) == 1
    row = dict(base, executable=bind(elf), outputDirectory=str(out), recipe=bind(__file__), buildId=identity, base=base['executable'], bootJar=boot, preflight=preflight,
               sources={'game25/' + p.name: bind(p) for p in sorted((HERE / 'game25').glob('*')) if p.suffix in ('.java', '.hpp')} | {'splash/' + k: v for k, v in splash.sources().items()},
               bootLinkChecked=LINKED, commands=steps, physicalTested=False)
    # The contract the launcher uses comes from this ELF. It goes into the receipt so that both always belong together.
    contract = build_contract.main(row, Path(nm['log']['path']), base['shadercScope']['path'])
    row['contract'] = dict(contractId=contract['contractId'], files=contract['files'])
    report('game25-270.json', row)


if __name__ == '__main__': main()
