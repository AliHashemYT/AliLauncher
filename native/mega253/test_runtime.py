"""AliLauncher by AliHashemYT. Verify both actual pinned runtime archives and repair paths."""
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import JDK, RUNTIME_LOCK, ROOT, bind, output, report, run, xz_jar
from index_runtimes import write_index


def main():
    out = output('alilauncher-runtime253-reference')
    print(out, flush=True)
    services = HERE / 'services'
    sources = [*sorted(services.glob('*.java')), HERE.parent/'launcher-v251/services/SafeRuntimeTar.java']
    front = json.loads((ROOT/'artifacts/alilauncher-dev251-build-v1.json').read_text())
    jar = front['observerJar']
    assert bind(jar['path']) == jar
    cp = jar['path'] + ';' + str(xz_jar())
    classes = out/'classes'
    commands = [run([JDK/'javac.exe','--release','17','-encoding','UTF-8','-cp',cp,'-d',classes,*sources],out,'compile')]
    resources = classes / 'org/ps4java/services'
    (resources/'native-runtimes.json').write_bytes(RUNTIME_LOCK.read_bytes())
    versions = []
    for item in json.loads(RUNTIME_LOCK.read_text())['artifacts']:
        archive = Path('G:/OrbisCraft-Builds/cyrene-native-runtime-assets') / f"jre{item['version']}-orbis-x86_64.tar.xz"
        write_index(archive, item, resources / (item['id']+'-files.json'))
        commands.append(run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',str(classes)+';'+cp,
            'org.ps4java.services.RuntimeInstallerReference',out/('test-'+item['id']),archive,item['id']],out,item['id'],300))
        versions.append(json.loads(Path(commands[-1]['log']['path']).read_text().splitlines()[-1]))
    report('runtime253-tests.json',dict(commands=commands,versions=versions,classes=str(classes),
           sources=[bind(p) for p in sources], inventories=[bind(p) for p in resources.glob('*-files.json')]))


if __name__ == '__main__':
    main()
