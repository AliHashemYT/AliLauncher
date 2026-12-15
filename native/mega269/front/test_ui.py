"""AliLauncher by AliHashemYT. 2.69 UI tests on the PC: the 2.51 safety scenarios (confirmations, USB, file manager)
against the new pages, then test/navigation.cpp (every control reachable with the D-pad, flows, random presses)."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a[:120])
    return t.replace(a, b)


def main():
    front = json.loads((ROOT / 'artifacts/frontend269.json').read_text(encoding='utf8'))
    tree = Path(front['outputDirectory']) / 'frontend-source'
    for p in (HERE / 'ui').iterdir():
        assert p.read_bytes() == (tree / 'core' / p.name).read_bytes(), 'build_front.py first: ' + p.name
    out = output('alilauncher-ui269-test')
    old = (ROOT / 'native/launcher-v251/reference_usb_ui.cpp').read_text(encoding='utf8')
    old = once(old, 'int lc_create_template(LcStore*,const char*,int,LcInstance*){return 0;}', 'int lc_create_template(LcStore*,const char*,int,LcInstance*,void(*)(uint64_t,uint64_t)){return 0;}')
    old = once(old, 'b.id==LC_PLAY&&a.value', '(b.id==LC_PLAY||b.id==ALI_OPTIONS)&&a.value')
    old = once(old, 'b.id==LC_REMOVE||', 'b.id==LC_REMOVE||b.id==ALI_USB_EXPORT||')  # To USB is a button on each row now
    # The pack import button is reached with the D-pad now; navigation.cpp proves it for every control.
    a = old.index(' u={};u.tab=3;u.listKind="search";u.toolbarFocus=true;')
    old = old[:a] + old[old.index('\n', a) + 1:]
    old = once(old, 'CHECK(presets==2);lc_input(u,s,LC_CIRCLE,&out);', 'CHECK(presets==2);lc_input(u,s,LC_RIGHT,&out);CHECK(u.key==2);lc_input(u,s,LC_CROSS,&out);')
    old = once(old, 'u={};u.tab=8;u.listKind="content";click(bridge,u,s,out,ALI_FM_OPEN);', 'u={};u.tab=5;u.profile=true;click(bridge,u,s,out,ALI_FM_OPEN);')
    (out / 'safety.cpp').write_text(old, encoding='utf8')
    flags = ['-std=c++17', '-O1', '-static', '-Wall', '-Wextra', '-Wno-misleading-indentation', '-Wno-unused-parameter',
             '-Wno-missing-field-initializers', '-Wno-logical-op-parentheses', '-include', 'errno.h', '-I', tree / 'core', '-I', tree / 'input',
             '-I', ROOT / 'native/lwjgl/glfw/devices', '-D_GLIBCXX_ASSERTIONS', '-D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE']
    sources = [tree / 'core' / (n + '.cpp') for n in ('ui', 'ui_layout', 'ali_actions', 'catalog_ui', 'r4_bridge', 'plain_text')] + [tree / 'input/model.cpp']
    results = {}
    service = (tree / 'core/services.cpp').read_text(encoding='utf8')
    (out / 'services_poll.inc').write_text(service[service.index('static bool readDisplay(LcUi&u){'):service.index('int lc_services_stop()')], encoding='utf8')
    flags += ['-I', out]
    for name, test in (('safety', out / 'safety.cpp'), ('navigation', HERE / 'test/navigation.cpp'), ('jobs', HERE / 'test/jobs.cpp')):
        exe = out / (name + '.exe')
        subprocess.run(list(map(str, [LLVM / 'clang++.exe', *flags, *sources, test, '-o', exe])), check=True)
        r = subprocess.run([str(exe), str(ROOT / 'native/launcher-v231/assets/font.bin')], cwd=out, capture_output=True, text=True)
        print(name, r.returncode, r.stdout.strip(), r.stderr.strip()[-1500:], flush=True)
        if r.returncode:
            sys.exit(1)
        results[name] = json.loads(r.stdout)
    # The real store.cpp, with the console paths moved into a PC folder.
    disk = out / 'ps4'
    app, data = (disk / 'app0').as_posix(), (disk / 'launcher').as_posix()
    body = (tree / 'core/store.cpp').read_text(encoding='utf8').replace('/app0/', app + '/').replace('/data/ps4java/launcher/v1', data).replace('/data/ps4java/', disk.as_posix() + '/')
    (out / 'store.cpp').write_text(body, encoding='utf8')
    import re
    names = re.findall(r'"([^"]+)"', (tree / 'core/standard_template_files.h').read_text(encoding='utf8')) if (tree / 'core/standard_template_files.h').exists() else []
    if not names:
        inc = next(p for p in tree.rglob('*.h') if 'lc_standard_files' in p.read_text(encoding='utf8', errors='replace'))
        names = re.findall(r'"([^"]+)"', inc.read_text(encoding='utf8'))
    files = ['game25/versions.ini', 'game25.bin', 'game25/ready.ini', 'game25/boot.jar', 'game263/ready.ini', 'game263.bin',
             'runtime/fabric/ready.ini', 'runtime/fabric/fabulously-optimized-5.2.8/mods/sodium.jar']
    files += ['launcher/templates/fabric-1.20.1-standard/' + n for n in names if n == 'options.txt' or n.startswith('config/')]
    files += ['runtime/fabric/fabulously-optimized-5.2.8/' + n for n in names if n.startswith('config/')]
    for n in files:
        f = disk / 'app0' / n
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b'x')
    exe = out / 'store.exe'
    subprocess.run(list(map(str, [LLVM / 'clang++.exe', '-std=c++17', '-O1', '-static', '-ffunction-sections', '-Wl,--gc-sections', '-I', tree / 'core',
                                  out / 'store.cpp', HERE / 'test/new_games.cpp', '-o', exe])), check=True)
    r = subprocess.run([str(exe), app, data], cwd=out, capture_output=True, text=True)
    print('new games', r.returncode, r.stdout.strip(), r.stderr.strip()[-1500:], flush=True)
    if r.returncode:
        sys.exit(1)
    results['newGames'] = json.loads(r.stdout)
    report('ui269-test.json', dict(schema=1, front=bind(ROOT / 'artifacts/frontend269.json'), results=results,
                                   sources=[bind(__file__), bind(HERE / 'test/navigation.cpp'), bind(HERE / 'test/jobs.cpp'), bind(HERE / 'test/new_games.cpp')], physicalPS4Tested=False))


if __name__ == '__main__':
    main()
