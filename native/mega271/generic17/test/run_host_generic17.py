"""AliLauncher by AliHashemYT. 2.71: plays old Minecraft versions on this PC with the production classes of generic17/java.

  python run_host_generic17.py 1.20.4 1.18.2 ...      [--round play|sigterm|title] [--mods] [--pool] [--compat] [--keep]

Each version gets a new game below G:/OrbisCraft-Builds/generic17-host, with the folders, files and JVM options of the
console (2048 MiB heap, 64 MiB class space, 192 MiB metaspace, 1.20.1's libraries on the class path). What is not the
console: Windows, the PC's OpenGL driver, the official LWJGL 3.3.1 in place of the Orbis build, no account.
play: title, new world, about 50 s with the pad (a scripted DualShock through GenericPad; with --mods the keyboard,
because a controller mod has the pad), inventory, save and quit to title, Quit Game. sigterm: the world is open when
the console asks the game to close. Pictures are in <game>/shots and must be looked at: exit code 0 alone is no proof."""
import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_generic17 as package  # noqa: E402
from common import JDK, ROOT  # noqa: E402

CACHE = Path('G:/OrbisCraft-Builds/version-cache')
WORK = Path('G:/OrbisCraft-Builds/generic17-host')
RUNTIME = Path('G:/OrbisCraft-Builds/alilauncher-mega269-package/run-20261215T203041638867Z/extracted/uroot/runtime')
LAUNCH = Path('G:/OrbisCraft-Builds/alilauncher-frontend269/run-20261215T202504986866Z/ps4-real-minecraft-launch.jar')
JMODS = Path('D:/PS4-Java-Builds/java-minecraft-world-image-v3/run-20261021T100349518405Z/jmods')
LWJGL = Path('D:/Modded Minecraft/Install/libraries/org/lwjgl')
JAVA25 = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin/java.exe'
ENV = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH')}
MODULES = 'jdk.unsupported,java.management,java.logging,java.xml,java.desktop,jdk.zipfs,jdk.crypto.ec,java.sql,java.naming,jdk.naming.dns,java.compiler,java.net.http,java.scripting'
# What the console's bootstrap gives a generic17 game (c2/build_c2.py), without what exists only there.
FLAGS = ('-Xmx2048m -Xms512m -Xss2m -XX:MaxRAM=2048m -XX:ReservedCodeCacheSize=64m -XX:InitialCodeCacheSize=4m -XX:-SegmentedCodeCache '
         '-XX:+UseParallelGC -XX:ParallelGCThreads=4 -XX:-TieredCompilation -XX:CICompilerCount=2 -XX:CompileThreshold=1000 -Xshare:off '
         '-XX:CompressedClassSpaceSize=64m -XX:MaxMetaspaceSize=192m -XX:ActiveProcessorCount=6 -XX:UseAVX=0 -XX:-UsePerfData '
         '-Djava.awt.headless=true -Dps4java.generic17=true -Dps4java.width=1280 -Dps4java.height=720 '
         '-Dio.netty.noUnsafe=true -Dio.netty.noPreferDirect=true -Dorg.lwjgl.system.allocator=system -Dorg.lwjgl.opengl.explicitInit=true '
         '--add-opens=java.base/java.util.zip=ALL-UNNAMED').split()


def java(tool, *args, jdk=JDK):
    r = subprocess.run([str(jdk / (tool + '.exe')), *map(str, args)], capture_output=True, text=True, env=ENV)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def lwjgl():
    return [p for m in ('lwjgl', 'lwjgl-glfw', 'lwjgl-opengl', 'lwjgl-openal', 'lwjgl-stb')
            for p in (LWJGL / m / '3.3.1' / f'{m}-3.3.1.jar', LWJGL / m / '3.3.1' / f'{m}-3.3.1-natives-windows.jar')]


