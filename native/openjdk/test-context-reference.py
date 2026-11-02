"""Exercise the generated context probe with explicit injected boundary failures."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-context-probes/reference'; out.mkdir(exist_ok=True)
generated = out.parent / 'context_probe.cpp'
model = native / 'signal_reference.cpp'
text = model.read_text(encoding='utf-8')
changes = [('#include "orbis_signal_probe.h"', '#include "context_probe.h"'),
    ('context[30]', 'context[40]'), ('context[22]', 'context[28]'),
    ('context[25]', 'context[31]'), ('context[27]', 'context[33]'),
    ('int info = 30;', 'context[29] = mode == 10 ? 0 : 0x43; context[32] = 0x3b;\n'
     '    if (mode == 11) context[31] = 0;\n    int info = 30;')]
for before, after in changes:
    if text.count(before) != 1:
        raise ValueError('Reference anchor is not unique: ' + before)
    text = text.replace(before, after)
prefix = '''
static int mapping_mode;
struct MappingFixture { uint64_t start, end, offset; int32_t protection, type; uint32_t flags; char name[32]; };
extern "C" int sceKernelVirtualQuery(const void* address, int, void* output, size_t bytes) {
    assert(bytes == 72);
    if (mapping_mode == 1) return -1;
    if (mapping_mode == 2) return 0; // Successful stub with unwritten output.
    MappingFixture result = {};
    result.start = reinterpret_cast<uintptr_t>(address) - 16;
    result.end = reinterpret_cast<uintptr_t>(address) + 16;
    result.protection = mapping_mode == 3 ? 1 : 5;
    result.flags = mapping_mode == 4 ? 0 : 16;
    if (mapping_mode == 5) result.end = result.start;
    memcpy(output, &result, sizeof(result));
    if (mapping_mode == 6) reinterpret_cast<uint64_t*>(output)[9] = 0;
    return 0;
}
'''
text = text.replace('int main() {', prefix + '\nint main() {')
position = text.rfind('}')
extra = '''
    assert(ps4jvm_context_probe(NULL) == EINVAL);
    for (mapping_mode = 0; mapping_mode <= 6; ++mapping_mode) {
        mode=0; action={}; mask={}; sends=installs=queries=sleeps=0;
        Ps4jvmContextReport result={};
        int code=ps4jvm_context_probe(&result);
        assert(result.signal.delivered == 1 && result.signal.context_layout_matches && result.selectors_match);
        assert(!result.signal.handler_retained && !action.handler && mask.bits[0] == 0);
        if (!mapping_mode) assert(!code && result.pc_executable_mapping && result.context_base_bytes == 64);
        else assert(code == EPROTO && !result.pc_executable_mapping);
        if (mapping_mode == 6) assert(!result.mapping_canaries_intact);
    }
    mapping_mode = 0;
    for (mode=9; mode<=11; ++mode) {
        action={}; mask={}; sends=installs=queries=sleeps=0;
        Ps4jvmContextReport result={};
        assert(ps4jvm_context_probe(&result) == EPROTO && !result.signal.context_layout_matches);
        assert(!result.signal.handler_retained && !action.handler && mask.bits[0] == 0);
    }
'''
text = text[:position] + extra + text[position:]
fixture = out / 'context_reference.cpp'; fixture.write_text(text, encoding='utf-8')
exe = out / 'context-reference.exe'
command = list(map(str, [root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe', '-std=c++17',
    '-O2', '-static', '-DPS4JVM_SIGNAL_REFERENCE=1', '-Dps4jvm_signal_probe=ps4jvm_candidate_signal_probe',
    '-I', native, generated, fixture, '-o', exe]))
compiled = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compiled.stdout + compiled.stderr)
compiled.check_returncode()
result = subprocess.run([str(exe)], capture_output=True)
(out / 'run.log').write_bytes(result.stdout + result.stderr)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
report = {'schema': 1, 'status': 'passed' if not result.returncode else 'failed',
    'evidence': 'desktop-injected-boundary-tests', 'consoleTested': False, 'nativeSignalDelivered': False,
    'cases': 22, 'scope': 'Eleven original signal cases plus null/context anchors and seven native mapping models',
    'generatedProbeSha256': sha(generated), 'fixtureSha256': sha(fixture), 'baseFixtureSha256': sha(model),
    'compileCommand': command, 'exitCode': result.returncode}
(root / 'artifacts/openjdk-context-reference.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report))
result.check_returncode()
