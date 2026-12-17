"""AliLauncher - created and maintained by AliHashemYT. 2.81: game25.bin and game263.bin (Minecraft 26.3 and newer).

- Java itself, its start options and its memory settings are those of 2.78, which ran 26.4 on a PS4. The new Java of 2.79 (C2) closed 26.4 while
  the mods were loading; nothing of it is in here.
- From 2.79 stay: 1920x1080 (native/ali_screen.h), now with a way back (native/screen_guard.h), and no disk write for every picture.
usage: python build_java25.py"""
import hashlib, importlib.util, json, re, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; NATIVE = HERE.parent
spec = importlib.util.spec_from_file_location('older275', NATIVE / 'mega275/older.py'); older = importlib.util.module_from_spec(spec); spec.loader.exec_module(older)
r = older.recipe('build_games.py', [("load('desktop274.json')", "load('desktop277.json')")]); bind, report, command, load, run, swap, LLVM, ROOT = (r[n] for n in ('bind', 'report', 'command', 'load', 'run', 'swap', 'LLVM', 'ROOT'))
sys.path[:0] = [str(HERE / 'memory')]
import real_code_test
once = older.once


def main_text(name, t):
    port = 'port25' if name == 'game25' else 'port263'
    t = once(t, '#include "ali_splash.h"\n', '#include "ali_splash.h"\n#include "screen_guard.h"\nstatic AliScreenGuard ali281_screen;static int ali281_shown;\n')
    t = once(t, 'setenv("ALI25_ERROR_OPTION",errorFile,1);', 'setenv("ALI25_ERROR_OPTION",errorFile,1);'
             f'if(ali_guard_begin(ali281_screen,"/data/ps4java/{port}/screen-state.ini",ALI25_BUILD_ID)){{FILE* own=fopen("/data/ps4java/alilauncher-screen.ini","rb");if(own)fclose(own);else setenv("ALI281_SMALL_SCREEN","1",1);}}event("small-screen",ali281_screen.small);')
    t = once(t, 'ali242_usage_sample();}}\n', 'ali242_usage_sample();\n'
             '        if(!ali281_shown&&vmCreated){unsigned sent=0,seen=0;ali240_presentation_counts(&sent,&seen);if(seen>=900){ali281_shown=1;ali_guard_write(ali281_screen,"shown");}}}}\n')
    return once(t, 'void ali263_process_exit(int result){', 'void ali263_process_exit(int result){if(!result&&ali281_screen.path[0])ali_guard_write(ali281_screen,"clean");')


def graphics_text(t):
    t = once(t, '    if(!code&&(stage==5||', '    if(stage==5&&code>=0)return; /* 2.81: every picture answers 1 here, and each line waited for the disk */\n    if(!code&&(stage==5||')
    t = once(t, '#include "SDL_orbisenvironment.h"\n', '#include "SDL_orbisenvironment.h"\n#include "ali_screen.h"\nextern const char* ali263_game_directory(void);\n')
    return once(t, 'const char* values[]={"1280x720",', 'const char* values[]={getenv("ALI281_SMALL_SCREEN")?"1280x720":ali_screen_mode(ali263_game_directory()),')


def window_text(t):
    t = once(t, 'static bool init(SDL_VideoDevice *device){\n    (void)device;\n', '''static bool init(SDL_VideoDevice *device){
    (void)device;
    const char *chosen=getenv("ORBIS_EGL_MODE");int w=0,h=0; // 2.81: the size of this start, see ali_screen.h
    if(chosen&&SDL_sscanf(chosen,"%dx%d",&w,&h)==2&&mode(w,h)){output_w=w;output_h=h;}
''')
    t = once(t, '    if(!mode(window->w,window->h))return SDL_SetError("Unsupported Orbis render dimensions");\n', '    // The one window is as large as the screen, whatever the game asked for; the event below tells it.\n')
    t = once(t, '"%dx%d",window->w,window->h);', '"%dx%d",output_w,output_h);'); t = once(t, '    output_w=window->w;output_h=window->h;orbis_window=window;\n', '    orbis_window=window;\n')
    return once(t, 'SDL_SetMouseFocus(window);return true;', 'SDL_SetMouseFocus(window);if(window->w!=output_w||window->h!=output_h)SDL_SendWindowEvent(window,SDL_EVENT_WINDOW_RESIZED,output_w,output_h);return true;')


