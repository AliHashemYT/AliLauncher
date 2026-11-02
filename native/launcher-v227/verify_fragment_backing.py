"""Fragmented physical pool regression, actual demand policy and retirement.

No GPU/console execution claim: physical pages and mappings are strict doubles.
"""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json

target=ROOT/'artifacts/launcher-fragment-backing-reference-2.14-v2.json'
assert not target.exists()
out=Path('G:/OrbisCraft-Builds/fragment-backing-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True);commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,timeout=120)
 log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8')
 commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)))
 assert not r.returncode,str(log)
 print(label,r.stdout.strip(),flush=True)

# Reproduce 213's single-span assumption using its untouched policy and fixture.
prior=ROOT/'native/launcher-v213'
text=(prior/'DemandMemoryReference.c').read_text()
text=text.replace(' if(injected())return -78;',' if(injected()||(fragmented&&n>8*1024*1024))return -78;')
text=text.replace('static int allocate(','static bool fragmented;\nstatic int allocate(')
text=text.replace('int main(void){','int historical_main(void){')
text+=r'''
int main(void){
 reset();struct oc_dm_state s;assert(!oc_dm_boot(&s,api()));fragmented=true;
 int64_t physical;unsigned before=calls;uint64_t a=BASE+64*1024*1024;
 assert(oc_dm_map(&s,100,a,46219264,131072,0,&physical));
 assert(s.allocation_errors==1&&!s.chunks&&held==OC_DM_PRIVATE&&calls==before+1);
 close_state(&s);
 puts("213_FRAGMENTATION_REPRODUCED physicalTotalCanFit=true individualFreeSpans8MiB=true requestedBytes46219264=true noVirtualAllocationFailure=true kernelFixture=true actualPs4=false");
}
'''
p=out/'reproduce213.c';p.write_text(text)
run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',prior,p,'-o',out/'old.exe'],'compile213-single-span-regression')
run([out/'old.exe'],'reproduce213-single-span-regression')

