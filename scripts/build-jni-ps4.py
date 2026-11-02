"""Cross-compile real OpenJDK ZIP JNI wrappers; no VM or mock JNI execution."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.deps/openjdk17-bsd'
LOCK = json.loads((ROOT / 'native/openjdk/source.lock.json').read_text(encoding='utf-8'))
SDK = ROOT / '.deps/openorbis-0.5.4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK = ROOT / '.deps/jdk-17.0.16+8'
BUILD = ROOT / 'build/jni-ps4'
BUILD.mkdir(parents=True, exist_ok=True)
env = os.environ.copy()
for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS'):
    env.pop(name, None)
commands = []
inputs = []

def run(command, name):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True, env=env)
    (BUILD / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
    commands.append({'name': name, 'command': list(map(str, command)), 'exitCode': result.returncode})
    if result.returncode:
        raise RuntimeError(name + ' failed: ' + result.stderr[-3000:])
    return result.stdout

def upstream(path):
    file = SOURCE / path
    pinned = subprocess.run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE),
                             'show', LOCK['commit'] + ':' + path], check=True, capture_output=True).stdout
    data = file.read_bytes()
    # Git may check text out with CRLF on Windows; no other modification is accepted.
    if data.replace(b'\r\n', b'\n') != pinned.replace(b'\r\n', b'\n'):
        raise ValueError('Upstream file differs from pinned commit: ' + path)
    inputs.append({'path': path, 'checkoutSha256': hashlib.sha256(data).hexdigest(),
                   'gitBlobSha256': hashlib.sha256(pinned).hexdigest()})
    return file

def elf(path):
    data = path.read_bytes()
    if data[:6] != b'\x7fELF\x02\x01' or int.from_bytes(data[18:20], 'little') != 62:
        raise ValueError('Expected target ELF64 x86-64: ' + str(path))

report = {'schema': 1, 'target': 'ps4', 'status': 'building', 'sourceCommit': LOCK['commit'],
          'consoleTested': False, 'jniExecuted': False, 'completeLibzip': False,
          'jvmAvailable': False, 'scope': 'Four actual java.util.zip JNI wrappers and target JNI probe objects only'}
try:
    staged = BUILD / 'java/java/util/zip'
    staged.mkdir(parents=True, exist_ok=True)
    generated = BUILD / 'generated'
    generated.mkdir(exist_ok=True)
    version = upstream('make/conf/version-numbers.conf').read_text(encoding='utf-8')
    major = re.search(r'^DEFAULT_VERSION_CLASSFILE_MAJOR=(\d+)', version, re.M).group(1)
    minor = re.search(r'^DEFAULT_VERSION_CLASSFILE_MINOR=(\d+)', version, re.M).group(1)
    constants = upstream('src/java.base/share/native/include/classfile_constants.h.template')
    (generated / 'classfile_constants.h').write_text(
        constants.read_text(encoding='utf-8').replace('@@VERSION_CLASSFILE_MAJOR@@', major)
        .replace('@@VERSION_CLASSFILE_MINOR@@', minor), encoding='utf-8')
    classes = BUILD / 'classes'
    classes.mkdir(exist_ok=True)
    names = ('Deflater', 'Inflater', 'CRC32', 'Adler32')
    java = []
    for name in names:
        original = upstream('src/java.base/share/classes/java/util/zip/' + name + '.java')
        target = staged / (name + '.java')
        shutil.copyfile(original, target)
        java.append(target)
    run([JDK / 'bin/javac.exe', '-implicit:none', '-h', generated, '-d', classes,
         '--patch-module', 'java.base=' + str(BUILD / 'java'), *java], 'generate-jni-headers')
    includes = [SOURCE / 'src/java.base/share/native/include', SOURCE / 'src/java.base/unix/native/include',
                SOURCE / 'src/java.base/share/native/libjava', SOURCE / 'src/java.base/unix/native/libjava',
                SOURCE / 'src/hotspot/share/include', SOURCE / 'src/hotspot/os/posix/include',
                generated, ROOT / 'build/zlib-ps4/include']
    for path in ('src/java.base/share/native/include/jni.h', 'src/java.base/unix/native/include/jni_md.h',
                 'src/java.base/share/native/libjava/jni_util.h', 'src/java.base/share/native/libjava/jlong.h',
                 'src/java.base/unix/native/libjava/jlong_md.h', 'src/hotspot/share/include/jvm.h',
                 'src/hotspot/os/posix/include/jvm_md.h'):
        upstream(path)
    flags = ['--target=x86_64-pc-freebsd12-elf', '-O2', '-g', '-fPIC', '-fno-stack-protector',
             '-D__ORBIS__=1', '-isysroot', str(SDK), '-isystem', str(SDK / 'include')]
    for include in includes:
        flags += ['-I', str(include)]
    objects = []
    for name in names:
        src = upstream('src/java.base/share/native/libzip/' + name + '.c')
        obj = BUILD / (name + '.o')
        run([LLVM / 'clang.exe', *flags, '-std=c11', '-c', src, '-o', obj], 'compile-' + name)
        elf(obj)
        objects.append(obj)
    run([LLVM / 'clang.exe', *flags, '-std=c11', '-c', ROOT / 'native/jni/abi_check.c',
         '-o', BUILD / 'abi_check.o'], 'compile-abi-check')
    elf(BUILD / 'abi_check.o')
    run([LLVM / 'clang++.exe', *flags, '-std=c++17', '-nostdinc++', '-isystem', SDK / 'include/c++/v1',
         '-c', ROOT / 'probes/java/native_probe.cpp', '-o', BUILD / 'native_probe.o'], 'compile-native-probe')
    elf(BUILD / 'native_probe.o')
    run([LLVM / 'clang.exe', *flags, '-std=c11', '-D_GNU_SOURCE=1', '-c', ROOT / 'native/jni/jvm_runner.c',
         '-o', BUILD / 'jvm_runner.o'], 'compile-jvm-runner')
    elf(BUILD / 'jvm_runner.o')
    run([LLVM / 'clang++.exe', *flags, '-std=c++17', '-nostdinc++', '-isystem', SDK / 'include/c++/v1',
         '-c', ROOT / 'native/jni/jvm_prx.cpp', '-o', BUILD / 'jvm_prx.o'], 'compile-jvm-prx')
    elf(BUILD / 'jvm_prx.o')
    library = BUILD / 'libjava_zip_jni.a'
    run([LLVM / 'llvm-ar.exe', 'rcs', library, *objects], 'archive-zip-jni')
    symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', library], 'defined-symbols')
    exports = sorted(set(re.findall(r'\bT\s+(Java_java_util_zip_\w+|ZIP_CRC32)\s*$', symbols, re.M)))
    for name in names:
        if not any(symbol.startswith('Java_java_util_zip_' + name + '_') for symbol in exports):
            raise ValueError('Missing JNI exports for ' + name)
    raw_undefined = run([LLVM / 'llvm-nm.exe', '--undefined-only', library], 'undefined-symbols')
    undefined = sorted(set(re.findall(r'\bU\s+(\S+)\s*$', raw_undefined, re.M)))
    report.update(status='compiled_components', sourceFiles=4, jniExports=exports,
                  unresolvedSymbols=undefined, library=str(library),
                  librarySha256=hashlib.sha256(library.read_bytes()).hexdigest(),
                  generatedHeaders=[{'path': str(file), 'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}
                                    for file in sorted(generated.glob('java_util_zip_*.h'))],
                  probeObject=str(BUILD / 'native_probe.o'), targetAbiCheck='compiled',
                  invocationObjects=[str(BUILD / name) for name in ('jvm_runner.o', 'jvm_prx.o')],
                  limitations=['No linked libzip PRX or libjvm', 'JNI callbacks not executed',
                               'JNU exception helpers require class-library integration'])
except Exception as error:
    report.update(status='blocked', error=str(error))
finally:
    report.update(commands=commands, inputs=inputs)
    data = json.dumps(report, indent=2)
    (BUILD / 'build-evidence.json').write_text(data, encoding='utf-8')
    (ROOT / 'artifacts/jni-native-build.json').write_text(data, encoding='utf-8')
print(json.dumps({key: value for key, value in report.items() if key not in ('commands', 'inputs')}, indent=2))
if report['status'] == 'blocked':
    raise SystemExit(1)