def member(archive, name): return subprocess.run([str(LLVM / 'llvm-ar.exe'), 'p', str(archive), name], capture_output=True, check=True).stdout


def code(path): # instructions and constants, without file names and line numbers
    a = subprocess.run([str(LLVM / 'llvm-objdump.exe'), '-dr', '--no-show-raw-insn', str(path)], capture_output=True, text=True, check=True).stdout
    return a.split('Disassembly', 1)[1]


def window(top, link, steps):
    """SDL_orbisvideo.c in a copy of the SDL archive. The unchanged source must first give the shipped code."""
    source = NATIVE / 'minecraft-263/sdl/SDL_orbisvideo.c'; found = []
    def walk(o):
        if isinstance(o, list) and o and all(isinstance(x, str) for x in o):
            if '-c' in o and str(source) in o: found.append(list(o))
        elif isinstance(o, (list, dict)):
            for x in (o if isinstance(o, list) else o.values()): walk(x)
    walk(load('sdl3-orbis-library-v1.json')); base = found[0]; old = next(a for a in link if 'libsdl3-' in a); name = 'SDL_orbisvideo.c.o'
    (top / 'sdl').mkdir(); (top / 'sdl/old').mkdir(); changed = top / 'sdl/SDL_orbisvideo.c'; changed.write_text(window_text(source.read_text(encoding='utf8')), encoding='utf8')
    for label, src, obj in (('window-control', source, top / 'sdl/old' / name), ('window', changed, top / 'sdl' / name)):
        c = list(base); c[c.index('-c') + 1], c[c.index('-o') + 1] = str(src), str(obj); c[c.index('-c'):c.index('-c')] = ['-I', str(source.parent)]; steps.append(run(c, top, 'compile-' + label))
    (top / 'sdl/shipped.o').write_bytes(member(old, name)); assert code(top / 'sdl/shipped.o') == code(top / 'sdl/old' / name), 'the shipped window code is another one'
    new = top / Path(old).name; shutil.copyfile(old, new); steps.append(run([LLVM / 'llvm-ar.exe', 'r', new, top / 'sdl' / name], top, 'replace-window')); swap(link, old, new)


