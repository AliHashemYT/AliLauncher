"""Compile the real GPU JNI adapter on PC with typed ownership/failure responses."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha}


def main():
    inputs, commands = {}, []
    def bind(path):
        row = binding(path)
        inputs[row['path']] = row
        return row
    source_report = ROOT/'artifacts/gpu-java-opengl-bridge-build.json'
    native = json.loads(source_report.read_text())
    bind(source_report)
    original = next(c['command'] for c in native['commands'] if '-c' in c['command'])
    include = []
    for index, arg in enumerate(original):
        if arg == '-I' and ('/include' in original[index+1].replace('\\', '/') or 'mesa-ps4-' in original[index+1]):
            include += ['-I', original[index+1]]
    llvm = ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    out = Path('D:/PS4-Java-Builds/gpu-java-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    executable = out/'bridge-reference.exe'
    bind(__file__)
    bind(HERE/'bridge.c')
    bind(ROOT/'native/gpu/java/opengl_bridge.c')
    command = [str(llvm/'clang.exe'), '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-H', *include,
               str(HERE/'bridge.c'), '-o', str(executable)]
    env = dict(os.environ)
    env['PATH'] = str(llvm) + os.pathsep + env.get('PATH', '')
    for name, argv in [('compile-reference', command), ('run-reference', [str(executable)])]:
        bind(argv[0])
        process = subprocess.run(argv, env=env, capture_output=True, text=True, errors='replace', timeout=60)
        log = out/(name + '.log')
        log.write_text(process.stdout + process.stderr)
        commands.append({'command': argv, 'exitCode': process.returncode, 'log': bind(log)})
        if process.returncode:
            raise ValueError('Reference failed: ' + str(log))
        if name.startswith('compile'):
            for line in process.stderr.splitlines():
                found = re.fullmatch(r'\.+ (.+)', line)
                if found:
                    bind(found.group(1))
        else:
            result = json.loads(process.stdout)
    for row in inputs.values():
        if binding(row['path']) != row:
            raise ValueError('Reference input changed')
    report = {'schema': 1, **result, 'adapterSource': binding(ROOT/'native/gpu/java/opengl_bridge.c'),
              'inputs': list(inputs.values()), 'commands': commands, 'executable': binding(executable),
              'scope': 'PC execution of the actual EGL/JNI adapter with typed failure responses. Resource ownership, cleanup retry and bounded lookup checks only; no native console/GPU execution.'}
    target = ROOT/'artifacts/gpu-java-bridge-reference.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'checks': report['checks'], 'report': str(target)}))


if __name__ == '__main__':
    main()
