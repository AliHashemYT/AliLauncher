from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-gpu-placement-reference-2.09-v2.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/gpu-placement-reference-2.17')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,timeout=120);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
for source,name in [('GpuVaReference.c','randomized'),('GpuPlacementReference.c','fragmentation')]:
 run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror',HERE/source,'-o',out/(name+'.exe')],'compile-'+name);run([out/(name+'.exe')],'execute-'+name)
old=(ROOT/'native/launcher-v208/ac_orbis_drm.c').read_text(encoding='utf-8');new=(HERE/'ac_orbis_drm.c').read_text(encoding='utf-8')
# Exact map/unmap, completion, physical backing and resource-free code is retained.
start=old.index('static uint64_t\norbis_align_up');end=old.index('\nint\nac_drm_va_range_free',start)
ns=new.index('static uint64_t\norbis_align_up');ne=new.index('\nint\nac_drm_va_range_free',ns)
assert old[:start]==new[:ns] and old[end:]==new[ne:]
function=new[new.index('int\nac_drm_va_range_alloc('):ne]
fixture=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include <inttypes.h>
#include <errno.h>
struct amdgpu_va {uint64_t base,size;bool retired;struct amdgpu_va *next;};
typedef struct amdgpu_va *amdgpu_va_handle;typedef void ac_drm_device;
enum amdgpu_gpu_va_range { RANGE_ANY };
#include "gpu_va_policy.h"
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define AMDGPU_VA_RANGE_32_BIT 1
static const uint64_t orbis_va_base=0x200000000ull,orbis_va_end=0x210000000ull;
static struct amdgpu_va *orbis_va_list;static int orbis_va_lock;static bool noReuse;static unsigned waits;
static char *refenv(const char *name){return noReuse&&!strcmp(name,"ORBIS_VA_NO_REUSE")?"1":NULL;}
#define getenv refenv
static void say(const char *s,...){(void)s;}
#define mesa_logi say
#define mesa_logw say
#define mesa_loge say
static uint64_t os_time_get_nano(void){return 11000000000ull;}
static uint64_t orbis_page_size(void){return 16384;}
static void simple_mtx_lock(int *p){assert(!*p);*p=1;}
static void simple_mtx_unlock(int *p){assert(*p);*p=0;}
static void orbis_retire_ranges(void){}
static bool ac_orbis_wait_gpu_idle(uint64_t ns){assert(!orbis_va_lock&&ns==50000000);waits++;return false;}
'''+function+r'''
int main(int argc,char **argv){(void)argv;noReuse=argc>1;uint64_t a=0,b=0;amdgpu_va_handle x=NULL,y=NULL;
 assert(!ac_drm_va_range_alloc(NULL,RANGE_ANY,65536,16384,0,&a,&x,0));
 assert(a==(noReuse?orbis_va_base:orbis_va_end-81920));
 assert(!ac_drm_va_range_alloc(NULL,RANGE_ANY,16ull*1024*1024,16384,0,&b,&y,0));
 assert(b==(noReuse?orbis_va_base+81920:orbis_va_base));assert(x->size==81920);
 uint64_t forced=orbis_va_base+32ull*1024*1024,c=0;amdgpu_va_handle z=NULL;
 assert(!ac_drm_va_range_alloc(NULL,RANGE_ANY,65536,16384,forced,&c,&z,0)&&c==forced);
 assert(ac_drm_va_range_alloc(NULL,RANGE_ANY,65536,16384,forced,&c,&z,0)==-EINVAL);
 assert(ac_drm_va_range_alloc(NULL,RANGE_ANY,0,16384,0,&c,&z,0)==-EINVAL);
 while(orbis_va_list){struct amdgpu_va *p=orbis_va_list;orbis_va_list=p->next;free(p);}
 orbis_va_list=calloc(1,sizeof(*orbis_va_list));*orbis_va_list=(struct amdgpu_va){orbis_va_base,orbis_va_end-orbis_va_base,true,NULL};
 assert(ac_drm_va_range_alloc(NULL,RANGE_ANY,32ull*1024*1024,16384,0,&c,&z,0)==-ENOMEM);
 assert(orbis_va_list&&orbis_va_list->retired&&waits==(noReuse?0:1)&&!orbis_va_lock);free(orbis_va_list);
 puts("GPU_ALLOCATOR_API_PASS exactProductionFunction=true noReuseFirstAllocationRetained=true fixedAddress=true guardPage=true incompleteGpuNeverAuthorizesReuse=true physicalGpu=false");
}
'''
p=out/'allocator.c';p.write_text(fixture);run([LLVM/'clang.exe','-std=c11','-O2','-I',HERE,p,'-o',out/'allocator.exe'],'compile-exact-production-allocator');run([out/'allocator.exe'],'execute-allocator-default');run([out/'allocator.exe','no-reuse'],'execute-allocator-no-reuse-diagnostic')
policyPath=ROOT/'artifacts/launcher-gpu-placement-2.09-v2.json';policy=json.loads(policyPath.read_text());assert policy['originalObjectReproducedByteIdentically'] and policy['changedMembers']==['ac_orbis_drm.c.o']
target.write_text(json.dumps(dict(schema=1,policy=bind(policyPath),sources=[bind(HERE/'gpu_va_policy.h'),bind(HERE/'GpuVaReference.c'),bind(HERE/'GpuPlacementReference.c')],commands=commands,randomizedLayouts=30000,fragmentationReplaySyntheticNotActualPs4Trace=True,physicalBackingAndRetirementSourceByteIdenticalTo208=True,allFittingHolesRemainAvailable=True,noPhysicalMemoryIncrease=True,physicalPs4Verified=False),indent=2)+'\n');print(target)
