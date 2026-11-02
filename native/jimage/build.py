"""Compile pinned OpenJDK image readers for Orbis; no Java or console success implied."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[2]
source = root / '.deps/openjdk17-bsd'
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
out = root / 'build/jimage-ps4'; out.mkdir(parents=True, exist_ok=True)
lock = json.loads((root / 'native/openjdk/source.lock.json').read_text())
commands, inputs = [], []


def run(command, name):
    env = os.environ.copy()
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS'): env.pop(key, None)
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True, env=env)
    (out / (name + '.log')).write_text(result.stdout + result.stderr)
    commands.append({'name': name, 'command': list(map(str, command)), 'exitCode': result.returncode})
    if result.returncode: raise RuntimeError(name + ' failed; see ' + str(out / (name + '.log')))
    return result.stdout


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path):
    file = source / path
    blob = subprocess.check_output(['git', '-c', 'safe.directory=' + str(source), '-C', str(source),
                                    'show', lock['commit'] + ':' + path])
    data = file.read_bytes()
    if data.replace(b'\r\n', b'\n') != blob.replace(b'\r\n', b'\n'):
        raise ValueError('Pinned jimage source differs: ' + path)
    inputs.append({'path': path, 'sha256': sha(file), 'gitBlobSha256': hashlib.sha256(blob).hexdigest()})
    return file


report = {'schema': 1, 'target': 'orbis-x86-64', 'sourceCommit': lock['commit'],
          'status': 'building', 'consoleTested': False, 'javaExecuted': False,
          'scope': 'Actual OpenJDK jimage reader and JNI buffer components, static archive and strict link only'}
try:
    main = 'src/java.base/share/native/libjimage/'
    paths = [main + name + '.cpp' for name in ('endian', 'imageDecompressor', 'imageFile', 'jimage', 'NativeImageBuffer')]
    paths += ['src/java.base/unix/native/libjimage/osSupport_unix.cpp']
    generated = out / 'generated'; generated.mkdir(exist_ok=True)
    classes = out / 'classes'; classes.mkdir(exist_ok=True)
    java = verify('src/java.base/share/classes/jdk/internal/jimage/NativeImageBuffer.java')
    run([root / '.deps/jdk-17.0.16+8/bin/javac.exe', '-implicit:none', '-h', generated,
         '-d', classes, '--patch-module', 'java.base=' + str(java.parent), java], 'generate-jni-header')
    for header in sorted((source / main).glob('*.hpp')): verify(header.relative_to(source).as_posix())
    includes = [source / main, source / 'src/java.base/share/native/include',
                source / 'src/java.base/unix/native/include', root / 'build/zlib-ps4/include', generated,
                source / 'src/java.base/share/native/libjava', source / 'src/java.base/unix/native/libjava']
    flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g', '-fPIC',
             '-D__ORBIS__=1', '-D_GNU_SOURCE=1', '-fno-exceptions', '-fno-rtti',
             '-fno-stack-protector', '-nostdinc++', '-isysroot', sdk, '-isystem', sdk / 'include',
             '-isystem', sdk / 'include/c++/v1']
    for include in includes: flags += ['-I', include]
    objects = []
    for path in paths:
        file = verify(path); obj = out / (file.stem + '.o')
        if file.name == 'imageDecompressor.cpp':
            original = file.read_text()
            start = original.index('static void* findEntry(const char* name) {')
            end = original.index('\n}', start) + 2
            declaration = 'extern "C" jboolean ZIP_InflateFully(void*, jlong, void*, jlong, char**);\n'
            body = '''static void* findEntry(const char* name) {
    return strcmp(name, "ZIP_InflateFully") == 0 ? reinterpret_cast<void*>(&ZIP_InflateFully) : NULL;
}'''
            file = generated / file.name
            file.write_text(original[:start] + declaration + body + original[end:])
            inputs.append({'path': str(file), 'sha256': sha(file), 'scope': 'Static target ZIP binding overlay'})
        if file.name == 'osSupport_unix.cpp':
            original = file.read_text()
            start = original.index('jlong osSupport::size(const char *path) {')
            end = original.index('\n}', start) + 2
            body = '''jlong osSupport::size(const char *path) {
    int64_t bytes = -1;
    return ps4jvm_regular_file_size(path, &bytes) == 0 ? bytes : -1;
}'''
            file = generated / file.name
            file.write_text(original[:start] + body + original[end:])
            adapter = root / 'native/openjdk/orbis_file_stat.h'
            inputs.append({'path': str(adapter), 'sha256': sha(adapter)})
            inputs.append({'path': str(file), 'sha256': sha(file), 'scope': 'stat ABI overlay'})
            run([llvm / 'clang++.exe', *flags, '-include', adapter, '-c', file, '-o', obj],
                'compile-' + file.stem)
            objects.append(obj)
            continue
        run([llvm / 'clang++.exe', *flags, '-c', file, '-o', obj], 'compile-' + file.stem)
        objects.append(obj)
    # Compile the exact upstream inflate entry point with its original license.
    # This is a recorded extraction, not a full libzip implementation.
    zip_source = verify('src/java.base/share/native/libzip/zip_util.c')
    original = zip_source.read_text()
    start = original.index('JNIEXPORT jboolean\nZIP_InflateFully(')
    end = original.index('\n}\n', start) + 3
    extracted = generated / 'zip_inflate.c'
    extracted.write_text(original[:original.index('*/') + 2] + '\n#include <string.h>\n#include "jni.h"\n#include "zlib.h"\n' + original[start:end])
    inputs.append({'path': str(extracted), 'sha256': sha(extracted), 'scope': 'Exact ZIP_InflateFully extraction'})
    zip_object = out / 'zip_inflate.o'
    run([llvm / 'clang.exe', *[f for f in flags if f != '-std=c++17'], '-std=c11', '-c', extracted,
         '-o', zip_object], 'compile-zip-inflate')
    objects.append(zip_object)
    archive = out / 'libjimage_orbis.a'
    if archive.exists(): archive.unlink()
    run([llvm / 'llvm-ar.exe', 'rcs', archive, *objects], 'archive')
    check = out / 'jimage-link-check.so'
    zlib = root / 'build/zlib-ps4/libz.a'
    run([llvm / 'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined',
         '--eh-frame-hdr', '-T', root / 'native/openjdk/orbis-unwind.ld',
         '--whole-archive', archive, '--no-whole-archive', zlib,
         '-L' + str(sdk / 'lib'), '-lc++', '-lc++abi', '-lc', '-lkernel',
         sdk / 'lib/libclang_rt.builtins-x86_64.a', '-o', check], 'strict-link')
    exports = run([llvm / 'llvm-nm.exe', '--defined-only', '--just-symbol-name', archive], 'exports').splitlines()
    if not all(name in exports for name in ('JIMAGE_Open', 'JIMAGE_Close', 'JIMAGE_FindResource', 'JIMAGE_GetResource')):
        raise ValueError('Required image-reader exports missing')
    notices = out / 'reader-notices.txt'
    notice = 'OpenJDK jimage reader and exact ZIP_InflateFully extraction\nSource: https://github.com/battleblow/jdk17u/tree/' + lock['commit'] + '\n'
    for item in inputs:
        path = source / item['path']
        if path.is_file():
            contents = path.read_text()
            if contents.lstrip().startswith('/*'):
                notice += '\n\n' + item['path'] + '\n' + contents[:contents.index('*/') + 2]
    notice += '\n\n' + (source / 'LICENSE').read_text() + '\n' + (source / 'ADDITIONAL_LICENSE_INFO').read_text()
    notices.write_text(notice, encoding='utf-8')
    report.update(status='compiled_and_strict_linked', archive=str(archive), archiveSha256=sha(archive),
                  strictLink=str(check), strictLinkSha256=sha(check), sourceFiles=len(objects),
                  exports=sorted(name for name in exports if name.startswith('JIMAGE_')),
                  zlibSha256=sha(zlib), notices=str(notices), noticesSha256=sha(notices),
                  completeLibzip=False, statAbiConsoleVerified=False)
except Exception as error:
    report.update(status='failed', error=str(error))
finally:
    report.update(commands=commands, inputs=inputs)
    data = json.dumps(report, indent=2) + '\n'
    (out / 'build-evidence.json').write_text(data)
    (root / 'artifacts/jimage-native-build.json').write_text(data)
print(json.dumps({k:v for k,v in report.items() if k not in ('commands','inputs')},indent=2))
if report['status'] != 'compiled_and_strict_linked': raise SystemExit(1)
