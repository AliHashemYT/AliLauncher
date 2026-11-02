"""Inject API boundary failures into the actual 1.15 generated probe."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-protection-context-probes/reference'
out.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
base = root / 'build/openjdk-module-context-probes/reference/module_reference.cpp'
receipt = json.loads((root / 'artifacts/openjdk-module-context-reference.json').read_text())
if sha(base) != receipt['fixtureSha256']:
    raise ValueError('Frozen module fixture changed')
text = base.read_text().split('int main() {')[0].replace('module_context_probe.h', 'protection_context_probe.h')
text += r'''
static int range_mode;
extern "C" int sceKernelQueryMemoryProtection(void* address, void** start, void** end, int32_t* protection) {
    if(range_mode==1) return -1;
    if(range_mode==2) return 0; // Stub success must not become a capability.
    *start=reinterpret_cast<void*>(reinterpret_cast<uintptr_t>(address)-16);
    *end=reinterpret_cast<void*>(reinterpret_cast<uintptr_t>(address)+16);
    *protection=range_mode==3 ? 1 : 5;
    if(range_mode==4) *end=*start;
    if(range_mode==5) *start=reinterpret_cast<void*>(reinterpret_cast<uintptr_t>(address)+1);
    if(range_mode==6) reinterpret_cast<uint64_t*>(end)[2]=0; // trailing canary
    if(range_mode==7) protection[1]=0; // adjacent padding
    return 0;
}
int main() {
    assert(ps4jvm_context_probe(nullptr)==EINVAL);
    for(module_mode=0;module_mode<=16;++module_mode) {
        mode=0; range_mode=0; action={}; mask={}; sends=installs=queries=sleeps=0;
        Ps4jvmContextReport r{}; assert(ps4jvm_context_probe(&r)==0);
        assert(r.signal_code==0 && r.context_code==0 && r.restoration_code==0 && r.address_code==0);
        assert(r.signal.delivered==1 && !r.signal.handler_retained && !action.handler && !mask.bits[0]);
        assert(r.module_validation_code==0 ? module_mode==0 : module_mode!=0);
        if(module_mode==16) assert(!strcmp(r.module_failure_reason,"info_size") && r.module_returned_size==0);
        if(module_mode==5 || module_mode==6 || module_mode==15) assert(!r.module_canaries_intact);
    }
    module_mode=0;
    for(range_mode=0;range_mode<=7;++range_mode) {
        mode=0; action={}; mask={}; sends=installs=queries=sleeps=0;
        Ps4jvmContextReport r{}; int code=ps4jvm_context_probe(&r);
        assert((range_mode==0)==(code==0));
        assert(r.signal_code==0 && r.context_code==0 && r.restoration_code==0);
        assert(r.module_validation_code==0); // Range rejection stays separate.
        assert((range_mode==0)==bool(r.pc_executable_mapping));
        if(range_mode==6 || range_mode==7) assert(code==EFAULT && !r.mapping_canaries_intact);
    }
    range_mode=0;
    for(mode=1;mode<=9;++mode) {
        action={}; mask={}; sends=installs=queries=sleeps=0;
        if(mode==3) action.handler=owned_action;
        Ps4jvmContextReport r{}; assert(ps4jvm_context_probe(&r)!=0);
        assert(mode==9 ? r.signal_code==0 && r.context_code!=0 : r.signal_code!=0);
    }
}
'''
fixture = out / 'protection_reference.cpp'
fixture.write_text(text)
generated = out.parent / 'protection_context_probe.cpp'
exe = out / 'protection-reference.exe'
command = list(map(str, [root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe',
    '-std=c++17', '-O2', '-static', '-DPS4JVM_SIGNAL_REFERENCE=1', '-I', native,
    generated, fixture, '-o', exe]))
compiled = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compiled.stdout + compiled.stderr)
compiled.check_returncode()
result = subprocess.run([str(exe)], capture_output=True)
(out / 'run.log').write_bytes(result.stdout + result.stderr)
report = {'schema': 1, 'status': 'passed' if result.returncode == 0 else 'failed',
    'cases': 35, 'evidence': 'desktop-injected-boundary-tests', 'consoleTested': False,
    'javaExecuted': False, 'generatedProbeSha256': sha(generated), 'fixtureSha256': sha(fixture),
    'baseFixtureSha256': sha(base), 'exitCode': result.returncode, 'compileCommand': command}
(root / 'artifacts/openjdk-protection-context-reference.json').write_text(json.dumps(report, indent=2))
print(json.dumps({'status': report['status'], 'cases': report['cases']}))
result.check_returncode()