fixture=r'''
#define main original_policy_reference_main
#include "DemandMemoryReference.c"
#undef main
static unsigned char *contents[1024];
static unsigned char* resolve(uint64_t a,bool write){
 for(unsigned i=0;i<nm;i++)if(maps[i].live&&a>=maps[i].address&&a<maps[i].address+maps[i].bytes){
  if(write)assert(maps[i].prot&2);unsigned slot=0;
  while(slot<np&&physical[slot].id!=maps[i].id)slot++;
  assert(slot<np&&physical[slot].live);
  if(!contents[slot]){contents[slot]=calloc(1,physical[slot].bytes);assert(contents[slot]);}
  return contents[slot]+a-maps[i].address;
 }
 assert(!"Virtual byte without live physical backing");return NULL;
}
static void clear_contents(void){for(unsigned i=0;i<1024;i++){free(contents[i]);contents[i]=NULL;}}
static void dispose_failed(struct oc_dm_state*s){
 /* Simulate the existing guarded retirement retry, not process-wide unmapping. */
 while(s->chunks){struct oc_dm_chunk*p=s->chunks;
  assert(!p->uncertain);assert(oc_dm_retire(s,p->address,p->bytes,p->physical,true));
 }
 close_state(s);
}
int main(void){
 const uint64_t bytes=46219264,alignment=131072,a=BASE+64*1024*1024;
 struct oc_dm_state s;int64_t first,guard;reset();assert(!oc_dm_boot(&s,api()));
 largest_allowed=8*1024*1024;unsigned before=np;
 assert(!oc_dm_map(&s,100,a,bytes,alignment,0,&first));
 assert(s.split_attempts==1&&s.split_recoveries==1&&s.split_failures==0&&s.live==bytes);
 assert(np-before==6&&s.split_live==6&&s.maps==1&&!s.last_code);
 assert(s.last_contiguous_failed_bytes==bytes&&s.allocation_errors==1);
 uint64_t cursor=a;for(struct oc_dm_piece*p=s.chunks->pieces;p;p=p->next){
  assert(p->address==cursor&&p->bytes<=8*1024*1024);cursor+=p->bytes;
 }
 assert(cursor==a+bytes&&s.chunks->physical==first);
 /* Model all addressed bytes against actual recorded physical pieces. In
    particular the guard must alias first-page contents, never a dummy page. */
 for(uint64_t i=0;i<bytes;i++)*resolve(a+i,true)=(unsigned char)((i*17+(i>>13))&255);
 assert(!oc_dm_guard(&s,100,a+bytes,OC_DM_PAGE,0,&guard)&&guard==first&&np-before==6);
 for(uint64_t i=0;i<bytes;i++)assert(*resolve(a+i,false)==(unsigned char)((i*17+(i>>13))&255));
 for(uint64_t i=0;i<OC_DM_PAGE;i++)assert(*resolve(a+bytes+i,false)==*resolve(a+i,false));
 uint64_t before_calls=calls;assert(!oc_dm_retire(&s,a,bytes,first,false)&&calls==before_calls);
 fail_fixed=true;assert(!oc_dm_retire(&s,a,bytes,first,true)&&s.live==bytes);fail_fixed=false;
 /* Guard and full primary revoked, second physical release fails. Released
    pieces are remembered so retry never double-frees or loses the VA owner. */
 fail_call=calls+6;assert(!oc_dm_retire(&s,a,bytes,first,true)&&s.chunks&&s.live>0&&s.live<bytes);fail_call=0;
 assert(oc_dm_overlap(&s,a,bytes+OC_DM_PAGE));assert(oc_dm_retire(&s,a,bytes,first,true));
 assert(s.live==0&&s.split_live==0&&s.allocated==s.released);close_state(&s);clear_contents();
 /* The fallback can reduce its segment size without relaxing resource alignment. */
 reset();assert(!oc_dm_boot(&s,api()));largest_allowed=1024*1024;
 assert(!oc_dm_map(&s,101,a,bytes,alignment,3,&first));assert(s.split_live==45&&s.live==bytes);
 dispose_failed(&s);
 /* Insufficient aggregate memory is a real failure, not a success or cap:
    every temporary page rolls back; an unrelated live BO remains readable. */
 reset();assert(!oc_dm_boot(&s,api()));int64_t old;
 assert(!oc_dm_map(&s,102,a-4*1024*1024,OC_DM_PAGE,OC_DM_PAGE,3,&old));
 largest_allowed=8*1024*1024;physical_limit=held+24*1024*1024;
 assert(oc_dm_map(&s,103,a,bytes,alignment,0,&first));
 assert(s.split_failures==1&&s.live==OC_DM_PAGE&&!s.split_live&&!query(a-4*1024*1024,OC_DM_PAGE,OC_DM_PROT));
 assert(oc_dm_retire(&s,a-4*1024*1024,OC_DM_PAGE,old,true));close_state(&s);
 /* Exhaustively fail each kernel call in the successful fragmented path.
    Retry may recover a refused allocation; otherwise no partial success leaks. */
 reset();assert(!oc_dm_boot(&s,api()));largest_allowed=8*1024*1024;before=calls;
 assert(!oc_dm_map(&s,104,a,bytes,alignment,0,&first));unsigned points=calls-before;
 dispose_failed(&s);
 for(unsigned f=1;f<=points;f++){
  reset();assert(!oc_dm_boot(&s,api()));largest_allowed=8*1024*1024;fail_call=calls+f;
  int e=oc_dm_map(&s,105,a,bytes,alignment,0,&first);fail_call=0;
  if(!e){assert(s.live==bytes&&s.chunks&&!s.chunks->reserved);}
  else assert(!s.chunks||s.chunks->reserved);
  dispose_failed(&s);
 }
 /* Failed revoke retains all pieces; it may not free mapped physical pages. */
 reset();assert(!oc_dm_boot(&s,api()));largest_allowed=8*1024*1024;
 fail_map=fail_fixed=true;assert(oc_dm_map(&s,106,a,bytes,alignment,0,&first));
 assert(s.chunks&&s.live==bytes&&s.chunks->reserved);fail_map=fail_fixed=false;
 dispose_failed(&s);

 /* Map rollback with a failed release remains owned and recoverable. */
 reset();assert(!oc_dm_boot(&s,api()));largest_allowed=8*1024*1024;
 fail_map=fail_release=true;assert(oc_dm_map(&s,107,a,bytes,alignment,0,&first));
 assert(s.chunks&&s.chunks->reserved&&s.live==bytes);fail_map=fail_release=false;
 dispose_failed(&s);
 /* A broken FIXED result is not safely reclaimable at the expected address. */
 reset();assert(!oc_dm_boot(&s,api()));largest_allowed=8*1024*1024;wrong_map_call=calls+8;
 assert(oc_dm_map(&s,108,a,bytes,alignment,0,&first)&&s.chunks&&s.chunks->uncertain);
 before=calls;assert(!oc_dm_retire(&s,a,bytes,s.chunks->physical,true)&&calls==before&&s.live==bytes);
 assert(!unmap((void*)(uintptr_t)s.base,s.window_bytes));
 for(struct oc_dm_piece*q=s.chunks->pieces;q;){struct oc_dm_piece*next=q->next;assert(!release(q->physical,q->bytes));free(q);q=next;}
 free(s.chunks);assert(!release(s.private_physical,OC_DM_PRIVATE)&&!held);
 printf("FRAGMENT_BACKING_REFERENCE_PASS requestedBytes=%llu physicallyScatteredSameVirtualBuffer=true allBytesAndGuardSentinelVerified=true resourceAlignmentRetained=true noExtraBacking=true monolithicFastPathRetained=true aggregateShortageFailsAndRollsBack=true partialReleaseRetryNoDoubleFree=true failurePoints=%u actualGPU=false actualPs4=false\n",(unsigned long long)bytes,points);
}
'''
p=out/'fragment-policy.c';p.write_text(fixture)
run([LLVM/'clang.exe','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',HERE,p,'-o',out/'new.exe'],'compile214-fragmented-pool')
run([out/'new.exe'],'execute214-fragmented-pool-and-failures')
target.write_text(json.dumps(dict(schema=1,policy=bind(HERE/'gpu_demand_memory.h'),source=bind(HERE/'ac_orbis_drm.c'),commands=commands,baseline213SingleSpanFailureReproduced=True,allBufferBytesAndFirstPageAliasSentinelsVerified=True,physicalTotalShortageStillFails=True,failedRevokeAndPartialReleaseRetainOwnership=True,normalMonolithicPathRetained=True,physicalPs4Verified=False,gpuExecutionVerified=False),indent=2)+'\n')
print(target)
