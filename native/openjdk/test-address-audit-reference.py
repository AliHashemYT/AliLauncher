"""Check bounded address-audit records under unwritten/corrupted native outputs."""
import hashlib
import json
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[2]
native=root/'native/openjdk'
out=root/'build/libjava-io-probe/address-reference'; out.mkdir(exist_ok=True)
fixture=out/'audit_reference.cpp'
fixture.write_text(r'''
#include "address_audit.h"
#include <assert.h>
#include <stddef.h>
#include <string.h>
struct Segment { uint64_t start; uint32_t size; int32_t protection; };
struct Module { uint64_t size; char name[256]; Segment segments[4]; uint32_t count; uint8_t fingerprint[20]; };
static int mode, range_mode, queries;
extern "C" int sceKernelQueryMemoryProtection(void* address, void** start, void** end, int* protection) {
    ++queries;
    if (range_mode==1) return -1;
    if (range_mode==2) return 0;
    *start=address; *end=reinterpret_cast<void*>(reinterpret_cast<uint64_t>(address)+16); *protection=5;
    if (range_mode==3) reinterpret_cast<uint32_t*>(protection)[1]=0;
    if (range_mode==4) reinterpret_cast<uint64_t*>(start)[-1]=0;
    return 0;
}
extern "C" int sceKernelGetModuleList(uint32_t* list, size_t capacity, size_t* count) {
    assert(capacity==256);
    if (mode==1) return -1;
    if (mode==2) return 0;
    *count=mode==3?257:mode==4?0:1; list[0]=7;
    if (mode==5) reinterpret_cast<uint64_t*>(list)[128]=0;
    if (mode==6) reinterpret_cast<uint64_t*>(count)[1]=0;
    return 0;
}
extern "C" int sceKernelGetModuleInfo(uint32_t handle, void* destination) {
    assert(handle==7);
    auto* output=reinterpret_cast<Module*>(destination); assert(output->size==352);
    if (mode==7) return -1;
    if (mode==10) return 0;
    output->count=mode==9?5:1;
    output->segments[0]={0x800000000ULL,4096,5};
    if (mode==8) reinterpret_cast<uint64_t*>(output)[44]=0;
    return 0;
}
static Ps4jvmAddressAudit report;
int main() {
    ps4jvm_address_audit(0x800000010ULL, NULL); assert(!queries);
    unsigned cases=1;
    for (mode=0; mode<=10; ++mode) {
        range_mode=0; ps4jvm_address_audit(0x800000010ULL,&report);
        assert(report.pc.contains_address && report.control.contains_address);
        if (mode>=1 && mode<=6) assert(report.completed==0);
        else if (mode==8) assert(!report.canaries_intact && !report.completed);
        else {
            assert(report.completed==1 && report.canaries_intact);
            if (mode==7) assert(report.modules[0].code==-1);
            else if (mode==10) assert(!report.modules[0].output_changed && !report.modules[0].segment_count);
            else assert(report.modules[0].output_changed && report.modules[0].starts[0]==0x800000000ULL);
        }
        ++cases;
    }
    mode=0;
    for(range_mode=0;range_mode<=4;++range_mode) {
        ps4jvm_address_audit(0x800000010ULL,&report);
        assert(report.pc.contains_address==(range_mode==0)); ++cases;
    }
    range_mode=0; ps4jvm_address_audit(0,&report);
    assert(!report.pc.contains_address && report.pc.code && report.control.contains_address); ++cases;
    assert(cases==18);
}
''')
exe=out/'audit-reference.exe'
command=list(map(str,[root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe','-std=c++17','-O2','-static',
    '-I',native,native/'address_audit.cpp',fixture,'-o',exe]))
compiled=subprocess.run(command,capture_output=True,text=True)
(out/'compile.log').write_text(compiled.stdout+compiled.stderr); compiled.check_returncode()
result=subprocess.run([str(exe)],capture_output=True)
(out/'run.log').write_bytes(result.stdout+result.stderr)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={'schema':1,'status':'passed' if not result.returncode else 'failed','cases':18,
    'sourceSha256':sha(native/'address_audit.cpp'),'fixtureSha256':sha(fixture),'command':command,'exitCode':result.returncode,
    'evidence':'desktop-injected-boundary-tests','consoleTested':False,'javaExecuted':False,
    'scope':'Bounded raw module outputs and range queries; errors, stubs and output canaries; no inferred native success'}
(root/'artifacts/openjdk-address-audit-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report)); result.check_returncode()
