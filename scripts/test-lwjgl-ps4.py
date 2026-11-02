"""Run the genuine Orbis LWJGL core wrappers in an isolated hidden emulator.

No foundation/graphics checks are excluded, no desktop native replaces target
objects, and this result is never treated as hardware or VM execution evidence.
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT / '.deps/openorbis-0.5.4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
BUILD = ROOT / 'build/lwjgl-ps4'
run_dir = BUILD / ('emulator-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
package = run_dir / 'target/package'
user = run_dir / 'user'
package.mkdir(parents=True)
user.mkdir()
commands = []
env = os.environ.copy()
env['OO_PS4_TOOLCHAIN'] = str(SDK)
env['SHADPS4_ENABLE_IPC'] = 'true'
report = {'schema': 1, 'evidence': 'emulator-only', 'target': 'Orbis x86-64',
          'emulator': 'shadPS4 0.19.0', 'sourceVersion': '3.3.1', 'runDirectory': str(run_dir),
          'jniVmTested': False, 'callbacksTested': False, 'consoleTested': False,
          'nativePlay': False, 'status': 'building'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(command, name):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True, env=env, timeout=90)
    (run_dir / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
    commands.append({'name': name, 'command': list(map(str, command)), 'exitCode': result.returncode})
    if result.returncode:
        raise RuntimeError(name + ' failed: ' + result.stderr[-4000:])

try:
    evidence = json.loads((BUILD / 'build-evidence.json').read_text(encoding='utf-8'))
    if evidence['status'] != 'compiled_and_strict_linked_components':
        raise ValueError('LWJGL target build is not complete')
    for path_key, hash_key in (('archive', 'archiveSha256'), ('probeObject', 'probeObjectSha256')):
        if sha(Path(evidence[path_key])) != evidence[hash_key]:
            raise ValueError('Stale LWJGL target object/archive hash: ' + path_key)
    ffi_archive = ROOT / 'build/libffi-ps4/libffi.a'
    if sha(ffi_archive) != evidence['libffiArchive']['sha256']:
        raise ValueError('Stale libffi archive hash')
    report.update(sourceCommit=evidence['sourceCommit'], archiveSha256=evidence['archiveSha256'],
                  probeObjectSha256=evidence['probeObjectSha256'], libffiSha256=sha(ffi_archive))
    emulator_archive = ROOT / '.deps/downloads/shadps4-win64-sdl-0.19.0.zip'
    if sha(emulator_archive) != 'b9600602a809b7cb4aaf29cbeb0917d32caecf27bc5a9232df76200fbf80c017':
        raise ValueError('Pinned shadPS4 archive hash mismatch')
    for number in (1000, 1001, 1002, 1003):
        for name in ('savedata', 'trophy', 'inputs'):
            (user / f'home/{number}/{name}').mkdir(parents=True)
    (user / 'config.json').write_text(json.dumps({
        'Log': {'type': 'msvc', 'filter': '*:Info', 'sync': True, 'flush_level': 'info', 'skip_duplicate': True},
        'General': {'discord_rpc_enabled': False, 'enable_upnp': False, 'shad_net_enabled': False}
    }), encoding='utf-8')
    for file in ('libc.prx', 'libSceFios2.prx'):
        target = package / 'sce_module' / file
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(SDK / 'samples/graphics/sce_module' / file, target)
    # Use the existing application's public title metadata only. The eboot and
    # all native code are built below into this independent private test folder.
    target = package / 'sce_sys/param.sfo'
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / 'build/ps4-mesa/package/sce_sys/param.sfo', target)
    object = run_dir / 'emulator_main.o'
    run([LLVM / 'clang++.exe', '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g',
         '-D__ORBIS__=1', '-D_GNU_SOURCE=1', '-fPIC', '-fno-stack-protector',
         '-isysroot', SDK, '-isystem', SDK / 'include', '-c',
         ROOT / 'native/lwjgl/emulator_main.cpp', '-o', object], 'compile-main')
    linker_script = run_dir / 'lwjgl-link.x'
    run(['python', ROOT / 'scripts/prepare-mesa-link.py', '--sdk-script', SDK / 'link.x',
         '--output', linker_script], 'prepare-link-script')
    elf = run_dir / 'lwjgl-probe.elf'
    run([LLVM / 'ld.lld.exe', '-m', 'elf_x86_64', '-pie', '--gc-sections', '--no-undefined',
         '--script', linker_script, '--script', ROOT / 'native/ps4/crt-arrays.ld', '-o', elf,
         SDK / 'lib/crt1.o', object, BUILD / 'core_probe.o', BUILD / 'liblwjgl_orbis_core.a',
         ffi_archive, '-L' + str(SDK / 'lib'), '-lc', '-lkernel', '-lm',
         '-lSceSysmodule', '-lSceSystemService'], 'link-target')
    authinfo = (ROOT / 'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip()
    if len(authinfo) != 272 or any(c not in '0123456789abcdefABCDEF' for c in authinfo):
        raise ValueError('Invalid checked application AUTHINFO')
    eboot = package / 'eboot.bin'
    run([SDK / 'bin/windows/create-fself.exe', '-in', elf, '-out', run_dir / 'lwjgl-probe.oelf',
         '--eboot', eboot, '--paid', '0x3800000000000011', '--authinfo', authinfo], 'create-self')
    report.update(targetSha256=sha(eboot), elfSha256=sha(elf))
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    command = [str(ROOT / '.deps/shadps4-0.19.0/shadPS4.exe'), '-g', str(eboot), '--fullscreen', 'false']
    stdout = open(run_dir / 'stdout.log', 'w', encoding='utf-8')
    stderr = open(run_dir / 'stderr.log', 'w', encoding='utf-8')
    process = subprocess.Popen(command, cwd=run_dir, env=env, stdin=subprocess.PIPE,
                               stdout=stdout, stderr=stderr, text=True, startupinfo=startup,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    process.stdin.write('RUN\nSTART\n')
    process.stdin.flush()
    natural_exit = True
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        natural_exit = False
        process.stdin.write('STOP\n')
        process.stdin.flush()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    stdout.close(); stderr.close()
    report.update(naturalExit=natural_exit, emulatorExitCode=process.returncode)
    result_path = user / 'data/ps4java-lwjgl/core-result.json'
    if not result_path.is_file():
        raise ValueError('Actual target did not write its result')
    result = json.loads(result_path.read_text(encoding='utf-8'))
    report['nativeResult'] = result
    expected = {'schema': 1, 'evidence': 'emulator-only', 'sourceVersion': '3.3.1', 'code': 0,
                'completedCases': 10, 'pointerBytes': 8, 'jniVmTested': False,
                'callbacksTested': False, 'consoleTested': False, 'nativePlay': False}
    if any(result.get(key) != value for key, value in expected.items()):
        raise ValueError('Actual target native case result failed')
    if not natural_exit or process.returncode != 0:
        raise ValueError('Emulator did not close successfully through shell exit')
    log = (user / 'data/ps4java-lwjgl/core.log').read_text(encoding='utf-8')
    if 'shell-exit-request' not in log or 'shell-exit-returned' in log:
        raise ValueError('Unexpected shell exit behavior')
    report['status'] = 'passed'
except Exception as error:
    report.update(status='failed', error=str(error))
finally:
    report['commands'] = commands
    data = json.dumps(report, indent=2) + '\n'
    (run_dir / 'run-report.json').write_text(data, encoding='utf-8')
    (ROOT / 'artifacts/lwjgl-native-emulator.json').write_text(data, encoding='utf-8')
print(json.dumps({k: v for k, v in report.items() if k != 'commands'}, indent=2))
if report['status'] != 'passed':
    raise SystemExit(1)
