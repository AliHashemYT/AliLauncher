"""Execute the native invocation runner against real desktop JDK17 in isolated processes."""
import json
import os
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
build = root / 'build/jni-host-reference'
build.mkdir(parents=True, exist_ok=True)
classes = build / 'classes'
classes.mkdir(exist_ok=True)
jdk = root / '.deps/jdk-17.0.16+8'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
env = os.environ.copy()
env['PATH'] = ';'.join((str(jdk / 'bin/server'), str(jdk / 'bin'), str(llvm), env['PATH']))
for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS'):
    env.pop(name, None)
commands = []

def run(command):
    result = subprocess.run(list(map(str, command)), env=env, capture_output=True, text=True, timeout=90)
    commands.append({'command': list(map(str, command)), 'exitCode': result.returncode})
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result

report = {'schema': 1, 'target': 'windows-x64', 'ps4Verified': False,
          'scope': 'Actual JNI_CreateJavaVM lifecycle only; desktop VM does not establish an Orbis JVM'}
try:
    run([jdk / 'bin/javac.exe', '--release', '17', '-encoding', 'UTF-8', '-d', classes,
         root / 'probes/java/RuntimeProbe.java', root / 'probes/jvm/RunnerArgumentProbe.java',
         root / 'probes/jvm/RunnerThrowingProbe.java', root / 'probes/jvm/RunnerExitProbe.java'])
    includes = ['-I', str(jdk / 'include'), '-I', str(jdk / 'include/win32')]
    run([llvm / 'clang.exe', '-std=c11', '-O2', *includes, '-c', root / 'native/jni/jvm_runner.c',
         '-o', build / 'runner.o'])
    library = build / 'ps4jni_probe.dll'
    run([llvm / 'clang++.exe', '-std=c++17', '-O2', '-static', '-shared', *includes,
         root / 'probes/java/native_probe.cpp', '-o', library])
    exe = build / 'runner-probe.exe'
    run([llvm / 'clang++.exe', '-std=c++17', '-O2', '-static', *includes,
         root / 'probes/jvm/runner_probe.cpp', build / 'runner.o', jdk / 'lib/jvm.lib', '-o', exe])
    scenarios = []
    for name in ('runtime', 'unicode', 'missing', 'exception', 'invalid-utf8', 'exit-hook'):
        result = run([exe, classes, library, name])
        (build / (name + '.stdout.log')).write_text(result.stdout, encoding='utf-8')
        (build / (name + '.stderr.log')).write_text(result.stderr, encoding='utf-8')
        if 'private-test-exception-must-not-appear-in-report' in result.stdout + result.stderr:
            raise ValueError('Java exception text leaked into diagnostics')
        data = json.loads(result.stdout.strip().splitlines()[-1])
        if name == 'runtime':
            java = json.loads(result.stdout.strip().splitlines()[-2])
            if any(value != 'passed' for value in java['probes'].values()):
                raise ValueError('Java/JNI runtime probe failed')
            data['javaProbes'] = java['probes']
        scenarios.append(data)
    report.update(status='passed', scenarios=scenarios)
except Exception as error:
    report.update(status='failed', error=str(error))
finally:
    report['commands'] = commands
    (root / 'artifacts/jvm-runner-host-reference.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({key: value for key, value in report.items() if key != 'commands'}, indent=2))
if report['status'] != 'passed':
    raise SystemExit(1)
