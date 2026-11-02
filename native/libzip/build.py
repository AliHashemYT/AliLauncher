#!/usr/bin/env python3
"""Build pinned, unchanged OpenJDK17 libzip against the bound external zlib."""
import argparse
from datetime import datetime, timezone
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
UNITS = ('Adler32', 'CRC32', 'Deflater', 'Inflater', 'zip_util')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def binding(path, expected=None):
    path = Path(path).resolve()
    digest = sha(path)
    if expected is not None and digest != expected:
        raise ValueError('Bound input changed: ' + str(path))
    return {'path': str(path), 'sha256': digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('D:/PS4-Java-Builds/libzip-target'))
    args = parser.parse_args()
    out = args.output.resolve() / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs = {}
    commands = []
    env = dict(os.environ)
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)

    def record(path, expected=None):
        item = binding(path, expected)
        inputs[item['path']] = item
        return item

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, env=env, capture_output=True, text=True, errors='replace', timeout=120)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout

    git = ['git', '-c', 'safe.directory=' + str(SOURCE), '-C', SOURCE]
    tree = run([*git, 'ls-tree', '-r', PIN], 'pinned-tree')
    blobs = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2] for line in tree.splitlines()}

    def pinned(path):
        path = Path(path).resolve()
        relative = path.relative_to(SOURCE).as_posix()
        data = path.read_bytes().replace(b'\r\n', b'\n')
        digest = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        if blobs.get(relative) != digest:
            raise ValueError('Source differs from pinned Git blob: ' + relative)
        return {**record(path), 'gitBlob': digest, 'sourceRelativePath': relative}

    builder = record(__file__)
    for name in ('clang.exe', 'llvm-ar.exe', 'llvm-nm.exe', 'llvm-readelf.exe', 'ld.lld.exe'):
        record(LLVM / name)
    image_path = ROOT / 'artifacts/openjdk-runtime-image.json'
    image = json.loads(image_path.read_text(encoding='utf-8'))
    image_binding = record(image_path)
    if image['sourceCommit'] != PIN or image['status'] != 'built_candidate' or image['imageClassVerification']['status'] != 'passed':
        raise ValueError('Require verified pinned source-built java.base API')
    runtime_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    runtime_bytes = runtime_path.read_bytes()
    runtime = json.loads(runtime_bytes.decode('utf-8'))
    runtime_origin = {'path': str(runtime_path), 'sha256': hashlib.sha256(runtime_bytes).hexdigest()}
    runtime_snapshot = out / 'runtime-build-input.json'
    runtime_snapshot.write_bytes(runtime_bytes)
    runtime_binding = record(runtime_snapshot, runtime_origin['sha256'])
    if runtime['sourceCommit'] != PIN or runtime['status'] != 'compiled_and_strict_linked':
        raise ValueError('Require current strict-linked Zero runtime')
    runtime_candidate = record(runtime['candidate']['path'], runtime['candidate']['sha256'])
    zlib_path = ROOT / 'artifacts/zlib-native-build.json'
    zlib = json.loads(zlib_path.read_text(encoding='utf-8'))
    zlib_binding = record(zlib_path)
    if zlib['status'] != 'compiled' or zlib['version'] != '1.3.2':
        raise ValueError('Require the actual compiled target zlib1.3.2')
    zlib_archive = record(zlib['library'], zlib['librarySha256'])
    zlib_include = Path(zlib['library']).parent / 'include'
    zlib_headers = []
    for name in ('zlib.h', 'zconf.h'):
        copied = record(zlib_include / name)
        original = record(ROOT / '.deps/zlib-1.3.2' / name, copied['sha256'])
        zlib_headers.append({'compiledHeader': copied, 'upstreamHeader': original})
    record(ROOT / '.deps/downloads/zlib-1.3.2.tar.gz', zlib['sourceSha256'])
    generated = out / 'generated'
    staged = out / 'pinned-java'
    generated.mkdir()
    java_sources = []
    api_classes = []
    for name in UNITS[:-1]:
        source = SOURCE / ('src/java.base/share/classes/java/util/zip/' + name + '.java')
        java_sources.append(pinned(source))
        target = staged / ('java/util/zip/' + name + '.java')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        relative = 'java/util/zip/' + name + '.class'
        compiled = next(row for row in image['classFiles'] if Path(row['path']).as_posix().endswith('/' + relative))
        api_classes.append(record(compiled['path'], compiled['sha256']))
    header_command = [JDK / 'bin/javac.exe', '--system', 'none', '--module-path', Path(image['directory']) / 'classes',
                      '--add-modules', 'java.base', '--patch-module', 'java.base=' + str(staged),
                      '-implicit:none', '-source', '17', '-target', '17', '-h', generated, '-d', out / 'header-classes',
                      *sorted(staged.rglob('*.java'))]
    record(JDK / 'bin/javac.exe')
    run(header_command, 'generate-pinned-jni-headers')
    headers = [binding(generated / ('java_util_zip_' + name + '.h')) for name in UNITS[:-1]]
    version_path = SOURCE / 'make/conf/version-numbers.conf'
    template_path = SOURCE / 'src/java.base/share/native/include/classfile_constants.h.template'
    pinned(version_path)
    pinned(template_path)
    version = version_path.read_text(encoding='utf-8')
    constants = template_path.read_text(encoding='utf-8')
    for suffix in ('MAJOR', 'MINOR'):
        value = re.search(r'^DEFAULT_VERSION_CLASSFILE_' + suffix + r'=(\d+)', version, re.M).group(1)
        constants = constants.replace('@@VERSION_CLASSFILE_' + suffix + '@@', value)
    (generated / 'classfile_constants.h').write_text(constants, encoding='utf-8')
    constant_header = binding(generated / 'classfile_constants.h')
    includes = [generated, zlib_include, *[SOURCE / x for x in (
        'src/java.base/share/native/include', 'src/java.base/unix/native/include',
        'src/hotspot/share/include', 'src/hotspot/os/posix/include',
        'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava',
        'src/java.base/share/native/libzip')]]
    flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c11', '-O2', '-g', '-fPIC',
             '-ffunction-sections', '-fdata-sections', '-fno-stack-protector', '-D__ORBIS__=1',
             '-D_GNU_SOURCE=1', '-D_ALLBSD_SOURCE=1', '-D_LARGEFILE64_SOURCE=1',
             '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=zip', '-UDEBUG', '-isysroot', SDK,
             '-isystem', SDK / 'include']
    for directory in includes:
        flags += ['-I', directory]
    units = []
    for name in UNITS:
        source = SOURCE / ('src/java.base/share/native/libzip/' + name + '.c')
        source_binding = pinned(source)
        obj = out / (name + '.o')
        dep = out / (name + '.d')
        run([LLVM / 'clang.exe', *flags, '-MD', '-MF', dep, '-c', source, '-o', obj], 'compile-' + name)
        raw = obj.read_bytes()
        if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20], 'little') != 62:
            raise ValueError('Not target ELF64 x86_64: ' + str(obj))
        deps = dep.read_text(encoding='utf-8').replace('\\\n', ' ').split(': ', 1)[1]
        for token in re.split(r'(?<!\\)\s+', deps.strip()):
            path = Path(token.replace('\\ ', ' ')).resolve()
            if path.is_relative_to(SOURCE):
                pinned(path)
            elif path.is_file() and not path.is_relative_to(out):
                record(path)
        symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', obj], 'symbols-' + name)
        exports = sorted(set(re.findall(r'\bT\s+((?:Java_|ZIP_|JNI_OnLoad_)\S+)\s*$', symbols, re.M)))
        units.append({'source': source_binding, 'compiledSource': source_binding, 'object': binding(obj),
                      'bodyPreserved': True, 'exports': exports, 'compileCommand': commands[-2]})
    archive = out / 'libzip-orbis.a'
    run([LLVM / 'llvm-ar.exe', 'rcs', archive, *[row['object']['path'] for row in units]], 'archive-libzip')
    symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', archive], 'archive-exports')
    defined = sorted(set(re.findall(r'\bT\s+(\S+)\s*$', symbols, re.M)))
    jni_exports = sorted(name for name in defined if name.startswith('Java_'))
    required = ['JNI_OnLoad_zip', 'ZIP_Open', 'ZIP_Close', 'ZIP_FindEntry', 'ZIP_ReadEntry',
                'ZIP_GetNextEntry', 'ZIP_InflateFully', 'ZIP_CRC32'] + jni_exports
    if not all(name in defined for name in required) or len(jni_exports) != 27:
        raise ValueError('Unexpected actual libzip export inventory: ' + str(jni_exports))
    pinned(SOURCE / 'src/java.base/share/native/libzip/zip_util.h')
    pinned(SOURCE / 'make/modules/java.base/lib/CoreLibraries.gmk')
    candidate = out / 'libzip-strict-link-candidate.so'
    link = [LLVM / 'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined', '--error-limit=0',
            '--whole-archive', archive, '--no-whole-archive', zlib_archive['path'], runtime_candidate['path'],
            '-L' + str(SDK / 'lib'), '-lc', '-lkernel', SDK / 'lib/libclang_rt.builtins-x86_64.a', '-o', candidate]
    for name in ('libc.a', 'libkernel.so', 'libclang_rt.builtins-x86_64.a'):
        record(SDK / 'lib' / name)
    run(link, 'strict-link-libzip')
    strict_link = commands[-1]
    linked_symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', candidate], 'candidate-exports')
    if not all(re.search(r'\bT\s+' + re.escape(name) + r'\s*$', linked_symbols, re.M) for name in required):
        raise ValueError('Required export lost in strict-linked candidate')
    relocations = run([LLVM / 'llvm-readelf.exe', '-r', candidate], 'candidate-relocations')
    for item in list(inputs.values()):
        binding(item['path'], item['sha256'])
    evidence = {'schema': 1, 'status': 'compiled_and_strict_linked', 'sourceCommit': PIN, 'target': 'ps4',
                'builder': builder, 'outputDirectory': str(out), 'inputs': list(inputs.values()), 'commands': commands,
                'units': units, 'selectedUnits': len(UNITS), 'upstreamBodiesPreserved': True,
                'staticNative': True, 'libraryName': 'zip', 'mmapEnabled': False,
                'jniHeadersGeneratedFromPinnedJavaSources': True, 'hostClassesCopied': False,
                'sourceBuiltApiReport': image_binding, 'sourceBuiltApiClasses': api_classes,
                'javaSourceDeclarations': java_sources, 'generatedHeaders': headers, 'generatedConstantHeader': constant_header,
                'headerCommand': list(map(str, header_command)),
                'externalZlibBuildReport': zlib_binding, 'externalZlibArchive': zlib_archive, 'externalZlibHeaders': zlib_headers,
                'runtimeBuildReport': runtime_binding, 'runtimeBuildReportOrigin': runtime_origin,
                'runtimeCandidate': runtime_candidate,
                'archive': binding(archive), 'candidate': binding(candidate), 'strictLink': strict_link,
                'jniExports': jni_exports, 'nativeExports': [name for name in defined if not name.startswith('Java_')],
                'requiredLinkedSymbols': required, 'allRequiredSymbolsLinked': True,
                'allBoundInputsUnchangedAfterBuild': True, 'consoleTested': False, 'targetJniExecuted': False,
                'scope': 'Unchanged pinned libzip target archive and separate strict ELF dependency link; no registry integration or PS4 execution'}
    path = ROOT / 'artifacts/libzip-native-build.json'
    data = json.dumps(evidence, indent=2) + '\n'
    path.write_text(data, encoding='utf-8')
    (out / 'build-report.json').write_text(data, encoding='utf-8')
    print(json.dumps({'status': evidence['status'], 'jniExports': len(jni_exports), 'archive': evidence['archive'], 'report': str(path)}))


if __name__ == '__main__':
    main()
