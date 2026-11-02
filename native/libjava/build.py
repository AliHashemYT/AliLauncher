"""Compile pinned OpenJDK class-library natives; preserve errors and VM gates."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import argparse

root = Path(__file__).resolve().parents[2]
source = root / '.deps/openjdk17-bsd'
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
jdk = root / '.deps/jdk-17.0.16+8'
lock = json.loads((root / 'native/openjdk/source.lock.json').read_text())
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, default=root / 'build/libjava-ps4')
parser.add_argument('--static-native', action='store_true',
                    help='Use upstream STATIC_BUILD/LIBRARY_NAME=java for an embedded JNI library')
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
generated = out / 'generated'; generated.mkdir(exist_ok=True)
stage = out / 'java'; stage.mkdir(exist_ok=True)
objects_dir = out / 'objects'; objects_dir.mkdir(exist_ok=True)
env = os.environ.copy()
for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS'):
    env.pop(key, None)
inputs, commands, units = {}, [], []
evidence = {'schema': 1, 'sourceCommit': lock['commit'], 'target': 'ps4',
    'status': 'building', 'consoleTested': False, 'jniExecuted': False,
    'usableLibjava': False, 'javaExecuted': False,
    'scope': 'Pinned shared/Unix libjava component compilation; not a complete class-library port'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, name):
    command = list(map(str, command))
    result = subprocess.run(command, capture_output=True, text=True, errors='replace', env=env)
    log = out / (name + '.log')
    log.write_text(result.stdout + result.stderr, encoding='utf-8')
    commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
    return result


git = ['git', '-c', 'safe.directory=' + str(source), '-C', str(source)]
tree = subprocess.run([*git, 'ls-tree', '-r', lock['commit']], check=True, capture_output=True, text=True)
blobs = {}
for line in tree.stdout.splitlines():
    metadata, path = line.split('\t', 1)
    mode, kind, digest = metadata.split()
    if kind == 'blob':
        blobs[path] = digest


def pinned(path):
    path = Path(path)
    relative = path.relative_to(source).as_posix()
    data = path.read_bytes()
    normalized = data.replace(b'\r\n', b'\n')
    blob = hashlib.sha1(b'blob ' + str(len(normalized)).encode() + b'\0' + normalized).hexdigest()
    if blobs.get(relative) != blob:
        raise ValueError('Source differs from pinned Git blob: ' + relative)
    inputs[relative] = {'path': relative, 'gitBlob': blob, 'checkoutSha256': hashlib.sha256(data).hexdigest()}
    return path


def elf(path):
    data = path.read_bytes()
    if data[:6] != b'\x7fELF\x02\x01' or int.from_bytes(data[18:20], 'little') != 62:
        raise ValueError('Not target ELF64 x86-64: ' + str(path))


try:
    native_dirs = [source / ('src/java.base/' + platform + '/native/libjava') for platform in ('share', 'unix', 'bsd')]
    native_sources = sorted(path for directory in native_dirs for path in directory.glob('*.c'))
    headers = set()
    for path in native_sources:
        text = pinned(path).read_text(encoding='utf-8')
        headers.update(re.findall(r'#include\s+"((?:java|jdk)_[a-zA-Z0-9_]+\.h)"', text))
    # Resolve outer classes from native header names; javac emits nested headers.
    classes = {}
    for header in sorted(headers):
        parts = header[:-2].split('_')
        class_index = next((i for i, part in enumerate(parts) if part[0].isupper()), None)
        if class_index is None:
            continue  # Handwritten java_props/jdk_util headers, not JNI classes.
        relative = Path(*parts[:class_index + 1]).with_suffix('.java')
        candidates = [source / ('src/java.base/' + platform + '/classes') / relative for platform in ('share', 'unix')]
        original = next((path for path in candidates if path.is_file()), None)
        if not original:
            raise ValueError('No pinned Java source for JNI header: ' + header)
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(pinned(original).read_bytes())
        classes[str(relative)] = target
    result = run([jdk / 'bin/javac.exe', '-implicit:none', '-h', generated, '-d', out / 'classes',
        '--patch-module', 'java.base=' + str(stage), *classes.values()], 'generate-jni-headers')
    if result.returncode:
        raise RuntimeError('Pinned JNI header generation failed; see generate-jni-headers.log')
    missing = [header for header in headers if any(part[0].isupper() for part in header[:-2].split('_'))
               and not (generated / header).is_file()]
    if missing:
        raise ValueError('JNI headers not emitted: ' + ', '.join(sorted(missing)))
    for directory in native_dirs:
        for header in directory.glob('*.h'):
            pinned(header)
    includes = [source / path for path in ('src/java.base/share/native/include',
        'src/java.base/unix/native/include', 'src/hotspot/share/include',
        'src/hotspot/os/posix/include', 'src/java.base/share/native/libfdlibm')]
    for directory in includes:
        for header in directory.glob('*.h'):
            pinned(header)
    version = pinned(source / 'make/conf/version-numbers.conf').read_text(encoding='utf-8')
    version_numbers = [re.search(r'^DEFAULT_VERSION_' + suffix + r'=(\d+)', version, re.M).group(1)
                       for suffix in ('FEATURE', 'INTERIM', 'UPDATE', 'PATCH')]
    while len(version_numbers) > 1 and version_numbers[-1] == '0':
        version_numbers.pop()
    version_string = '.'.join(version_numbers) + '-orbis-research'
    template = pinned(source / 'src/java.base/share/native/include/classfile_constants.h.template')
    constants = template.read_text(encoding='utf-8')
    for suffix in ('MAJOR', 'MINOR'):
        value = re.search(r'^DEFAULT_VERSION_CLASSFILE_' + suffix + r'=(\d+)', version, re.M).group(1)
        constants = constants.replace('@@VERSION_CLASSFILE_' + suffix + '@@', value)
    (generated / 'classfile_constants.h').write_text(constants, encoding='utf-8')
    flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c11', '-O2', '-g', '-fPIC', '-ffunction-sections', '-fdata-sections',
        '-fno-stack-protector', '-D__ORBIS__=1', '-D_GNU_SOURCE=1', '-DBSD=1', '-D_ALLBSD_SOURCE=1',
        '-DVERSION_STRING="' + version_string + '"',
        '-D_LARGEFILE64_SOURCE=1', '-DARCHPROPNAME="amd64"', '-isysroot', str(sdk),
        '-isystem', str(sdk / 'include')]
    if args.static_native:
        flags += ['-DSTATIC_BUILD=1', '-DLIBRARY_NAME=java']
    for directory in [*includes, *native_dirs, generated]:
        flags += ['-I', str(directory)]
    objects = []
    io_overlays = []
    process_overlays = []
    for path in native_sources:
        name = path.parent.parent.parent.name + '-' + path.stem
        obj = objects_dir / (name + '.o')
        unit_flags = list(flags)
        compile_source = path
        if path.name == 'ProcessHandleImpl_bsd.c':
            # Replace the unverified kinfo_proc/sysctl parser with a limited
            # native self-process adapter. Preserve the pinned upstream input.
            compile_source = root / 'native/libjava/orbis_process.c'
            process_overlays.append({'original': str(path), 'originalSha256': sha(path),
                'replacement': str(compile_source), 'replacementSha256': sha(compile_source),
                'scope': 'Actual getpid/getppid; missing optional timing/command fields; enumeration and foreign inspection throw UnsupportedOperationException'})
        if path.name == 'ProcessHandleImpl_unix.c':
            text = path.read_text(encoding='utf-8')
            before = 'ProcessHandleImpl_Info_startTimeID, startTime);'
            after = 'ProcessHandleImpl_Info_startTimeID, startTime > 0 ? startTime : -1);'
            if text.count(before) != 1:
                raise ValueError('Process Info start-time overlay anchor changed')
            text = text.replace(before, after)
            process_replacements = [{'before': before, 'after': after}]
            for method, result in (('_00024Info_info0', ''), ('_isAlive0', '-1'),
                                   ('_parent0', '-1'), ('_destroy0', 'JNI_FALSE')):
                begin = text.index('\nJava_java_lang_ProcessHandleImpl' + method + '(')
                declaration = text.index('    pid_t pid = (pid_t) jpid;', begin)
                # Never let a 64-bit Java PID wrap onto this process (or a
                # process group). Preserve the exact PID before any native call.
                original = '    pid_t pid = (pid_t) jpid;'
                replacement = original + '\n    if (jpid <= 0 || (jlong)pid != jpid) return ' + result + ';'
                text = text[:declaration] + text[declaration:].replace(original, replacement, 1)
                process_replacements.append({'method': method, 'before': original, 'after': replacement})
            original = '    jlong start = Java_java_lang_ProcessHandleImpl_isAlive0(env, obj, jpid);'
            replacement = original + '\n    if ((*env)->ExceptionCheck(env) || start < 0) return JNI_FALSE;'
            if text.count(original) != 1:
                raise ValueError('Process destroy exception overlay anchor changed')
            text = text.replace(original, replacement)
            process_replacements.append({'before': original, 'after': replacement})
            compile_source = out / 'ProcessHandleImpl_unix_orbis.c'
            compile_source.write_text(text, encoding='utf-8')
            process_overlays.append({'original': str(path), 'originalSha256': sha(path),
                'generated': str(compile_source), 'generatedSha256': sha(compile_source),
                'replacements': process_replacements,
                'scope': 'Unknown start time stays unavailable; reject nonpositive/truncated Java PIDs before inspection or signaling'})
        if path.name == 'io_util_md.c':
            text = path.read_text(encoding='utf-8')
            replacements = [('#include "io_util_md.h"', '#include "io_util_md.h"\n#include "orbis_io.h"'),
                ('struct stat64', 'Ps4jvmIoStat'), ('fstat64(', 'ps4jvm_io_fstat('),
                ('ioctl(fd, FIONREAD, &n)', 'ps4jvm_io_pending(fd, &n)'),
                ('char *p = (char *)ps + strlen(ps) - 1;',
                 'size_t ps_length = strlen(ps);\n        char *p = (char *)ps + (ps_length ? ps_length - 1 : 0);')]
            for before, after in replacements:
                if before not in text:
                    raise ValueError('I/O overlay anchor missing: ' + before)
                text = text.replace(before, after)
            compile_source = out / 'io_util_orbis.c'
            compile_source.write_text(text, encoding='utf-8')
            unit_flags += ['-I', str(root / 'native/libjava')]
            io_overlays.append({'original': str(path), 'originalSha256': sha(path),
                'generated': str(compile_source), 'generatedSha256': sha(compile_source),
                'replacements': [{'before': before, 'after': after} for before, after in replacements]})
        if path.name == 'StrictMath.c':
            # This wrapper only uses fdlibm. Select the same explicit x86-64
            # little-endian configuration as the previously built math archive.
            unit_flags += ['-U_ALLBSD_SOURCE', '-D_LITTLE_ENDIAN=1', '-fno-strict-aliasing', '-ffp-contract=off']
        if path.name == 'UnixFileSystem_md.c':
            text = path.read_text(encoding='utf-8')
            replacements = [('#include "io_util_md.h"', '#include "io_util_md.h"\n#include "orbis_io.h"'),
                ('struct stat64', 'Ps4jvmIoStat'), ('stat64(path, &sb)', 'ps4jvm_io_stat(path, &sb)'),
                ('utimes(path, tv)', 'ps4jvm_io_set_times(path, tv[0].tv_sec, tv[0].tv_usec, tv[1].tv_sec, tv[1].tv_usec)')]
            for before, after in replacements:
                if before not in text:
                    raise ValueError('Filesystem overlay anchor missing: ' + before)
                text = text.replace(before, after)
            compile_source = out / 'UnixFileSystem_orbis.c'
            compile_source.write_text(text, encoding='utf-8')
            unit_flags += ['-I', str(root / 'native/libjava')]
            io_overlays.append({'original': str(path), 'originalSha256': sha(path),
                'generated': str(compile_source), 'generatedSha256': sha(compile_source),
                'replacements': [{'before': before, 'after': after} for before, after in replacements]})
        compiled = run([llvm / 'clang.exe', *unit_flags, '-c', compile_source, '-o', obj], 'compile-' + name)
        record = {'source': str(path), 'sourceSha256': sha(path), 'compiled': compiled.returncode == 0,
                  'compiledSource': str(compile_source), 'compiledSourceSha256': sha(compile_source),
                  'command': commands[-1], 'errors': compiled.stderr if compiled.returncode else ''}
        if not compiled.returncode:
            elf(obj); objects.append(obj)
            record.update(object=str(obj), objectSha256=sha(obj))
        units.append(record)
    io_source = root / 'native/libjava/orbis_io.cpp'
    io_object = objects_dir / 'orbis-io.o'
    io_command = [llvm / 'clang++.exe', '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g',
        '-fPIC', '-fno-stack-protector', '-fno-exceptions', '-fno-rtti', '-isysroot', sdk,
        '-isystem', sdk / 'include', '-c', io_source, '-o', io_object]
    run(io_command, 'compile-orbis-io').check_returncode()
    elf(io_object); objects.append(io_object)
    evidence['ioAdapter'] = {'source': str(io_source), 'sourceSha256': sha(io_source),
        'header': str(io_source.with_suffix('.h')), 'headerSha256': sha(io_source.with_suffix('.h')),
        'nativeStatHeaderSha256': sha(root / 'native/openjdk/orbis_file_stat.h'),
        'object': str(io_object), 'objectSha256': sha(io_object), 'overlays': io_overlays,
        'consoleTested': False, 'jniExecuted': False,
        'scope': 'Descriptor and java.io.File metadata translation plus guarded BSD pending-byte ioctl; NIO, timezone and disk space remain unported; process support is limited separately'}
    evidence['processAdapter'] = {'source': str(root / 'native/libjava/orbis_process.c'),
        'sourceSha256': sha(root / 'native/libjava/orbis_process.c'), 'overlays': process_overlays,
        'header': str(source / 'src/java.base/unix/native/libjava/ProcessHandleImpl_unix.h'),
        'headerSha256': sha(source / 'src/java.base/unix/native/libjava/ProcessHandleImpl_unix.h'),
        'object': next(unit['object'] for unit in units if Path(unit['source']).name == 'ProcessHandleImpl_bsd.c'),
        'objectSha256': next(unit['objectSha256'] for unit in units if Path(unit['source']).name == 'ProcessHandleImpl_bsd.c'),
        'consoleTested': False, 'jniExecuted': False,
        'scope': 'Self PID/parent only; optional Info metadata unavailable; enumeration and foreign-process inspection unsupported'}
    if not objects:
        raise RuntimeError('No libjava units compiled')
    archive = out / 'libjava-orbis-components.a'
    if archive.exists():
        archive.unlink()  # Recreate this single output; never retain stale members.
    run([llvm / 'llvm-ar.exe', 'rcs', archive, *objects], 'archive-components').check_returncode()
    exports = run([llvm / 'llvm-nm.exe', '--defined-only', archive], 'defined-symbols')
    exports.check_returncode()
    jni = sorted(set(re.findall(r'\bT\s+(Java_\S+)\s*$', exports.stdout, re.M)))
    jvm = root / 'build/openjdk-ps4/libjvm-link-attempt.so'
    jvm_report = json.loads((root / 'artifacts/openjdk-native-link.json').read_text())
    if sha(jvm) != jvm_report['strictSharedLibraryCandidateSha256'] or jvm_report['strictSharedLibraryLink']['exitCode']:
        raise ValueError('JVM ELF candidate differs from its strict link report')
    math_report = json.loads((root / 'artifacts/openjdk-native-compile.json').read_text())['fdlibm']
    math = Path(math_report['archive'])
    if sha(math) != math_report['sha256']:
        raise ValueError('fdlibm differs from its component build')
    linked = run([llvm / 'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined', '--error-limit=0',
        '--whole-archive', archive, '--no-whole-archive', math, jvm, '-L' + str(sdk / 'lib'),
        '-lc', '-lkernel', sdk / 'lib/libclang_rt.builtins-x86_64.a', '-o', out / 'libjava-link-attempt.so'],
        'strict-link')
    unresolved = sorted(set(re.findall(r'undefined symbol: (\S+)', linked.stderr)))
    license_path = pinned(source / 'LICENSE')
    notices = 'OpenJDK native libjava research components\nSource: ' + lock['repository'] + '\nCommit: ' + lock['commit'] + '\n\n'
    notices += license_path.read_text(encoding='utf-8') + '\n'
    for path in native_sources:
        text = path.read_text(encoding='utf-8')
        notices += '\n' + path.relative_to(source).as_posix() + '\n' + text[:text.index('*/') + 2] + '\n'
    (out / 'source-notices.txt').write_text(notices, encoding='utf-8')
    evidence.update(status='compiled_components', archive=str(archive), archiveSha256=sha(archive),
        staticNative=args.static_native,
        selectedUnits=len(units), compiledUnits=sum(unit['compiled'] for unit in units), adapterUnits=2,
        replacedUnits=1, jniExports=jni,
        strictLinkExitCode=linked.returncode, undefinedSymbols=unresolved,
        strictSharedLibraryCandidate=str(out / 'libjava-link-attempt.so') if linked.returncode == 0 else None,
        strictSharedLibraryCandidateSha256=sha(out / 'libjava-link-attempt.so') if linked.returncode == 0 else None,
        jvmCandidateSha256=sha(jvm), fdlibmSha256=sha(math),
        sourceNotices={'path': str(out / 'source-notices.txt'), 'sha256': sha(out / 'source-notices.txt')},
        hostHeaderGenerator={'javaCompiler': str(jdk / 'bin/javac.exe'), 'sha256': sha(jdk / 'bin/javac.exe'),
                             'purpose': 'Compile pinned Java declarations for JNI headers only; not an Orbis image'},
        generatedHeaders=[{'path': str(path), 'sha256': sha(path)} for path in sorted(generated.glob('*.h'))],
        limitations=['Native stat/signals/platform methods require Orbis integration',
                     'Process enumeration and foreign-process inspection explicitly unsupported; CPU/start time, command and UID unknown',
                     'Component archive and strict ELF attempt are not a usable libjava PRX',
                     'No Java/JNI or class-library execution on console'])
except Exception as error:
    evidence.update(status='blocked', error=str(error))
finally:
    evidence.update(inputs=list(inputs.values()), commands=commands, units=units)
    data = json.dumps(evidence, indent=2) + '\n'
    (out / 'build-evidence.json').write_text(data, encoding='utf-8')
    (root / ('artifacts/libjava-embedded-build.json' if args.static_native
             else 'artifacts/libjava-native-build.json')).write_text(data, encoding='utf-8')
print(json.dumps({key: evidence.get(key) for key in ('status', 'selectedUnits', 'compiledUnits',
    'strictLinkExitCode', 'undefinedSymbols', 'error', 'usableLibjava')}))
if evidence['status'] == 'blocked':
    raise SystemExit(1)
