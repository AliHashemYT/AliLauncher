"""AliLauncher by AliHashemYT. 2.69: the launcher service in the new jar, tested on the PC.
The 2.31 and 2.51 reference suites run unchanged, except the one case 2.69 changes on purpose."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, JDK, bind, output, report


def main():
    front = json.loads((ROOT / 'artifacts/frontend269.json').read_text(encoding='utf8'))
    assert bind(front['jar']['path']) == front['jar']
    out = output('alilauncher-services269-test')
    env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'CLASSPATH')}
    ref = (ROOT / 'native/launcher-v231/services/ServicesReference.java').read_text(encoding='utf8')
    # 2.31 refused every mod the game already had in another file. 2.69 keeps a copy that is just as new.
    start = ref.index('        reject(()->worker.dispatch(request("mods.installRecommended","instanceId","i-conflict"')
    ref = ref[:start] + ref[start:].replace('reject(()->worker.dispatch(request("mods.installRecommended","instanceId","i-conflict","projectId","mainProject")));',
                                           'worker.dispatch(request("mods.installRecommended","instanceId","i-conflict","projectId","mainProject"));', 1)
    (out / 'ServicesReference.java').write_text(ref, encoding='utf8')
    usb = ROOT / 'native/launcher-v251/services/UsbReference.java'
    subprocess.run([str(JDK / 'javac.exe'), '-encoding', 'UTF-8', '-cp', front['jar']['path'], '-d', str(out / 'classes'),
                    str(out / 'ServicesReference.java'), str(usb), str(HERE / 'test/Services269.java')], check=True, env=env)
    results = {}
    for name in ('ServicesReference', 'UsbReference', 'Services269'):
        # The tests share the package of the service, so their classes come first on the path.
        r = subprocess.run([str(JDK / 'java.exe'), '-cp', str(out / 'classes') + os.pathsep + front['jar']['path'], 'org.ps4java.services.' + name, str(out / name)],
                           capture_output=True, text=True, env=env, cwd=out)
        print(name, r.returncode, r.stdout.strip()[-400:], r.stderr.strip()[-1800:], flush=True)
        if r.returncode:
            sys.exit(1)
        results[name] = r.stdout.strip()[-400:]
    report('services269-test.json', dict(schema=1, jar=front['jar'], results=results, sources=[bind(__file__), bind(HERE / 'test/Services269.java')], physicalPS4Tested=False))


if __name__ == '__main__':
    main()
