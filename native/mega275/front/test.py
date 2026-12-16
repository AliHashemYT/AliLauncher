"""AliLauncher - created and maintained by AliHashemYT. 2.75 launcher tests on the PC: the 2.71 UI suite on the new sources,
pictures of the new dialog, the services in the new jar. usage: python test.py [folder with real crash files]"""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / 'mega271'
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, JDK, LLVM, bind, output, report
from changes import once


def main():
    front = json.loads((ROOT / 'artifacts/frontend275.json').read_text(encoding='utf8'))
    for row in (*front['sources'], front['jar'], front['executable']): assert bind(row['path']) == row, 'build_front.py first: ' + row['path']
    tree = Path(front['outputDirectory']) / 'frontend-source'; out = output('alilauncher-test275')
    # 2.71 suite
    sys.path.insert(0, str(OLD / 'front')); qr = next((tree / 'auth/qrcodegen').glob('qrcodegen.c*'))
    text = (OLD / 'front/test_ui.py').read_text(encoding='utf8')
    text = once(text, "[tree / 'input/model.cpp']", "[tree / 'input/model.cpp', QR]")
    suite = {'__name__': 'suite', '__file__': str(OLD / 'front/test_ui.py'), 'QR': qr}; exec(compile(text, 'test_ui.py', 'exec'), suite)
    ui = out / 'ui'; ui.mkdir(); results = suite['run_all'](tree, ui)
    exe = out / 'notice.exe'
    subprocess.run(list(map(str, [LLVM / 'clang++.exe', '-std=c++17', '-O1', '-static', '-include', 'errno.h', '-I', tree / 'core', '-I', tree / 'input', '-I', ROOT / 'native/lwjgl/glfw/devices', '-I', ui,
                   *[tree / 'core' / (n + '.cpp') for n in ('ui', 'ui_layout', 'ali_actions', 'catalog_ui', 'r4_bridge', 'plain_text')], tree / 'input/model.cpp', qr, HERE / 'test/notice.cpp', '-o', exe])), check=True)
    r = subprocess.run([str(exe), str(ROOT / 'native/launcher-v231/assets/font.bin'), str(out)], capture_output=True, text=True); print('notice', r.returncode, r.stdout, r.stderr[-1500:]); assert not r.returncode
    results['notice'] = r.stdout.strip()
    env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'CLASSPATH')}
    subprocess.run([str(JDK / 'javac.exe'), '-encoding', 'UTF-8', '-cp', front['jar']['path'], '-d', str(out / 'classes'), str(HERE.parent / 'services/Services275.java')], check=True, env=env)
    r = subprocess.run([str(JDK / 'java.exe'), '-cp', str(out / 'classes') + os.pathsep + front['jar']['path'], 'org.ps4java.services.Services275', str(out / 'services'), *sys.argv[1:2]], capture_output=True, text=True, env=env)
    print(r.stdout[-6000:], r.stderr[-2500:]); assert not r.returncode; results['services'] = r.stdout.strip().splitlines()[-1]
    # 2.71 services
    text = (OLD / 'services/test_services.py').read_text(encoding='utf8').replace('artifacts/frontend271.json', 'artifacts/frontend275.json').replace('alilauncher-services271-test', 'alilauncher-services275-test').replace('services271-test.json', 'services275-test.json')
    exec(compile(text, 'test_services.py', 'exec'), {'__name__': '__main__', '__file__': str(OLD / 'services/test_services.py')})
    report('front275-test.json', dict(schema=1, front=bind(ROOT / 'artifacts/frontend275.json'), results=results, outputDirectory=str(out), recipe=bind(__file__), physicalPS4Tested=False)); print('FRONT275_TESTED')


if __name__ == '__main__': main()
