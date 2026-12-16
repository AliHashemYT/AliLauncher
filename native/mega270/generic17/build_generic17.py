"""AliLauncher by AliHashemYT. 2.70: the folder /app0/runtime/generic17 (Minecraft 1.13 to 1.20.4 except 1.20.1).

  versions.ini   the versions this AliLauncher starts (native/mega270/generic17/versions.ini, checked here against
                 Mojang's version files)
  log4j2.xml     log setup for all of them (no lookups, no network, only the game log)
  fabric/        the AliLauncher build of Fabric Loader (fabric/PatchLoader17.java), its upstream libraries, the names
                 file of every version listed as fabric, and pins.ini (SHA-256 of each, checked on the console)

Output: a new folder below G:/OrbisCraft-Builds/generic17-270; receipt artifacts/generic17-270.json.
usage: python build_generic17.py [--no-receipt]"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, bind, output  # noqa: E402

JAVA25 = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin/java.exe'
DEPS = Path('G:/OrbisCraft-Builds/fabric26-deps')
CACHE = Path('G:/OrbisCraft-Builds/version-cache')
LOCK = json.loads((HERE / 'fabric/fabric17.lock.json').read_text(encoding='utf8'))
LOG = ('<Configuration status="WARN"><Appenders><Console name="Console" target="SYSTEM_OUT" follow="true">'
       '<PatternLayout pattern="[%d{HH:mm:ss}] [%t/%level]: %msg{nolookups}%n%throwable"/></Console></Appenders>'
       '<Loggers><Root level="info"><AppenderRef ref="Console"/></Root></Loggers></Configuration>\n')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rows(path=HERE / 'versions.ini'):
    data = Path(path).read_bytes()
    assert len(data) <= 8192 and data.isascii() and b'\r' not in data
    out = []
    for line in data.decode().splitlines():
        if not line or line.startswith('#'):
            continue
        v, state, sha1, index, loader = line.split(' ')
        source = CACHE / 'versions' / v / f'{v}.json'
        meta = json.loads(source.read_text(encoding='utf8'))
        assert re.fullmatch(r'1\.(1[3-9]|20)(\.\d)?', v) and v != '1.20.1' and v not in [r[0] for r in out], v
        assert hashlib.sha1(source.read_bytes()).hexdigest() == sha1 and meta['assetIndex']['id'] == index, v
        assert state in ('stable', 'experimental') and loader in ('fabric', 'vanilla'), v
        assert state == 'experimental' or int(v.split('.')[1]) >= 17, v
        out.append((v, state, sha1, index, loader))
    return out


def fabric(folder, versions):
    """The fabric folder for these versions."""
    folder = Path(folder)
    folder.mkdir(parents=True)
    pins = []
    for e in LOCK['libraries']:
        source = DEPS / e['dir'] / e['file']
        assert sha(source) == e['sha256'], source
        if e['file'].startswith('fabric-loader-'):
            target = folder / LOCK['patchedLoader']
            env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS')}
            r = subprocess.run([str(JAVA25), str(HERE / 'fabric/PatchLoader17.java'), str(source), str(target)], capture_output=True, text=True, env=env)
            assert r.returncode == 0, r.stdout + r.stderr
            assert sha(target) == LOCK['patchedSha256'], 'the patched loader is another file now: ' + sha(target)
        else:
            target = folder / e['file']
            shutil.copyfile(source, target)
        pins.append(target)
    for v in versions:
        target = folder / f'intermediary-{v}.jar'
        shutil.copyfile(CACHE / f'libraries/net/fabricmc/intermediary/{v}/intermediary-{v}.jar', target)
        assert sha(target) == LOCK['intermediary'][v], v
        pins.append(target)
    (folder / 'pins.ini').write_text('# AliLauncher 2.70: Fabric files for the generic Java 17 start\n' + ''.join(f'{p.name} {sha(p)}\n' for p in pins), encoding='ascii', newline='\n')


def main():
    listed = rows()
    assert listed, 'versions.ini lists nothing'
    stage = output('generic17-270') / 'stage' / 'runtime/generic17'
    stage.mkdir(parents=True)
    shutil.copyfile(HERE / 'versions.ini', stage / 'versions.ini')
    (stage / 'log4j2.xml').write_text(LOG, encoding='ascii', newline='\n')
    fabric(stage / 'fabric', [r[0] for r in listed if r[4] == 'fabric'])
    files = {p.relative_to(stage.parents[1]).as_posix(): bind(p) for p in sorted(stage.rglob('*')) if p.is_file()}
    receipt = {'schema': 1, 'stage': str(stage.parents[1]).replace('\\', '/'), 'target': '/app0/runtime/generic17', 'files': files,
               'versions': [dict(zip(('version', 'state', 'versionJsonSha1', 'assetIndex', 'loader'), r)) for r in listed],
               'recipe': bind(__file__), 'physicalTested': False}
    if '--no-receipt' not in sys.argv:
        (ROOT / 'artifacts/generic17-270.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
    print(stage, len(files), 'files', sum(f['bytes'] for f in files.values()), 'bytes')


if __name__ == '__main__':
    main()
