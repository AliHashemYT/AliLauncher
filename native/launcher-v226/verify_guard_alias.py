"""Execute retained RADV flags/call sequence and production demand-map branch.

The kernel is a failure-checking host fixture, never a PS4/GPU result.
"""
from common import ROOT, HERE, LLVM, bind
from pathlib import Path
from datetime import datetime, timezone
import subprocess, json

target = ROOT/'artifacts/launcher-guard-alias-reference-2.14-v1.json'
assert not target.exists()
out = Path('G:/OrbisCraft-Builds/guard-alias-reference-2.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True)
commands = []

def function(s, signature):
    a=s.index(signature); i=s.index('{',a)+1; depth=1
    while depth:
        if s[i]=='{': depth+=1
        elif s[i]=='}': depth-=1
        i+=1
    return s[a:i]

for version in [212,214]:
    directory=ROOT/f'native/launcher-v{version}'
    source=(directory/'ac_orbis_drm.c').read_text(encoding='utf-8')
    radv=(directory/'radv_amdgpu_bo.c').read_text(encoding='utf-8')
    begin=source.index('static int\norbis_backing_map_locked(')
    end=source.index('#endif',begin)+len('#endif')
    branch=source[begin:end]+'\nreturn -ENOTSUP;\n}\n'
    create=radv.index('radv_amdgpu_winsys_bo_create(')
    begin=radv.index('   r = radv_amdgpu_bo_va_op(ws, kms_handle, 0, size, va, flags, 0, AMDGPU_VA_OP_MAP);',create)
    end=radv.index('   bo->bo = buf_handle;',begin)
    sequence=radv[begin:end]
    fixture='#define main policy_reference_main\n#include "'+str(directory/'DemandMemoryReference.c').replace('\\','/')+'"\n#undef main\n'+r'''
#include <stdarg.h>
#include <inttypes.h>
#define __PS4__ 1
#define MAX2(a,b) ((a)>(b)?(a):(b))
#define AMDGPU_GEM_DOMAIN_VRAM 1
#define ORBIS_KERNEL_WC_GARLIC 0
#define ORBIS_KERNEL_WB_ONION 3
#define off_t int64_t
struct orbis_bo {bool foreign;uint64_t alignment,preferred_heap,demand_owner,garlic_addr,garlic_bytes,size;int64_t garlic_phys;};
static struct oc_dm_state orbis_dm;
static uint64_t orbis_va_base,orbis_va_end,orbis_dm_next_owner;
static int orbis_dm_lock;
static uint64_t orbis_page_size(void){return OC_DM_PAGE;}
static bool orbis_vram_garlic_on(void){return true;}
static void simple_mtx_lock(int*p){assert(!*p);*p=1;}
static void simple_mtx_unlock(int*p){assert(*p);*p=0;}
static void orbis_demand_stats(bool f){(void)f;}
static bool orbis_budget(unsigned*p,unsigned n){return (*p)++<n;}
static void say(const char*f,...){(void)f;}
#define mesa_loge say
'''+branch+r'''
#define getpagesize() OC_DM_PAGE
#define align64(a,b) (((a)+(b)-1)&~((b)-1))
#define RADEON_FLAG_READ_ONLY 1
#define RADEON_FLAG_GL2_BYPASS 2
#define RADEON_FLAG_VM_UPDATE_WAIT 4
#define RADEON_FLAG_VM_PAD_1PAGE 8
#define AMDGPU_VM_PAGE_READABLE 1
#define AMDGPU_VM_PAGE_WRITEABLE 2
#define AMDGPU_VM_PAGE_EXECUTABLE 4
#define AMDGPU_VM_MTYPE_UC 16
#define AMDGPU_VA_OP_MAP 1
#define GFX9 9
#define DRM_SYNCOBJ_WAIT_FLAGS_WAIT_ALL 1
#define DRM_SYNCOBJ_WAIT_FLAGS_WAIT_FOR_SUBMIT 2
#define VK_ERROR_OUT_OF_DEVICE_MEMORY -2
struct radv_amdgpu_winsys {struct {int gfx_level;}info;int vm_ioctl_lock;uint64_t vm_timeline_seq_num;uint32_t vm_timeline_syncobj;void*dev;};
static struct orbis_bo buffer;
static int ac_drm_bo_va_op_raw(void*d,uint32_t h,uint64_t off,uint64_t n,uint64_t a,uint64_t flags,uint32_t op){
 (void)d;assert(h==1&&op==AMDGPU_VA_OP_MAP);
 return orbis_backing_map_locked(&buffer,off,n,a,!(flags&AMDGPU_VM_PAGE_WRITEABLE));
}
static int ac_drm_bo_va_op_raw2(void*d,uint32_t h,uint64_t off,uint64_t n,uint64_t a,uint64_t flags,uint32_t op,uint32_t sync,uint64_t point,int x,int y){
 (void)sync;(void)point;(void)x;(void)y;return ac_drm_bo_va_op_raw(d,h,off,n,a,flags,op);
}
static int ac_drm_cs_syncobj_timeline_wait(void*d,uint32_t*s,uint64_t*p,int count,int64_t timeout,int flags,void*out){
 (void)d;(void)s;(void)p;(void)count;(void)timeout;(void)flags;(void)out;return 0;
}
'''+function(radv,'static int\nradv_amdgpu_bo_va_op(')+r'''
static int actual_radv_create_maps(struct radv_amdgpu_winsys*ws,uint64_t va,uint64_t size){
 int r,result=0;uint32_t kms_handle=1,flags=RADEON_FLAG_VM_PAD_1PAGE;
'''+sequence+r'''
 return 0;
error_va_map:return result;
}
int main(void){
 reset();assert(!oc_dm_boot(&orbis_dm,api()));orbis_va_base=orbis_dm.base+OC_DM_PRIVATE;orbis_va_end=orbis_dm.end;
 struct radv_amdgpu_winsys ws={.info={.gfx_level=GFX9}};
 uint64_t va=orbis_dm.base+64*1024*1024,size=2*1024*1024;
 buffer=(struct orbis_bo){.alignment=OC_DM_PAGE,.preferred_heap=AMDGPU_GEM_DOMAIN_VRAM,.size=size};
 unsigned before=np;int r=actual_radv_create_maps(&ws,va,size);
 assert(buffer.garlic_addr==va&&buffer.garlic_bytes==size&&np==before+1&&!orbis_dm_lock);
'''
    if version==212:
        fixture+=r'''
 assert(r==VK_ERROR_OUT_OF_DEVICE_MEMORY&&!orbis_dm.allocation_errors&&!orbis_dm.map_errors);
 puts("212_REPRODUCED actualRADVCreateMapSequence=true actualRADVFlagTranslation=true actualProductionDemandBranch=true guardRejectedBeforeKernel=true physicalOOM=false actualPs4=false");
'''
    else:
        fixture+=r'''
 assert(!r&&orbis_dm.guard_maps==1&&orbis_dm.live==size&&held==OC_DM_PRIVATE+size);
 unsigned stable_calls=calls;assert(!actual_radv_create_maps(&ws,va,size)&&calls==stable_calls);
 assert(oc_dm_overlap(&orbis_dm,va+size,OC_DM_PAGE));
 assert(!oc_dm_retire(&orbis_dm,va,size,buffer.garlic_phys,false));
 assert(!query(va+size,OC_DM_PAGE,OC_DM_GUARD_PROT));
 puts("214_FIXED actualRADVCreateMapSequence=true actualRADVFlagTranslation=true actualProductionDemandBranch=true firstPhysicalPageAliasedReadOnly=true primaryOwnershipUnchanged=true guardAddsNoPhysicalAllocation=true repeatedMappingsIdempotent=true actualPs4=false");
'''
    fixture+=r'''
 assert(oc_dm_retire(&orbis_dm,va,size,buffer.garlic_phys,true));close_state(&orbis_dm);
'''
    if version==214:
        fixture+=r'''
 reset();assert(!oc_dm_boot(&orbis_dm,api()));orbis_va_base=orbis_dm.base+OC_DM_PRIVATE;orbis_va_end=orbis_dm.end;
 largest_allowed=8*1024*1024;size=46206720;
 buffer=(struct orbis_bo){.alignment=131072,.preferred_heap=AMDGPU_GEM_DOMAIN_VRAM,.size=size};
 before=np;r=actual_radv_create_maps(&ws,va,size);
 assert(!r&&np-before==6&&orbis_dm.split_recoveries==1&&orbis_dm.guard_maps==1);
 assert(buffer.garlic_addr==va&&buffer.garlic_bytes==align64(size,OC_DM_PAGE));
 assert(oc_dm_retire(&orbis_dm,va,buffer.garlic_bytes,buffer.garlic_phys,true));close_state(&orbis_dm);
 puts("214_RADV_FRAGMENT_RECOVERY_PASS exactRADVCreateAndFlags=true exactProductionBridge=true actualFailedMeshBytes46206720=true physicalPieces6=true originalBOAlignmentAndMetadata=true actualPs4=false");
'''
    fixture+='}\n'
    path=out/f'production-{version}.c';path.write_text(fixture,encoding='utf-8')
    for command,label in [([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wno-unused-parameter','-Wno-unused-function','-I',directory,path,'-o',out/f'production-{version}.exe'],f'compile-{version}'),([out/f'production-{version}.exe'],f'execute-{version}')]:
        c=list(map(str,command));r=subprocess.run(c,capture_output=True,text=True,timeout=60)
        log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8')
        commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)))
        assert not r.returncode,str(log)
        print(label,r.stdout.strip(),flush=True)
target.write_text(json.dumps(dict(schema=1,baselineSources=[bind(ROOT/'native/launcher-v212'/n) for n in ['gpu_demand_memory.h','ac_orbis_drm.c','radv_amdgpu_bo.c']],candidateSources=[bind(HERE/n)for n in ['gpu_demand_memory.h','ac_orbis_drm.c','radv_amdgpu_bo.c']],commands=commands,exactProductionDemandBranch=True,exactRadvFlagTranslation=True,exactRadvCreateMappingSequence=True,baseline212Reproduced=True,candidate214Pass=True,physicalPs4Verified=False,gpuExecutionVerified=False),indent=2)+'\n')
print(target)
