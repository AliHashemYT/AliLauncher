from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-gpu-va-reference-2.02-v1.json';assert not target.exists()
out=Path('H:/PS4-Java-Builds/gpu-va-reference-2.02')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/'GpuVaReference.c','-o',out/'va.exe'],'compile-exact-placement-policy')
assert 'GPU_VA_REFERENCE_PASS'in run([out/'va.exe'],'exercise-placement-policy')
s=(HERE/'ac_orbis_drm.c').read_text(encoding='utf-8');a=s.index('static void\norbis_retire_ranges(void)');b=s.index('\nstatic int\norbis_backing_unmap_locked',a);function=s[a:b]
# Execute the exact production retirement function with deterministic completion and lock/syscall seams.
fixture=r'''
#define __PS4__ 1
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <assert.h>
#include <sys/types.h>
struct amdgpu_va {bool retired;struct amdgpu_va *next;};
struct orbis_retire {uint64_t addr,size,seq,garlic_addr,garlic_bytes;int64_t garlic_phys;};
static bool orbis_arena_unmapped=true;static uint32_t value;static uint32_t *orbis_fence_label=&value;
static uint64_t orbis_submit_seq_no;static int orbis_retire_lock=0,orbis_va_lock=0;
static struct amdgpu_va *orbis_va_list;static struct orbis_retire orbis_retire_q[4];
#define ORBIS_RETIRE_MAX 4
static unsigned orbis_retire_count,orbis_retire_head,protected_count,restored;
#define p_atomic_read(p) (*(p))
static void simple_mtx_lock(int *p){assert(!*p);if(p==&orbis_va_lock)assert(orbis_retire_lock);*p=1;}
static void simple_mtx_unlock(int *p){assert(*p);if(p==&orbis_retire_lock)assert(!orbis_va_lock);*p=0;}
static void orbis_garlic_put_back(uint64_t a,uint64_t b,off_t c){(void)a;(void)b;(void)c;assert(orbis_retire_lock&&orbis_va_lock);assert(orbis_va_list);restored++;}
static void orbis_protect_now(uint64_t a,uint64_t b){(void)a;(void)b;assert(orbis_retire_lock&&orbis_va_lock);assert(orbis_va_list);assert(restored);protected_count++;}
'''+function+r'''
int main(void){
 orbis_va_list=calloc(1,sizeof(*orbis_va_list));orbis_va_list->retired=true;
 orbis_retire_count=1;orbis_retire_q[0]=(struct orbis_retire){.addr=16,.size=16,.seq=3};orbis_submit_seq_no=3;value=2;
 orbis_retire_ranges();assert(orbis_va_list&&orbis_retire_count==1&&!protected_count&&!restored);
 value=3;orbis_retire_ranges();assert(!orbis_va_list&&!orbis_retire_count&&protected_count==1&&restored==1);
 assert(!orbis_retire_lock&&!orbis_va_lock);
 puts("GPU_RETIRE_REFERENCE_PASS exactProductionFunction=true protectBeforeReuse=true incompleteFenceRetained=true lockOrder=true physicalGpu=false");
}
'''
p=out/'retire.c';p.write_text(fixture,encoding='utf-8');run([LLVM/'clang.exe','-std=c11','-O2',p,'-o',out/'retire.exe'],'compile-exact-retirement-function')
assert 'GPU_RETIRE_REFERENCE_PASS'in run([out/'retire.exe'],'exercise-protection-before-reuse')
build=ROOT/'artifacts/launcher-gpu-va-2.02-v1.json';j=json.loads(build.read_text());assert j['baselineObjectReproducedByteIdentically']and j['changedMembers']==['ac_orbis_drm.c.o']
target.write_text(json.dumps(dict(schema=1,status='exact_placement_and_retirement_PC_pass_physicalGpu_unverified',policyBuild=bind(build),sources=[bind(HERE/'GpuVaReference.c'),bind(HERE/'gpu_va_policy.h'),bind(HERE/'ac_orbis_drm.c')],fixture=bind(p),commands=commands,physicalPs4Verified=False,graphicsGlitchesFixedOnConsole=False),indent=2)+'\n',encoding='utf-8');print(target)
