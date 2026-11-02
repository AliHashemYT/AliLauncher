"""Reproduce the GPU1.32 missing-tzdb failure using unchanged Java probes.

Two private Java homes contain identical host module resources, Windows timezone
mapping and the target-bound security/logging configuration. Only the repaired
home contains source-generated tzdb.dat. The actual Java assertions and original
four-module/32 MiB host command are retained. This is host OS/native evidence,
not execution of the source-built Orbis java.base or a console success receipt.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
MODULES = ['java.base', 'java.logging', 'java.management', 'jdk.unsupported']


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def main():
    target = ROOT / 'artifacts/minecraft-support-tzdb-reference-v1.json'
    assert not target.exists(), 'Completed canonical reference is immutable'
    out = Path('D:/PS4-Java-Builds/minecraft-support-tzdb-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs = {}

    def bind(path, expected=None):
        row = binding(path)
        if expected:
            assert Path(expected['path']).resolve() == Path(row['path']), str(path)
            assert row['sha256'] == expected['sha256'], str(path)
            assert 'bytes' not in expected or row['bytes'] == expected['bytes'], str(path)
        inputs[row['path']] = row
        return row

    def read(name):
        path = ROOT / 'artifacts' / name
        bind(path)
        return json.loads(path.read_text())

    bind(__file__)
    reference = read('minecraft-support-reference-v1.json')
    session = read('gpu-java-window-build-1.32.json')
    logging = read('java-logging-image-v1.json')
    tzdb = read('java-tzdb-build-v1.json')
    assert reference['status'] == 'passed_actual_minecraft_support_host_reference'
    assert reference['combined'] == dict(libraries=255, libraryChecks=41, support=63, supportChecks=35)
    assert reference['limitedModules'] == MODULES and reference['heapBytes'] == 32 * 1024 * 1024
    assert tzdb['sourceCommit'] == PIN
    runtime_tzdb = bind(tzdb['runtimeTzdb']['path'], tzdb['runtimeTzdb'])
    independent_tzdb = bind(tzdb['independentBuildTzdb']['path'], tzdb['independentBuildTzdb'])
    assert runtime_tzdb['bytes'] == independent_tzdb['bytes'] > 0
    assert runtime_tzdb['sha256'] == independent_tzdb['sha256']
    for row in reference['inputs']:
        bind(row['path'], row)
    security = bind(session['securityFile']['path'], session['securityFile'])
    logging_config = bind(logging['loggingConfiguration']['path'], logging['loggingConfiguration'])
    host_modules = bind(JDK / 'lib/modules')
    host_mapping = bind(JDK / 'lib/tzmappings')

    original_command = next(row['command'] for row in reference['commands'] if row['command'][-1] == 'CombinedReference')
    assert original_command[original_command.index('--limit-modules') + 1].split(',') == MODULES
    assert original_command[original_command.index('--add-modules') + 1].split(',') == MODULES
    assert '-Xmx32m' in original_command
    assert '-Dps4java.support.hostDiagnostics=true' in original_command
    assert not any(arg.startswith('-Djava.home=') for arg in original_command)
    env = dict(os.environ)
    for key in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)

    common_files = {
        'lib/modules': host_modules,
        'lib/tzmappings': host_mapping,
        'conf/security/java.security': security,
        'conf/logging.properties': logging_config,
    }
    cases = []
    for name, repaired in [('missing-tzdb', False), ('source-tzdb-present', True)]:
        home = out / name
        staged = {}
        for relative, row in common_files.items():
            path = home / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(row['path'], path)
            actual = binding(path)
            assert actual['sha256'] == row['sha256'] and actual['bytes'] == row['bytes']
            staged[relative] = actual
        timezone_file = home / 'lib/tzdb.dat'
        if repaired:
            shutil.copyfile(runtime_tzdb['path'], timezone_file)
            staged['lib/tzdb.dat'] = binding(timezone_file)
            assert staged['lib/tzdb.dat']['sha256'] == runtime_tzdb['sha256']
        else:
            assert not timezone_file.exists()
        command = [original_command[0], '-Djava.home=' + str(home), *original_command[1:]]
        assert command[:1] + command[2:] == original_command
        process = subprocess.run(command, env=env, capture_output=True, text=True,
                                 encoding='utf-8', errors='replace', timeout=120)
        log = out / (name + '.log')
        log.write_text(process.stdout + process.stderr, encoding='utf-8')
        rows = [json.loads(line.removeprefix('COMBINED_RESULT ')) for line in process.stdout.splitlines()
                if line.startswith('COMBINED_RESULT ')]
        assert len(rows) == 1, str(log)
        result = rows[0]
        expected = dict(libraries=255, libraryChecks=41, support=63 if repaired else 55,
                        supportChecks=35 if repaired else 31)
        assert result == expected and process.returncode == (0 if repaired else 1), str(log)
        assert "can't open" not in process.stderr and 'tzmappings' not in process.stderr, str(log)
        if repaired:
            assert 'NoClassDefFoundError' not in process.stderr and 'FileNotFoundException' not in process.stderr
        else:
            for marker in ('java.io.FileNotFoundException:', 'tzdb.dat',
                           'java.lang.NoClassDefFoundError: Could not initialize class sun.util.calendar.ZoneInfoFile',
                           'java.lang.ExceptionInInitializerError: Exception java.lang.Error:',
                           'sun.util.calendar.ZoneInfoFile.<clinit>', 'java.util.Calendar.getInstance',
                           'ZipArchiveOutputStream.<init>', 'MinecraftSupportProbe.compression'):
                assert marker in process.stderr, (str(log), marker)
        cases.append(dict(name=name, result=result, command=command, exitCode=process.returncode,
                          log=binding(log), fixture=staged, sourceTzdbPresent=repaired))

    for relative in common_files:
        a, b = [case['fixture'][relative] for case in cases]
        assert (a['bytes'], a['sha256']) == (b['bytes'], b['sha256'])
    for row in inputs.values():
        assert binding(row['path']) == row, row['path']
    report = dict(
        schema=1, status='passed_minecraft_support_tzdb_host_reference',
        createdAtUtc=datetime.now(timezone.utc).isoformat(), outputDirectory=str(out),
        originalSupportReference=binding(ROOT / 'artifacts/minecraft-support-reference-v1.json'),
        sourceTzdbBuild=binding(ROOT / 'artifacts/java-tzdb-build-v1.json'),
        runtimeTzdb=runtime_tzdb, originalCombinedCommand=original_command,
        missingTzdb=cases[0], repairedTzdb=cases[1], combinedChecks=76,
        limitedModules=MODULES, heapBytes=32 * 1024 * 1024,
        hostFixturesIdenticalExceptTzdb=True, unchangedProbeJars=True,
        unchangedProbeClasspathAndOptions=True, windowsTimezoneMappingWarnings=0,
        initialZoneInfoInitializationFailure='java.lang.Error wrapping java.io.FileNotFoundException for lib/tzdb.dat, initially caught by Log4j; the remembered class initialization failure appears as ExceptionInInitializerError in the later cause chain.',
        laterZipFailure='java.lang.NoClassDefFoundError: Could not initialize class sun.util.calendar.ZoneInfoFile, reached through Calendar.getInstance in ZipArchiveOutputStream construction after the two GZIP assertions passed.',
        missingFileRootCause='Missing java.home/lib/tzdb.dat poisons ZoneInfoFile during Log4j date formatting; Calendar in the ZIP output constructor later throws NoClassDefFoundError.',
        hostBaseRuntimeExecuted=True, targetBaseRuntimeExecuted=False,
        sourceBaseRuntimeExecuted=False,
        consoleTested=False, networkTested=False, authenticationAttempted=False,
        actualMinecraftStartupTested=False, nativePlay=False, inputs=list(inputs.values()),
        scope='Actual unchanged old41 plus support35 assertions on host Java17 under the original source loader/logging/management patches, four-module limit and32MiB heap. Identical host module resources and Windows timezone mapping plus target security/logging config isolate the timezone data resource. Host OS/native services and host java.base; no Orbis execution, target default-timezone detection, sockets/TLS/authentication, game/world/Fabric or performance claim. Host exception messages are diagnostic only; target exception policy is unchanged.')
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], missing=cases[0]['result'], repaired=cases[1]['result'], report=str(target))))


if __name__ == '__main__':
    main()
