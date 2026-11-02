"""Run production bounded mapping logic with real Windows page protections."""
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / 'build/openjdk-memory-audit/reference'
out.mkdir(parents=True, exist_ok=True)
source = root / 'native/openjdk/orbis_memory_audit.cpp'
header = source.with_suffix('.h')
fixture = out / 'reference.cpp'
fixture.write_text(r'''
#include "orbis_memory_audit.h"
#include <windows.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
static unsigned checks=0, native_reads=0, bad_writes=0, active=0, reserves=0;
static int query_mode=0, map_mode=0;
static void* owned=nullptr;
#define CHECK(v) do { ++checks; if (!(v)) {printf("FAIL line %d\n", __LINE__); return 1;} } while(0)
extern "C" int getpagesize() { return 4096; }
extern "C" int sysctl(const int* mib,unsigned count,void* old,size_t* bytes,const void* next,size_t next_bytes) {
    ++native_reads;
    if (next || next_bytes || !mib || count!=2 || mib[0]!=6) { ++bad_writes; errno=EINVAL; return -1; }
    if (query_mode==1) { errno=ENOENT; return -1; }
    uint64_t value=mib[1]==7 ? 4096 : (UINT64_C(8)<<30);
    if (query_mode==2) { *bytes=3; return 0; }
    if (query_mode==3 && mib[1]==5) value=0;
    if (query_mode==4 && mib[1]==7) value=16384;
    if (query_mode==5) { ((uint64_t*)old)[1]=0; return 0; }
    if (query_mode==6) { ((uint64_t*)bytes)[1]=0; return 0; }
    if (query_mode==7 && mib[1]!=7) value=UINT64_C(0x80000001);
    const size_t width=(query_mode==8 || mib[1]==7) ? 4 : 8;
    memcpy(old,&value,width); *bytes=width; return 0;
}
extern "C" void* mmap(void* address,size_t bytes,int protection,int flags,int descriptor,int64_t offset) {
    if (descriptor!=-1 || offset || protection || !(flags&2)) { errno=EINVAL; return (void*)UINTPTR_MAX; }
    if (!(flags&0x1000) && map_mode!=6) { errno=EINVAL; return (void*)UINTPTR_MAX; }
    if (flags&16) {
        if (!owned || address!=owned) { errno=EINVAL; return (void*)UINTPTR_MAX; }
        if (map_mode==2) return address; // False-success reset must fail zero readback.
        if (map_mode==3) { errno=ENOMEM; return (void*)UINTPTR_MAX; }
        if (!VirtualFree(address,bytes,MEM_DECOMMIT)) { errno=EIO; return (void*)UINTPTR_MAX; }
        return address;
    }
    if (map_mode==4) { errno=ENOMEM; return (void*)UINTPTR_MAX; }
    ++reserves;
    owned=VirtualAlloc(nullptr,bytes,MEM_RESERVE,PAGE_NOACCESS);
    if (!owned) {errno=ENOMEM; return (void*)UINTPTR_MAX;}
    ++active; return owned;
}
extern "C" int mprotect(void* address,size_t bytes,int protection) {
    if (address!=owned) {errno=EINVAL; return -1;}
    if (map_mode==1 && protection==3) {errno=EACCES; return -1;}
    if (map_mode==5 && protection==0) {errno=EACCES; return -1;}
    if (protection==3 && !VirtualAlloc(address,bytes,MEM_COMMIT,PAGE_READWRITE)) {errno=ENOMEM; return -1;}
    DWORD previous=0;
    if (!VirtualProtect(address,bytes,protection==3?PAGE_READWRITE:PAGE_NOACCESS,&previous)) {errno=EIO; return -1;}
    return 0;
}
extern "C" int munmap(void* address,size_t) {
    if (address!=owned || !VirtualFree(address,0,MEM_RELEASE)) {errno=EINVAL; return -1;}
    owned=nullptr; --active; return 0;
}
int main() {
    Ps4jvmNumericMemoryAudit query{};
    CHECK(ps4jvm_audit_numeric_memory(nullptr)==EINVAL);
    CHECK(ps4jvm_audit_numeric_memory(&query)==0 && native_reads==3 && !bad_writes);
    CHECK(query.physical.value==(UINT64_C(8)<<30) && query.real.value==query.physical.value);
    CHECK(query.page.value==4096 && query.page.width==4 && query.physical.width==8 && query.canaries_intact);
    query_mode=1; CHECK(ps4jvm_audit_numeric_memory(&query)==ENOENT && !query.physical.value);
    query_mode=2; CHECK(ps4jvm_audit_numeric_memory(&query)==EPROTO && !query.physical.value);
    query_mode=3; CHECK(ps4jvm_audit_numeric_memory(&query)==ERANGE && !query.physical.value);
    query_mode=4; CHECK(ps4jvm_audit_numeric_memory(&query)==ERANGE && !query.page.value);
    query_mode=5; CHECK(ps4jvm_audit_numeric_memory(&query)==EFAULT && !query.canaries_intact);
    query_mode=6; CHECK(ps4jvm_audit_numeric_memory(&query)==EFAULT && !query.canaries_intact);
    query_mode=7; CHECK(ps4jvm_audit_numeric_memory(&query)==ERANGE && !query.physical.value);
    query_mode=8; CHECK(ps4jvm_audit_numeric_memory(&query)==ERANGE && !query.physical.value); // Truncated 8-GiB is zero.
    CHECK(!bad_writes);
    Ps4jvmBoundedMappingAudit map{};
    CHECK(ps4jvm_audit_bounded_mapping(4096,nullptr)==EINVAL);
    CHECK(ps4jvm_audit_bounded_mapping(0,&map)==EINVAL && !active);
    CHECK(ps4jvm_audit_bounded_mapping(4097,&map)==EINVAL && !active);
    CHECK(ps4jvm_audit_bounded_mapping(33U*1024U*1024U,&map)==EINVAL && !active);
    const size_t bytes=32U*1024U*1024U;
    CHECK(ps4jvm_audit_bounded_mapping(bytes,&map)==0 && !active);
    CHECK(map.sdk_flags.reserve_code==EINVAL && map.sdk_flags.final_code==EINVAL && !map.sdk_flags.reserved_bytes);
    CHECK(map.bsd_flags.anonymous_flag==0x1000 && map.bsd_flags.reserved_bytes==bytes && reserves==1);
    CHECK(map.bsd_flags.written_bytes==bytes && map.bsd_flags.verified_bytes==bytes && map.bsd_flags.readback_passed);
    CHECK(!map.bsd_flags.protect_none_code && !map.bsd_flags.reset_code && !map.bsd_flags.recommit_code);
    CHECK(map.bsd_flags.reset_verified_bytes==bytes && map.bsd_flags.reset_zero_passed && map.bsd_flags.released);
    map_mode=1; CHECK(ps4jvm_audit_bounded_mapping(8192,&map)==EACCES && !active && map.bsd_flags.released);
    map_mode=2; CHECK(ps4jvm_audit_bounded_mapping(8192,&map)==EIO && !active && !map.bsd_flags.reset_zero_passed);
    map_mode=3; CHECK(ps4jvm_audit_bounded_mapping(8192,&map)==ENOMEM && !active && !map.bsd_flags.recommit_code==false);
    map_mode=4; CHECK(ps4jvm_audit_bounded_mapping(8192,&map)==ENOMEM && !active && !map.bsd_flags.reserved_bytes);
    map_mode=5; CHECK(ps4jvm_audit_bounded_mapping(8192,&map)==EACCES && !active && map.bsd_flags.protect_none_code==EACCES);
    map_mode=6; CHECK(ps4jvm_audit_bounded_mapping(8192,&map)==0 && !active && map.sdk_flags.released && map.bsd_flags.released);
    CHECK(map.sdk_flags.final_code==0 && map.bsd_flags.final_code==0 && map.sdk_flags.reset_zero_passed && map.bsd_flags.reset_zero_passed);
    CHECK(!owned && !active);
    printf("PASS: %u production memory audit boundary/real-page checks\n",checks);
}
'''.replace('!map.bsd_flags.recommit_code==false', 'map.bsd_flags.recommit_code==ENOSYS'))
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
exe = out / 'reference.exe'
command = [str(llvm/'clang++.exe'), '-std=c++17', '-O2', '-static', '-I', str(source.parent),
           str(source), str(fixture), '-o', str(exe)]
subprocess.run(command,check=True,capture_output=True,text=True)
result = subprocess.run([str(exe)],check=True,capture_output=True,text=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'schema':1,'status':'passed','source':str(source),'sourceSha256':sha(source),
    'header':str(header),'headerSha256':sha(header),'command':command,'output':result.stdout.strip(),
    'consoleTested':False,'javaExecuted':False,
    'scope':'Production adapter with injected sysctl cases and real VirtualAlloc protection/decommit; no Orbis RAM claims'}
(root/'artifacts/openjdk-memory-audit-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(result.stdout.strip())