def build(out, name, receipt, steps):
    base = load(receipt); assert bind(base['executable']['path']) == base['executable']; before = Path(base['outputDirectory']); top = out / name; top.mkdir()
    link = command(base['commands'], 'link-' + name)
    for p in before.iterdir():
        if p.suffix in ('.h', '.hpp', '.c', '.cpp') and p.is_file(): shutil.copyfile(p, top / p.name)
    for p in (HERE / 'native/ali_screen.h', HERE / 'native/screen_guard.h'): shutil.copyfile(p, top / p.name)
    for n, change in (('game_main.cpp', lambda t: main_text(name, t)), ('game-graphics.c', graphics_text)):
        p = top / n; p.write_text(change(p.read_text(encoding='utf8')), encoding='utf8')
    digest = hashlib.sha256(base['buildId'].encode())
    for p in (Path(__file__), HERE / 'native/ali_screen.h', HERE / 'native/screen_guard.h'): digest.update(p.read_bytes())
    identity = re.sub(r'v27\d-[0-9a-f]+$', 'v281-', base['buildId']) + digest.hexdigest()[:16]; assert 'v281' in identity
    for n in ('java25_identity.h', 'sdl_probe_identity.h'): p = top / n; p.write_text(once(p.read_text(encoding='utf8'), base['buildId'], identity), encoding='utf8')
    for label, obj in {'game25': (('compile-game-main-25', 'game-main.o'), ('compile-game-graphics-25', 'game-graphics.o')), 'game263': (('compile-game-main', 'game-main.o'), ('compile-game-graphics', 'game-graphics.o'))}[name]:
        c = [a.replace(str(before), str(top)) for a in command(base['commands'], label)]; assert c[c.index('-I') + 1] == str(top)
        steps.append(run(c, top, label)); swap(link, next(a for a in link if a.endswith('\\' + obj)), top / obj)
    window(top, link, steps)
    elf = top / f'{name}.elf'; swap(link, base['executable']['path'], elf); steps.append(run(link, top, 'link-' + name)); data = elf.read_bytes()
    for need in (identity, 'small-screen', 'screen-state.ini', '-XX:ReservedCodeCacheSize=96m', 'alilauncher-screen.ini', vm_image()): assert need.encode() in data, need
    assert base['buildId'].encode() not in data and b'C2 CompilerThread' not in data
    old, new = r['symbols'](base['executable']['path'], top, name + '-symbols-before'), r['symbols'](elf, top, name + '-symbols')
    allowed = lambda n: n.startswith(('ali_screen', 'ali_guard', 'ali281', '_ZL', '_ZZL')) # the new helpers
    gone, added = sorted(n for n in old - new if not allowed(n)), sorted(n for n in new - old if not allowed(n)); print(name, 'gone', gone, 'added', added)
    assert not gone and not added, (gone, added)
    nm = subprocess.run([str(LLVM / 'llvm-nm.exe'), '--defined-only', '--format=posix', str(elf)], capture_output=True, text=True, check=True).stdout
    for need in ('ps4java_game_reserve', 'JNI_CreateJavaVM'): assert re.search(rf'^{need} ', nm, re.M), need
    system = lambda p: set(subprocess.run([str(LLVM / 'llvm-nm.exe'), '-D', '-u', '--format=just-symbols', str(p)], capture_output=True, text=True, check=True).stdout.split())
    more = system(elf) - system(base['executable']['path']); print(name, 'system functions', len(system(elf)), 'new', sorted(more)); assert not more
    r['vm'].linked(top, elf); result = real_code_test.check(top, elf); print(name, *result); assert not result[0] and 'GOOD: 0 of 20' in result[1]
    return dict(base, executable=bind(elf), base=base['executable'], outputDirectory=str(top), recipe=bind(__file__), buildId=identity, commands=steps, physicalTested=False)


def vm_image(): return load('desktop277.json')['image']['sha256']


def main():
    from datetime import datetime, timezone
    out = Path('D:/PS4-Java-Builds/alilauncher-java25-281') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True); print(out, flush=True)
    exe = out / 'screen_guard_test.exe'; subprocess.run([str(LLVM / 'x86_64-w64-mingw32-clang++.exe'), '-std=c++17', '-static', str(HERE / 'native/screen_guard_test.cpp'), '-o', str(exe)], check=True)
    test = subprocess.run([str(exe), str(out)], capture_output=True, text=True); print(test.stdout.strip()); assert not test.returncode
    for name, receipt in (('game25', 'game25-278.json'), ('game263', 'minecraft263-game278.json')):
        row = build(out, name, receipt, [])
        if name == 'game25':
            nm = run([LLVM / 'llvm-nm.exe', '--defined-only', row['executable']['path']], out / name, 'final-symbols')
            contract = r['build_contract'].main(row, Path(nm['log']['path']), row['shadercScope']['path'], write=False); row['contract'] = dict(contractId=contract['contractId'], files=contract['files']); report('game25-contract281.json', contract)
        report(receipt.replace('278', '281'), row)
    print('JAVA25_281_BUILT')


if __name__ == '__main__': main()
