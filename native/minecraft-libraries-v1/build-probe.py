"""Execute real pinned Minecraft libraries under bounded Java module limits.

PC component reference only. No network requests, game JAR, authentication or
desktop native loading is requested. The existing audited cache is immutable.
"""
from datetime import datetime, timezone
import hashlib, json, os, re, subprocess, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
JDK = ROOT / '.deps/jdk-17.0.16+8'
SELECTED = (
    'com.google.code.gson:gson:2.10', 'com.google.guava:failureaccess:1.0.1',
    'com.google.guava:guava:31.1-jre', 'com.mojang:brigadier:1.1.8',
    'it.unimi.dsi:fastutil:8.5.9', 'org.joml:joml:1.10.5',
    'io.netty:netty-common:4.1.82.Final', 'io.netty:netty-buffer:4.1.82.Final',
    'commons-codec:commons-codec:1.15', 'commons-io:commons-io:2.11.0',
    'org.apache.logging.log4j:log4j-api:2.19.0',
    'org.apache.logging.log4j:log4j-core:2.19.0',
    'org.apache.logging.log4j:log4j-slf4j2-impl:2.19.0',
    'org.slf4j:slf4j-api:2.0.1', 'com.mojang:logging:1.1.1',
)


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


def main():
    target = ROOT / 'artifacts/minecraft-libraries-reference-v1.json'
    assert not target.exists(), 'Refusing to overwrite completed reference'
    out = Path('D:/PS4-Java-Builds/minecraft-libraries-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []

    def bind(path, expected=None):
        value = binding(path)
        if expected:
            assert value == expected, str(path)
        inputs[value['path']] = value
        return value

    audit_path = ROOT / 'artifacts/minecraft-java-dependency-audit-1.20.1.json'
    bind(audit_path)
    audit = json.loads(audit_path.read_text())
    assert audit['manifestSha1'] == 'c0a00f47b3dae01d83e21be9a646c9232379d9ab'
    bind(audit['manifest']['path'], audit['manifest'])
    available = {entry['name']: entry for entry in audit['libraries']}
    libraries = []
    for name in SELECTED:
        entry = available[name]
        bind(entry['file']['path'], entry['file'])
        path = Path(entry['file']['path'])
        assert path.stat().st_size == entry['official']['size']
        with path.open('rb') as file:
            assert hashlib.file_digest(file, 'sha1').hexdigest() == entry['official']['sha1']
        libraries.append(entry)
    env = dict(os.environ)
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)

    def run(command, name, expected_code=0):
        command = list(map(str, command))
        bind(command[0])
        result = subprocess.run(command, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append(dict(command=command, exitCode=result.returncode, log=bind(log)))
        assert result.returncode == expected_code, str(log)
        return result.stdout

    bind(__file__)
    source = HERE / 'MinecraftLibrariesProbe.java'
    bind(source)
    classes = out / 'classes'
    paths = [entry['file']['path'] for entry in libraries]
    run([JDK / 'bin/javac.exe', '-source', '17', '-target', '17', '-encoding', 'UTF-8', '-XDstringConcat=inline',
         '-cp', os.pathsep.join(paths), '-d', classes, source], 'compile-probe')
    own_classes = [bind(path) for path in sorted(classes.rglob('*.class'))]
    assert len(own_classes) == 3
    for entry in own_classes:
        data = Path(entry['path']).read_bytes()
        assert data[:4] == b'\xca\xfe\xba\xbe' and int.from_bytes(data[6:8], 'big') == 61
    jar = out / 'ps4-minecraft-libraries-probe.jar'
    run([JDK / 'bin/jar.exe', '--create', '--file', jar, '--date=2026-07-21T00:00:00Z', '-C', classes, '.'], 'create-probe-jar')
    bind(jar)
    cases = []
    for name, exclude, code, logging in [('all-libraries', None, 0, True),
            ('missing-gson', 'com.google.code.gson:gson:2.10', 1, True),
            ('current-three-module-limit', None, 1, False)]:
        selected_paths = [entry['file']['path'] for entry in libraries if entry['name'] != exclude]
        modules = 'java.base,jdk.unsupported,java.management' + (',java.logging' if logging else '')
        stdout = run([JDK / 'bin/java.exe', '--limit-modules', modules,
                      '--add-modules', modules, '-Xmx64m',
                      '-Dps4java.library.hostDiagnostics=true',
                      '-cp', os.pathsep.join([str(jar), *selected_paths]), 'MinecraftLibrariesProbe'], name, code)
        rows = [line.removeprefix('LIBRARY_RESULT ') for line in stdout.splitlines() if line.startswith('LIBRARY_RESULT ')]
        assert len(rows) == 1
        result = json.loads(rows[0])
        assert set(result) == {'passedMask', 'checks', 'failureTypes'} and len(result['failureTypes']) == 8
        if not logging:
            assert result == dict(passedMask=253, checks=35,
                                 failureTypes=['', 'java.lang.NoClassDefFoundError'] + [''] * 6), result
            assert 'java/util/logging/Logger' in Path(commands[-1]['log']['path']).read_text()
        elif exclude is None:
            assert result == dict(passedMask=255, checks=41, failureTypes=[''] * 8), result
        else:
            assert result == dict(passedMask=254, checks=35,
                                 failureTypes=['java.lang.NoClassDefFoundError'] + [''] * 7), result
        cases.append(dict(name=name, result=result))
    report = dict(schema=1, status='passed_actual_pinned_minecraft_library_component_reference',
                  source=binding(source), probeJar=binding(jar), classes=own_classes,
                  minecraftVersion='1.20.1', libraries=libraries, libraryCount=len(libraries),
                  limitedModules=['java.base', 'jdk.unsupported', 'java.management', 'java.logging'],
                  groups=['gson', 'guava', 'brigadier', 'fastutil', 'joml', 'netty-buffer', 'commons', 'logging'],
                  expectedMask=255, expectedChecks=41, hostHeapBytes=64 * 1024 * 1024, cases=cases,
                  commands=commands, inputs=list(inputs.values()), gameJarDownloaded=False,
                  actualMinecraftStartupTested=False, consoleTested=False, nativePlay=False,
                  scope='Real official third-party Java artifacts exercised on host Java17 restricted to base/unsupported/management/logging. Java logging is not yet in the PS4 image. Missing Gson rejects its group and preserves seven remaining groups. No Orbis result, native library compatibility, network/TLS or Minecraft game/world claim.')
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], libraries=len(libraries), checks=41, cases=len(cases), report=str(target))))


if __name__ == '__main__':
    main()
