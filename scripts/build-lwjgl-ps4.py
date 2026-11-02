"""Compile pinned LWJGL core JNI against genuine Orbis and OpenJDK headers.

This creates component archives and a strict ELF shared link check, not a
loadable PRX, complete LWJGL runtime, GLFW backend or working Minecraft port.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.deps/lwjgl3-3.3.1'
SDK = ROOT / '.deps/openorbis-0.5.4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK_SOURCE = ROOT / '.deps/openjdk17-bsd'
BUILD = ROOT / 'build/lwjgl-ps4'
NATIVE = ROOT / 'native/lwjgl'
BUILD.mkdir(parents=True, exist_ok=True)
COMMIT = 'ad602750ad87939276d1889b28a757061e90715b'
TAG_OBJECT = '65b1730a0cfff48110fb2d5ec3d9850442986174'
commands, inputs, local_inputs = [], [], []
env = os.environ.copy()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--host-reference', action='store_true', help='Also execute actual desktop Java/C LWJGL memory and JNI reference')
args = parser.parse_args()

def host_reference():
    host = BUILD / 'host-reference'
    host.mkdir(exist_ok=True)
    jdk = ROOT / '.deps/jdk-17.0.16+8'
    jar = ROOT / '.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl/lwjgl/3.3.1/ae58664f88e18a9bb2c77b063833ca7aaec484cb/lwjgl-3.3.1.jar'
    if hashlib.sha1(jar.read_bytes()).hexdigest() != 'ae58664f88e18a9bb2c77b063833ca7aaec484cb':
        raise ValueError('Official LWJGL 3.3.1 Java jar checksum mismatch')
    host_report = {'schema': 1, 'target': 'windows-x64', 'evidence': 'desktop-reference',
                   'ps4Verified': False, 'sourceVersion': '3.3.1', 'sourceCommit': COMMIT,
                   'javaJarSha256': sha(jar), 'javaJarSha1': 'ae58664f88e18a9bb2c77b063833ca7aaec484cb',
                   'scope': 'Actual LWJGL Java 3.3.1 classes with newly compiled desktop JNI core wrappers',
                   'status': 'building'}
    try:
        for option in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS'):
            env.pop(option, None)
        main = 'modules/lwjgl/core/src/main/c/'
        generated = 'modules/lwjgl/core/src/generated/c/'
        for path in (main + 'windows/WindowsConfig.h', main + 'windows/WindowsLWJGL.h'):
            upstream(path)
        flags = ['-O2', '-g', '-fms-extensions', '-fgnu89-inline', '-DLWJGL_WINDOWS=1',
                 '-include', str(NATIVE / 'HostCompilerCompat.h'),
                 '-I', str(jdk / 'include'), '-I', str(jdk / 'include/win32'),
                 '-I', str(SOURCE / main), '-I', str(SOURCE / main / 'windows')]
        names = [main + name + '.c' for name in ('common_tools', 'org_lwjgl_system_MemoryUtil', 'org_lwjgl_system_ThreadLocalUtil')]
        names += [generated + 'org_lwjgl_system_' + name + '.c' for name in (
            'MemoryAccessJNI', 'JNI', 'jni_JNINativeInterface', 'libc_LibCString', 'libc_LibCStdlib',
            'libc_LibCLocale', 'libc_LibCErrno')]
        names += [generated + 'windows/org_lwjgl_system_windows_WinBase.c']
        host_objects = []
        for name in names:
            source = upstream(name)
            obj = host / (source.stem + '.o')
            run([LLVM / 'clang.exe', *flags, '-c', source, '-o', obj], 'host-compile-' + source.stem)
            host_objects.append(obj)
        library = host / 'lwjgl.dll'
        run([LLVM / 'clang.exe', '-shared', '-static', *host_objects, '-o', library], 'host-link-core')
        classes = host / 'classes'
        classes.mkdir(exist_ok=True)
        probe = NATIVE / 'java/org/lwjgl/system/CoreReferenceProbe.java'
        run([jdk / 'bin/javac.exe', '--release', '17', '-cp', jar, '-d', classes, probe], 'host-compile-java-probe')
        command = [jdk / 'bin/java.exe', '-Xmx128m', '-Xcheck:jni',
                   '-Dorg.lwjgl.system.allocator=system', '-Dorg.lwjgl.librarypath=' + str(host),
                   '-cp', str(classes) + os.pathsep + str(jar), 'org.lwjgl.system.CoreReferenceProbe']
        output = run(command, 'host-execute-java-probe')
        result = json.loads(output.strip().splitlines()[-1])
        if result.get('status') != 'passed' or result.get('completedCases') != 8:
            raise ValueError('Actual desktop JNI reference returned failure')
        host_report.update(status='passed', completedCases=8, nativeResult=result,
                           library=str(library), librarySha256=sha(library), probeSha256=sha(probe))
    except Exception as error:
        host_report.update(status='failed', error=str(error))
    (ROOT / 'artifacts/lwjgl-native-host-reference.json').write_text(json.dumps(host_report, indent=2) + '\n', encoding='utf-8')
    if host_report['status'] != 'passed':
        raise RuntimeError('Desktop LWJGL JNI reference failed: ' + host_report['error'])
    return host_report

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(command, name):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True, env=env)
    (BUILD / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
    commands.append({'name': name, 'command': list(map(str, command)), 'exitCode': result.returncode})
    if result.returncode:
        raise RuntimeError(name + ' failed: ' + result.stderr[-6000:])
    return result.stdout

def upstream(path):
    file = SOURCE / path
    pinned = subprocess.run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE),
                             'show', COMMIT + ':' + path], check=True, capture_output=True).stdout
    if file.read_bytes().replace(b'\r\n', b'\n') != pinned.replace(b'\r\n', b'\n'):
        raise ValueError('Source differs from pinned commit: ' + path)
    inputs.append({'path': path, 'checkoutSha256': sha(file), 'gitBlobSha256': hashlib.sha256(pinned).hexdigest()})
    return file

def elf(path):
    raw = path.read_bytes()
    if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20], 'little') != 62:
        raise ValueError('Expected Orbis ELF64 x86-64: ' + str(path))

report = {'schema': 1, 'target': 'ps4', 'status': 'building', 'sourceVersion': '3.3.1',
          'sourceCommit': COMMIT, 'tagObject': TAG_OBJECT, 'consoleTested': False,
          'jniExecutedOnConsole': False, 'completeLwjglRuntime': False, 'loadablePrxBuilt': False,
          'javaPlatformIntegrated': False, 'glfwAvailable': False, 'openalAvailable': False,
          'nativePlay': False}
try:
    tag = run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', SOURCE,
               'rev-parse', 'refs/tags/3.3.1'], 'source-tag').strip()
    head = run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', SOURCE,
                'rev-parse', 'HEAD'], 'source-head').strip()
    tree = run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', SOURCE,
                'rev-parse', COMMIT + '^{tree}'], 'source-tree').strip()
    if tag != TAG_OBJECT or head != COMMIT:
        raise ValueError('LWJGL source checkout is not the pinned official 3.3.1 release')
    report['sourceTree'] = tree
    license_file = upstream('LICENSE.md')
    (BUILD / 'LWJGL-LICENSE.txt').write_bytes(license_file.read_bytes())
    main = 'modules/lwjgl/core/src/main/c/'
    generated = 'modules/lwjgl/core/src/generated/c/'
    upstream(main + 'common_tools.h')
    # Java platform remains a separate integration gate, but lock its actual
    # detection and loading code so the port cannot silently reuse Linux.
    for name in ('Platform.java', 'Library.java', 'APIUtil.java', 'SharedLibraryUtil.java'):
        upstream('modules/lwjgl/core/src/main/java/org/lwjgl/system/' + name)
    jdk_lock = json.loads((ROOT / 'native/openjdk/source.lock.json').read_text(encoding='utf-8'))
    jni_inputs = []
    for name in ('src/java.base/share/native/include/jni.h', 'src/java.base/unix/native/include/jni_md.h'):
        file = JDK_SOURCE / name
        blob = subprocess.run(['git', '-c', 'safe.directory=' + str(JDK_SOURCE), '-C', str(JDK_SOURCE),
                               'show', jdk_lock['commit'] + ':' + name], check=True, capture_output=True).stdout
        if file.read_bytes().replace(b'\r\n', b'\n') != blob.replace(b'\r\n', b'\n'):
            raise ValueError('JNI header differs from pinned OpenJDK source: ' + name)
        jni_inputs.append({'path': name, 'sha256': sha(file), 'sourceCommit': jdk_lock['commit']})
    report['jniHeaders'] = jni_inputs
    ffi_evidence = json.loads((ROOT / 'build/libffi-ps4/build-evidence.json').read_text(encoding='utf-8'))
    ffi_archive = ROOT / 'build/libffi-ps4/libffi.a'
    if sha(ffi_archive) != ffi_evidence['librarySha256']:
        raise ValueError('libffi archive no longer matches its build evidence')
    report['libffiArchive'] = {'path': str(ffi_archive), 'sha256': sha(ffi_archive)}
    includes = [SOURCE / main, JDK_SOURCE / 'src/java.base/share/native/include',
                JDK_SOURCE / 'src/java.base/unix/native/include', ROOT / 'build/libffi-ps4/include', NATIVE]
    flags = ['--target=x86_64-pc-freebsd12-elf', '-O2', '-g', '-fPIC', '-fno-stack-protector',
             '-D__ORBIS__=1', '-D_GNU_SOURCE=1', '-std=gnu11', '-fgnu89-inline',
             '-ffunction-sections', '-fdata-sections', '-isysroot', str(SDK),
             '-isystem', str(SDK / 'include'), '-include', str(NATIVE / 'OrbisConfig.h')]
    for include in includes:
        flags += ['-I', str(include)]
    names = [main + 'common_tools.c', main + 'org_lwjgl_system_MemoryUtil.c',
             main + 'org_lwjgl_system_ThreadLocalUtil.c', main + 'org_lwjgl_system_Callback.c',
             *[generated + 'org_lwjgl_system_' + name + '.c' for name in (
                 'MemoryAccessJNI', 'JNI', 'jni_JNINativeInterface', 'libc_LibCString',
                 'libc_LibCStdlib', 'libc_LibCStdio', 'libc_LibCLocale', 'libc_LibCErrno',
                 'libffi_LibFFI', 'libffi_FFICIF', 'libffi_FFIClosure')]]
    objects = []
    for name in names:
        src = upstream(name)
        obj = BUILD / (src.stem + '.o')
        extra = ['-include', str(NATIVE / 'ffi_compat.h')] if 'libffi_LibFFI' in name else []
        run([LLVM / 'clang.exe', *flags, *extra, '-c', src, '-o', obj], 'compile-' + src.stem)
        elf(obj)
        objects.append(obj)
    for name in ('abi_check.c', 'orbis_modules.c', 'orbis_jni.c', 'core_probe.c'):
        src = NATIVE / name
        local_inputs.append({'path': str(src.relative_to(ROOT)), 'sha256': sha(src)})
        obj = BUILD / (src.stem + '.o')
        run([LLVM / 'clang.exe', *flags, '-c', src, '-o', obj], 'compile-' + src.stem)
        elf(obj)
        if name not in ('abi_check.c', 'core_probe.c'):
            objects.append(obj)
    library = BUILD / 'liblwjgl_orbis_core.a'
    # Remove old members when source scope changes; do not keep a stale object.
    if library.exists():
        library.unlink()
    run([LLVM / 'llvm-ar.exe', 'rcs', library, *objects], 'archive-core')
    shared = BUILD / 'lwjgl-core-link-check.so'
    run([LLVM / 'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined', '-o', shared,
         '--whole-archive', library, '--no-whole-archive', ffi_archive,
         '-L' + str(SDK / 'lib'), '-lc', '-lkernel', '-lm'], 'strict-shared-link')
    elf(shared)
    defined = run([LLVM / 'llvm-nm.exe', '--defined-only', library], 'core-defined-symbols')
    exports = sorted(set(re.findall(r'\bT\s+(Java_org_lwjgl_\S+|JNI_OnLoad|JNI_OnUnload)\s*$', defined, re.M)))
    imports = run([LLVM / 'llvm-nm.exe', '--dynamic', '--undefined-only', shared], 'shared-imports')
    undefined = sorted(set(re.findall(r'\bU\s+(\S+)\s*$', imports, re.M)))
    report.update(status='compiled_and_strict_linked_components', sourceFiles=len(names),
                  nativeExports=exports, exportCount=len(exports), dynamicImports=undefined,
                  archive=str(library), archiveSha256=sha(library),
                  strictLinkCheck=str(shared), strictLinkSha256=sha(shared),
                  abiCheck='compiled', unsupportedAbiConstants=-1,
                  probeObject=str(BUILD / 'core_probe.o'), probeObjectSha256=sha(BUILD / 'core_probe.o'),
                  probeCases=10, probeExecuted=False,
                  limitations=['Core native code compiled and linked, not loaded by an Orbis JVM',
                               'Java Platform/APIUtil integration for Orbis is still required',
                               'Orbis module adapter not exercised on console',
                               'Callback/closure compilation is not callback execution evidence',
                               'No GLFW, OpenAL, STB or GL context/window integration'])
    lock = {'schema': 1, 'repository': 'https://github.com/LWJGL/lwjgl3.git', 'version': '3.3.1',
            'tagObject': TAG_OBJECT, 'commit': COMMIT, 'tree': tree, 'files': inputs}
    (NATIVE / 'source.lock.json').write_text(json.dumps(lock, indent=2) + '\n', encoding='utf-8')
    if args.host_reference:
        report['desktopReference'] = host_reference()
except Exception as error:
    report.update(status='blocked', error=str(error))
finally:
    report.update(commands=commands, sourceInputs=inputs, localInputs=local_inputs)
    data = json.dumps(report, indent=2) + '\n'
    (BUILD / 'build-evidence.json').write_text(data, encoding='utf-8')
    (ROOT / 'artifacts/lwjgl-native-build.json').write_text(data, encoding='utf-8')
print(json.dumps({k: v for k, v in report.items() if k not in ('commands', 'sourceInputs', 'localInputs', 'nativeExports')}, indent=2))
if report['status'] == 'blocked':
    raise SystemExit(1)
