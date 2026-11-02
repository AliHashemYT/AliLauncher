"""Exercise the real generated wrapper against malformed read-only API responses."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-module-context-probes/reference'; out.mkdir(exist_ok=True)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
base = root / 'build/openjdk-context-probes/reference/context_reference.cpp'
receipt = json.loads((root / 'artifacts/openjdk-context-reference.json').read_text())
if sha(base) != receipt['fixtureSha256']:
    raise ValueError('Preserve the 1.12 reference fixture')
text = base.read_text().split('int main() {')[0].replace('#include "context_probe.h"',
    '#include "module_context_probe.h"')
text += r'''
struct SegmentFixture { uint64_t start; uint32_t size; int32_t protection; };
struct ModuleFixture { uint64_t size; char name[256]; SegmentFixture segments[4]; uint32_t count; uint8_t fingerprint[20]; };
static int module_mode;
extern "C" int sceKernelGetModuleList(uint32_t* list, size_t capacity, size_t* count) {
    assert(capacity == 256);
    if (module_mode == 1) return -1;
    if (module_mode == 2) return 0;
    *count = module_mode == 3 ? 257 : module_mode == 4 ? 0 : 1;
    list[0] = 7;
    if (module_mode == 5) reinterpret_cast<uint64_t*>(list)[128] = 0;
    if (module_mode == 6) reinterpret_cast<uint64_t*>(count)[1] = 0;
    return 0;
}
extern "C" int sceKernelGetModuleInfo(uint32_t module, void* output) {
    assert(module == 7);
    auto* info = reinterpret_cast<ModuleFixture*>(output);
    assert(info->size == 352);
    if (module_mode == 7) return -1;
    if (module_mode == 8) return 0;
    info->count = module_mode == 9 ? 5 : 2;
    const uint64_t addresses[] = {reinterpret_cast<uint64_t>(&ps4jvm_context_probe),
                                reinterpret_cast<uint64_t>(&pthread_kill)};
    for (int i=0; i<2; ++i) info->segments[i] = {addresses[i], 1, 5};
    if (module_mode == 10) info->segments[1].protection = 1;
    if (module_mode == 11) info->segments[0].protection = 1;
    if (module_mode == 12) info->segments[1].start += 1;
    if (module_mode == 13) info->segments[1].size = 0;
    if (module_mode == 14) info->segments[1].start = UINT64_MAX;
    if (module_mode == 15) reinterpret_cast<uint64_t*>(info)[44] = 0;
    if (module_mode == 16) info->size = 0;
    return 0;
}
int main() {
    assert(ps4jvm_context_probe(NULL) == EINVAL);
    // Preserve all original action/delivery/restoration boundary checks.
    for (mode=0; mode<=9; ++mode) {
        action={}; mask={}; sends=installs=queries=sleeps=0;
        if (mode == 3) action.handler=owned_action;
        Ps4jvmSignalReport result={};
        int code=ps4jvm_candidate_signal_probe(&result);
        if (!mode) assert(!code && result.context_layout_matches && !result.handler_retained);
        else assert(code != 0);
    }
    for (module_mode=0; module_mode<=16; ++module_mode) {
        mode=0; mapping_mode=1; action={}; mask={}; sends=installs=queries=sleeps=0;
        Ps4jvmContextReport result={};
        int code=ps4jvm_context_probe(&result);
        assert(result.signal.delivered == 1 && result.signal.context_layout_matches);
        assert(!result.signal.handler_retained && !action.handler && !mask.bits[0]);
        assert(result.mapping_code == -1 && !result.pc_executable_mapping);
        if (!module_mode) {
            assert(!code && result.module_count == 1 && result.module_canaries_intact);
            assert(result.control_executable_module && result.pc_executable_module);
            assert(result.pc_segment_start == result.signal.saved_pc && result.pc_segment_end == result.signal.saved_pc+1);
        } else assert(code != 0);
        if (module_mode == 5 || module_mode == 6 || module_mode == 15) assert(!result.module_canaries_intact);
    }
    module_mode=0;
    for (mapping_mode=0; mapping_mode<=6; ++mapping_mode) {
        mode=0; action={}; mask={}; sends=installs=queries=sleeps=0;
        Ps4jvmContextReport result={};
        int code=ps4jvm_context_probe(&result);
        assert(mapping_mode == 6 ? code == EFAULT : code == 0);
        assert(result.pc_executable_mapping == (mapping_mode == 0));
    }
    mode=1; action={}; mask={};
    Ps4jvmContextReport result={};
    assert(ps4jvm_context_probe(&result) == ENOSYS && !result.module_count && !result.pc_executable_module);
}
'''
text = text.replace('static int mapping_mode;',
    'extern "C" int ps4jvm_candidate_signal_probe(Ps4jvmSignalReport*);\nstatic int mapping_mode;')
fixture = out / 'module_reference.cpp'; fixture.write_text(text)
generated = out.parent / 'module_context_probe.cpp'
exe = out / 'module-reference.exe'
command = list(map(str, [root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe', '-std=c++17',
    '-O2', '-static', '-DPS4JVM_SIGNAL_REFERENCE=1', '-I', native, generated, fixture, '-o', exe]))
compiled = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compiled.stdout + compiled.stderr)
compiled.check_returncode()
result = subprocess.run([str(exe)], capture_output=True)
(out / 'run.log').write_bytes(result.stdout + result.stderr)
report = {'schema': 1, 'status': 'passed' if not result.returncode else 'failed', 'cases': 36,
    'evidence': 'desktop-injected-boundary-tests', 'consoleTested': False, 'javaExecuted': False,
    'generatedProbeSha256': sha(generated), 'fixtureSha256': sha(fixture), 'baseFixtureSha256': sha(base),
    'compileCommand': command, 'exitCode': result.returncode,
    'scope': 'Action/delivery restoration, module list/info bounds and canaries, executable segment membership, mapping failures'}
(root / 'artifacts/openjdk-module-context-reference.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report))
result.check_returncode()
