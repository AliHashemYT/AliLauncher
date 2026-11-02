"""Build independent compressed JAR/classpath probe against source-built java.base."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
JDK = ROOT / '.deps/jdk-17.0.16+8'


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    image_path = ROOT / 'artifacts/openjdk-runtime-image.json'
    image = json.loads(image_path.read_text())
    if image['status'] != 'built_candidate' or image['imageClassVerification']['status'] != 'passed':
        raise ValueError('Require verified source-built java.base API')
    if binding(image['runtimeImage']['path'])['sha256'] != image['runtimeImage']['sha256']:
        raise ValueError('Source-built image changed')
    output = Path('D:/PS4-Java-Builds/archive-probe') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    env = os.environ.copy()
    for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(name, None)
    sources = [ROOT / 'native/openjdk/archive-bootstrap.java', ROOT / 'native/openjdk/archive-dependency.java']
    before = [binding(path) for path in sources]
    commands = []
    classes = []
    for source, subdirectory in zip(sources, ('probe-classes', 'dependency-classes')):
        directory = output / subdirectory
        command = [str(JDK / 'bin/javac.exe'), '--system', 'none', '--module-path', str(Path(image['directory']) / 'classes'),
                   '--add-modules', 'java.base', '-source', '17', '-target', '17', '-encoding', 'UTF-8',
                   '-XDstringConcat=inline', '-d', str(directory), str(source)]
        run = subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)
        (output / (subdirectory + '.log')).write_text(run.stdout + run.stderr)
        if run.returncode:
            raise RuntimeError('Source-built-api archive probe compilation failed: ' + run.stderr)
        commands.append(command)
        files = list(directory.glob('*.class'))
        if len(files) != 1 or files[0].read_bytes()[:8] != bytes.fromhex('cafebabe0000003d'):
            raise ValueError('Expected one Java17 class per isolated compilation directory')
        classes.append(files[0])
    payload = bytes((i * 17 + 13) & 255 for i in range(4096))
    fixture = output / 'classpath-probe.jar'
    entries = [('META-INF/MANIFEST.MF', b'Manifest-Version: 1.0\r\n\r\n', zipfile.ZIP_STORED),
               ('Ps4ArchiveDependency.class', classes[1].read_bytes(), zipfile.ZIP_DEFLATED),
               ('payload/stored.bin', payload, zipfile.ZIP_STORED),
               ('payload/deflated.bin', payload, zipfile.ZIP_DEFLATED)]
    with zipfile.ZipFile(fixture, 'w') as jar:
        for name, data, method in entries:
            info = zipfile.ZipInfo(name, (2026, 7, 21, 0, 0, 0))
            info.compress_type = method
            info.external_attr = 0o100644 << 16
            jar.writestr(info, data)
    if before != [binding(path) for path in sources]:
        raise ValueError('Archive sources changed during compilation')
    report = {'schema': 1, 'status': 'compiled', 'sourceCommit': image['sourceCommit'],
              'builder': binding(Path(__file__)), 'sources': before, 'compileCommands': commands,
              'probeClass': binding(classes[0]), 'dependencyClass': binding(classes[1]), 'fixtureJar': binding(fixture),
              'runtimeImage': image['runtimeImage'], 'runtimeImageBuildReport': binding(image_path),
              'javac': binding(JDK / 'bin/javac.exe'),
              'classLoaderPolicy': 'Dependency exists only inside compressed fixture JAR; source probe calls system class loader, verifies code-source URI and dependency bytecode result; no JNI DefineClass of dependency',
              'methods': {'runArchiveRead': '(Ljava/lang/String;)I', 'runClasspathLoad': '(Ljava/lang/String;)I'},
              'expectedArchiveBytes': 8192, 'expectedClasspathResult': 900,
              'entries': [{'name': name, 'bytes': len(data), 'compression': method} for name, data, method in entries],
              'bytecodeExecuted': False, 'consoleTested': False, 'orbisRuntimeCompatible': False}
    path = ROOT / 'artifacts/openjdk-runtime-archive-probe.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    (output / 'build-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': 'compiled', 'report': str(path), 'fixtureJar': report['fixtureJar']}))


if __name__ == '__main__':
    main()
