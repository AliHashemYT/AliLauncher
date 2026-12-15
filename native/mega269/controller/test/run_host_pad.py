"""AliLauncher - created and maintained by AliHashemYT. 2.69 PC check: real Minecraft 26.4 + Fabric + Controlify,
started through the console's FabricLaunch with the controller mod, driven by a virtual DualShock 4 (mod/).

usage: python run_host_pad.py [seconds] [--keep] [--without-link] [--v1]
--without-link leaves the controller mod out; --v1 starts with an instance a 2.68 build already seeded.
Everything is written under G:/OrbisCraft-Builds/controller269/host. Nothing is downloaded: assets are made
from files already on this PC (local_assets.py). The game is always closed at the end."""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
CONTROLLER = HERE.parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / 'tools/versions'), str(HERE), str(CONTROLLER)]
import boot_link_check, local_assets
JDK = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
OUT = Path('G:/OrbisCraft-Builds/controller269/host'); OUT.mkdir(parents=True, exist_ok=True)
STAGE0 = Path('G:/OrbisCraft-Builds/fabric26-orbis/stage')
GAME25 = ROOT / 'native/mega269/game25'
BOOT = ('KnotHooks', 'FabricRoots', 'FabricLaunch', 'PipelineCompileLock', 'IoPoolCap', 'JnaBootstrapFix', 'ControlifySdlFix')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def classpath(): return boot_link_check.classpath('26.4') + sorted(str(p) for p in Path('G:/OrbisCraft-Builds/fabric26-hostnatives').glob('*.jar'))

def javac(out, cp, sources):
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    subprocess.run([str(JDK / 'javac.exe'), '--release', '25', '-encoding', 'UTF-8', '-nowarn', '-cp', ';'.join(map(str, cp)), '-d', str(out), *map(str, sources)], check=True)

def stage_and_pins(with_link=True):
    """The 2.68 stage plus the controller mod, and pins that list it (what the 2.69 build_fabric.py will do)."""
    subprocess.run([sys.executable, str(CONTROLLER / 'build_controller_mod.py')], check=True)
    link = Path(json.loads((OUT.parent / 'mod/receipt.json').read_text())['jar'])
    stage = OUT / 'stage'
    if stage.exists(): shutil.rmtree(stage)
    shutil.copytree(STAGE0, stage)
    pins = (ROOT / 'native/mega268/game25/FabricPins.java').read_text(encoding='utf8').replace('"2.68"', '"2.69"')
    if with_link:
        shutil.copyfile(link, stage / 'mods' / link.name)
        last = re.findall(r'\{"mods/[^}]*\}', pins)[-1]
        pins = pins.replace(last, last + ',\n        {"mods/%s", "%s", "optional"}' % (link.name, sha(link)))
    src = OUT / 'pins/FabricPins.java'; src.parent.mkdir(exist_ok=True); src.write_text(pins, encoding='utf8')
    return stage, src

def boot_classes(cp, pins, extra=()):
    out = OUT / 'classes'
    javac(out, cp, [ROOT / 'native/mega254/TransientBufferFix.java', *(GAME25 / (n + '.java') for n in BOOT), pins, *extra])
    return out

def test_mod(cp):
    work = OUT / 'testmod'
    deps = Path('G:/OrbisCraft-Builds/fabric26-deps')
    javac(work, cp + [deps / 'mods/controlify-4.1.0+mc26.4-universal.jar', deps / 'libs/fabric-loader-0.20.1.jar'], sorted((HERE / 'mod/src').rglob('*.java')))
    jar = OUT / 'ali269padtest.jar'
    with zipfile.ZipFile(jar, 'w') as z:
        z.write(HERE / 'mod/fabric.mod.json', 'fabric.mod.json')
        for p in work.rglob('*.class'): z.write(p, p.relative_to(work).as_posix())
    return jar

def main():
    os.environ.pop('_JAVA_OPTIONS', None)
    seconds = next((int(a) for a in sys.argv[1:] if a.isdigit()), 240)
    cp = classpath()
    stage, pins = stage_and_pins('--without-link' not in sys.argv)
    classes = boot_classes(cp, pins, [ROOT / 'native/mega268/test/HostFabric26.java'])
    jar = test_mod(cp)
    assets, index = local_assets.build(OUT / 'assets')
    game = OUT / 'game'
    if '--keep' not in sys.argv and game.exists(): shutil.rmtree(game)
    mods = game / 'mods'; mods.mkdir(parents=True, exist_ok=True)
    if '--v1' in sys.argv:
        for p in (STAGE0 / 'mods').glob('*.jar'): shutil.copyfile(p, mods / p.name)
        (mods / '.alilauncher-fabric26-seeded-v1').write_text('schema=1\nbuild=2.68\ncopied=x\n')
    shutil.copyfile(jar, mods / jar.name)
    cmd = [JDK / 'java.exe', '-Xms256m', '-Xmx1536m', '-XX:MaxMetaspaceSize=288m', '-XX:+UseSerialGC', '--enable-native-access=ALL-UNNAMED',
           *[a for a in sys.argv[1:] if a.startswith('-D')],
           '-cp', ';'.join([str(classes)] + cp), 'org.alilauncher.port263.HostFabric26', stage, game, assets, index]
    log = OUT / 'host-run.log'
    with open(log, 'w', encoding='utf8') as f:
        p = subprocess.Popen(list(map(str, cmd)), stdout=f, stderr=subprocess.STDOUT, cwd=str(OUT))
        try: code = p.wait(seconds)
        except subprocess.TimeoutExpired: code = f'still running after {seconds}s, stopped'
        finally:
            if p.poll() is None: p.kill(); p.wait()
    text = log.read_text(encoding='utf8', errors='replace')
    print('\n'.join(l for l in text.splitlines() if re.search(r'PADTEST|ALI26|ontrolify\)|controlify|resourcepacks', l))[:9000])
    print('exit', code, 'log', log)
    return 0 if code == 0 and 'PADTEST RESULT ok' in text else 1

if __name__ == '__main__': sys.exit(main())
