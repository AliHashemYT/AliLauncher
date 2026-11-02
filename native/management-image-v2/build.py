"""Rebuild the three-module image with the pinned bootstrap-loader mapping.

All old image/build receipts are immutable. Only the generated ModuleLoaderMap
class family may change; every other non-jlink-generated resource is compared.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SOURCE = ROOT / '.deps/openjdk17-bsd'
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
REPORT = ROOT / 'artifacts/java-management-image-v2.json'
MODULES = ['java.base', 'java.management', 'jdk.unsupported']
FAMILY = {'jdk/internal/module/ModuleLoaderMap.class',
          'jdk/internal/module/ModuleLoaderMap$Mapper.class',
          'jdk/internal/module/ModuleLoaderMap$Modules.class'}


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def main():
    assert not REPORT.exists(), 'Refusing to replace completed image receipt'
    out = Path('D:/PS4-Java-Builds/java-management-image-v2') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False)
    inputs, commands = {}, []
    env = dict(os.environ)
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)

    def bind(path, expected=None):
        row = binding(path)
        if expected:
            assert row['sha256'] == expected['sha256'] and ('bytes' not in expected or row['bytes'] == expected['bytes']), str(path)
        inputs[row['path']] = row
        return row

    def run(command, name, rejected=False):
        command = list(map(str, command))
        bind(command[0])
        result = subprocess.run(command, capture_output=True, text=True, errors='replace', env=env, timeout=180)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append(dict(name=name, command=command, exitCode=result.returncode, log=bind(log)))
        assert (result.returncode != 0) if rejected else (result.returncode == 0), str(log)
        return result.stdout + result.stderr

    git = ['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE)]
    tree = subprocess.check_output([*git, 'ls-tree', '-r', PIN], text=True)
    blobs = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2] for line in tree.splitlines()}

    def pinned(path):
        path = Path(path).resolve()
        relative = path.relative_to(SOURCE).as_posix()
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert blobs.get(relative) == blob, relative
        return bind(path)

    bind(__file__)
    previous_path = ROOT / 'artifacts/java-management-build-v1.json'
    previous = json.loads(previous_path.read_text(encoding='utf-8'))
    bind(previous_path)
    assert previous['sourceCommit'] == PIN and previous['hostClassesCopied'] is False
    for row in previous['classFiles']:
        bind(row['path'], row)
    assert len(previous['classFiles']) == 479
    for field in ('runtimeImage', 'archive', 'managementJmod'):
        bind(previous[field]['path'], previous[field])
    prior_path = ROOT / 'artifacts/openjdk-unsupported-image.json'
    bind(prior_path)
    prior = json.loads(prior_path.read_text(encoding='utf-8'))
    for field in ('javaBaseJmod', 'unsupportedJmod'):
        bind(prior[field]['path'], prior[field])
    session_path = ROOT / 'artifacts/gpu-java-window-build-1.27.json'
    bind(session_path)
    session = json.loads(session_path.read_text(encoding='utf-8'))
    jar = session['managementJar']
    bind(jar['path'], jar)

    generator = SOURCE / 'make/jdk/src/classes/build/tools/module/GenModuleLoaderMap.java'
    template = SOURCE / 'src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java'
    config = SOURCE / 'make/conf/module-loader-map.conf'
    for path in (generator, template, config,
                 SOURCE / 'src/hotspot/share/classfile/modules.cpp',
                 SOURCE / 'src/hotspot/share/runtime/thread.cpp'):
        pinned(path)
    # The target's selected modules all belong to the pinned BOOT_MODULES list.
    boot = config.read_text(encoding='utf-8').split('BOOT_MODULES=', 1)[1].split('PLATFORM_MODULES', 1)[0]
    assert all(re.search(r'\b' + re.escape(name) + r'\b', boot) for name in MODULES)
    tools = out / 'tools'
    generated = out / 'gensrc/jdk/internal/module/ModuleLoaderMap.java'
    generated.parent.mkdir(parents=True)
    run([JDK / 'bin/javac.exe', '-d', tools, generator], 'compile-pinned-generator')
    run([JDK / 'bin/java.exe', '-cp', tools, 'build.tools.module.GenModuleLoaderMap',
         '-boot', ','.join(MODULES), '-o', generated, template], 'generate-module-loader-map')
    raw = generated.read_text(encoding='utf-8')
    empty = 'Set.of(new String[] { "" });'
    assert raw.count(empty) == 1
    # The upstream generator's empty placeholder is a single empty-name entry.
    # For this restricted image there are no platform modules: normalize that
    # generated sentinel to the empty array without altering upstream sources.
    generated.write_text(raw.replace(empty, 'Set.of(new String[] { });'), encoding='utf-8')
    generated_binding = bind(generated)
    base_classes = Path(prior['javaBaseJmod']['path']).parent.parent / 'classes/java.base'
    assert base_classes.is_dir()
    for path in sorted(base_classes.rglob('*.class')):
        bind(path)
    classes = out / 'classes/java.base'
    run([JDK / 'bin/javac.exe', '--system', 'none', '--module-path', Path(prior['javaBaseJmod']['path']).parent,
         '--add-modules', 'java.base', '--patch-module',
         'java.base=' + os.pathsep.join((str(base_classes), str(out / 'gensrc'))), '-source', '17', '-target', '17',
         '-XDstringConcat=inline', '-d', classes, generated], 'compile-source-loader-map')
    compiled = {path.relative_to(classes).as_posix(): bind(path) for path in classes.rglob('*.class')}
    assert set(compiled) == FAMILY, compiled

    extracted = out / 'base-jmod-extracted'
    run([JDK / 'bin/jmod.exe', 'extract', '--dir', extracted, prior['javaBaseJmod']['path']], 'extract-source-base-jmod')
    with zipfile.ZipFile(prior['javaBaseJmod']['path']) as source_jmod:
        old_family = out / 'old-loader-map'
        for local in FAMILY:
            path = old_family / local
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source_jmod.read('classes/' + local))
            bind(path)
        for name in source_jmod.namelist():
            if name.endswith('/'):
                continue
            assert source_jmod.read(name) == (extracted / name).read_bytes()
    for local, row in compiled.items():
        shutil.copyfile(row['path'], extracted / 'classes' / local)
    jmods = out / 'jmods'
    jmods.mkdir()
    base_jmod = jmods / 'java.base.jmod'
    run([JDK / 'bin/jmod.exe', 'create', '--class-path', extracted / 'classes',
         '--target-platform', 'freebsd-amd64', '--module-version', '17.0.20',
         '--libs', extracted / 'lib', '--config', extracted / 'conf',
         '--legal-notices', extracted / 'legal', '--date', '2026-07-21T00:00:00Z', base_jmod],
        'create-updated-source-base-jmod')
    with zipfile.ZipFile(prior['javaBaseJmod']['path']) as old, zipfile.ZipFile(base_jmod) as new:
        assert set(old.namelist()) == set(new.namelist())
        changes = {name for name in old.namelist() if old.read(name) != new.read(name)}
        assert changes <= {'classes/' + name for name in FAMILY} and changes
        jmod_preserved = len(old.namelist()) - len(changes)
    bind(base_jmod)
    for name, row in (('jdk.unsupported', prior['unsupportedJmod']), ('java.management', previous['managementJmod'])):
        destination = jmods / (name + '.jmod')
        shutil.copyfile(row['path'], destination)
        assert bind(destination)['sha256'] == row['sha256']
    for suffix in ('a', 'b'):
        run([JDK / 'bin/jlink.exe', '--module-path', jmods, '--add-modules', ','.join(MODULES),
             '--output', out / ('image-' + suffix), '--endian', 'little',
             '--disable-plugin', 'generate-jli-classes', '--no-man-pages', '--no-header-files'], 'link-image-' + suffix)
        run([JDK / 'bin/jimage.exe', 'verify', out / ('image-' + suffix) / 'lib/modules'], 'verify-image-' + suffix)
    image = bind(out / 'image-a/lib/modules')
    assert bind(out / 'image-b/lib/modules')['sha256'] == image['sha256']
    helper = HERE / 'ImageAndLoaderReference.java'
    bind(helper)
    exports = ['--add-exports', 'java.base/jdk.internal.jimage=ALL-UNNAMED',
               '--add-exports', 'java.base/jdk.internal.loader=ALL-UNNAMED',
               '--add-exports', 'java.base/jdk.internal.module=ALL-UNNAMED']
    run([JDK / 'bin/javac.exe', *exports, '-d', tools, helper], 'compile-image-loader-reference')
    audits = []
    for suffix in ('a', 'b'):
        audits.append(json.loads(run([JDK / 'bin/java.exe', *exports, '-cp', tools, 'ImageAndLoaderReference',
            out / ('image-' + suffix) / 'lib/modules', previous['runtimeImage']['path'], classes, old_family],
            'audit-image-and-actual-loader-' + suffix)))
    assert audits[0] == audits[1]
    assert audits[0]['status'] == 'passed' and audits[0]['bootModules'] == MODULES
    # Real host boot phase2 consumes the old/new generated class family. The
    # original map must reproduce prohibited java.lang.management, while the
    # new map must boot and pass the existing unchanged 19-check Java probe.
    boot_args = [JDK / 'bin/java.exe', '--limit-modules', ','.join(MODULES),
                 '--add-modules', ','.join(MODULES), '--patch-module']
    failed = run([*boot_args, 'java.base=' + str(old_family), '-cp', jar['path'], 'ManagementProbe'],
                 'old-map-real-host-startup-rejection', rejected=True)
    assert 'prohibited package name: java.lang.management' in failed, failed
    success = json.loads(run([*boot_args, 'java.base=' + str(classes), '-cp', jar['path'], 'ManagementProbe'],
                             'new-map-real-host-startup-success'))
    assert success == dict(status='passed', checks=19)
    report = dict(schema=1, status='built_source_management_image_with_verified_bootstrap_loader_map',
        sourceCommit=PIN, outputDirectory=str(out), previousBuild=bind(previous_path),
        previousRuntimeImage=previous['runtimeImage'], runtimeImage=image,
        javaBaseJmod=bind(base_jmod), managementJmod=previous['managementJmod'],
        unsupportedJmod=prior['unsupportedJmod'], generatedSource=generated_binding,
        loaderMapClasses=list(compiled.values()), loaderMapChangedJmodEntries=sorted(changes),
        preservedJmodEntries=jmod_preserved, bootstrapModules=MODULES, platformModules=[],
        emptyPlatformSentinelNormalization='Generated empty-name placeholder replaced with an empty array; pinned generator and template unchanged',
        imageAudit=audits[0], independentlyLinkedImagesIdentical=True,
        oldMapHostStartupRejectedForProhibitedManagementPackage=True,
        newMapHostStartupAndManagementProbe=success,
        reusedManagementClassFiles=479, reusedManagementNativeArchive=previous['archive'],
        reusedManagementJar=jar, hostClassesCopied=False, consoleTested=False, nativePlay=False,
        commands=commands, inputs=list(inputs.values()),
        scope='Source-derived image loader metadata fix. Host boot reproduction is not Orbis execution or a console success.')
    REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status=report['status'], report=str(REPORT), runtimeImage=image, audit=audits[0])))


if __name__ == '__main__':
    main()
