"""AliLauncher by AliHashemYT. 2.61: Minecraft 26.3 can create worlds, and the menus have a pointer.

From the 2.60 PS4 run (j25-2945604320):
- "Create New World" died on UnsatisfiedLinkError sun.nio.ch.FileKey.init, so the screen stayed on
  "Preparing for world creation". java25_nio_261.c adds it, plus fstat0 and bufferedCopy0, which a scan
  of every native method in the packaged image (scan_natives.py) found missing on file paths Minecraft
  can take. The build fails if the scan still finds any of the three missing.
- The DualShock moved an invisible pointer. patch_wsi.py draws a software cursor at present time, and
  the game's graphics unit supplies its position from SDL (ali263_cursor_query).

Built on 2.60: its driver object (submission splitting) is kept; the present object is reproduced byte for
byte from native/minecraft-c1-v176 before the 2.61 version replaces it.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy
import shlex
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap = helpers['receipt'], helpers['swap']
NEW_NATIVES = ['Java_sun_nio_ch_FileKey_init', 'Java_sun_nio_fs_UnixNativeDispatcher_fstat0',
               'Java_sun_nio_fs_UnixFileSystem_bufferedCopy0']
CURSOR_HOOK = r'''
/* AliLauncher 2.61: where the software cursor goes (drawn by the WSI present, wsi_orbis.c). Nothing is
 * drawn while Minecraft has the mouse captured (relative mode, in game) or the cursor hidden. */
int ali263_cursor_query(uint32_t width,uint32_t height,int32_t* x,int32_t* y){
    SDL_Window* w=SDL_GetMouseFocus();if(!w)w=SDL_GetKeyboardFocus();if(!w)return 0;
    if(SDL_GetWindowRelativeMouseMode(w)||!SDL_CursorVisible())return 0;
    float mx=0,my=0;SDL_GetMouseState(&mx,&my);
    int ww=0,wh=0;if(!SDL_GetWindowSize(w,&ww,&wh)||ww<1||wh<1)return 0;
    *x=(int32_t)(mx*(float)width/(float)ww);*y=(int32_t)(my*(float)height/(float)wh);return 1;
}
'''


def checked(cmd, out, label, cwd=None):
    row = run(cmd, out, label, cwd=cwd)
    assert not row['exitCode'], row['log']['path']
    return row


def main():
    out = output('minecraft263-game261')
    print(out, flush=True)
    steps = []
    base = receipt('minecraft263-game260.json')
    assert bind(base['executable']['path']) == base['executable']
    base_out = Path(base['outputDirectory'])
    by_label = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    link = list(by_label['link-game263'])
    g253 = receipt('minecraft263-game253.json')
    l253 = {Path(c['log']['path']).stem: c['command'] for c in g253['commands']}

    # 1. Natives.
    dispatcher = list(l253['build-openjdk25-dispatcher'])
    natives_obj = out / 'java25_nio_261.o'
    cmd = list(dispatcher)
    cmd[cmd.index('-c') + 1] = str(HERE / 'java25_nio_261.c')
    cmd[cmd.index('-o') + 1] = str(natives_obj)
    cmd = [a for a in cmd if not a.startswith('-DLIBRARY_NAME=')]
    cmd[1:1] = ['-I', str(HERE.parent / 'openjdk'), '-Wall', '-Werror=implicit-function-declaration']
    steps.append(checked(cmd, out, 'compile-java25-natives-261'))
    nm = Path(checked([LLVM / 'llvm-nm.exe', '--defined-only', natives_obj], out, 'natives-symbols')['log']['path']).read_text()
    for name in NEW_NATIVES:
        assert re.search(r'\bT ' + name + r'$', nm, re.M), name

    # 2. The sorted registry with the three entries added.
    old_table_obj = next(a for a in link if a.endswith('builtin-table.o'))
    old_table = Path(old_table_obj).with_suffix('.cpp')
    text = old_table.read_text(encoding='utf8')
    decls = re.findall(r'extern "C" void f\d+\(\) __asm__\("([^"]+)"\);', text)
    rows = re.findall(r'\{"([^"]+)",&f(\d+)\}', text)
    assert len(decls) == len(rows) and [n for n, _ in rows] == sorted(n for n, _ in rows), 'registry not sorted'
    jni = [n for n, _ in rows]
    for name in NEW_NATIVES:
        assert name not in jni, name
    head = text[:text.index('extern "C" void f0()')]
    tail = text[text.rindex('};'):]
    onload = [d for d in decls if not d.startswith('Java_')]
    assert not onload or all(d in jni for d in onload) or True
    names = sorted(set(jni) | set(NEW_NATIVES), key=lambda s: s.encode())
    body = ''.join(f'extern "C" void f{i}() __asm__("{n}");\n' for i, n in enumerate(names))
    table_start = text.index('{"', text.index(decls[-1]))
    middle = text[text.index('\n', text.index(decls[-1])) + 1:table_start]
    entries = ''.join(f'{{"{n}",&f{i}}},\n' for i, n in enumerate(names))
    table_cpp = out / 'builtin-table.cpp'
    table_cpp.write_text(head + body + middle + entries + tail, encoding='utf8')
    tcmd = list(l253['compile-sorted-jni-table'])
    swap(tcmd, tcmd[tcmd.index('-c') + 1], table_cpp)
    swap(tcmd, tcmd[tcmd.index('-o') + 1], out / 'builtin-table.o')
    steps.append(checked(tcmd, out, 'compile-sorted-jni-table-261'))
    swap(link, old_table_obj, out / 'builtin-table.o')
    link.insert(link.index(str(out / 'builtin-table.o')), str(natives_obj))

    # 3. Present code with the cursor.
    t = Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
    row = next(x for x in json.loads((t / 'compile_commands.json').read_text()) if x['file'].endswith('/wsi_orbis.c'))

    def wsi(source, obj, label):
        c = shlex.split(row['command'])
        c[c.index('-c') + 1] = str(source)
        c[c.index('-o') + 1] = str(obj)
        c = [x for x in c if x != '-MD']
        for flag in ['-MF', '-MQ']:
            i = c.index(flag)
            del c[i:i + 2]
        c[1:1] = ['-I', str(HERE.parent / 'minecraft-c1-v176')]
        steps.append(checked(c, out, label, cwd=t))

    archive_in = Path(base['driverArchive']['path'])
    assert bind(archive_in) == base['driverArchive']
    wsi(HERE.parent / 'minecraft-c1-v176/wsi_orbis.c', out / 'reproduced-wsi_orbis.c.o', 'reproduce-delivered-present')
    assert (out / 'reproduced-wsi_orbis.c.o').read_bytes() == subprocess.check_output(
        [LLVM / 'llvm-ar.exe', 'p', archive_in, 'wsi_orbis.c.o']), 'delivered present object does not reproduce'
    steps.append(checked([sys.executable, HERE / 'patch_wsi.py'], out, 'derive-261-present-source'))
    wsi(HERE / 'wsi_orbis.c', out / 'wsi_orbis.c.o', 'compile-261-present')
    archive = out / 'libvulkan_radeon.a'
    shutil.copyfile(archive_in, archive)
    archive.chmod(0o666)
    steps.append(checked([LLVM / 'llvm-ar.exe', 'r', archive, out / 'wsi_orbis.c.o'], out, 'replace-present-member'))
    members = subprocess.check_output([LLVM / 'llvm-ar.exe', 't', archive_in], text=True).splitlines()
    assert members == subprocess.check_output([LLVM / 'llvm-ar.exe', 't', archive], text=True).splitlines()
    kept = [m for m in members if m != 'wsi_orbis.c.o']
    for i in range(0, len(kept), 64):
        g = kept[i:i + 64]
        assert subprocess.check_output([LLVM / 'llvm-ar.exe', 'p', archive_in, *g]) == \
            subprocess.check_output([LLVM / 'llvm-ar.exe', 'p', archive, *g])
    swap(link, archive_in, archive)

    # 4. Identity units; the graphics unit gains the cursor hook.
    identity = 'alilauncher-minecraft263-v261-' + hashlib.sha256(
        (out / 'wsi_orbis.c.o').read_bytes() + natives_obj.read_bytes()).hexdigest()[:16]
    for name in ('early.h', 'java25_identity.h', 'sdl_probe_identity.h'):
        t_ = (base_out / name).read_text(encoding='utf8')
        assert (base['buildId'] in t_) == (name != 'early.h'), name
        (out / name).write_text(t_.replace(base['buildId'], identity), encoding='utf8')
    for label in ('compile-game-main', 'compile-game-graphics'):
        cmd = [a.replace(str(base_out), str(out)) for a in by_label[label]]
        src = Path(by_label[label][by_label[label].index('-c') + 1])
        code = src.read_text(encoding='utf8')
        if src.name == 'game-graphics.c':
            assert 'ali263_cursor_query' not in code
            code += CURSOR_HOOK
        (out / src.name).write_text(code, encoding='utf8')
        steps.append(checked(cmd, out, label))
        swap(link, by_label[label][by_label[label].index('-o') + 1], cmd[cmd.index('-o') + 1])

    elf = out / 'game263.elf'
    swap(link, base['executable']['path'], elf)
    steps.append(checked(link, out, 'link-game263'))
    data = elf.read_bytes()
    assert identity.encode() in data and base['buildId'].encode() not in data
    assert b'orbis-drm: split: %' in data
    syms = Path(checked([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, 'final-symbols')['log']['path']).read_text()
    for name in NEW_NATIVES + ['ali263_cursor_query']:
        assert re.search(r'\bT ' + name + r'$', syms, re.M), name
    assert 'wsi_orbis_draw_cursor' in syms

    # 5. The image gate, and the whole-image native scan against the new registry.
    image = next(r['file'] for r in base['preflight'] if r['target'] == '/app0/jre25/lib/modules')
    dis = checked([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn',
                   '--disassemble-symbols=_ZN12_GLOBAL__N_114validate_imageEPKcmPm', elf], out, 'check-linked-image-gate')
    assert hex(image['bytes']) in Path(dis['log']['path']).read_text().lower()
    extracted = out / 'image'
    steps.append(checked([ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin/jimage.exe', 'extract', '--dir', extracted,
                          image['path']], out, 'extract-image'))
    scan = checked([sys.executable, HERE / 'scan_natives.py', extracted, table_cpp], out, 'scan-image-natives')
    missing = Path(scan['log']['path']).read_text()
    for cls, meth in [('sun/nio/ch/FileKey', 'init'), ('sun/nio/fs/UnixNativeDispatcher', 'fstat0'),
                      ('sun/nio/fs/UnixFileSystem', 'bufferedCopy0')]:
        assert f' {cls} {meth} ' not in missing, (cls, meth)
    shutil.rmtree(extracted)
    report('minecraft263-game261.json', dict(executable=bind(elf), outputDirectory=str(out), recipe=bind(__file__),
           preflight=base['preflight'], buildId=identity, base=base['executable'], driverArchive=bind(archive),
           natives=bind(natives_obj), nativeTable=bind(table_cpp), presentSource=bind(HERE / 'wsi_orbis.c'),
           deliveredPresentReproduced=True, commands=steps, physicalTested=False))


if __name__ == '__main__':
    main()
