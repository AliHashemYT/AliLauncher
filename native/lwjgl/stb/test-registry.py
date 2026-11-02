"""Exercise the production expanded resolver with boundary and failure cases."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]

def main():
    inputs = {}
    def bind(path, sha=None):
        path = Path(path).resolve()
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha is not None and value != sha:
            raise ValueError('Registry input changed: ' + str(path))
        row = {'path': str(path), 'sha256': value}
        inputs[str(path)] = row
        return row
    report_path = ROOT / 'artifacts/openjdk-zero-stb-candidate.json'
    bound_report = bind(report_path)
    report = json.loads(report_path.read_text())
    bind(__file__)
    for key in ('registrySource', 'registryObject', 'tableSource', 'tableObject', 'hotspotArchive', 'strictLink'):
        bind(report[key]['path'], report[key]['sha256'])
    if (report['staticBindings'] != 4276 or report['baselineBindingsPreserved'] != 4060 or
            report['preservedVmMembers'] != 503 or report['registryCapacity'] != 8192):
        raise ValueError('Unexpected STB candidate preservation')
    table = Path(report['tableSource']['path']).read_text()
    names = re.findall(r'\{"([^"\n]+)", [^\n]+\},', table)
    if names != sorted(set(names)) or len(names) != 4276 or not set(report['addedBindings']) <= set(names):
        raise ValueError('Malformed combined JNI table')
    out = Path('D:/PS4-Java-Builds/stb-registry-reference') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    compiler = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
    bind(compiler)
    fixture = ROOT / 'native/lwjgl/stb/registry_reference.cpp'
    bind(fixture)
    jdk = ROOT / '.deps/jdk-17.0.16+8'
    pinned = ROOT / '.deps/openjdk17-bsd'
    includes = [ROOT / 'native/openjdk', jdk / 'include', jdk / 'include/win32',
                pinned / 'src/java.base/share/native/libjava', pinned / 'src/java.base/windows/native/libjava',
                pinned / 'src/hotspot/share/include', pinned / 'src/hotspot/os/windows/include']
    for path in (ROOT / 'native/openjdk/orbis_builtin_java.h', jdk / 'include/jni.h', jdk / 'include/win32/jni_md.h', pinned / 'src/java.base/share/native/libjava/jni_util.h'):
        bind(path)
    exe = out / 'registry-reference.exe'
    command = [str(compiler), '-std=c++17', '-O2', *[x for path in includes for x in ('-I', str(path))],
               report['registrySource']['path'], str(fixture), '-o', str(exe)]
    p = subprocess.run(command, capture_output=True, text=True, timeout=60)
    (out / 'compile.log').write_text(p.stdout + p.stderr)
    if p.returncode:
        raise ValueError('Registry compilation failed: ' + str(out / 'compile.log'))
    cases, checks = [], 0
    env = dict(os.environ)
    env['PATH'] = str(compiler.parent) + os.pathsep + env.get('PATH', '')
    for count in (3, 4096, 4276, 8192):
        p = subprocess.run([str(exe), str(count)], capture_output=True, text=True, timeout=15, env=env)
        (out / ('case-' + str(count) + '.log')).write_text(p.stdout + p.stderr)
        match = re.fullmatch(r'STB_REGISTRY_PASS ' + str(count) + r' (\d+)\n?', p.stdout)
        if p.returncode or not match:
            raise ValueError('Registry boundary test failed: ' + str(count))
        n = int(match[1]); checks += n
        cases.append({'entries': count, 'checks': n, 'exitCode': p.returncode})
    bind(exe)
    for row in list(inputs.values()):
        bind(row['path'], row['sha256'])
    result = {'schema': 1, 'status': 'passed_pc_stb_registry_only', 'candidateBuildReport': bound_report,
              'inputs': list(inputs.values()), 'compileCommand': command, 'cases': cases, 'checks': checks,
              'staticBindingsVerified': 4276, 'baselineBindingsPreserved': 4060, 'registryCapacity': 8192,
              'productionRegistryExecuted': True, 'functionAddressesInjected': True,
              'actualTargetJniExecuted': False, 'consoleTested': False, 'nativePlay': False,
              'scope': 'Production resolver publication, capacity boundaries, sorted entries and every lookup at four table sizes; injected addresses only, no target Java execution.'}
    (ROOT / 'artifacts/openjdk-zero-stb-registry-reference.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'cases': len(cases), 'checks': checks}))

if __name__ == '__main__':
    main()
