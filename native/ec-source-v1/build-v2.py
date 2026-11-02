"""Compile pinned SunEC against target modules; execute only a source-patched host."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, os, shutil, subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SOURCE = ROOT / '.deps/openjdk17-bsd'
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


def main():
    target = ROOT / 'artifacts/java-ec-source-v1.json'
    assert not target.exists()
    out = Path('D:/PS4-Java-Builds/java-ec-source-v2') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []

    def bind(path, expected=None):
        row = binding(path)
        if expected is not None:
            assert row == expected
        assert row['path'] not in inputs or inputs[row['path']] == row
        inputs[row['path']] = row
        return row

    def pinned(path):
        relative = path.relative_to(SOURCE).as_posix()
        expected = subprocess.check_output(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE), 'rev-parse', PIN + ':' + relative], text=True).strip()
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == expected
        return bind(path)

    env = dict(os.environ)
    for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(name, None)

    def run(command, name):
        command = list(map(str, command)); bind(command[0])
        process = subprocess.run(command, cwd=out, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        log = out / (name + '.log'); log.write_text(process.stdout + process.stderr, encoding='utf-8')
        commands.append(dict(command=command, exitCode=process.returncode, log=bind(log)))
        assert process.returncode == 0, str(log)
        return process.stdout + process.stderr

    bind(__file__)
    bind(HERE/'build.py'); bind(ROOT/'artifacts/java-ec-source-v1-host-launch-failed.json')
    image_path = ROOT / 'artifacts/java-zipfs-image-v2.json'; bind(image_path)
    image = json.loads(image_path.read_text()); assert image['sourceCommit'] == PIN
    jmods = out / 'jmods'; jmods.mkdir()
    for name, row in image['moduleArchives'].items():
        bind(row['path'], row); destination = jmods / (name + '.jmod')
        shutil.copyfile(row['path'], destination); bind(destination)
    source_root = SOURCE / 'src/jdk.crypto.ec/share/classes'
    sources = sorted(source_root.rglob('*.java'))
    resources = sorted(p for p in source_root.rglob('*') if p.is_file() and p.suffix != '.java')
    assert sources
    for path in sources + resources:
        pinned(path)
    classes, headers = out / 'classes', out / 'headers'
    run([JDK/'bin/javac.exe', '--system', 'none', '--module-path', jmods, '-source', '17', '-target', '17', '-encoding', 'UTF-8', '-XDstringConcat=inline', '-h', headers, '-d', classes, *sources], 'compile-pinned-ec')
    assert not list(headers.rglob('*.h'))
    for path in resources:
        destination = classes / path.relative_to(source_root)
        destination.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(path, destination)
    class_files = [bind(p) for p in sorted(classes.rglob('*.class'))]
    legal = out / 'legal'; legal.mkdir()
    for name in ('LICENSE', 'ASSEMBLY_EXCEPTION', 'ADDITIONAL_LICENSE_INFO'):
        pinned(SOURCE/name); shutil.copyfile(SOURCE/name, legal/name); bind(legal/name)
    archive = out / 'jdk.crypto.ec.jmod'
    run([JDK/'bin/jmod.exe', 'create', '--class-path', classes, '--target-platform', 'freebsd-amd64', '--module-version', '17.0.20', '--legal-notices', legal, '--date', '2026-07-21T00:00:00Z', archive], 'package-source-ec')
    probe = HERE / 'EcProviderReference.java'; bind(probe)
    probe_classes = out / 'reference'
    run([JDK/'bin/javac.exe', '--system', 'none', '--module-path', jmods, '-source', '17', '-target', '17', '-encoding', 'UTF-8', '-d', probe_classes, probe], 'compile-host-reference-against-target-base')
    class_log = out / 'source-provider-classes.log'
    passed = run([JDK/'bin/java.exe', '-Xms32m', '-Xmx64m', '--limit-modules', 'java.base,jdk.crypto.ec', '--add-modules', 'jdk.crypto.ec', '--patch-module', 'jdk.crypto.ec='+str(classes), '-Xlog:class+load=info:file='+class_log.name, '-cp', probe_classes, 'EcProviderReference'], 'execute-source-patched-host-provider')
    assert 'SOURCE_EC_HOST_CHECKS 23' in passed
    log_text = class_log.read_text(); bind(class_log)
    loaded = ('SunEC', 'ECDHKeyAgreement', 'ECDSASignature', 'XDHKeyAgreement', 'ed.EdDSASignature')
    for name in loaded:
        prefix = 'sun.security.ec.' + name + ' source: '
        assert any(prefix in line and '/classes/' in line for line in log_text.splitlines()), name
    loader_map = SOURCE / 'make/conf/module-loader-map.conf'; pinned(loader_map)
    platform = loader_map.read_text().split('PLATFORM_MODULES=', 1)[1].split('PLATFORM_MODULES_windows', 1)[0]
    assert 'jdk.crypto.ec' in platform
    value = dict(schema=1, status='compiled_pinned_ec_provider_and_passed_source_patched_host_reference', sourceCommit=PIN,
                 outputDirectory=str(out), targetBaseImageBuild=bind(image_path), moduleArchive=bind(archive),
                 sourceFiles=len(sources), sourceResources=len(resources), classFiles=class_files,
                 generatedNativeHeaders=0, newNativeBindings=0, hostClassesCopied=False,
                 targetModulesUsedForCompilation=True, actualSourceHostProviderExecuted=True,
                 sourceProviderClassesObserved=list(loaded), referenceChecks=23,
                 referenceRandomProvider='SUN:DRBG on the Windows host only',
                 intendedLoader='platform', loaderPolicySource=bind(loader_map),
                 integratedIntoGpu148=False, targetRuntimeImageBuilt=False, consoleTested=False,
                 secureEntropyVerified=False, tlsVerifiedOnPs4=False, nativePlay=False,
                 commands=commands, inputs=list(inputs.values()),
                 scope='Unmodified pinned Java EC module compiled against the seven target jmods and executed through a source-patched Windows host provider. Covers P-256 ECDH/ECDSA, X25519, Ed25519 and malformed-input rejection. No PS4 execution, TLS exchange, target random-source proof, deterministic known-answer vector certification or game result. No candidate/source dependency files modified.')
    for row in inputs.values():
        assert binding(row['path']) == row
    target.write_text(json.dumps(value, indent=2)+'\n')
    (out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=value['status'], report=str(target), sourceFiles=len(sources), classes=len(class_files), referenceChecks=23)))


if __name__ == '__main__':
    main()