def build(folder):
    """The production classes with the options of the launch jar, then the PC parts."""
    main, host = folder / 'classes', folder / 'host'
    for p in (main, host):
        shutil.rmtree(p, ignore_errors=True)
        p.mkdir(parents=True)
    orbis = [RUNTIME / 'lwjgl-orbis-core-3.3.1.jar', RUNTIME / 'lwjgl-orbis-glfw-3.3.1.jar']
    java('javac', '--system', 'none', '--module-path', JMODS, '--add-modules', 'ALL-MODULE-PATH', '-XDstringConcat=inline', '-proc:none', '-encoding', 'UTF-8',
         '-cp', ';'.join(map(str, [LAUNCH, *orbis])), '-d', main, *sorted((HERE.parent / 'java').rglob('*.java')))
    java('java', HERE / 'host/PatchHostGlfw.java', LWJGL / 'lwjgl-glfw/3.3.1/lwjgl-glfw-3.3.1.jar', host, jdk=JAVA25.parent)
    java('javac', '-proc:none', '-encoding', 'UTF-8', '-cp', ';'.join(map(str, [main, LAUNCH, *lwjgl()])), '-d', host, *sorted((HERE / 'host/org').rglob('*.java')))
    return main, host


def junction(link, target):
    if not link.exists():
        link.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], check=True, capture_output=True)


def shared(root, v):
    """As the launcher's install job leaves it."""
    junction(root / 'shared/libraries', CACHE / 'libraries')
    junction(root / 'shared/assets', CACHE / 'assets')
    d = root / 'shared/generic17' / v
    d.mkdir(parents=True, exist_ok=True)
    for a, b in ((f'{v}.jar', 'client.jar'), (f'{v}.json', 'version.json')):
        if not (d / b).exists():
            os.link(CACHE / 'versions' / v / a, d / b)
    (d / 'ready.ini').write_text(f'schema=1\nversion={v}\n', newline='\n')


def row(v, loader):
    raw = (CACHE / 'versions' / v / f'{v}.json').read_bytes()
    import hashlib
    return f"{v} {'stable' if int(v.split('.')[1]) >= 17 else 'experimental'} {hashlib.sha1(raw).hexdigest()} {json.loads(raw)['assetIndex']['id']} {loader}"


class Memory(ctypes.Structure):
    _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('peak', 'now', 'a', 'b', 'c', 'd', 'commit', 'peakCommit', 'private')]


def process_memory(p):
    m = Memory()
    m.cb = ctypes.sizeof(m)
    return m.peak >> 20 if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)), ctypes.byref(m), m.cb) else 0


