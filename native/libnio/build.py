#!/usr/bin/env python3
"""Build the bounded Orbis NIO metadata JNI archive, without runtime integration."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '.deps/openjdk17-bsd'
SDK = ROOT / '.deps/openorbis-0.5.4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
METHODS = {'init': '()I', 'getcwd': '()[B', 'stat0': '(JLsun/nio/fs/UnixFileAttributes;)V', 'strerror': '(I)[B'}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def binding(path, expected=None):
    path = Path(path).resolve()
    digest = sha(path)
    if expected is not None and digest != expected:
        raise ValueError('Bound input changed: ' + str(path))
    return {'path': str(path), 'sha256': digest}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('D:/PS4-Java-Builds/libnio-metadata-target'))
    args = parser.parse_args()
    out = args.output.resolve() / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []
    env = dict(os.environ)
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)
    def record(path, expected=None):
        row = binding(path, expected); inputs[row['path']] = row; return row
    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, env=env, capture_output=True, text=True, errors='replace', timeout=120)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr, encoding='utf-8')
        row = {'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)}
        commands.append(row)
        if result.returncode: raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout
    tree = run(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', SOURCE, 'ls-tree', '-r', PIN], 'pinned-tree')
    blobs = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2] for line in tree.splitlines()}
    def pinned(path):
        path = Path(path).resolve(); relative = path.relative_to(SOURCE).as_posix()
        data = path.read_bytes().replace(b'\r\n', b'\n')
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        if blobs.get(relative) != blob: raise ValueError('Unpinned source: ' + relative)
        return {**record(path), 'gitBlob': blob, 'sourceRelativePath': relative}
    builder = record(__file__)
    for tool in ('clang.exe', 'clang++.exe', 'llvm-ar.exe', 'llvm-nm.exe', 'llvm-readelf.exe', 'ld.lld.exe'):
        record(LLVM / tool)
    image_path = ROOT / 'artifacts/openjdk-runtime-image.json'
    image = json.loads(image_path.read_text(encoding='utf-8')); image_binding = record(image_path)
    if image['sourceCommit'] != PIN or image['imageClassVerification']['status'] != 'passed':
        raise ValueError('Require verified source-built java.base')
    runtime_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    runtime_bytes = runtime_path.read_bytes(); runtime = json.loads(runtime_bytes.decode('utf-8'))
    if runtime['sourceCommit'] != PIN or runtime['status'] != 'compiled_and_strict_linked':
        raise ValueError('Require strict-linked dependency candidate')
    snapshot = out / 'runtime-build-input.json'; snapshot.write_bytes(runtime_bytes)
    runtime_binding = record(snapshot)
    runtime_origin = {'path': str(runtime_path), 'sha256': runtime_binding['sha256']}
    candidate_dependency = record(runtime['candidate']['path'], runtime['candidate']['sha256'])
    generated, staged = out / 'generated', out / 'pinned-java'
    generated.mkdir()
    java_path = SOURCE / 'src/java.base/unix/classes/sun/nio/fs/UnixNativeDispatcher.java'
    java_source = pinned(java_path)
    stage = staged / 'sun/nio/fs/UnixNativeDispatcher.java'; stage.parent.mkdir(parents=True); stage.write_bytes(java_path.read_bytes())
    record(JDK / 'bin/javac.exe')
    run([JDK / 'bin/javac.exe', '--system', 'none', '--module-path', Path(image['directory']) / 'classes',
         '--add-modules', 'java.base', '--patch-module', 'java.base=' + str(staged), '-implicit:none',
         '-source', '17', '-target', '17', '-h', generated, '-d', out / 'header-classes', stage], 'generate-pinned-jni-header')
    header = record(generated / 'sun_nio_fs_UnixNativeDispatcher.h')
    declarations = re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);', Path(header['path']).read_text())
    inventory = [{'method': name, 'descriptor': desc, 'returnType': result, 'symbol': symbol, 'arguments': args.strip()}
                 for name, desc, result, symbol, args in declarations if name in METHODS]
    if {row['method']: row['descriptor'] for row in inventory} != METHODS: raise ValueError('Wrong pinned JNI descriptors')
    template = SOURCE / 'src/java.base/share/native/include/classfile_constants.h.template'
    version = SOURCE / 'make/conf/version-numbers.conf'; pinned(template); pinned(version)
    text = template.read_text(); conf = version.read_text()
    for suffix in ('MAJOR', 'MINOR'):
        value = re.search(r'^DEFAULT_VERSION_CLASSFILE_' + suffix + r'=(\d+)', conf, re.M).group(1)
        text = text.replace('@@VERSION_CLASSFILE_' + suffix + '@@', value)
    constant = generated / 'classfile_constants.h'; constant.write_text(text, encoding='utf-8'); record(constant)
    includes = [generated, ROOT / 'native/libnio', *[SOURCE / relative for relative in (
        'src/java.base/share/native/include', 'src/java.base/unix/native/include',
        'src/hotspot/share/include', 'src/hotspot/os/posix/include', 'src/java.base/share/native/libjava',
        'src/java.base/unix/native/libjava')]]
    flags = ['--target=x86_64-pc-freebsd12-elf', '-O2', '-g', '-fPIC', '-ffunction-sections', '-fdata-sections',
             '-fno-stack-protector', '-D__ORBIS__=1', '-D_GNU_SOURCE=1', '-D_ALLBSD_SOURCE=1',
             '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=nio', '-isysroot', SDK, '-isystem', SDK / 'include']
    for directory in includes: flags += ['-I', directory]
    onload = SOURCE / 'src/java.base/share/native/libnio/nio_util.c'
    upstream = [pinned(onload), pinned(SOURCE / 'src/java.base/unix/native/libnio/fs/UnixNativeDispatcher.c'),
                pinned(SOURCE / 'src/java.base/unix/classes/sun/nio/fs/UnixFileAttributes.java')]
    source_paths = [ROOT / 'native/libnio/orbis_metadata.cpp', ROOT / 'native/libnio/orbis_metadata_jni.cpp', onload]
    units = []
    for source in source_paths:
        source_row = record(source); obj, dep = out / (source.stem + '.o'), out / (source.stem + '.d')
        cxx = source.suffix == '.cpp'
        cxx_flags = ['-nostdinc++', '-isystem', SDK / 'include/c++/v1'] if cxx else []
        run([LLVM / ('clang++.exe' if cxx else 'clang.exe'), '-std=' + ('c++17' if cxx else 'c11'), *cxx_flags,
             *flags, '-MD', '-MF', dep, '-c', source, '-o', obj], 'compile-' + source.stem)
        raw = obj.read_bytes()
        if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20], 'little') != 62: raise ValueError('Wrong target ELF')
        deps = dep.read_text().replace('\\\n', ' ').split(': ', 1)[1]
        for token in re.split(r'(?<!\\)\s+', deps.strip()):
            path = Path(token.replace('\\ ', ' ')).resolve()
            if path.is_relative_to(SOURCE): pinned(path)
            elif path.is_file(): record(path)
        units.append({'source': source_row, 'object': record(obj), 'compileCommand': commands[-1],
                      'upstreamBodyPreserved': source == onload})
    record(ROOT / 'native/libnio/orbis_metadata.h')
    record(ROOT / 'native/libjava/orbis_io.cpp')
    record(ROOT / 'native/openjdk/orbis_file_stat.h')
    record(SDK / 'include/unistd.h'); record(SDK / 'include/bits/errno.h')
    archive = out / 'libnio-metadata-orbis.a'
    run([LLVM / 'llvm-ar.exe', 'rcs', archive, *[row['object']['path'] for row in units]], 'archive')
    symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', archive], 'archive-symbols')
    exports = sorted(set(re.findall(r'\bT\s+((?:Java_|JNI_OnLoad_)\S+)\s*$', symbols, re.M)))
    required = sorted(['JNI_OnLoad_nio'] + [row['symbol'] for row in inventory])
    # DEF_JNI_OnLoad also creates its unchanged internal dynamic helper.
    if exports != sorted(required + ['JNI_OnLoad_dynamic_nio']): raise ValueError('Unexpected NIO JNI surface: ' + str(exports))
    candidate = out / 'libnio-metadata-strict-link-candidate.so'
    link = [LLVM / 'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined', '--error-limit=0',
            '--whole-archive', archive, '--no-whole-archive', candidate_dependency['path'],
            '-L' + str(SDK / 'lib'), '-lc', '-lkernel', SDK / 'lib/libclang_rt.builtins-x86_64.a', '-o', candidate]
    for name in ('libc.a', 'libkernel.so', 'libclang_rt.builtins-x86_64.a'): record(SDK / 'lib' / name)
    run(link, 'strict-link'); strict = commands[-1]
    linked = run([LLVM / 'llvm-nm.exe', '--defined-only', candidate], 'candidate-symbols')
    if not all(re.search(r'\bT\s+' + name + r'\s*$', linked, re.M) for name in required): raise ValueError('Missing linked JNI export')
    run([LLVM / 'llvm-readelf.exe', '-r', candidate], 'candidate-relocations')
    for row in list(inputs.values()): binding(row['path'], row['sha256'])
    report = {'schema': 1, 'status': 'compiled_and_strict_linked', 'sourceCommit': PIN, 'target': 'ps4',
        'builder': builder, 'outputDirectory': str(out), 'inputs': list(inputs.values()), 'commands': commands,
        'upstreamReferences': upstream, 'units': units, 'staticNative': True, 'libraryName': 'nio',
        'jniHeaderGeneratedFromPinnedJavaSource': True, 'generatedHeader': header, 'javaSourceDeclaration': java_source,
        'sourceBuiltApiReport': image_binding, 'runtimeBuildReport': runtime_binding, 'runtimeBuildReportOrigin': runtime_origin,
        'runtimeCandidate': candidate_dependency, 'archive': record(archive), 'candidate': record(candidate), 'strictLink': strict,
        'jniMethods': inventory, 'requiredLinkedSymbols': required, 'requiredPublicJniExportCount': 5,
        'internalStaticOnLoadHelper': 'JNI_OnLoad_dynamic_nio', 'unsupportedNioJniExported': False,
        'capabilities': 0, 'attributeFields': 14, 'nativeStatBytes': 120,
        'metadataPolicy': 'Guarded explicit kernel layout; all 14 pinned fields; bounded path and interruption retries; validated times; no fabricated identity',
        'cwdPolicy': 'SDK typed getcwd with guarded output; audited SDK implementation is an ENOSYS stub; no native cwd success claimed',
        'currentDirectoryBackendAvailable': False,
        'errorMessagePolicy': 'Explicit known BSD errors keyed by argument; no ambient errno',
        'allRequiredSymbolsLinked': True, 'allBoundInputsUnchangedAfterBuild': True,
        'consoleTested': False, 'targetJniExecuted': False, 'fileKeyIdentityHardwareVerified': False,
        'scope': 'Independent bounded metadata archive and strict dependency link; no current runtime registry integration'}
    data = json.dumps(report, indent=2) + '\n'
    path = ROOT / 'artifacts/libnio-metadata-build.json'; path.write_text(data, encoding='utf-8')
    (out / 'build-report.json').write_text(data, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'publicJniExports': 5, 'archive': report['archive'], 'report': str(path)}))

if __name__ == '__main__': main()
