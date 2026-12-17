"""AliLauncher - created and maintained by AliHashemYT. 2.79: Minecraft on Java 17 starts in 1920x1080 (ali_screen.h), as 26.x does.

Two objects of game-c2.bin: runtime_v2.o (an old settings file said 1280x720 for every game) and the Orbis part of GLFW. Until now a start that
was closed before its first picture left a mark that kept every later start at 1280x720; now it costs one start. The check of the first picture
waits 20 seconds instead of 5, because a big modpack keeps the window busy for longer. F8 still goes to 1280x720 at once."""
import os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; NATIVE = HERE.parents[1]
sys.path[:0] = [str(NATIVE / 'mega271/c2'), str(NATIVE / 'launcher-v251')]
import platform_profile as old
from common import LLVM, ROOT, run
import json
once = old.once


def runtime_text(t):
    t = once(t, '#include <stdatomic.h>\n', '#include <stdatomic.h>\n#include "ali_screen.h"\nextern const char* orbiscraft_java_directory(void);\n')
    return once(t, 'int ps4java_runtime_width(void){return width;}int ps4java_runtime_height(void){return height;}',
                '/* 2.79: not from the settings file of 1.83, which says 1280x720 on every console. Chosen once for a start. */\n'
                'static void screen(void){static int chosen;if(!chosen){chosen=1;sscanf(ali_screen_mode(orbiscraft_java_directory()),"%dx%d",&width,&height);}}\n'
                'int ps4java_runtime_width(void){screen();return width;}int ps4java_runtime_height(void){screen();return height;}')


def platform_text(t):
    t = once(t, 'if(chosen.width>1280&&(pending_marker()||arm_marker())){chosen.width=1280;chosen.height=720;++rollback_count;}',
             'if(chosen.width>1280){const int before=pending_marker();if(before)clear_marker();if(before||arm_marker()){chosen.width=1280;chosen.height=720;++rollback_count;}} /* 2.79: one start, not for ever */')
    t = once(t, 'confirm_deadline=now+5000000;', 'confirm_deadline=now+20000000;')
    return once(t, '(void)m;*v=(GLFWvidmode){owner?owner->null.width:1280,owner?owner->null.height:720,8,8,8,60};return GLFW_TRUE;',
                '(void)m;int w=1280,h=720;const char* start=getenv("ORBIS_START_MODE");if(owner){w=owner->null.width;h=owner->null.height;}'
                'else if(start&&!strcmp(start,"1920x1080")){w=1920;h=1080;}else if(start&&!strcmp(start,"1600x900")){w=1600;h=900;}\n'
                '    *v=(GLFWvidmode){w,h,8,8,8,60};return GLFW_TRUE;')


def recorded(o, part):
    if isinstance(o, list) and o and all(isinstance(x, str) for x in o): return list(o) if '-c' in o and any(x.endswith(part) for x in o) else None
    for x in (o if isinstance(o, list) else o.values() if isinstance(o, dict) else ()):
        hit = recorded(x, part)
        if hit: return hit


