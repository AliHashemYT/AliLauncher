"""Bounded host-only audit of external JCE policy, Policy and default trust data.

Never mutates the active1.33 fixture, dependencies or existing evidence. Uses
source policy files and the previously source-generated cacerts, not host trust
roots. Fixed crypto test vectors do not test or replace secure entropy.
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
SOURCE = ROOT / '.deps/openjdk17-bsd'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def main():
    target = ROOT / 'artifacts/runtime-data-audit-host-reference-v1.json'
    assert not target.exists(), 'Canonical successful audit is immutable'
    out = Path('D:/PS4-Java-Builds/runtime-data-audit-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs = {}

    def bind(path, expected=None):
        row = binding(path)
        if expected:
            assert row['sha256'] == expected['sha256'] and Path(row['path']) == Path(expected['path']).resolve()
            assert 'bytes' not in expected or row['bytes'] == expected['bytes']
        inputs[row['path']] = row
        return row

    def read(name):
        path = ROOT / 'artifacts' / name
        bind(path)
        return json.loads(path.read_text())

    bind(__file__)
    probe = bind(HERE / 'RuntimeDataProbe.java')
    reference = read('minecraft-support-reference-v1.json')
    repaired = read('minecraft-support-tzdb-reference-v1.json')
    original_image = read('openjdk-runtime-image.json')
    session = read('gpu-java-window-build-1.33.json')
    assert original_image['sourceCommit'] == PIN
    command = next(c['command'] for c in reference['commands'] if c['command'][-1] == 'CombinedReference')
    options = command[1:command.index('-cp')]
    assert '-Xmx32m' in options
    assert options[options.index('--limit-modules') + 1] == 'java.base,java.logging,java.management,jdk.unsupported'
    env = dict(os.environ)
    for key in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(key, None)
    compiler = bind(JDK / 'bin/javac.exe')
    java = bind(command[0])
    classes = out / 'classes'
    compile_command = [compiler['path'], '-source', '17', '-target', '17', '-encoding', 'UTF-8', '-d', str(classes), probe['path']]
    compiled = subprocess.run(compile_command, env=env, capture_output=True, text=True, timeout=120)
    (out / 'compile.log').write_text(compiled.stdout + compiled.stderr)
    assert compiled.returncode == 0
    bind(classes / 'RuntimeDataProbe.class')
    common_sources = {
        'lib/modules': bind(JDK / 'lib/modules'),
        'lib/tzmappings': bind(JDK / 'lib/tzmappings'),
        'lib/tzdb.dat': bind(repaired['runtimeTzdb']['path'], repaired['runtimeTzdb']),
        'conf/security/java.security': bind(session['securityFile']['path'], session['securityFile']),
    }
    policies = {}
    for name in ('default_local.policy', 'default_US_export.policy'):
        policies['conf/security/policy/unlimited/' + name] = bind(SOURCE / 'src/java.base/share/conf/security/policy/unlimited' / name)
    default_policy = bind(SOURCE / 'src/java.base/share/lib/security/default.policy')
    cacerts = next(row for row in original_image['generatedData'] if row['path'].replace('\\', '/').endswith('/lib/security/cacerts'))
    bind(cacerts['path'], cacerts)
    cases = []
    specifications = [
        ('crypto-policies-missing', 'crypto', {}, 1),
        ('crypto-source-policies-present', 'crypto', policies, 0),
        ('default-policy-missing', 'policy', {}, 1),
        ('source-default-policy-present', 'policy', {'lib/security/default.policy': default_policy}, 0),
        ('default-trust-store-missing', 'trust', policies, 0),
        ('source-cacerts-present', 'trust', dict(policies, **{'lib/security/cacerts': cacerts}), 0),
    ]
    for name, mode, extra, expected_exit in specifications:
        home = out / name
        staged = {}
        for relative, row in dict(common_sources, **extra).items():
            destination = home / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(row['path'], destination)
            staged[relative] = binding(destination)
            assert staged[relative]['sha256'] == row['sha256']
        executed = [java['path'], *options, '-Djava.home=' + str(home), '-cp', str(classes), 'RuntimeDataProbe', mode]
        process = subprocess.run(executed, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        log = out / (name + '.log')
        log.write_text(process.stdout + process.stderr, encoding='utf-8')
        assert process.returncode == expected_exit, str(log)
        assert 'tzmappings' not in process.stderr
        result_rows = [json.loads(line.removeprefix('RUNTIME_DATA_RESULT ')) for line in process.stdout.splitlines() if line.startswith('RUNTIME_DATA_RESULT ')]
        result = result_rows[0] if result_rows else None
        if expected_exit == 0:
            assert len(result_rows) == 1
            if mode == 'crypto':
                assert result['checks'] == 7
            if mode == 'trust':
                assert result['acceptedIssuers'] == 0 if name.endswith('missing') else result['acceptedIssuers'] > 0
        elif mode == 'crypto':
            assert "Can't read cryptographic policy directory: unlimited" in process.stderr
        else:
            assert 'Failed to load default.policy' in process.stderr
        cases.append(dict(name=name, mode=mode, command=executed, exitCode=process.returncode,
                          result=result, log=binding(log), fixture=staged))
    for row in inputs.values():
        assert binding(row['path']) == row
    report = dict(schema=1, status='passed_bounded_runtime_data_host_audit', createdAtUtc=datetime.now(timezone.utc).isoformat(),
                  outputDirectory=str(out), sourceCommit=PIN, sources=dict(cryptoPolicies=policies, defaultPolicy=default_policy, cacerts=cacerts),
                  compileCommand=compile_command, compileLog=binding(out / 'compile.log'), cases=cases,
                  limitedModules=['java.base', 'java.logging', 'java.management', 'jdk.unsupported'], heapBytes=33554432,
                  unchangedCandidateSession=binding(ROOT / 'artifacts/gpu-java-window-build-1.33.json'),
                  inputs=list(inputs.values()), consoleTested=False, nativePlay=False, networkTested=False,
                  sourceBaseRuntimeExecuted=False, secureEntropyTested=False, tlsHandshakeTested=False,
                  scope='Host Java17 OS/native services under original four-module32MiB limits and source loader/logging/management patches. Source JCE/default policy files and previously source-generated cacerts in isolated homes; host modules/mapping retained explicitly. Fixed AES vectors/IVs are test data only. No keys generated, entropy fallback installed, socket/DNS/HTTP/TLS handshake, certificate verification bypass, Orbis execution, candidate package mutation or actual Minecraft/Fabric startup.')
    target.write_text(json.dumps(report, indent=2) + '\n')
    (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], cases=len(cases), report=str(target))))


if __name__ == '__main__':
    main()
