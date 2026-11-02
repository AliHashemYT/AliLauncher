#!/usr/bin/env python3
"""Verify actual startup overlays preserve pinned code and publish phase evidence."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SCOPE_MARKERS = {
    775: 'zero_heap_initialize_return',
    941: 'zero_metaspace_arbitrary_reservation_return',
    965: 'zero_metaspace_expandable_context_return',
    971: 'zero_metaspace_nonexpandable_context_return',
    1009: 'zero_metaspace_get_chunk_result_return',
}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def normalized(text):
    # Inserting a return marker moves a trailing source comment to the
    # marker line; stripping that marker may leave whitespace before '//'.
    return re.sub(r'\s+', ' ', text).replace(' //', '//').strip()


def main():
    builder = module('zero_builder', ROOT / 'native/openjdk/build-zero-runtime.py')
    overlay = module('zero_overlay', ROOT / 'native/openjdk/prepare-source.py')
    report_path = ROOT / 'artifacts/openjdk-zero-runtime-build.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    builder.verify(report['builder']['path'], report['builder']['sha256'])
    assert report['runtimeReportSchema'] == 4
    assert report['vmStartupTraceHook'] == 'ps4jvm_zero_vm_trace'
    archive = builder.archive_member_hashes(report['hotspotArchive']['path'])
    phases = report['vmStartupTracePhases']
    assert len({row['phase'] for row in phases}) == len(phases)
    assert len({row['name'] for row in phases}) == len(phases)
    observed_phases = []
    preserved = []
    for row in report['vmStartupOverrides']:
        record = next(item for item in report['objects'] if item['source'] == row['generated'])
        builder.verify(record['source'], record['sourceSha256'])
        builder.verify(record['object'], record['objectSha256'])
        assert archive[Path(record['object']).name] == record['objectSha256']
        original_path = builder.SOURCE / row['source']
        builder.verify(original_path, row['originalSha256'])
        generated = Path(row['generated']).read_text(encoding='utf-8')
        observed_phases += [int(value) for value in re.findall(r'ps4jvm_zero_record_vm_phase\((\d+)\);', generated)]
        scopes = re.findall(r'Ps4jvmZeroVmPhaseReturn (zero_[a-z_]+_return)\((\d+)\);', generated)
        for variable, value in scopes:
            assert SCOPE_MARKERS.get(int(value)) == variable
        observed_phases += [int(value) for variable, value in scopes]
        stripped = generated.removeprefix('#include "zero_runtime_config.h"\n')
        stripped = re.sub(r'ps4jvm_zero_record_vm_phase\(\d+\);', '', stripped)
        stripped = re.sub(r'Ps4jvmZeroVmPhaseReturn zero_[a-z_]+_return\(\d+\);', '', stripped)
        if row['source'].endswith('universe.cpp'):
            heap = overlay.extract_function(generated, 'jint Universe::initialize_heap()')
            assert heap.count('return _collectedHeap->initialize();') == 1
            assert heap.count('Ps4jvmZeroVmPhaseReturn zero_heap_initialize_return(775);') == 1
            assert heap.index('ps4jvm_zero_record_vm_phase(774);') < heap.index(
                'Ps4jvmZeroVmPhaseReturn zero_heap_initialize_return(775);') < heap.index(
                'return _collectedHeap->initialize();')
            universe = overlay.extract_function(generated, 'jint universe_init()')
            assert universe.index('ps4jvm_zero_record_vm_phase(725);') < universe.index('return JNI_EINVAL;')
            assert 'return JNI_EINVAL;\n  }\n  ps4jvm_zero_record_vm_phase(726);' in universe
        if row['source'].endswith('safepointMechanism.cpp'):
            stripped = stripped.removeprefix('#include <errno.h>\n')
            stripped = re.sub(r'ps4jvm_zero_record_polling_pages\([^;]+\);', '', stripped)
            for kind in ('bad', 'good'):
                stripped = stripped.replace('const bool zero_' + kind + '_protected = ', '')
                stripped = re.sub(r'const int zero_' + kind + r'_code = [^;]+;', '', stripped)
            # Exact production calls remain once each, including the protection
            # calls whose formerly ignored results are now merely recorded.
            for operation in ('os::reserve_memory(allocation_size)',
                              'os::commit_memory_or_exit(polling_page, allocation_size, false,',
                              'os::protect_memory(bad_page,  page_size, os::MEM_PROT_NONE)',
                              'os::protect_memory(good_page, page_size, os::MEM_PROT_READ)'):
                assert generated.count(operation) == 1
        assert normalized(stripped) == normalized(original_path.read_text(encoding='utf-8'))
        preserved.append(row['source'])
    loader = report['classLoaderBootstrap']
    builder.verify(loader['source'], loader['sourceSha256'])
    builder.verify(loader['object'], loader['objectSha256'])
    assert archive[Path(loader['object']).name] == loader['objectSha256']
    observed_phases += [int(value) for value in re.findall(r'ps4jvm_zero_record_vm_phase\((\d+)\);',
                                                        Path(loader['source']).read_text(encoding='utf-8'))]
    backend = report['canonicalizerBackend']
    builder.verify(backend['source'], backend['sourceSha256'])
    builder.verify(backend['object'], backend['objectSha256'])
    assert archive[Path(backend['object']).name] == backend['objectSha256']
    observed_phases += [int(value) for value in re.findall(r'ps4jvm_zero_record_vm_phase\((\d+)\);',
                                                        Path(backend['source']).read_text(encoding='utf-8'))]
    assert sorted(observed_phases) == sorted(row['phase'] for row in phases)
    assert set(preserved) == {
        'src/hotspot/share/runtime/thread.cpp', 'src/hotspot/share/runtime/init.cpp',
        'src/hotspot/share/runtime/safepointMechanism.cpp', 'src/hotspot/share/memory/universe.cpp',
        'src/hotspot/share/gc/shared/genCollectedHeap.cpp',
        'src/hotspot/share/memory/metaspace.cpp',
        'src/hotspot/share/memory/metaspace/metaspaceContext.cpp',
        'src/hotspot/share/memory/metaspace/chunkManager.cpp',
    }
    primitive = next(row for row in report['objects'] if Path(row['source']).name == 'zero-hotspot-primitives.cpp')
    builder.verify(primitive['source'], primitive['sourceSha256'])
    primitive_text = Path(primitive['source']).read_text(encoding='utf-8')
    assert 'const size_t page = ps4j_page_size();' in overlay.extract_function(primitive_text, 'int os::vm_page_size()')
    assert 'Bsd::set_page_size(vm_page_size());' in overlay.extract_function(primitive_text, 'void os::init()')
    functions = '\n'.join(overlay.extract_function(primitive_text, signature) for signature in
                          ('extern "C" void ps4jvm_zero_record_vm_phase(',
                           'extern "C" void ps4jvm_zero_record_polling_pages(',
                           'extern "C" void ps4jvm_get_zero_runtime_report('))
    out = Path('D:/PS4-Java-Builds/zero-runtime/startup-reference-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True, exist_ok=False)
    source = out / 'startup-recorder-reference.cpp'
    source.write_text('#include "zero_runtime_config.h"\n#include <assert.h>\n#include <errno.h>\n#include <stdio.h>\n'
                      'Ps4jvmZeroRuntimeReport zero_state; unsigned callbacks, observed_phase;\n'
                      'extern "C" void ps4jvm_zero_vm_trace(unsigned phase) {\n'
                      '  assert(zero_state.vm_phase == phase && zero_state.stage == 10);\n'
                      '  observed_phase = phase; ++callbacks;\n}\n' + functions + r'''
unsigned heap_initializer_calls;
int heap_initializer_return_probe() {
    assert(observed_phase == 774 && zero_state.vm_phase == 774);
    ++heap_initializer_calls;
    return -37;
}
int heap_direct_return_probe() {
    ps4jvm_zero_record_vm_phase(774);
    Ps4jvmZeroVmPhaseReturn zero_heap_initialize_return(775);
    return heap_initializer_return_probe();
}
int main() {
    unsigned cases = 0; zero_state.schema = 4; zero_state.stage = 10;
    ps4jvm_zero_record_vm_phase(100);
    assert(callbacks == 1 && observed_phase == 100 && zero_state.vm_phase == 100); ++cases;
    ps4jvm_zero_record_polling_pages(16384, 32768, 0, ENOSYS, ENOSYS);
    assert(callbacks == 1 && zero_state.vm_page_bytes == 16384 && zero_state.polling_allocation_bytes == 32768 &&
           zero_state.polling_reserved_address == 0 && zero_state.polling_bad_protect_code == ENOSYS &&
           zero_state.polling_good_protect_code == ENOSYS); ++cases;
    ps4jvm_zero_record_polling_pages(16384, 32768, 0x100000, 0, EACCES);
    ps4jvm_zero_record_vm_phase(307);
    assert(callbacks == 2 && observed_phase == 307 && zero_state.polling_reserved_address == 0x100000 &&
           zero_state.polling_bad_protect_code == 0 && zero_state.polling_good_protect_code == EACCES); ++cases;
    Ps4jvmZeroRuntimeReport snapshot = {}; ps4jvm_get_zero_runtime_report(&snapshot);
    assert(snapshot.schema == 4 && snapshot.stage == 10 && snapshot.vm_phase == 307 &&
           snapshot.polling_good_protect_code == EACCES); ++cases;
    ps4jvm_get_zero_runtime_report(NULL); assert(callbacks == 2); ++cases;
    assert(heap_direct_return_probe() == -37 && heap_initializer_calls == 1 && callbacks == 4 &&
           observed_phase == 775 && zero_state.vm_phase == 775); ++cases;
    printf("{\"passed\":%u}\n", cases);
}
''', encoding='utf-8')
    exe = out / 'startup-recorder-reference.exe'
    command = [str(builder.LLVM / 'clang++.exe'), '-std=c++17', '-O2',
               '-I', str(Path(report['configurationHeader']['path']).parent),
               '-I', str(ROOT / 'native/openjdk'), '-I', str(ROOT / 'native/libjava'), str(source), '-o', str(exe)]
    compiled = subprocess.run(command, capture_output=True, text=True)
    (out / 'compile.log').write_text(compiled.stdout + compiled.stderr, encoding='utf-8')
    if compiled.returncode:
        raise RuntimeError('Startup recorder reference failed: ' + str(out / 'compile.log'))
    result = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
    (out / 'run.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    checks = json.loads(result.stdout)['passed']
    evidence = {'schema': 1, 'status': 'passed', 'sourceCommit': builder.PIN,
                'buildReport': {'path': str(report_path), 'sha256': builder.sha(report_path)},
                'pinnedStartupSourcesPreserved': preserved, 'actualPhaseMarkersVerified': len(phases),
                'classLoaderOverlay': {'path': loader['source'], 'sha256': loader['sourceSha256']},
                'recorderBoundaryChecksPassed': checks, 'source': {'path': str(source), 'sha256': builder.sha(source)},
                'compileCommand': command, 'runLog': str(out / 'run.log'),
                'scope': 'Exact generated recorder functions on Windows plus target archive and pinned startup call preservation; startup calls not executed',
                'nativeSyscallsExecuted': False, 'jniVmCreated': False, 'javaExecuted': False, 'consoleTested': False}
    (ROOT / 'artifacts/openjdk-zero-startup-trace-reference.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'passed', 'pinnedStartupSourcesPreserved': len(preserved),
                      'actualPhaseMarkersVerified': len(phases), 'recorderBoundaryChecksPassed': checks}))


if __name__ == '__main__':
    main()
