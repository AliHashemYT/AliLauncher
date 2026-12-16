"""AliLauncher, created and maintained by AliHashemYT. 2.70: the small mod set of a new Minecraft 1.20.1 game.

Takes exactly four jars, byte for byte, from the Fabulously Optimized folder of the delivered 2.69 package: Sodium and
Controlify, plus the two libraries Controlify needs. Config: the settings the PS4 was tuned with for these mods.
Package the folder as /app0/runtime/fabric/smooth-1.20.1 (files = the receipt's list). Nothing is downloaded.
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, bind, output, report

MODS = {'sodium-fabric-mc1.20-0.4.10+build.27.jar': 'sodium', 'Controlify-1.6.0+1.20.jar': 'controlify',
        'yet-another-config-lib-fabric-3.1.1+1.20.jar': 'yet_another_config_lib_v3', 'fabric-api-0.88.0+1.20.1.jar': 'fabric-api'}
BUILT_IN = {'minecraft', 'java', 'fabricloader'}
# Key lines and resource packs of mods that are not in this set leave options.txt.
GONE_KEYS = ('key_key.zoomify', 'key_zoomify.', 'key_key.antighost.', 'key_iris.', 'key_key.fabricskyboxes.', 'key_key.fabrishot.',
             'key_key.dynamic_fps.', 'key_key.entityculling.', 'key_key.modmenu.')


def options(text):
    out = []
    for line in text.splitlines():
        if line.startswith(GONE_KEYS):
            continue
        if line.startswith('resourcePacks:'):
            line = 'resourcePacks:["vanilla","fabric"]'
        out.append(line)
    result = '\n'.join(out) + '\n'
    assert 'file/' not in result and 'continuity' not in result and 'resourcePacks:["vanilla","fabric"]' in result
    return result


def needs(jar):
    """Every mod id the jar (and the jars nested in it) needs, and every id it brings along."""
    want, have = set(), set()

    def look(data):
        with zipfile.ZipFile(data) as z:
            if 'fabric.mod.json' not in z.namelist():
                return
            info = json.loads(z.read('fabric.mod.json').decode('utf8'), strict=False)
            have.add(info['id'])
            have.update(info.get('provides', []))
            want.update(info.get('depends', {}))
            for inner in info.get('jars', []):
                with z.open(inner['file']) as f:
                    import io
                    look(io.BytesIO(f.read()))
    look(jar)
    return want, have


def main():
    package = json.loads((ROOT / 'artifacts/alilauncher-dev269-package-v1.json').read_text(encoding='utf8'))
    rows = {r['target']: r for r in package['payloads']}
    stage = Path(package['outputDirectory']) / 'package'
    out = output('alilauncher-smooth1201-270')
    target = out / 'smooth-1.20.1'
    (target / 'mods').mkdir(parents=True)
    (target / 'config').mkdir()

    def source(rel):
        assert bind(stage / rel)['sha256'] == rows[rel]['sha256'], rel
        return stage / rel

    want, have = set(), set(BUILT_IN)
    for name, mod in MODS.items():
        src = source('runtime/fabric/fabulously-optimized-5.2.8/mods/' + name)
        shutil.copyfile(src, target / 'mods' / name)
        assert bind(src)['sha256'] == bind(target / 'mods' / name)['sha256']
        w, h = needs(src)
        assert mod in h, (name, sorted(h)[:5])
        want |= w
        have |= h
    assert want <= have, ('a mod of this set needs something that is not here', sorted(want - have))
    template = 'launcher/templates/fabric-1.20.1-standard/'
    for name in ('sodium-options.json', 'orbiscraft-streaming.properties'):
        shutil.copyfile(source(template + 'config/' + name), target / 'config' / name)
    # delegate_setup would wait for desktop SDL files that the PS4 never loads.
    (target / 'config/controlify.json').write_text(json.dumps({'global': {'delegate_setup': False, 'load_vibration_natives': False,
                                                                          'vibration_onboarded': True}}) + '\n', encoding='utf8', newline='\n')
    (target / 'options.txt').write_text(options(source(template + 'options.txt').read_text(encoding='utf8')), encoding='utf8', newline='\n')
    files = {p.relative_to(target).as_posix(): bind(p)['sha256'] for p in sorted(target.rglob('*')) if p.is_file()}
    assert sorted(p.name for p in (target / 'mods').iterdir()) == sorted(MODS)
    report('smooth1201-270.json', dict(schema=1, outputDirectory=str(out), stage=str(target), packagePath='runtime/fabric/smooth-1.20.1', files=files,
                                       base=bind(ROOT / 'artifacts/alilauncher-dev269-package-v1.json'), builder=bind(__file__), physicalPS4Tested=False))


if __name__ == '__main__':
    main()
