"""Verify the actual 1.22 delta and execute its production registry on PC."""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('gpu_stb_builder', HERE / 'build.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def main():
    inputs, checks, rejected = {}, 0, []

    def bind(path, expected=None):
        row = b.binding(path)
        b.require(expected is None or row['sha256'] == expected['sha256'], 'Reference input changed: ' + str(path))
        inputs[row['path']] = row
        return row

    def check(value, message):
        nonlocal checks
        b.require(value, message)
        checks += 1

    def reject(name, callback):
        try:
            callback()
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError('Malformed data was accepted: ' + name)

    def read(path, expected=None):
        bind(path, expected)
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))

    bind(__file__)
    bind(HERE / 'build.py')
    report = read(b.REPORT)
    check(report['status'] == 'compiled_and_strict_linked_gpu_openal_stb_runtime' and report['staticBindings'] == 4273 and report['baselineBindingsPreserved'] == 4057, 'Wrong combined runtime')
    check(report['registryCapacity'] == 8192 and report['preservedVmMembers'] == 503, 'Wrong capacity or VM preservation')
    closure = read(report['verifiedInputClosure']['path'], report['verifiedInputClosure'])
    check(len(closure) == report['verifiedInputCount'], 'Incomplete input closure')
    expected_inputs = {row['path']: row for row in closure}
    check(len(expected_inputs) == len(closure), 'Duplicate closure input')
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(b.binding, expected_inputs):
            check(row == expected_inputs[row['path']], 'Reference inherited input changed: ' + row['path'])
            inputs[row['path']] = row
    receipt = read(report['baselineConsoleReceipt']['path'], report['baselineConsoleReceipt'])
    check(report['baselineConsoleSourceAssociationVerified'] is True and receipt['status'] == 'passed_java_gpu_window_correctness' and
          receipt['runId'] == report['baselineConsoleRunId'] == '1864729' and
          receipt['packageSha256'] == report['baselineConsolePackageSha256'] and receipt['javaOpenALVerified'] is True,
          'Successful actual GPU/OpenAL baseline proof changed')
    for key in ('registrySource', 'registryObject', 'tableSource', 'tableObject', 'hotspotArchive', 'strictLink', 'nativeStbArchive', 'coreJar', 'stbJar'):
        bind(report[key]['path'], report[key])
    old = read(report['actualBaselineRuntime']['path'], report['actualBaselineRuntime'])
    source = Path(old['registrySource']['path']).read_text()
    generated = Path(report['registrySource']['path']).read_text()
    check(b.extend_registry(source) == generated, 'Unexpected production registry edit')
    for name, value in [('missing-limit', source.replace('count > 4096', 'count > 4000')),
                        ('missing-openal', source.replace('JNI_OnLoad_lwjgl_openal', 'JNI_OnLoad_fake')),
                        ('preexisting-stb', source + '\n// JNI_OnLoad_lwjgl_stb\n')]:
        reject(name, lambda value=value: b.extend_registry(value))
    _, old_names, _ = b.table_parts(Path(old['tableSource']['path']).read_text())
    _, names, _ = b.table_parts(Path(report['tableSource']['path']).read_text())
    check(len(names) == 4273 and len(old_names) == 4057 and all(names.get(k) == v for k, v in old_names.items()), 'Baseline mapping changed')
    check(set(names) - set(old_names) == set(report['addedBindings']) and len(report['addedBindings']) == 216, 'Actual added JNI surface changed')
    check({'JNI_OnLoad_lwjgl_openal', 'JNI_OnLoad_lwjgl_stb', 'JNI_OnLoad_lwjgl_glfw'} <= set(names), 'Required initializer omitted')
    old_entries = b.jar_entries(report['baselineCoreJar']['path'])
    new_entries = b.jar_entries(report['coreJar']['path'])
    delta = b.core_delta(old_entries, new_entries)
    check(delta == read(report['coreJarEntryComparison']['path'], report['coreJarEntryComparison']), 'Core-entry proof differs')
    check(sum(row['preserved'] for row in delta) == report['preservedCoreEntries'], 'Core entries lost')
    altered = dict(new_entries); altered['org/lwjgl/system/MemoryUtil.class'] += b'bad'
    reject('unrelated-core-change', lambda: b.core_delta(old_entries, altered))
    altered = dict(new_entries); altered['injected.class'] = b'bad'
    reject('extra-core-entry', lambda: b.core_delta(old_entries, altered))
    altered = dict(new_entries); altered.pop('org/lwjgl/system/MemoryUtil.class')
    reject('missing-core-entry', lambda: b.core_delta(old_entries, altered))
    reject('no-loader-change', lambda: b.core_delta(old_entries, old_entries))

    ar_spec = importlib.util.spec_from_file_location('gpu_stb_test_ar', ROOT / 'native/libnio/build-runtime-candidate.py')
    ar = importlib.util.module_from_spec(ar_spec); ar_spec.loader.exec_module(ar)
    before, after = ar.ar_members(old['hotspotArchive']['path']), ar.ar_members(report['hotspotArchive']['path'])
    check(set(before) == set(after) and len(before) == 504 and before['zero-builtin-registry.o'] != after['zero-builtin-registry.o'], 'Private VM registry replacement failed')
    preserved = {name: value for name, value in before.items() if name != 'zero-builtin-registry.o'}
    check(all(after[name] == value for name, value in preserved.items()) and preserved == read(report['preservedVmMemberHashesManifest']['path'], report['preservedVmMemberHashesManifest']), 'Unrelated VM bytes changed')
    check(b.tls_shape(report['strictLink']['path']) == report['linkedTls'] and
          report['linkedTls']['alignment'] == report['baselineTls']['alignment'] == 32 and
          report['linkedTls']['memoryBytes'] == report['linkedTls']['fileBytes'] and
          report['additionalTlsBytes'] == report['linkedTls']['memoryBytes'] - report['baselineTls']['memoryBytes'] >= 0,
          'TLS loader contract changed')

    out = Path('D:/PS4-Java-Builds/gpu-stb-runtime-reference-1.22') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    compiler = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
    fixture = HERE / 'registry_reference.cpp'
    bind(compiler); bind(fixture)
    jdk, pinned = ROOT / '.deps/jdk-17.0.16+8', ROOT / '.deps/openjdk17-bsd'
    includes = [ROOT / 'native/openjdk', jdk / 'include', jdk / 'include/win32',
                pinned / 'src/java.base/share/native/libjava', pinned / 'src/java.base/windows/native/libjava',
                pinned / 'src/hotspot/share/include', pinned / 'src/hotspot/os/windows/include']
    for path in (ROOT / 'native/openjdk/orbis_builtin_java.h', jdk / 'include/jni.h', jdk / 'include/win32/jni_md.h', pinned / 'src/java.base/share/native/libjava/jni_util.h'):
        bind(path)
    exe = out / 'registry-reference.exe'
    command = [str(compiler), '-std=c++17', '-O2', *[arg for path in includes for arg in ('-I', str(path))], report['registrySource']['path'], str(fixture), '-o', str(exe)]
    p = subprocess.run(command, capture_output=True, text=True, timeout=60)
    log = out / 'compile.log'; log.write_text(p.stdout + p.stderr)
    check(p.returncode == 0, 'Registry reference compile failed: ' + str(log))
    names_path = out / 'actual-jni-names.txt'; names_path.write_text('\n'.join(names) + '\n')
    env = dict(os.environ); env['PATH'] = str(compiler.parent) + os.pathsep + env.get('PATH', '')
    cases = []
    for mode, value in [('capacity', '5'), ('capacity', '4057'), ('capacity', '4273'), ('capacity', '8192'), ('actual', str(names_path))]:
        p = subprocess.run([str(exe), mode, value], env=env, capture_output=True, text=True, timeout=30)
        case_log = out / ('case-' + str(len(cases)) + '.log'); case_log.write_text(p.stdout + p.stderr)
        match = re.fullmatch(r'GPU_STB_REGISTRY_PASS (\d+) (\d+)\n?', p.stdout)
        check(p.returncode == 0 and match is not None, 'Production registry execution failed: ' + str(case_log))
        check(int(match[1]) == (4273 if mode == 'actual' else int(value)), 'Wrong tested table size')
        cases.append({'mode': mode, 'entries': int(match[1]), 'checks': int(match[2]), 'exitCode': p.returncode, 'log': b.binding(case_log)})
    bind(exe); bind(names_path); bind(log)
    manifest = out / 'verified-reference-inputs.json'
    manifest.write_text(json.dumps(list(inputs.values()), indent=2) + '\n')
    result = {'schema': 1, 'status': 'passed_pc_gpu_openal_stb_registry_reference',
              'candidateBuildReport': b.binding(b.REPORT), 'outputDirectory': str(out),
              'inputs': [b.binding(__file__), b.binding(fixture), b.binding(manifest)],
              'verifiedInputClosure': b.binding(manifest), 'verifiedInputCount': len(inputs),
              'compileCommand': command, 'cases': cases, 'structuralChecks': checks,
              'registryChecks': sum(row['checks'] for row in cases), 'rejectedMutations': rejected,
              'productionRegistryExecuted': True, 'actualTableNamesExercised': 4273, 'functionAddressesInjected': True,
              'actualTargetJniExecuted': False, 'consoleTested': False, 'javaStbVerified': False, 'nativePlay': False,
              'scope': 'Actual GPU/OpenAL/STB delta, full verified input closure and preserved VM/core entries; production resolver capacity, negative cases and all 4273 real table names execute on PC with injected addresses. Native strict linking is recorded separately in the candidate build. No console Java/GPU/STB execution.'}
    target = ROOT / 'artifacts/gpu-stb-runtime-reference-1.22.json'
    target.write_text(json.dumps(result, indent=2) + '\n')
    (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps({'status': result['status'], 'structuralChecks': checks, 'registryChecks': result['registryChecks'], 'rejectedMutations': len(rejected), 'report': str(target)}))


if __name__ == '__main__':
    main()
