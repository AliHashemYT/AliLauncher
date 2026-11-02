"""Execute unchanged production glue bodies against real host pages and public-API mocks."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/minecraft-live-direct-glue-reference-v1.json';assert not target.exists()
    corepath=ROOT/'artifacts/minecraft-live-direct-heap-reference-v1.json';core=json.loads(corepath.read_text());assert core['source']==binding(HERE/'direct_heap.cpp')
    out=Path('D:/PS4-Java-Builds/minecraft-live-direct-glue-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    api=out/'kernel_reference_api.h';api.write_text(r'''#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#define off_t int64_t
#define ORBIS_KERNEL_WB_ONION 0
#define ORBIS_KERNEL_PROT_CPU_RW 3
#define PROT_NONE 0
#define MAP_FAILED ((void*)-1)
extern "C" {
int64_t sceKernelGetDirectMemorySize(void);
int32_t sceKernelAllocateDirectMemory(int64_t,int64_t,size_t,size_t,int32_t,int64_t*);
int32_t sceKernelMapDirectMemory(void**,size_t,int32_t,int32_t,int64_t,size_t);
int32_t sceKernelMprotect(const void*,size_t,int);
int32_t sceKernelMunmap(void*,size_t);
int32_t sceKernelReleaseDirectMemory(int64_t,size_t);
void* mmap(void*,size_t,int,int,int,int64_t);
int munmap(void*,size_t);
}
''')
    text=(HERE/'orbis_heap.cpp').read_text();assert text.count('#include <orbis/libkernel.h>')==text.count('#include <sys/mman.h>')==1
    copied=out/'orbis_heap_for_host.cpp';copied.write_text(text.replace('#include <orbis/libkernel.h>','#include "kernel_reference_api.h"').replace('#include <sys/mman.h>','#include "kernel_reference_api.h"'))
    fixture=out/'glue_reference.cpp';fixture.write_text(r'''#define main preserved_core_fixture_main
#include REFERENCE_CPP
#undef main
#include "kernel_reference_api.h"
#include "orbis_heap.h"
static void* small;static size_t small_bytes;static unsigned small_reserves,small_protects,small_releases,mmap_calls,fixed_calls;
static int32_t kernel(int code){return code?int32_t(0x80020000U|unsigned(code)):0;}
extern "C" int64_t sceKernelGetDirectMemorySize(){return 8LL*1024*1024*1024;}
extern "C" int32_t sceKernelAllocateDirectMemory(int64_t start,int64_t end,size_t n,size_t a,int32_t type,int64_t* p){assert(start==0&&end==8LL*1024*1024*1024&&type==0);return kernel(allocate(n,a,p));}
extern "C" int32_t sceKernelMapDirectMemory(void** p,size_t n,int32_t prot,int32_t flags,int64_t off,size_t a){assert(prot==3&&flags==0&&!*p);return kernel(map(p,n,off,a));}
extern "C" int32_t sceKernelMprotect(const void* p,size_t n,int prot){return kernel(protect(const_cast<void*>(p),n,prot));}
extern "C" int32_t sceKernelMunmap(void* p,size_t n){return kernel(unmap(p,n));}
extern "C" int32_t sceKernelReleaseDirectMemory(int64_t off,size_t n){return kernel(release(off,n));}
extern "C" size_t ps4j_page_size(){return page;}
extern "C" void* ps4j_reserve(size_t n){assert(!small);small=VirtualAlloc(nullptr,n,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);assert(small);small_bytes=n;++small_reserves;DWORD old;assert(VirtualProtect(small,n,PAGE_NOACCESS,&old));return small;}
extern "C" int ps4j_protect(void* p,size_t n,int r,int w,int x){++small_protects;assert(!x&&small&&uintptr_t(p)>=uintptr_t(small)&&uintptr_t(p)+n<=uintptr_t(small)+small_bytes);DWORD old;return VirtualProtect(p,n,w?PAGE_READWRITE:r?PAGE_READONLY:PAGE_NOACCESS,&old)?0:EIO;}
extern "C" int ps4j_release(void* p,size_t n){assert(p==small&&n==small_bytes);++small_releases;assert(VirtualFree(p,0,MEM_RELEASE));small=nullptr;return 0;}
extern "C" void* mmap(void* address,size_t n,int prot,int flags,int fd,int64_t off){++mmap_calls;assert(prot==0&&fd==-1&&off==0&&(flags==0x1002||flags==0x1012));if(flags==0x1012){++fixed_calls;assert(small&&uintptr_t(address)>=uintptr_t(small)&&uintptr_t(address)+n<=uintptr_t(small)+small_bytes);assert(!ps4j_protect(address,n,1,1,0));memset(address,0,n);assert(!ps4j_protect(address,n,0,0,0));return address;}return ps4j_reserve(n);}
extern "C" int munmap(void* p,size_t n){return ps4j_release(p,n);}
int main(int argc,char** argv){assert(argc==2);mode=argv[1];
if(is("happy")){
void* p=ps4java_game_reserve(8*page);check(p&&small_reserves==1&&alloc_calls==0);check(!ps4java_game_protect(p,8*page,1,1,0));memset(p,0x5a,8*page);check(!ps4java_game_uncommit(p,page));check(fixed_calls==1);check(!ps4java_game_protect(p,page,1,0,0));check(static_cast<unsigned char*>(p)[0]==0&&static_cast<unsigned char*>(p)[page]==0x5a);check(!ps4java_game_release(p,8*page)&&small_releases==1);
unsigned fixed_before=fixed_calls;
p=ps4java_game_reserve(256ULL*1024*1024);check(p&&alloc_calls==1&&small_reserves==1);check(!ps4java_game_protect(p,4*page,1,1,0));memset(p,0x77,4*page);check(!ps4java_game_uncommit(p,4*page)&&fixed_calls==fixed_before);check(!ps4java_game_protect(p,4*page,1,0,0));check(static_cast<unsigned char*>(p)[0]==0);check(ps4java_game_protect(p,page,1,0,1)==EINVAL);check(!ps4java_game_release(p,256ULL*1024*1024));
check(!ps4java_game_attempt_reserve_at(reinterpret_cast<void*>(uintptr_t(page)),256ULL*1024*1024)&&errno==EADDRNOTAVAIL);check(fixed_calls==fixed_before);
check(ps4java_game_heap_audit(1024ULL*1024*1024)==0);check(ps4java_game_heap_audit(1024ULL*1024*1024)==EALREADY);check(snapshot().live_regions==0&&snapshot().held_bytes==0&&snapshot().quarantined_regions==0);check(fixed_calls==fixed_before&&small_reserves==1);
}else{
void* p=ps4java_game_reserve(256ULL*1024*1024);check(!p);check(errno==(is("allocate-failure")?ENOMEM:is("protect-failure")?EACCES:EIO));
check(snapshot().held_bytes==0&&snapshot().quarantined_regions==0);
}
FILE* out=fopen("glue.json","wb");assert(out);fputs("{\"hostReference\":true",out);ps4java_game_heap_json(out);fputs("}\n",out);fclose(out);
printf("GLUE_REFERENCE case=%s checks=%u realFirmware=false\n",mode,checks);
}
'''.replace('REFERENCE_CPP',json.dumps(str(HERE/'reference.cpp').replace('\\','/'))))
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';exe=out/'reference.exe'
    c=[llvm/'clang++.exe','-std=c++17','-O2','-static','-I',out,'-I',HERE,'-I',ROOT/'native/ps4',HERE/'direct_heap.cpp',copied,fixture,'-o',exe]
    p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=120);(out/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,str(out/'compile.log')
    cases=[]
    for name in ('happy','allocate-failure','map-failure','protect-failure'):
        directory=out/name;directory.mkdir();p=subprocess.run([str(exe),name],cwd=directory,capture_output=True,text=True,timeout=180);log=directory/'run.log';log.write_text(p.stdout+p.stderr);assert p.returncode==0,str(log)
        value=json.loads((directory/'glue.json').read_text())['gameDirectHeap']
        if name=='happy':
            assert value['auditCode']==0 and all(value[k] for k in ('initialZeroVerified','patternVerified','resetVerified','partialTrimVerified','auditPhysicalReleased'))
            assert value['auditBytes']==1024**3 and value['heldBytes']==value['quarantinedRegions']==value['liveRegions']==0 and value['firstNativeError']==0
        else:
            expected=dict(zip(('allocate-failure','map-failure','protect-failure'),(1,2,3)))[name]
            assert value['firstNativeOperation']==expected and value['firstNativeError']<0 and value['heldBytes']==0
        cases.append(dict(name=name,checks=int(re.search(r'checks=([0-9]+)',p.stdout)[1]),result=value,log=binding(log),snapshot=binding(directory/'glue.json')))
    result=dict(schema=1,status='production_glue_bodies_large_heap_audit_and_failure_codes_passed_on_host',outputDirectory=str(out),
        source=binding(HERE/'orbis_heap.cpp'),coreSource=core['source'],header=binding(HERE/'orbis_heap.h'),builder=binding(__file__),
        copiedTranslationUnit=binding(copied),publicApiMockHeader=binding(api),wrapper=binding(fixture),executable=binding(exe),
        unchangedProductionFunctionBodies=True,hostOnlyIncludeSubstitution=True,kernelCallsMocked=True,realHostPages=True,cases=cases,
        smallReservationsPreserveExistingBackend=True,directUncommitAvoidsFixedAnonymousReplacement=True,partialTrimsSupported=True,
        firstNativeFailurePreservedAcrossCleanup=True,consoleTested=False,hardwareAllocationVerified=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),cases=len(cases),checks=sum(c['checks'] for c in cases))),flush=True)
if __name__=='__main__':main()