def build(out, link, steps):
    """Both objects for this link; the recorded sources must first give the shipped code."""
    load = lambda n: json.loads((ROOT / 'artifacts' / n).read_text(encoding='utf8')); folder = out / 'screen'; (folder / 'control').mkdir(parents=True)
    c = recorded(load('native-launcher-build-2.27-v8.json'), 'runtime_v2.c'); source, shipped = Path(c[c.index('-c') + 1]), next(a for a in link if a.endswith('runtime_v2.o'))
    new = folder / 'runtime_v2.c'; new.write_text(runtime_text(source.read_text(encoding='utf8')), encoding='utf8')
    for src, obj in ((source, folder / 'control/runtime_v2.o'), (new, folder / 'runtime_v2.o')):
        cmd = list(c); cmd[cmd.index('-c') + 1], cmd[cmd.index('-o') + 1] = str(src), str(obj); cmd[cmd.index('-c'):cmd.index('-c')] = ['-I', str(source.parent), '-I', str(HERE)]; steps.append(run(cmd, folder, 'compile-runtime-' + obj.parent.name))
    assert old.code(folder / 'control/runtime_v2.o') == old.code(shipped), 'the toolchain makes another runtime_v2.o now'
    link[link.index(shipped)] = str(folder / 'runtime_v2.o')
    # GLFW
    archive = Path(next(a for a in link if a.endswith('libglfw_orbis_generic17.a'))); base = archive.parent / 'platform_generic.c'; name = 'orbis-15-platform.o'
    c = recorded(load('game-c2-271.json'), 'platform_generic.c'); new = folder / 'platform_generic.c'; new.write_text(platform_text(base.read_text(encoding='utf8')), encoding='utf8')
    for src, obj in ((base, folder / 'control' / name), (new, folder / name)):
        cmd = list(c); cmd[cmd.index('-c') + 1], cmd[cmd.index('-o') + 1] = str(src), str(obj); cmd[1:1] = ['-I', old.RECEIPT['source']['path'].rsplit('\\', 1)[0]]; steps.append(run(cmd, folder, 'compile-platform-' + obj.parent.name))
    (folder / 'shipped.o').write_bytes(old.member(archive, name)); assert old.code(folder / 'control' / name) == old.code(folder / 'shipped.o'), 'the toolchain makes another platform object now'
    target = folder / archive.name; shutil.copyfile(archive, target); steps.append(run([LLVM / 'llvm-ar.exe', 'r', target, folder / name], folder, 'replace-platform-member')); link[link.index(str(archive))] = str(target)
    host(folder, new, archive.parent, steps)


def host(folder, source, before, steps):
    """The real GLFW with the new file on the PC: the tests of 2.71, and the start after a start without a picture."""
    rows = json.loads((ROOT / 'artifacts/game-c2-271.json').read_text(encoding='utf8'))['commands']
    again = lambda label: list(next(s['command'] for s in rows if Path(s['log']['path']).stem == label and Path(s['log']['path']).parent.name == 'glfw'))
    reference = (before / 'display_reference.c').read_text(encoding='utf8')
    # The older tests wait 6 seconds for the rollback.
    assert reference.count('test_us+=6000000') == 2; reference = reference.replace('test_us+=6000000', 'test_us+=21000000')
    at = 'check(!_putenv_s("ORBIS_START_MODE","1920x1080"),"direct startup configuration");'
    reference = once(reference, at, at + '{const GLFWvidmode* early=glfwGetVideoMode(glfwGetPrimaryMonitor());check(early&&early->width==1920&&early->height==1080,"the screen before the first window");}')
    (folder / 'display_reference.c').write_text(reference, encoding='utf8'); made = {}
    for label in ('compile-host', 'compile-real-GLFW-reference', 'link-real-GLFW-reference'):
        c = again(label); names = {str(before / 'platform_generic.c'): source, str(before / 'display_reference.c'): folder / 'display_reference.c'} | {str(before / n): folder / n for n in ('host-platform.o', 'display_reference.o', 'display-reference.exe')}
        steps.append(run([str(names.get(a, a)) for a in c], folder, label))
    env = dict(os.environ, PATH=str(LLVM) + os.pathsep + os.environ.get('PATH', ''))
    for mode in ('', '--compat', '--cleanup-failure', '--mc113', '--mc115', '--mc117', '--any32'):
        (folder / 'display.pending').unlink(missing_ok=True)
        r = subprocess.run([str(folder / 'display-reference.exe'), *([mode] if mode in ('--compat', '--cleanup-failure') else [])], capture_output=True, text=True, cwd=folder, env=dict(env, ALI_ASK=mode if mode.startswith('--mc') or mode == '--any32' else ''), timeout=60)
        assert not r.returncode, (mode, r.stderr[-400:]); made[mode or 'core'] = 'passed'
    print('GLFW with 1080p:', made, flush=True)
