"""Compile against target modules and check isolated official Main on the PC.

The client remains an external private input. No download, FTP or packaging.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, os, subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
JDK = ROOT / '.deps/jdk-17.0.16+8'


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def main():
    target = ROOT / 'artifacts/minecraft-entry-probe-reference-v1.json'
    assert not target.exists()
    out = Path('D:/PS4-Java-Builds/minecraft-entry-probe-reference-v1') / datetime.now(
        timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = [], []

    def read(name):
        path = ROOT / 'artifacts' / name
        inputs.append(binding(path))
        return json.loads(path.read_text())

    def bound(row):
        assert binding(row['path']) == row
        inputs.append(row)
        return Path(row['path'])

    inputs.append(binding(__file__))
    old = read('minecraft-main-help-host-reference-v5.json')
    image = read('java-zipfs-image-v2.json')
    zipfs = read('java-zipfs-source-v1.json')
    desktop = read('java-audio-format-subset-v2.json')
    assert old['officialClientSha1'] == '0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838'
    client = bound(old['officialClient'])
    assert hashlib.sha1(client.read_bytes()).hexdigest() == old['officialClientSha1']
    # Preserve the exact known JAR order, while removing the client from its parent.
    original_cp = old['command'][old['command'].index('-cp') + 1].split(os.pathsep)
    assert original_cp.pop(0) == str(client)
    for name in original_cp:
        inputs.append(binding(name))
    env = dict(os.environ)
    for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(name, None)

    def run(arguments, name, code=0, marker=None):
        arguments = list(map(str, arguments))
        inputs.append(binding(arguments[0]))
        process = subprocess.run(arguments, cwd=out, env=env, capture_output=True,
            text=True, encoding='utf-8', errors='replace', timeout=90)
        assert len(process.stdout) + len(process.stderr) < 2 * 1024 * 1024
        log = out / (name + '.log')
        log.write_text(process.stdout + process.stderr, encoding='utf-8')
        commands.append(dict(command=arguments, exitCode=process.returncode,
            log=binding(log), expectedExitCode=code))
        assert process.returncode == code, str(log)
        if marker:
            assert marker in process.stdout, str(log)
        return process

    # Use source-built target jmods, never host module classes, for compilation.
    jmods = Path(image['outputDirectory']) / 'jmods'
    for path in sorted(jmods.glob('*.jmod')):
        inputs.append(binding(path))
    assert (jmods / 'jdk.zipfs.jmod').is_file()
    for name in ('MinecraftEntryProbe.java', 'EntryRejectionReference.java'):
        inputs.append(binding(HERE / name))
    classes = out / 'classes'
    run([JDK/'bin/javac.exe', '--system', 'none', '--module-path', jmods,
        '--add-modules', 'jdk.zipfs', '-source', '17', '-target', '17', '-encoding',
        'UTF-8', '-XDstringConcat=inline', '-cp', os.pathsep.join(original_cp),
        '-d', classes, HERE/'MinecraftEntryProbe.java', HERE/'EntryRejectionReference.java'],
        'compile-target-fixture')
    # Only the fixture is distributable; reference-only synthetic option inputs stay out.
    fixture = out / 'ps4-minecraft-entry-probe.jar'
    run([JDK/'bin/jar.exe', '--create', '--date', '2026-07-21T00:00:00Z', '--file',
        fixture, '-C', classes, 'MinecraftEntryProbe.class'], 'package-fixture')
    common = [JDK/'bin/java.exe', '-Xms32m', '-Xmx128m', '--limit-modules',
        'java.base,java.logging,java.management,java.xml,java.desktop,jdk.unsupported,jdk.zipfs',
        '--add-modules', 'java.logging,java.management,java.xml,java.desktop,jdk.unsupported,jdk.zipfs',
        '--patch-module', 'java.desktop='+str(Path(desktop['outputDirectory'])/'classes'),
        '--patch-module', 'jdk.zipfs='+str(Path(zipfs['outputDirectory'])/'classes'),
        '-Djava.awt.headless=true', '-Dio.netty.noUnsafe=true', '-Dio.netty.noPreferDirect=true']
    for row in desktop['classFiles'] + zipfs['emittedResources']:
        bound(row)
    cp = os.pathsep.join([str(classes), *original_cp])
    run([*common, '-cp', cp, 'EntryRejectionReference'], 'required-options-reference',
        marker='ENTRY_REJECTION_RESULT 6')
    run([*common, '-Xlog:class+load=info:file=entry-class-load.log::filecount=0',
        '-cp', cp, 'MinecraftEntryProbe', client], 'official-main-isolated-reference',
        marker='MINECRAFT_ENTRY_RESULT 8')
    run([*common, '-cp', cp, 'MinecraftEntryProbe', out/'absent.jar'], 'reject-absent-input', code=1)
    wrong = out/'wrong.jar'
    wrong.write_bytes(b'not a game JAR')
    run([*common, '-cp', cp, 'MinecraftEntryProbe', wrong], 'reject-wrong-input', code=1)
    shadow_cp = os.pathsep.join([str(client), cp])
    shadow = run([*common, '-cp', shadow_cp, 'MinecraftEntryProbe', client],
        'reject-shadowing-client', code=1)
    assert 'Client class shadows isolated input' in shadow.stderr
    loaded = out/'entry-class-load.log'
    text = loaded.read_text()
    assert 'net.minecraft.client.main.Main source:' in text
    assert 'jdk.nio.zipfs.ZipFileSystemProvider source:' in text
    rows = {row['path']: row for row in inputs}
    for row in rows.values():
        assert binding(row['path']) == row
    report = dict(schema=1, status='target_compiled_fixture_and_host_official_entry_rejection_verified',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(), outputDirectory=str(out),
        fixtureJar=binding(fixture), officialClient=old['officialClient'],
        officialClientSha1=old['officialClientSha1'], sourceImage=binding(ROOT/'artifacts/java-zipfs-image-v2.json'),
        expectedChecks=8, requiredOptionsReferenceChecks=6, malformedInputCases=3,
        expectedException='joptsimple.MissingRequiredOptionsException', expectedMissingOptions=['accessToken', 'version'],
        targetModulesUsedForCompilation=True, sourceDesktopAndZipfsPatchedOnHost=True,
        clientSeparateFromFixture=True, clientIncludedInParentClasspath=False, clientPackaged=False,
        credentialsUsed=False, authenticationTested=False, nativeBindingsExecuted=False,
        consoleTested=False, gameWorldStarted=False, nativePlay=False, hostHeapMiB=128,
        classLoadLog=binding(loaded), inputs=list(rows.values()), commands=commands,
        scope='PC Java17 with source ZIP/desktop classes and known support JARs. The unchanged client loads in a checked isolated URL loader and rejects absent required options. Not successful game startup, Orbis execution, authentication, JIT or performance evidence.')
    target.write_text(json.dumps(report, indent=2)+'\n')
    (out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], report=str(target), checks=8,
        fixture=report['fixtureJar'])))


if __name__ == '__main__':
    main()
