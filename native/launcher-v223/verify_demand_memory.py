"""Failure injection and exact production retirement; host APIs are fixtures, not PS4."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess
target=ROOT/'artifacts/launcher-gpu-demand-reference-2.14-v1.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/gpu-demand-reference-2.23')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,timeout=120);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True)
def function(text,signature):
 a=text.index(signature);i=text.index('{',a)+1;depth=1
 while depth:
  if text[i]=='{':depth+=1
  elif text[i]=='}':depth-=1
  i+=1
 return text[a:i]
source=(HERE/'ac_orbis_drm.c').read_text(encoding='utf-8')
run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',HERE,HERE/'DemandMemoryReference.c','-o',out/'policy.exe'],'compile-demand-policy-failures')
run([out/'policy.exe'],'execute-demand-policy-failures')
# Execute the actual production drain, with the policy's same tested physical
# API fixture. Incomplete GPU, queue overflow and cleanup failure must retain VA.
fixture=r'''
#define main standalone_reference_main
#include "DemandMemoryReference.c"
#undef main
#include <inttypes.h>
#include <stdarg.h>
#define off_t int64_t /* Orbis uses 64-bit off_t; Windows host CRT uses 32-bit. */
#define __PS4__ 1
#define ORBIS_RETIRE_MAX 4
struct amdgpu_va {uint64_t base,size;bool retired;struct amdgpu_va *next;};
static struct amdgpu_va *orbis_va_list;
struct orbis_bo {uint64_t garlic_addr,garlic_bytes,demand_owner;int64_t garlic_phys;};
static struct oc_dm_state orbis_dm;
static bool orbis_arena_unmapped=true;
static uint32_t fence;static uint32_t *orbis_fence_label=&fence;
static uint64_t orbis_submit_seq_no;
static int orbis_retire_lock,orbis_va_lock,orbis_dm_lock;
static struct orbis_retire {uint64_t addr,size,seq,garlic_addr,garlic_bytes;int64_t garlic_phys;} orbis_retire_q[ORBIS_RETIRE_MAX];
static unsigned orbis_retire_head,orbis_retire_count;
static uint64_t orbis_page_size(void){return OC_DM_PAGE;}
static void simple_mtx_lock(int*p){assert(!*p);*p=1;}
static void simple_mtx_unlock(int*p){assert(*p);*p=0;}
#define p_atomic_read(p) (*(p))
static void say(const char *s,...){(void)s;}
#define mesa_loge say
#define mesa_logw say
#define mesa_logi say
static bool orbis_budget(unsigned *p,unsigned n){return (*p)++<n;}
static void orbis_protect_now(uint64_t a,uint64_t n){(void)a;(void)n;assert(orbis_dm.enabled);}
static bool orbis_garlic_put_back(uint64_t a,uint64_t n,int64_t p){
 if(!n)return true;simple_mtx_lock(&orbis_dm_lock);bool ok=oc_dm_retire(&orbis_dm,a,n,p,true);simple_mtx_unlock(&orbis_dm_lock);return ok;
}
static void orbis_garlic_restore(struct orbis_bo*b){(void)b;assert(!"Legacy immediate release must not run");}
static void orbis_garlic_take(struct orbis_bo*b,uint64_t*a,uint64_t*n,int64_t*p){
 *a=b->garlic_addr;*n=b->garlic_bytes;*p=b->garlic_phys;b->garlic_addr=b->garlic_bytes=b->garlic_phys=b->demand_owner=0;
}
'''+function(source,'static void\norbis_retire_ranges(void)')+'\n'+function(source,'static int\norbis_backing_unmap_locked(')+r'''
static void locks_clear(void){assert(!orbis_retire_lock&&!orbis_va_lock&&!orbis_dm_lock);}
static struct orbis_bo prepare(unsigned owner,uint64_t a){
 int64_t p,q;assert(!oc_dm_map(&orbis_dm,owner,a,OC_DM_PAGE,OC_DM_PAGE,0,&p));
 assert(!oc_dm_guard(&orbis_dm,owner,a+OC_DM_PAGE,OC_DM_PAGE,0,&q)&&q==p);
 struct amdgpu_va *v=calloc(1,sizeof(*v));*v=(struct amdgpu_va){a,2*OC_DM_PAGE,true,orbis_va_list};orbis_va_list=v;
 return (struct orbis_bo){a,OC_DM_PAGE,owner,p};
}
int main(void){
 reset();assert(!oc_dm_boot(&orbis_dm,api()));uint64_t a=BASE+OC_DM_PRIVATE;
 struct orbis_bo b=prepare(100,a);fence=7;orbis_submit_seq_no=8;
 assert(!orbis_backing_unmap_locked(a,OC_DM_PAGE,&b));assert(!b.garlic_bytes&&orbis_retire_count==1);
 unsigned saved=calls;orbis_retire_ranges();assert(saved==calls&&orbis_dm.live==OC_DM_PAGE&&orbis_va_list);locks_clear();
 /* Recycled external BO handle cannot alias a pending old mapping: ownership
    uses monotonic per-mapping IDs; a new owner can map an independent address. */
 struct orbis_bo second=prepare(101,a+4*OC_DM_PAGE);
 int64_t p;assert(oc_dm_map(&orbis_dm,102,a,OC_DM_PAGE,OC_DM_PAGE,0,&p)==-EEXIST);
 fence=8;fail_fixed=true;orbis_retire_ranges();assert(orbis_retire_count==1&&orbis_va_list&&orbis_dm.live==2*OC_DM_PAGE);locks_clear();fail_fixed=false;
 fail_release=true;orbis_retire_ranges();assert(orbis_retire_count==1&&orbis_va_list&&orbis_dm.live==2*OC_DM_PAGE);locks_clear();fail_release=false;
 orbis_retire_ranges();assert(!orbis_retire_count&&orbis_va_list&&orbis_va_list->base==second.garlic_addr&&!orbis_va_list->next&&orbis_dm.live==OC_DM_PAGE);locks_clear();
 /* A full queue with GPU work outstanding neither drops entries nor detaches
    this BO's physical ownership. */
 fence=8;orbis_submit_seq_no=9;orbis_retire_count=ORBIS_RETIRE_MAX;saved=calls;
 assert(orbis_backing_unmap_locked(second.garlic_addr,OC_DM_PAGE,&second)==-EBUSY);
 assert(calls==saved&&second.garlic_bytes==OC_DM_PAGE&&orbis_retire_count==ORBIS_RETIRE_MAX);locks_clear();
 orbis_retire_count=0;assert(!orbis_backing_unmap_locked(second.garlic_addr,OC_DM_PAGE,&second));fence=9;
 orbis_retire_ranges();assert(!orbis_retire_count&&!orbis_dm.live&&!orbis_va_list);locks_clear();
 uint64_t big=a+16*1024*1024,n=2*1024*1024;int64_t bp,gp;largest_allowed=1024*1024;
 assert(!oc_dm_map(&orbis_dm,200,big,n,OC_DM_PAGE,0,&bp));assert(!oc_dm_guard(&orbis_dm,200,big+n,OC_DM_PAGE,0,&gp));
 assert(orbis_dm.split_live==2&&gp==bp);
 orbis_va_list=calloc(1,sizeof(*orbis_va_list));*orbis_va_list=(struct amdgpu_va){big,n+OC_DM_PAGE,true,NULL};
 struct orbis_bo split={big,n,200,bp};orbis_submit_seq_no=10;fence=9;
 assert(!orbis_backing_unmap_locked(big,n,&split));saved=calls;orbis_retire_ranges();assert(calls==saved&&orbis_dm.split_live==2&&orbis_va_list);
 fence=10;fail_release=true;orbis_retire_ranges();assert(orbis_dm.split_live==2&&orbis_va_list&&orbis_retire_count==1);fail_release=false;
 orbis_retire_ranges();assert(!orbis_dm.split_live&&!orbis_dm.live&&!orbis_va_list&&!orbis_retire_count);locks_clear();close_state(&orbis_dm);
 puts("DEMAND_RETIRE_PRODUCTION_PASS exactProductionDrain=true exactProductionUnmap=true latestGpuCompletionRequired=true failedRevokeOrReleaseRetainsQueueAndVA=true orphanMappingsBlockVAReuse=true fullQueueNoEarlyRelease=true locksBalanced=true actualGpu=false");
}
'''
p=out/'production-retirement.c';p.write_text(fixture)
run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',HERE,p,'-o',out/'retirement.exe'],'compile-exact-production-retirement-and-unmap')
run([out/'retirement.exe'],'execute-exact-production-retirement-and-unmap')
# Runtime bridge ownership/rights protections must remain in the actually
# cross-compiled source bound by the linked archive receipt.
policyPath=ROOT/'artifacts/launcher-gpu-demand-2.14-v1.json';policy=json.loads(policyPath.read_text())
assert policy['source']==bind(HERE/'ac_orbis_drm.c') and policy['demandPolicy']==bind(HERE/'gpu_demand_memory.h')
assert 'bo->demand_owner=++orbis_dm_next_owner;'in source
free_body=function(source,'int\nac_drm_bo_free(')
assert free_body.index('if(orbis_dm.enabled&&obo->garlic_bytes)')<free_body.index('orbis_bo_slot[obo->handle - 1] = NULL')
assert 'if(orbis_dm.enabled)return;'in function(source,'static void\norbis_protect_range_locked(')
assert policy['changedMembers']==['ac_orbis_drm.c.o'] and policy['originalObjectReproducedByteIdentically']
target.write_text(json.dumps(dict(schema=1,policy=bind(policyPath),sources=[bind(HERE/'gpu_demand_memory.h'),bind(HERE/'ac_orbis_drm.c'),bind(HERE/'DemandMemoryReference.c')],commands=commands,productionFixture=bind(p),bootstrapOneShotFailures=26,failureInjectionAndOwnershipPass=True,exactProductionRetirementAndUnmapPass=True,guardMappingsIncludedInProductionRetirement=True,splitPhysicalBackingIncludedInProductionRetirement=True,wholeWindowPhysicalAllocation=False,reservedWindowBytes=2147483648,privatePhysicalBytes=33570816,physicalPs4Verified=False,gpuExecutionVerified=False),indent=2)+'\n');print(target)
