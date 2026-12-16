"""AliLauncher - created and maintained by AliHashemYT. 2.71 PC checks with the real game: Minecraft + Fabric + Controlify,
started through the console's own FabricLaunch, driven by a virtual DualShock 4 (mod/).

usage: python run_host_game.py [26.4|26.4.1-rc-3|...] [pad|crash|refused|vanilla] [seconds]
  pad      one start: packaged mods, controller mod and the whole controller test; the set must end as "good"
  crash    a launcher update whose mod crashes while Minecraft starts: two real failed starts, then the third must be
           back on good mods and pass the controller test
  refused  the same with a mod that Fabric Loader itself refuses (it needs a mod that is not there)
  vanilla  without any mod (alilauncher-vanilla.txt): the fixes of the route without Fabric; stopped from outside
Everything is written under G:/OrbisCraft-Builds/controller270/host. Nothing is downloaded: assets are made from files
already on this PC (local_assets.py). The game is always closed at the end."""
import hashlib, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path
import host as h, local_assets

VERSION = next((a for a in sys.argv[1:] if '.' in a), '26.4')
MODE = next((a for a in sys.argv[1:] if a in ('pad', 'crash', 'refused', 'vanilla')), 'pad')
SECONDS = next((int(a) for a in sys.argv[1:] if a.isdigit()), 300)
BAD = {'refused': ('needs-a-missing-mod-1.0.0.jar', {'id': 'ali271needs', 'depends': {'ali271-does-not-exist': '*'}}),
       'crash': ('broken-update-1.0.0.jar', {'id': 'ali271crash', 'entrypoints': {'main': ['ali271.DoesNotExist']}})}.get(MODE)


def test_mod(cp):
    work, jar = h.OUT / 'testmod', h.OUT / 'ali269padtest.jar'
    h.javac(work, cp + [h.DEPS / 'mods/controlify-4.1.0+mc26.4-universal.jar', h.DEPS / 'libs/fabric-loader-0.20.1.jar'], sorted((h.HERE / 'mod/src').rglob('*.java')))
    with zipfile.ZipFile(jar, 'w') as z:
        z.write(h.HERE / 'mod/fabric.mod.json', 'fabric.mod.json')
        for p in work.rglob('*.class'): z.write(p, p.relative_to(work).as_posix())
    return jar


def auto(game):
    p = game.parent / 'auto-mods.ini'
    return dict(l.split('=', 1) for l in p.read_text(encoding='utf8').splitlines() if '=' in l) if p.is_file() else {}


def start(name, cp, boot, game, assets, index, kind):
    cmd = [h.JDK / 'java.exe', '-Xms256m', '-Xmx1536m', '-XX:MaxMetaspaceSize=288m', '-XX:+UseSerialGC', '--enable-native-access=ALL-UNNAMED', *h.console_java(), '-Dalilauncher.fabric.surviveMs=20000',
           '-cp', ';'.join(map(str, [*boot, *cp])), 'org.alilauncher.port263.HostFabric271', h.STAGE, game, assets, index, VERSION, kind]
    log = h.OUT / f'host-{name}.log'
    with open(log, 'w', encoding='utf8') as f:
        p = subprocess.Popen(list(map(str, cmd)), stdout=f, stderr=subprocess.STDOUT, cwd=str(h.OUT))
        try: code = p.wait(SECONDS)
        except subprocess.TimeoutExpired: code = 'stopped'
        finally:
            if p.poll() is None: p.kill(); p.wait()
    text = log.read_text(encoding='utf8', errors='replace')
    print(f'--- {name}: exit {code}, {log}')
    print('\n'.join(l[:230] for l in text.splitlines() if re.search(r'PADTEST RESULT|PADTEST FAIL|ALI26|ALI27|HOST271|Incompatible mods|Crash report|Loading Minecraft', l))[:6000])
    print('auto-mods.ini:', {k: v for k, v in auto(game).items() if k in ('state', 'fails', 'missing', 'removed')}, 'mods:', sorted(p.name for p in (game / 'mods').glob('*.jar')) if (game / 'mods').is_dir() else [])
    return code, text


def main():
    cp = h.classpath(VERSION)
    boot = h.boot_classes([h.HERE / 'HostFabric271.java'])
    jar = test_mod(h.classpath())
    kind = json.loads((h.CACHE / f'versions/{VERSION}/{VERSION}.json').read_text(encoding='utf8'))['type']
    assets, index = local_assets.build(h.OUT / 'assets', VERSION)
    instance = h.OUT / f'instance-{VERSION}-{MODE}'
    if instance.exists(): shutil.rmtree(instance)
    game = instance / 'game'; mods = game / 'mods'; mods.mkdir(parents=True)
    name = f'{VERSION}-{MODE}'
    if MODE == 'vanilla':
        (game / 'alilauncher-vanilla.txt').write_text('')
        code, text = start(name, cp, boot, game, assets, index, kind)
        # Sound engine or texture atlases: the resource reload ended and the title screen follows.
        ok = code == 'stopped' and 'HOST271 without Fabric' in text and re.search(r'Created: \d+x\d+.* atlas|Sound engine started|OpenAL initialized', text) and 'Crash report' not in text
    else:
        shutil.copyfile(jar, mods / jar.name)
        if BAD:
            file, extra = BAD
            with zipfile.ZipFile(mods / file, 'w') as z: z.writestr('fabric.mod.json', json.dumps({'schemaVersion': 1, 'version': '1.0.0', **extra}))
            row = f'{file}:{hashlib.sha256((mods / file).read_bytes()).hexdigest()}:{extra["id"]}'
            (game.parent / 'auto-mods.ini').write_text(f'schema=1\nmode=auto\nminecraft={VERSION}\nstate=candidate\nmods={row}\nfails=0\n', encoding='utf8')
            for n in (1, 2):
                code, text = start(f'{name}-{n}', cp, boot, game, assets, index, kind)
                assert code not in (0, 'stopped') and 'PADTEST RESULT ok' not in text, 'the bad set did not fail'
            name += '-3'
        code, text = start(name, cp, boot, game, assets, index, kind)
        state = auto(game)
        ok = code == 0 and 'PADTEST RESULT ok' in text and state.get('state') == 'good' and state.get('fails', '0') == '0'
        if BAD: ok = ok and not (mods / BAD[0]).exists() and bool(state.get('blocked')) and (mods / jar.name).is_file()
    print(f'HOST_GAME {VERSION} {MODE}', 'ok' if ok else 'FAILED')
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
