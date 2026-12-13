"""AliLauncher by AliHashemYT. 2.62: Minecraft 26.3 can lock worlds, open Multiplayer, and the pointer is smooth.

From the 2.61 PS4 run (j25-2876880369) and a prediction pass over the 26.3 client and the Java 25 image
(details at the top of java25_net_262.c):
- java25_net_262.c: file locks with the FreeBSD flock ABI (world creation failed with EINVAL), datagram and
  multicast natives (Multiplayer / LAN), IP-level socket option numbers translated from Linux to FreeBSD,
  file-store natives (getUsableSpace, used when a world loads), file times, links, mapped buffers.
- native/network-interface-v1/network_interface.cpp, the console NetworkInterface used by the Java 17 runtime
  since 1.71: Java 25 keeps the same fields, and multicast joins touch NetworkInterface.
- The 2.46 channel archive's own lock0/release0/setIntOption0/getIntOption0 (compiled against the SDK's Linux
  definitions) are renamed out of the way in a copy of the archive, so the registry binds the ones above.
- SDL input: gamepad_policy.h/gamepad_append.cpp move the pointer and camera over the real frame time, with a
  short low-pass (the old per-poll timing alternated 16/24 ms per frame).
The build fails if the image scan still reports any of the natives added here missing.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap = helpers['receipt'], helpers['swap']

OVERRIDDEN = ['Java_sun_nio_ch_UnixFileDispatcherImpl_lock0', 'Java_sun_nio_ch_UnixFileDispatcherImpl_release0',
              'Java_sun_nio_ch_Net_setIntOption0', 'Java_sun_nio_ch_Net_getIntOption0']
NET_NATIVES = (['Java_sun_nio_ch_Net_' + n for n in ('joinOrDrop4', 'blockOrUnblock4', 'setInterface4', 'getInterface4',
                                                     'joinOrDrop6', 'blockOrUnblock6', 'setInterface6', 'getInterface6')] +
               ['Java_sun_nio_ch_DatagramChannelImpl_' + n for n in ('disconnect0', 'receive0', 'send0')] +
               ['Java_sun_nio_ch_DatagramDispatcher_' + n for n in ('read0', 'readv0', 'write0', 'writev0', 'dup0')] +
               ['Java_sun_nio_fs_UnixNativeDispatcher_' + n for n in ('statvfs0', 'futimens0', 'utimensat0', 'link0',
                                                                      'symlink0', 'readlink0')] +
               ['Java_sun_nio_fs_BsdNativeDispatcher_' + n for n in ('initIDs', 'getfsstat', 'fsstatEntry', 'endfsstat')] +
               ['Java_java_nio_MappedMemoryUtils_' + n for n in ('registerNatives', 'isLoaded0', 'load0', 'unload0', 'force0')])
IF_NATIVES = ['Java_java_net_NetworkInterface_' + n for n in ('init', 'getAll', 'getByName0', 'getByIndex0',
              'getByInetAddress0', 'boundInetAddress0', 'isUp0', 'isLoopback0', 'isP2P0', 'supportsMulticast0',
              'getMacAddr0', 'getMTU0')]
NEW_NATIVES = NET_NATIVES + IF_NATIVES


def checked(cmd, out, label, cwd=None):
    row = run(cmd, out, label, cwd=cwd)
    assert not row['exitCode'], row['log']['path']
    return row


def defined(out, label, path):
    log = checked([LLVM / 'llvm-nm.exe', '--defined-only', path], out, label)['log']['path']
    return Path(log).read_text()


def main():
    out = output('minecraft263-game262')
    print(out, flush=True)
    steps = []
    base = receipt('minecraft263-game261.json')
    assert bind(base['executable']['path']) == base['executable']
    base_out = Path(base['outputDirectory'])
    by_label = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    link = list(by_label['link-game263'])

    # 1. The natives (C) and NetworkInterface (C++), with the 2.61 native compile command.
    ccmd = list(by_label['compile-java25-natives-261'])
    net_obj = out / 'java25_net_262.o'
    c = list(ccmd)
    c[c.index('-c') + 1] = str(HERE / 'java25_net_262.c')
    c[c.index('-o') + 1] = str(net_obj)
    steps.append(checked(c, out, 'compile-java25-net-262'))
    if_src = HERE.parent / 'network-interface-v1/network_interface.cpp'
    if_obj = out / 'network_interface.o'
    c = [a for a in ccmd if a not in ('-std=gnu11', '-Werror=implicit-function-declaration')]
    c[0] = str(Path(c[0]).with_name('clang++.exe'))
    c[1:1] = ['-std=c++17', '-fno-exceptions', '-fno-rtti']
    c[c.index('-c') + 1] = str(if_src)
    c[c.index('-o') + 1] = str(if_obj)
    steps.append(checked(c, out, 'compile-network-interface-262'))
    nm = defined(out, 'natives-symbols', net_obj) + defined(out, 'interface-symbols', if_obj)
    for name in NEW_NATIVES + OVERRIDDEN:
        assert re.search(r'\bT ' + name + r'$', nm, re.M), name
    link.insert(link.index(next(a for a in link if a.endswith('builtin-table.o'))), str(net_obj))
    link.insert(link.index(str(net_obj)) + 1, str(if_obj))

    # 2. The 2.46 channel archive without its SDK-ABI lock/option functions.
    channels_in = next(a for a in link if a.endswith('libjava25-channels-network246.a'))
    channels = out / 'libjava25-channels-network262.a'
    redefine = []
    for name in OVERRIDDEN:
        redefine += ['--redefine-sym', f'{name}=ali262_sdk_abi_{name[5:]}']
    steps.append(checked([LLVM / 'llvm-objcopy.exe', *redefine, channels_in, channels], out, 'rename-sdk-abi-natives'))
    before, after = defined(out, 'channels-before', channels_in), defined(out, 'channels-after', channels)
    for name in OVERRIDDEN:
        assert re.search(r'\bT ' + name + r'$', before, re.M) and not re.search(r'\bT ' + name + r'$', after, re.M)
        assert re.search(r'\bT ali262_sdk_abi_' + name[5:] + r'$', after, re.M), name
    swap(link, channels_in, channels)

    # 3. SDL input with frame-timed pointer/camera motion.
    inp = receipt('minecraft263-input-v1.json')
    assert bind(inp['source']['path']) == inp['source'] and bind(inp['archive']['path']) == inp['archive']
    assert inp['archive']['path'] in link
    text = Path(inp['source']['path']).read_text(encoding='utf8')
    cut = '#undef AliSDL_PumpInput\n#undef AliSDL_CloseInput\n'
    assert text.count(cut) == 1
    old_append = (HERE.parent / 'minecraft-263/game/gamepad_append.cpp').read_text(encoding='utf8')
    assert text.endswith(cut + old_append)
    source = text[:text.index(cut) + len(cut)] + (HERE / 'gamepad_append.cpp').read_text(encoding='utf8')
    sdl_src = out / 'SDL_orbisinput.cpp'
    sdl_src.write_text(source, encoding='utf8')
    icmd = list(next(c['command'] for c in inp['commands'] if 'compile-native-Vanilla-DS4-bindings' in c['log']['path']))
    icmd[1:1] = ['-I', str(HERE)]  # ahead of minecraft-263/game: the 2.62 gamepad_policy.h
    icmd[icmd.index('-c') + 1] = str(sdl_src)
    sdl_obj = out / 'SDL_orbisinput.cpp.o'
    icmd[icmd.index('-o') + 1] = str(sdl_obj)
    steps.append(checked(icmd, out, 'compile-frame-timed-input'))
    sdl_archive = out / 'libsdl3-game263.a'
    shutil.copyfile(inp['archive']['path'], sdl_archive)
    sdl_archive.chmod(0o666)
    steps.append(checked([LLVM / 'llvm-ar.exe', 'r', sdl_archive, sdl_obj], out, 'replace-input-member'))
    members = subprocess.check_output([LLVM / 'llvm-ar.exe', 't', inp['archive']['path']], text=True).splitlines()
    assert members == subprocess.check_output([LLVM / 'llvm-ar.exe', 't', sdl_archive], text=True).splitlines()
    swap(link, inp['archive']['path'], sdl_archive)

    # 4. The sorted registry with the new names.
    old_table_obj = next(a for a in link if a.endswith('builtin-table.o'))
    old_table = Path(old_table_obj).with_suffix('.cpp')
    text = old_table.read_text(encoding='utf8')
    decls = re.findall(r'extern "C" void f\d+\(\) __asm__\("([^"]+)"\);', text)
    rows = re.findall(r'\{"([^"]+)",&f(\d+)\}', text)
    assert len(decls) == len(rows) and [n for n, _ in rows] == sorted((n for n, _ in rows), key=lambda s: s.encode())
    jni = [n for n, _ in rows]
    for name in OVERRIDDEN:
        assert name in jni, name
    for name in NEW_NATIVES:
        assert name not in jni, name
    head = text[:text.index('extern "C" void f0()')]
    tail = text[text.rindex('};'):]
    names = sorted(set(jni) | set(NEW_NATIVES), key=lambda s: s.encode())
    body = ''.join(f'extern "C" void f{i}() __asm__("{n}");\n' for i, n in enumerate(names))
    table_start = text.index('{"', text.index(decls[-1]))
    middle = text[text.index('\n', text.index(decls[-1])) + 1:table_start]
    entries = ''.join(f'{{"{n}",&f{i}}},\n' for i, n in enumerate(names))
    table_cpp = out / 'builtin-table.cpp'
    table_cpp.write_text(head + body + middle + entries + tail, encoding='utf8')
    tcmd = list(by_label['compile-sorted-jni-table-261'])
    swap(tcmd, tcmd[tcmd.index('-c') + 1], table_cpp)
    swap(tcmd, tcmd[tcmd.index('-o') + 1], out / 'builtin-table.o')
    steps.append(checked(tcmd, out, 'compile-sorted-jni-table-262'))
    swap(link, old_table_obj, out / 'builtin-table.o')

    # 5. Identity units.
    identity = 'alilauncher-minecraft263-v262-' + hashlib.sha256(
        net_obj.read_bytes() + if_obj.read_bytes() + sdl_obj.read_bytes()).hexdigest()[:16]
    for name in ('early.h', 'java25_identity.h', 'sdl_probe_identity.h'):
        t_ = (base_out / name).read_text(encoding='utf8')
        assert (base['buildId'] in t_) == (name != 'early.h'), name
        (out / name).write_text(t_.replace(base['buildId'], identity), encoding='utf8')
    for label in ('compile-game-main', 'compile-game-graphics'):
        cmd = [a.replace(str(base_out), str(out)) for a in by_label[label]]
        src = Path(by_label[label][by_label[label].index('-c') + 1])
        shutil.copyfile(src, out / src.name)
        steps.append(checked(cmd, out, label))
        swap(link, by_label[label][by_label[label].index('-o') + 1], cmd[cmd.index('-o') + 1])

    elf = out / 'game263.elf'
    swap(link, base['executable']['path'], elf)
    steps.append(checked(link, out, 'link-game263'))
    data = elf.read_bytes()
    assert identity.encode() in data and base['buildId'].encode() not in data
    syms = defined(out, 'final-symbols', elf)
    for name in NEW_NATIVES + OVERRIDDEN + ['ali263_cursor_query']:
        assert len(re.findall(r'\b[Tt] ' + name + r'$', syms, re.M)) == 1, name
    assert 'wsi_orbis_draw_cursor' in syms  # static, inlined into the present path (as in 2.61)

    # 6. The image gate, and the whole-image native scan against the new registry.
    image = next(r['file'] for r in base['preflight'] if r['target'] == '/app0/jre25/lib/modules')
    dis = checked([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn',
                   '--disassemble-symbols=_ZN12_GLOBAL__N_114validate_imageEPKcmPm', elf], out, 'check-linked-image-gate')
    assert hex(image['bytes']) in Path(dis['log']['path']).read_text().lower()
    extracted = out / 'image'
    steps.append(checked([ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin/jimage.exe', 'extract', '--dir', extracted,
                          image['path']], out, 'extract-image'))
    scan = checked([sys.executable, HERE.parent / 'mega261/scan_natives.py', extracted, table_cpp], out,
                   'scan-image-natives')
    missing = Path(scan['log']['path']).read_text()
    for name in NEW_NATIVES:
        cls, meth = name[5:].rsplit('_', 1) if '_1' not in name else (None, None)
        if cls:
            assert f' {cls.replace("_", "/")} {meth} ' not in missing, name
    shutil.rmtree(extracted)
    report('minecraft263-game262.json', dict(executable=bind(elf), outputDirectory=str(out), recipe=bind(__file__),
           preflight=base['preflight'], buildId=identity, base=base['executable'], natives=bind(net_obj),
           networkInterface=bind(if_obj), channels=bind(channels), input=bind(sdl_archive), inputSource=bind(sdl_src),
           nativeTable=bind(table_cpp), commands=steps, physicalTested=False))


if __name__ == '__main__':
    main()