def play(v, args, classes):
    tag = v.replace('.', '-') + ('-mods' if args.mods else '') + ('-sigterm' if args.round == 'sigterm' else '')
    home = WORK / ('run-' + tag)
    if home.exists() and not args.keep:
        for link in ('root/shared/libraries', 'root/shared/assets'):
            if (home / link).exists():
                os.rmdir(home / link)  # a junction: only the link goes
        shutil.rmtree(home)
    root, packaged, shots = home / 'root', home / 'packaged', home / 'shots'
    shots.mkdir(parents=True, exist_ok=True)
    shared(root, v)
    loader = 'fabric' if args.mods or args.fabric else 'vanilla'
    if not packaged.exists():
        packaged.mkdir()
        (packaged / 'versions.ini').write_text('# PC test\n' + row(v, loader) + '\n', newline='\n')
        (packaged / 'log4j2.xml').write_text(package.LOG, newline='\n')
        if loader == 'fabric':
            package.fabric(packaged / 'fabric', [v])
    ident = 'i-host-' + v.replace('.', '-')
    instance = root / 'instances' / ident
    game = instance / 'game'
    game.mkdir(parents=True, exist_ok=True)
    (root / 'selected.ini').write_text(f'schema=1\nid={ident}\n', newline='\n')
    (instance / 'instance.ini').write_text(f'schema=1\nid={ident}\nname=Host {v}\nminecraft={v}\nloader=vanilla\nheapMiB=2048\n', newline='\n')
    (instance / 'port17-instance.ini').write_text(f'schema=1\nminecraft={v}\nnativeJava=17\nfreshProfile=true\n', newline='\n')
    if args.mods:
        import mods_for
        names = mods_for.install(v, instance)
        print(v, 'mods:', ', '.join(names), flush=True)
    main, host = classes
    asm = sorted((RUNTIME / 'fabric').glob('asm*.jar'))
    cp = [host, main, LAUNCH, *lwjgl(), *asm, *sorted((RUNTIME / 'minecraft-libs').glob('*.jar'))]
    parts = [int(x) for x in v.split('.')] + [0]
    command = [JDK / 'java.exe', *FLAGS, '--limit-modules=' + MODULES, f'-Dhost.minor={parts[1]}', f'-Dhost.patch={parts[2]}', f'-Dhost.shots={shots}',
               *[f'-Dminecraft.api.{k}.host=http://127.0.0.1:9' for k in ('auth', 'account', 'session', 'services', 'profiles')]]
    if args.pool:
        command += ['--patch-module=java.base=' + str(RUNTIME / 'ps4-zipfile-pool-classes'), '--patch-module=jdk.zipfs=' + str(RUNTIME / 'ps4-zipfs-pool-classes'), '-Dps4java.zipfile.pool.enabled=true']
    command += [f'-D{x}' for x in args.define]
    log = home / 'game.log'
    command += ['-cp', ';'.join(map(str, cp)), 'org.ps4java.generic.HostMain', root, packaged, args.round, log]
    begin = time.time()
    with open(home / 'process.log', 'w') as f:
        p = subprocess.Popen(list(map(str, command)), stdout=f, stderr=subprocess.STDOUT, env=dict(ENV, ALSOFT_DRIVERS='null'), cwd=game)
        (home / 'pid.txt').write_text(str(p.pid))
        peak = 0
        while p.poll() is None and time.time() - begin < args.limit:
            peak = max(peak, process_memory(p))
            time.sleep(1)
        if p.poll() is None:
            p.kill()
            print(v, 'KILLED after', args.limit, 's', flush=True)
        code = p.wait()
    text = log.read_text(encoding='utf8', errors='replace') if log.exists() else ''
    leave = re.search(r'the game leaves with code (-?\d+), pictures (\d+)(.*)', text)
    pools = {a.strip(): int(b) for a, b in re.findall(r', ([A-Za-z ]+) \d+/(\d+) MiB', leave.group(3))} if leave else {}
    worlds = [d for d in (game / 'saves').iterdir()] if (game / 'saves').exists() else []
    regions = sum(1 for d in worlds for _ in d.rglob('*.mca'))
    mark = lambda n: next((int(m) for m in re.findall(r'GENERIC17 (\d+) ms: ' + n, text)), None)  # noqa: E731
    result = dict(version=v, round=args.round, mods=args.mods, exit=code, leaves=leave and leave.group(1), seconds=round(time.time() - begin), peaks=pools, processPeakMiB=peak,
                  firstPictureMs=mark('pictures are shown'), worlds=len(worlds), levelDat=any((d / 'level.dat').exists() for d in worlds), regionFiles=regions,
                  hostFailed=re.findall(r'HOST FAILED .*', text), phases=re.findall(r'HOST checkpoint (\d)', text), screen=re.findall(r'ms: (screen .*|pictures go on.*)', text),
                  jndi=text.count('JndiLookup'), tokenInLog='host-test-token' in text)
    (home / 'result.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result), flush=True)
    return result


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('versions', nargs='+')
    a.add_argument('--round', default='play', choices=('play', 'sigterm', 'title'))
    a.add_argument('--mods', action='store_true')
    a.add_argument('--fabric', action='store_true')
    a.add_argument('--pool', action='store_true')
    a.add_argument('--keep', action='store_true')
    a.add_argument('--lane', default='a')
    a.add_argument('--limit', type=int, default=600)
    a.add_argument('--define', action='append', default=[])
    args = a.parse_args()
    classes = build(WORK / ('classes-' + args.lane))
    bad = [r['version'] for r in [play(v, args, classes) for v in args.versions] if r['exit'] or r['hostFailed']]
    sys.exit(1 if bad else 0)
