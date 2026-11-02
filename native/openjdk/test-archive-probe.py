#!/usr/bin/env python3
"""Execute the isolated, source-built-api archive fixture on desktop Java17.

Original Java/class/JAR inputs remain unchanged. Rejection JARs and classpath
directories are isolated PC fixtures, never console deliverables. The desktop
JDK supplies the executing runtime and its native compression/filesystem code.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[2]
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
PAYLOAD = bytes((i * 17 + 13) & 255 for i in range(4096))
NAMES = ('META-INF/MANIFEST.MF', 'Ps4ArchiveDependency.class', 'payload/stored.bin', 'payload/deflated.bin')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def binding(path, expected=None):
    path = Path(path).resolve()
    value = {'path': str(path), 'bytes': path.stat().st_size,
             'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    if expected is not None:
        require(type(expected) is dict and value == expected, 'Bound input changed: ' + str(path))
    return value


def verify_report(report):
    require(type(report.get('schema')) is int and report['schema'] == 1 and report.get('status') == 'compiled' and
            report.get('sourceCommit') == PIN and
            all(report.get(key) is False for key in ('bytecodeExecuted', 'consoleTested', 'orbisRuntimeCompatible')),
            'Archive build provenance or PC/console scope mismatch')
    require(type(report.get('expectedArchiveBytes')) is int and report['expectedArchiveBytes'] == 8192 and
            type(report.get('expectedClasspathResult')) is int and report['expectedClasspathResult'] == 900 and
            report.get('methods') == {'runArchiveRead': '(Ljava/lang/String;)I', 'runClasspathLoad': '(Ljava/lang/String;)I'},
            'Archive/classpath method contract mismatch')
    records = [report[key] for key in ('builder', 'probeClass', 'dependencyClass', 'fixtureJar',
                                      'runtimeImage', 'runtimeImageBuildReport', 'javac')]
    require(type(report.get('sources')) is list and len(report['sources']) == 2, 'Expected two isolated Java sources')
    records += report['sources']
    for record in records:
        binding(record['path'], record)
    require([Path(row['path']).name for row in report['sources']] == ['archive-bootstrap.java', 'archive-dependency.java'],
            'Unexpected archive sources')
    for key, name in (('probeClass', 'Ps4JavaArchiveProbe.class'), ('dependencyClass', 'Ps4ArchiveDependency.class')):
        path = Path(report[key]['path'])
        require(path.name == name and path.read_bytes()[:8] == bytes.fromhex('cafebabe0000003d') and
                [child.name for child in path.parent.glob('*.class')] == [name],
                'Class files are not isolated Java17 outputs: ' + key)
    require(Path(report['probeClass']['path']).parent.resolve() != Path(report['dependencyClass']['path']).parent.resolve(),
            'Dependency leaked into the probe compilation directory')
    commands = report.get('compileCommands')
    require(type(commands) is list and len(commands) == 2, 'Expected isolated source-built-api compilation commands')
    for command, source, key in zip(commands, report['sources'], ('probeClass', 'dependencyClass')):
        require(type(command) is list and command[command.index('--system') + 1] == 'none' and
                command[command.index('--add-modules') + 1] == 'java.base' and
                command[command.index('-source') + 1] == command[command.index('-target') + 1] == '17' and
                Path(command[command.index('-d') + 1]).resolve() == Path(report[key]['path']).parent.resolve() and
                Path(command[-1]).resolve() == Path(source['path']).resolve() and
                Path(command[0]).resolve() == Path(report['javac']['path']).resolve(),
                'Compilation used a different source/API/output contract')
    with zipfile.ZipFile(report['fixtureJar']['path']) as jar:
        entries = jar.infolist()
        require(tuple(row.filename for row in entries) == NAMES and len(set(NAMES)) == len(entries) and
                [row.compress_type for row in entries] == [0, 8, 0, 8] and
                jar.read(NAMES[1]) == Path(report['dependencyClass']['path']).read_bytes() and
                jar.read(NAMES[2]) == jar.read(NAMES[3]) == PAYLOAD and jar.testzip() is None,
                'Archive entry/dependency/compression/payload binding mismatch')
        require(report.get('entries') == [{'name': row.filename, 'bytes': row.file_size, 'compression': row.compress_type}
                                         for row in entries], 'Archive inventory differs from built bytes')
    image = json.loads(Path(report['runtimeImageBuildReport']['path']).read_text(encoding='utf-8'))
    require(image.get('status') == 'built_candidate' and image.get('sourceCommit') == PIN and
            image.get('imageClassVerification', {}).get('status') == 'passed' and
            report['runtimeImage'] == image.get('runtimeImage'), 'Source-built API image report mismatch')
    require(all(Path(command[command.index('--module-path') + 1]).resolve() ==
                (Path(image['directory']) / 'classes').resolve() for command in commands),
            'Compilation module path differs from source-built java.base')
    return records


def source_path(uri):
    parsed = urlsplit(uri)
    require(parsed.scheme == 'file' and parsed.netloc in ('', 'localhost'), 'Unexpected class-load source URI')
    path = unquote(parsed.path)
    if re.match(r'^/[A-Za-z]:/', path):
        path = path[1:]
    return Path(path).resolve()


def write_jar(path, entries):
    with zipfile.ZipFile(path, 'w') as jar:
        for name, data, method in entries:
            info = zipfile.ZipInfo(name, (2026, 7, 21, 0, 0, 0))
            info.compress_type, info.external_attr = method, 0o100644 << 16
            jar.writestr(info, data)


def main():
    report_path = ROOT / 'artifacts/openjdk-runtime-archive-probe.json'
    report_record = binding(report_path)
    report = json.loads(report_path.read_text(encoding='utf-8'))
    records = [report_record, binding(Path(__file__)), *verify_report(report)]
    java, javac = JDK / 'bin/java.exe', JDK / 'bin/javac.exe'
    records += [binding(path) for path in (java, javac, JDK / 'bin/server/jvm.dll', JDK / 'release')]
    env = os.environ.copy()
    for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(name, None)
    output = Path('D:/PS4-Java-Builds/archive-reference') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    version_command = [str(java), '-version']
    version = subprocess.run(version_command, env=env, capture_output=True, text=True, timeout=15)
    (output / 'java-version.log').write_text(version.stdout + version.stderr, encoding='utf-8')
    require(version.returncode == 0 and re.search(r'\bversion "17\.0\.16', version.stderr), 'Expected bound desktop JDK17')
    commands = [{'name': 'desktop-java-version', 'command': version_command, 'exitCode': version.returncode,
                 'log': binding(output / 'java-version.log')}]
    checks = {'isolated_source_built_api_inputs_verified': True, 'desktop_jdk17_verified': True}
    for label, mutate in (
            ('reject_changed_probe_hash', lambda value: value['probeClass'].update(sha256='0' * 64)),
            ('reject_changed_dependency_hash', lambda value: value['dependencyClass'].update(sha256='0' * 64)),
            ('reject_changed_archive_hash', lambda value: value['fixtureJar'].update(sha256='0' * 64)),
            ('reject_wrong_source_commit', lambda value: value.update(sourceCommit='0' * 40)),
            ('reject_false_console_claim', lambda value: value.update(consoleTested=True))):
        value = deepcopy(report)
        mutate(value)
        try:
            verify_report(value)
        except ValueError:
            checks[label] = True
        else:
            raise ValueError('Malformed archive provenance was accepted: ' + label)
    probe = Path(report['probeClass']['path']).resolve()
    dependency = Path(report['dependencyClass']['path']).read_bytes()
    fixture = Path(report['fixtureJar']['path']).resolve()
    with zipfile.ZipFile(fixture) as jar:
        entries = [(row.filename, jar.read(row), row.compress_type) for row in jar.infolist()]
    cases = {}

    def execute(name, archive, classpath, rejection=None, expected_source=None):
        directory = output / name
        directory.mkdir()
        command = [str(java), '-Xint', '-Xmx64m', '-Xlog:class+load=info:file=class-load.log:uptime,level,tags',
                   '-cp', os.pathsep.join(str(Path(path).resolve()) for path in classpath), 'Ps4JavaArchiveProbe', str(archive)]
        run = subprocess.run(command, env=env, cwd=directory, capture_output=True, text=True, timeout=20)
        log_path = directory / 'execute.log'
        log_path.write_text(run.stdout + run.stderr, encoding='utf-8')
        load_log = directory / 'class-load.log'
        sources = re.findall(r'\bPs4ArchiveDependency source: ([^\r\n]+)', load_log.read_text(encoding='utf-8'))
        if rejection is None:
            require(run.returncode == 0 and run.stdout.strip() == 'ARCHIVE_PASS 8192 900' and not run.stderr,
                    'Original desktop archive/classpath fixture failed')
        else:
            require(run.returncode != 0 and not run.stdout and rejection in run.stderr,
                    'Rejection fixture was accepted or failed for another reason: ' + name)
        if expected_source is None:
            require(not sources, 'Rejected archive unexpectedly loaded dependency: ' + name)
        else:
            require(len(sources) == 1 and source_path(sources[0]) == Path(expected_source).resolve(),
                    'Dependency source isolation mismatch: ' + name)
        row = {'status': 'passed', 'desktopFixture': True, 'expected': 'success' if rejection is None else 'rejected',
               'exitCode': run.returncode, 'stdout': run.stdout.strip(), 'expectedExceptionText': rejection,
               'classPath': [str(Path(path).resolve()) for path in classpath], 'argumentArchive': binding(archive),
               'classLoadSource': sources[0] if sources else None,
               'executedProbe': report['probeClass'], 'log': binding(log_path), 'classLoadLog': binding(load_log)}
        row['classpathFiles'] = [binding(path) for location in classpath if Path(location).is_dir()
                                 for path in sorted(Path(location).glob('*.class'))]
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as jar:
                row['dependencyEntrySha256'] = (hashlib.sha256(jar.read(NAMES[1])).hexdigest()
                                               if NAMES[1] in jar.namelist() else None)
        cases[name] = row
        commands.append({'name': 'execute-' + name, 'command': command, 'exitCode': run.returncode, 'log': row['log']})

    execute('original_compressed_dependency_and_payloads', fixture, [probe.parent, fixture], expected_source=fixture)
    malformed = output / 'malformed.jar'
    malformed.write_bytes(b'PC malformed ZIP rejection fixture')
    execute('malformed_archive', malformed, [probe.parent, malformed], 'java.util.zip.ZipException')
    for name, entry_name in (('wrong_stored_payload', NAMES[2]), ('wrong_deflated_payload', NAMES[3])):
        changed = [(name_, bytes([data[0] ^ 1]) + data[1:] if name_ == entry_name else data, method)
                   for name_, data, method in entries]
        archive = output / (name + '.jar')
        write_jar(archive, changed)
        execute(name, archive, [probe.parent, archive], 'Archive payload mismatch')
    for name, entry_name in (('missing_stored_payload', NAMES[2]), ('missing_deflated_payload', NAMES[3])):
        changed = [(name_ + '.absent' if name_ == entry_name else name_, data, method) for name_, data, method in entries]
        archive = output / (name + '.jar')
        write_jar(archive, changed)
        execute(name, archive, [probe.parent, archive], 'Fixture compression mismatch')
    wrong_method = output / 'wrong-compression.jar'
    write_jar(wrong_method, [(name, data, 8 if name == NAMES[2] else method) for name, data, method in entries])
    execute('wrong_compression_method', wrong_method, [probe.parent, wrong_method], 'Fixture compression mismatch')
    corrupt_crc = output / 'wrong-crc.jar'
    raw = bytearray(fixture.read_bytes())
    position, found = 0, False
    while True:
        position = raw.find(b'PK\x01\x02', position)
        if position < 0:
            break
        name_length = int.from_bytes(raw[position + 28:position + 30], 'little')
        name = bytes(raw[position + 46:position + 46 + name_length]).decode()
        if name == NAMES[2]:
            raw[position + 16:position + 20] = bytes(4)
            found = True
            break
        position += 4
    require(found, 'Stored CRC mutation target was absent')
    corrupt_crc.write_bytes(raw)
    execute('wrong_payload_crc', corrupt_crc, [probe.parent, corrupt_crc], 'Archive CRC mismatch')
    absent = output / 'missing-dependency.jar'
    write_jar(absent, [(name + '.absent' if name == NAMES[1] else name, data, method) for name, data, method in entries])
    execute('missing_jar_dependency', absent, [probe.parent, absent], 'java.lang.ClassNotFoundException: Ps4ArchiveDependency')
    execute('dependency_not_on_classpath', fixture, [probe.parent], 'java.lang.ClassNotFoundException: Ps4ArchiveDependency')
    alternate = output / 'alternate-origin.jar'
    alternate.write_bytes(fixture.read_bytes())
    execute('wrong_jar_source_origin', fixture, [probe.parent, alternate],
            'Dependency did not originate in fixture JAR', expected_source=alternate)
    leaked = output / 'leaked-classes'
    leaked.mkdir()
    (leaked / probe.name).write_bytes(probe.read_bytes())
    (leaked / 'Ps4ArchiveDependency.class').write_bytes(dependency)
    execute('dependency_leaked_into_class_directory', fixture, [leaked, fixture],
            'Dependency did not originate in fixture JAR', expected_source=leaked)
    # A single bipush literal in the otherwise identical rejection class changes
    # compute(117) from900 to901; the original Java and bytecode remain intact.
    old_code, new_code = bytes.fromhex('1a100768105160ac'), bytes.fromhex('1a100768105260ac')
    require(dependency.count(old_code) == 1, 'Expected dependency compute bytecode literal not found')
    wrong_result = output / 'wrong-dependency-result.jar'
    write_jar(wrong_result, [(name, data.replace(old_code, new_code) if name == NAMES[1] else data, method)
                             for name, data, method in entries])
    execute('wrong_dependency_bytecode_result', wrong_result, [probe.parent, wrong_result],
            'Dependency bytecode result mismatch', expected_source=wrong_result)
    checks.update(original_archive_bytes_8192_verified=True, original_classpath_result_900_verified=True,
        compressed_dependency_loaded_by_system_classloader=True, dependency_code_source_uri_checked_by_executed_probe=True,
        stored_and_deflated_payloads_and_crc_verified=True, dependency_absence_and_off_classpath_rejected=True,
        jar_and_directory_source_origin_rejected=True, wrong_dependency_bytecode_result_rejected=True)
    for record in records:
        binding(record['path'], record)
    for case in cases.values():
        for record in (case['argumentArchive'], case['log'], case['classLoadLog'], *case['classpathFiles']):
            binding(record['path'], record)
    verify_report(report)
    checks['all_bound_inputs_unchanged_after_tests'] = True
    result = {'schema': 1, 'status': 'passed', 'runDirectory': str(output.resolve()),
        'sourceCommit': PIN, 'inputs': records, 'archiveBuildReport': report_record,
        'executedProbeClass': report['probeClass'], 'dependencyClass': report['dependencyClass'],
        'executedFixtureJar': report['fixtureJar'], 'sources': report['sources'],
        'desktopJava': binding(java), 'desktopJvm': binding(JDK / 'bin/server/jvm.dll'),
        'commands': commands, 'cases': cases, 'caseCount': len(cases), 'failureCasesPassed': len(cases) - 1,
        'checks': checks, 'checkCount': len(checks), 'expectedArchiveBytes': 8192, 'expectedClasspathResult': 900,
        'expectedCodeSourceUri': fixture.as_uri(), 'dependencyOnlyInCompressedJarForSuccess': True,
        'sourceBuiltApiProbeBytecodeExecutedOnDesktop': True, 'storedAndDeflatedEntriesReadOnDesktop': True,
        'actualSystemClasspathDependencyLoadedOnDesktop': True, 'codeSourceOriginRejectionsVerified': True,
        'originalSourcesBytecodeAndJarUnchanged': True, 'allBoundInputsUnchangedAfterTests': True,
        'consoleTested': False, 'orbisRuntimeCompatible': False, 'targetJniExecuted': False,
        'javaExecutedOnPs4': False, 'nativePlay': False,
        'scope': 'Desktop JDK17 executes the original isolated source-built-api Java17 classes and compressed dependency JAR. '
                 'Desktop native ZIP/zlib and filesystem code service these calls; target libzip, NIO attributes, '
                 'PS4 classpath/JAR execution and complete Java17/Minecraft compatibility are not established.'}
    path = ROOT / 'artifacts/openjdk-runtime-archive-reference.json'
    path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    (output / 'reference-report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'report': str(path), 'caseCount': len(cases),
                      'failureCasesPassed': len(cases) - 1, 'checkCount': len(checks)}))


if __name__ == '__main__':
    main()
