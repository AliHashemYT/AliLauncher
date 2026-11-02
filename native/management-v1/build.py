"""Build pinned java.management classes/image and unchanged OpenJDK Orbis natives.

This produces a candidate, not a console result. Existing delivered probes and
their two-module images are never overwritten.
"""
from datetime import datetime, timezone
import hashlib, json, os, re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SOURCE = ROOT / '.deps/openjdk17-bsd'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
JDK = ROOT / '.deps/jdk-17.0.16+8'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SDK = ROOT / '.deps/openorbis-0.5.4'
REPORT = ROOT / 'artifacts/java-management-build-v1.json'

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)

def main():
    if REPORT.exists(): raise ValueError('Refusing to replace completed management build')
    out = Path('D:/PS4-Java-Builds/java-management-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []
    env = dict(os.environ)
    for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(name, None)
    def bind(path, expected=None):
        row = binding(path)
        if expected and any(row[k] != expected[k] for k in ('path', 'sha256')):
            raise ValueError('Input changed: ' + str(path))
        inputs[row['path']] = row
        return row
    def run(command, name, response=False):
        command = list(map(str, command)); bind(command[0])
        execution = command
        if response:
            rsp = out / (name + '.rsp')
            rsp.write_text('\n'.join('"' + s.replace('\\', '/').replace('"', '\\"') + '"' for s in command[1:]) + '\n')
            bind(rsp); execution = [command[0], '@' + str(rsp)]
        result = subprocess.run(execution, capture_output=True, text=True, errors='replace', env=env, timeout=180)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr)
        commands.append(dict(name=name, command=command, executionCommand=execution, exitCode=result.returncode, log=bind(log)))
        if result.returncode: raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout
    git = ['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE)]
    # Git is a host tool, not a file path in the commands helper.
    tree = subprocess.check_output([*git, 'ls-tree', '-r', PIN], text=True)
    blobs = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2] for line in tree.splitlines()}
    def pinned(path):
        path = Path(path).resolve(); relative = path.relative_to(SOURCE).as_posix()
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        if blobs.get(relative) != blob: raise ValueError('Unpinned source: ' + relative)
        return bind(path)
    bind(__file__)
    prior_path = ROOT / 'artifacts/openjdk-unsupported-image.json'; bind(prior_path)
    prior = json.loads(prior_path.read_text())
    assert prior['sourceCommit'] == PIN and prior['hostClassesCopied'] is False
    for field in ('runtimeImage', 'javaBaseJmod', 'unsupportedJmod'): bind(prior[field]['path'], prior[field])
    sources = sorted((SOURCE / 'src/java.management/share/classes').rglob('*.java'))
    assert len(sources) == 330
    for source in sources: pinned(source)
    for notice in ('LICENSE', 'ADDITIONAL_LICENSE_INFO', 'ASSEMBLY_EXCEPTION'): pinned(SOURCE / notice)
    classes = out / 'classes/java.management'; classes.mkdir(parents=True)
    headers = out / 'headers'; headers.mkdir()
    module_path = Path(prior['unsupportedJmod']['path']).parent
    assert sorted(p.name for p in module_path.glob('*.jmod')) == ['java.base.jmod', 'jdk.unsupported.jmod']
    run([JDK / 'bin/javac.exe', '--system', 'none', '--module-path', module_path,
        '-source', '17', '-target', '17', '-encoding', 'UTF-8', '-XDstringConcat=inline',
        '-h', headers, '-d', classes, *sources], 'compile-management', response=True)
    generated_classes = [bind(p) for p in sorted(classes.rglob('*.class'))]
    for header in headers.glob('*.h'): bind(header)
    jmods = out / 'jmods'; jmods.mkdir()
    for name, field in (('java.base', 'javaBaseJmod'), ('jdk.unsupported', 'unsupportedJmod')):
        shutil.copyfile(prior[field]['path'], jmods / (name + '.jmod')); bind(jmods / (name + '.jmod'))
    jmod = jmods / 'java.management.jmod'
    run([JDK / 'bin/jmod.exe', 'create', '--class-path', classes, '--target-platform', 'freebsd-amd64',
        '--date', '2026-07-21T00:00:00Z', jmod], 'jmod-management'); bind(jmod)
    for suffix in ('a', 'b'):
        run([JDK / 'bin/jlink.exe', '--module-path', jmods, '--add-modules', 'java.base,jdk.unsupported,java.management',
            '--output', out / ('image-' + suffix), '--endian', 'little', '--disable-plugin', 'generate-jli-classes',
            '--no-man-pages', '--no-header-files'], 'link-image-' + suffix)
        run([JDK / 'bin/jimage.exe', 'verify', out / ('image-' + suffix) / 'lib/modules'], 'verify-image-' + suffix)
    first, second = out / 'image-a/lib/modules', out / 'image-b/lib/modules'
    assert binding(first)['sha256'] == binding(second)['sha256']
    verifier = HERE / 'image-verify.java'; bind(verifier)
    exports = ['--add-exports', 'java.base/jdk.internal.jimage=ALL-UNNAMED']
    run([JDK / 'bin/javac.exe', *exports, '-d', out / 'tools', verifier], 'compile-image-verifier')
    audits = [json.loads(run([JDK / 'bin/java.exe', *exports, '-cp', out / 'tools', 'ManagementImageVerifier',
        out / ('image-' + suffix) / 'lib/modules', prior['runtimeImage']['path'], classes], 'audit-image-' + suffix)) for suffix in ('a', 'b')]
    assert audits[0] == audits[1] and audits[0]['status'] == 'passed'
    probe = HERE / 'ManagementProbe.java'; bind(probe)
    run([JDK / 'bin/javac.exe', '--system', 'none', '--module-path', jmods, '--add-modules', 'java.management',
        '-source', '17', '-target', '17', '-XDstringConcat=inline', '-d', out / 'probe', probe], 'compile-management-probe')
    reference = json.loads(run([JDK / 'bin/java.exe', '--limit-modules', 'java.base,jdk.unsupported,java.management',
        '--patch-module', 'java.management=' + str(classes), '-cp', out / 'probe', 'ManagementProbe'], 'host-management-probe'))
    assert reference == dict(status='passed', checks=19)
    template = SOURCE / 'src/java.base/share/native/include/classfile_constants.h.template'
    version = SOURCE / 'make/conf/version-numbers.conf'
    pinned(template); pinned(version)
    constants = template.read_text()
    for suffix in ('MAJOR', 'MINOR'):
        value = re.search(r'^DEFAULT_VERSION_CLASSFILE_' + suffix + r'=(\d+)', version.read_text(), re.M).group(1)
        constants = constants.replace('@@VERSION_CLASSFILE_' + suffix + '@@', value)
    (headers / 'classfile_constants.h').write_text(constants); bind(headers / 'classfile_constants.h')
    includes = [headers, SOURCE / 'src/java.base/share/native/include', SOURCE / 'src/java.base/unix/native/include',
        SOURCE / 'src/hotspot/share/include', SOURCE / 'src/hotspot/os/posix/include',
        SOURCE / 'src/java.base/share/native/libjava', SOURCE / 'src/java.base/unix/native/libjava',
        SOURCE / 'src/java.management/share/native/libmanagement']
    native_sources = sorted((SOURCE / 'src/java.management/share/native/libmanagement').glob('*.c'))
    assert len(native_sources) == 9
    objects = []
    flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c11', '-O2', '-g', '-fPIC', '-ffunction-sections',
        '-fdata-sections', '-fno-stack-protector', '-D__ORBIS__=1', '-D_GNU_SOURCE=1', '-D_ALLBSD_SOURCE=1',
        '-DSTATIC_BUILD=1', '-DLIBRARY_NAME=management', '-isysroot', SDK, '-isystem', SDK / 'include']
    for directory in includes: flags += ['-I', directory]
    for source in native_sources:
        pinned(source); obj = out / (source.stem + '.o')
        run([LLVM / 'clang.exe', *flags, '-H', '-c', source, '-o', obj], 'compile-native-' + source.stem)
        for line in Path(commands[-1]['log']['path']).read_text().splitlines():
            match = re.fullmatch(r'\.+ (.+)', line)
            if match:
                dep = Path(match[1]).resolve()
                if dep.is_relative_to(SOURCE): pinned(dep)
                else: bind(dep)
        raw = obj.read_bytes(); assert raw[:6] == b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20], 'little') == 62
        objects.append(bind(obj))
    archive = out / 'libmanagement-orbis.a'
    run([LLVM / 'llvm-ar.exe', 'rcs', archive, *[obj['path'] for obj in objects]], 'archive-management')
    symbols = run([LLVM / 'llvm-nm.exe', '--extern-only', '--defined-only', '--format=posix', archive], 'native-defined-symbols')
    native_names = sorted({line.split()[0] for line in symbols.splitlines() if len(line.split()) >= 2 and line.split()[1] == 'T' and (line.startswith('Java_') or line.startswith('JNI_OnLoad_'))})
    required = set()
    for path in headers.glob('*.h'):
        required.update(re.findall(r'JNICALL\s+(Java_\w+)\s*\(', path.read_text()))
    assert set(native_names) == required | {'JNI_OnLoad_management', 'JNI_OnLoad_dynamic_management'}, (sorted(required - set(native_names)), sorted(set(native_names) - required))
    # STATIC_BUILD emits a dynamic wrapper too; only the exact built-in load
    # name belongs in the static VM registry, as with the existing libraries.
    native_names.remove('JNI_OnLoad_dynamic_management')
    report = dict(schema=1, status='built_source_management_image_and_orbis_natives', sourceCommit=PIN, outputDirectory=str(out),
        sourceFiles=len(sources), classFiles=generated_classes, nativeSourceFiles=len(native_sources), objects=objects,
        archive=bind(archive), nativeBindings=native_names, runtimeImage=bind(first), managementJmod=bind(jmod),
        baselineImage=prior['runtimeImage'], imageAudit=audits[0], independentlyLinkedImagesIdentical=True,
        hostReference=reference, hostReferenceUses='Source-built java.management classes with host JVM/native management implementation; not Orbis native execution',
        nativeSourcesUnchanged=True, hostClassesCopied=False, consoleTested=False, nativePlay=False,
        commands=commands, inputs=list(inputs.values()),
        scope='Pinned BSD OpenJDK17 source module and all nine libmanagement C units compiled for Orbis. Native registry/link integration and console execution remain required.')
    REPORT.write_text(json.dumps(report, indent=2) + '\n'); (out / 'report.json').write_bytes(REPORT.read_bytes())
    print(json.dumps(dict(status=report['status'], classes=len(generated_classes), nativeBindings=len(native_names), report=str(REPORT))))

if __name__ == '__main__': main()
