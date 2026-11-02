#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "gpu_demand_memory.h"

struct physical {int64_t id;uint64_t bytes;bool live;};
struct mapping {uint64_t address,bytes;int64_t id;int prot;bool live;};
static struct physical physical[1024];static struct mapping maps[1024];
static unsigned np,nm,calls,fail_call,wrong_map_call;static int64_t next_id;static bool owned,fail_fixed,fail_release,fail_map;
static uint64_t held,peak,reservation_base,reservation_bytes;static const uint64_t BASE=0x400000000ull;
static unsigned reservation_mode,initial_requests;
static uint64_t largest_allowed=UINT64_MAX,physical_limit=UINT64_MAX;
static bool injected(void){return ++calls==fail_call;}
static int reserve(void **p,uint64_t n,int flags,uint64_t a){
 if(injected()||(flags&&fail_fixed))return -77;
 if(!flags){
  initial_requests++;assert(!owned&&n<=OC_DM_WINDOW&&n>=1536ull*1024*1024&&a==OC_DM_PAGE&&(uintptr_t)*p);
  if(reservation_mode==1||(reservation_mode==2&&n>1792ull*1024*1024)||(reservation_mode==3&&initial_requests==1))return -22;
  owned=true;reservation_base=BASE+(reservation_mode==4&&initial_requests==1?3ull*1024*1024*1024:0);reservation_bytes=n;
  *p=(void*)(uintptr_t)reservation_base;return 0;
 }
 uint64_t start=(uintptr_t)*p;assert(flags==OC_DM_FIXED&&a==OC_DM_PAGE&&owned&&oc_dm_fits(start,n,reservation_base,reservation_base+reservation_bytes));
 for(unsigned i=0;i<nm;i++)if(maps[i].live&&start<maps[i].address+maps[i].bytes&&maps[i].address<start+n){assert(start<=maps[i].address&&start+n>=maps[i].address+maps[i].bytes);maps[i].live=false;}
 return 0;
}
static int allocate(uint64_t n,uint64_t a,int type,int64_t *out){
 if(injected()||n>largest_allowed||n>physical_limit-held)return -78;
 assert(n<=OC_DM_WINDOW);assert(n&&!(n&(OC_DM_PAGE-1))&&a>=OC_DM_PAGE&&(type==3||type==0));
 assert(np<1024);*out=next_id++;physical[np++]=(struct physical){*out,n,true};held+=n;if(held>peak)peak=held;return 0;
}
static int map(void **p,uint64_t n,int prot,int flags,int64_t phys,uint64_t align){
 if(injected()||fail_map)return -79;
 assert((prot==OC_DM_PROT||prot==OC_DM_GUARD_PROT)&&flags==OC_DM_FIXED&&align>=OC_DM_PAGE&&owned);bool found=false;
 for(unsigned i=0;i<np;i++)if(physical[i].id==phys&&physical[i].live&&physical[i].bytes>=n)found=true;
 assert(found&&nm<1024);if(calls==wrong_map_call)*p=(void*)((uintptr_t)*p+512*1024*1024);
 uint64_t a=(uintptr_t)*p;assert(oc_dm_fits(a,n,BASE,BASE+OC_DM_WINDOW));maps[nm++]=(struct mapping){a,n,phys,prot,true};return 0;
}
static int release(int64_t phys,uint64_t n){
 if(injected()||fail_release)return -80;
 /* This assertion detects release-before-revocation, including error paths. */
 for(unsigned i=0;i<nm;i++)assert(!maps[i].live||maps[i].id!=phys);
 for(unsigned i=0;i<np;i++)if(physical[i].id==phys&&physical[i].live){assert(physical[i].bytes==n);physical[i].live=false;held-=n;return 0;}
 assert(!"Double or unknown physical release");return -1;
}
static int unmap(void *p,uint64_t n){
 if(injected())return -81;
 assert((uintptr_t)p==reservation_base&&n==reservation_bytes&&owned);owned=false;for(unsigned i=0;i<nm;i++)maps[i].live=false;return 0;
}
static int query(uint64_t a,uint64_t n,int prot){
 if(injected())return -82;
 if(!owned)return -1;
 int actual=0;for(unsigned i=0;i<nm;i++)if(maps[i].live&&oc_dm_fits(a,n,maps[i].address,maps[i].address+maps[i].bytes))actual=maps[i].prot;
 return actual==prot?0:-1;
}
static bool probe(uint64_t a,uint32_t v){if(injected())return false;assert(v==0xc0ffee00u||v==0xc0ffee01u);return query(a,4,OC_DM_PROT)==0;}
static bool alias_probe(uint64_t a,uint64_t alias,uint32_t v){
 if(injected())return false;
 assert(v==0x5a13c000u||v==0x5a13c001u);
 struct mapping *first=NULL,*second=NULL;
 for(unsigned i=0;i<nm;i++)if(maps[i].live){
  if(maps[i].address==a)first=&maps[i];if(maps[i].address==alias)second=&maps[i];
 }
 assert(first&&second&&first->id==second->id&&first->bytes==OC_DM_PAGE&&second->bytes==OC_DM_PAGE);
 assert(first->prot==OC_DM_PROT&&second->prot==OC_DM_GUARD_PROT);
 return true;
}
static void reset(void){memset(physical,0,sizeof(physical));memset(maps,0,sizeof(maps));np=nm=calls=fail_call=wrong_map_call=reservation_mode=initial_requests=0;next_id=0;owned=fail_fixed=fail_release=fail_map=false;held=peak=reservation_base=reservation_bytes=0;largest_allowed=physical_limit=UINT64_MAX;}
static struct oc_dm_api api(void){return (struct oc_dm_api){reserve,allocate,map,release,unmap,query,probe,alias_probe,3,0};}
static void close_state(struct oc_dm_state*s){assert(!s->chunks);assert(!unmap((void*)(uintptr_t)s->base,s->window_bytes));assert(!release(s->private_physical,OC_DM_PRIVATE));assert(!held);}
int main(void){
 struct oc_dm_state s;reset();assert(!oc_dm_boot(&s,api()));unsigned boot_calls=calls;
 assert(s.enabled&&held==OC_DM_PRIVATE&&peak==OC_DM_PRIVATE&&s.end-s.base==OC_DM_WINDOW);
 uint64_t a=s.base+OC_DM_PRIVATE;int64_t p=0,q=0;
 assert(!oc_dm_map(&s,1,a,64*1024*1024,OC_DM_PAGE,0,&p));
 assert(!oc_dm_map(&s,1,a,64*1024*1024,OC_DM_PAGE,0,&q)&&q==p&&s.maps==1);
 assert(oc_dm_map(&s,1,a+128*1024*1024,OC_DM_PAGE,OC_DM_PAGE,0,&q)==-ENOTSUP);
 assert(oc_dm_map(&s,2,a+OC_DM_PAGE,OC_DM_PAGE,OC_DM_PAGE,3,&q)==-EEXIST);
 assert(oc_dm_map(&s,2,a+1,OC_DM_PAGE,OC_DM_PAGE,3,&q)==-EINVAL);
 assert(oc_dm_map(&s,2,UINT64_MAX-4,OC_DM_PAGE,OC_DM_PAGE,3,&q)==-EINVAL);
 unsigned before=calls;assert(!oc_dm_retire(&s,a,64*1024*1024,p,false)&&calls==before&&s.live==64*1024*1024);
 fail_fixed=true;assert(!oc_dm_retire(&s,a,64*1024*1024,p,true)&&s.live==64*1024*1024&&oc_dm_overlap(&s,a,OC_DM_PAGE));fail_fixed=false;
 fail_release=true;assert(!oc_dm_retire(&s,a,64*1024*1024,p,true)&&s.live==64*1024*1024);fail_release=false;
 assert(!oc_dm_map(&s,2,a+80*1024*1024,OC_DM_PAGE,OC_DM_PAGE,3,&q));
 assert(oc_dm_retire(&s,a,64*1024*1024,p,true));assert(oc_dm_retire(&s,a+80*1024*1024,OC_DM_PAGE,q,true));assert(s.live==0&&!oc_dm_overlap(&s,a,OC_DM_PAGE));
 fail_map=true;assert(oc_dm_map(&s,3,a,OC_DM_PAGE,OC_DM_PAGE,3,&q)!=0&&!s.chunks&&held==OC_DM_PRIVATE);fail_map=false;
 fail_map=fail_fixed=true;assert(oc_dm_map(&s,3,a,OC_DM_PAGE,OC_DM_PAGE,3,&q)!=0&&s.chunks&&s.live==OC_DM_PAGE);fail_map=fail_fixed=false;
 assert(oc_dm_overlap(&s,a,OC_DM_PAGE));p=s.chunks->physical;assert(oc_dm_retire(&s,a,OC_DM_PAGE,p,true));close_state(&s);
 /* A kernel breaking FIXED never permits freeing pages still mapped elsewhere. */
 reset();wrong_map_call=3;assert(oc_dm_boot(&s,api())&&s.base&&!s.enabled&&owned&&held==OC_DM_PAGE);
 assert(!unmap((void*)(uintptr_t)s.base,OC_DM_WINDOW));assert(!release(0,OC_DM_PAGE));
 reset();assert(!oc_dm_boot(&s,api()));wrong_map_call=calls+2;
 assert(oc_dm_map(&s,81,BASE+OC_DM_PRIVATE,OC_DM_PAGE,OC_DM_PAGE,3,&p)&&s.chunks&&s.chunks->uncertain);
 p=s.chunks->physical;before=calls;assert(!oc_dm_retire(&s,BASE+OC_DM_PRIVATE,OC_DM_PAGE,p,true)&&calls==before);
 assert(held==OC_DM_PRIVATE+OC_DM_PAGE);assert(!unmap((void*)(uintptr_t)s.base,OC_DM_WINDOW));
 assert(!release(p,OC_DM_PAGE));assert(!release(s.private_physical,OC_DM_PRIVATE));free(s.chunks);
 /* Exhaustive one-shot failures across the real bootstrap API sequence. */
 for(unsigned f=1;f<=boot_calls;f++){
  reset();fail_call=f;int e=oc_dm_boot(&s,api());
  if(!e){assert(f==1&&s.enabled&&s.reserve_attempts==2);close_state(&s);continue;}
  assert(!s.enabled);
  if(!s.base)assert(!held&&!owned);
  else { /* failed cleanup remains explicitly owned, never mistaken for fallback */
   assert(owned);fail_call=0;assert(!unmap((void*)(uintptr_t)s.base,s.window_bytes));
   for(unsigned i=0;i<np;i++)if(physical[i].live)assert(!release(physical[i].id,physical[i].bytes));
  }
 }
 /* Physical211's refused reservation must not be interpreted as support.
  * All attempts use nonzero hints/page alignment; returned addresses are checked
  * even when the kernel ignores the hint. Reduced windows are VA only. */
 reset();reservation_mode=1;assert(oc_dm_boot(&s,api())&&!s.enabled&&!s.reservation_held&&!held&&s.reserve_attempts==12);
 reset();reservation_mode=2;assert(!oc_dm_boot(&s,api())&&s.window_bytes==1792ull*1024*1024&&s.reserve_attempts==5);close_state(&s);
 reset();reservation_mode=3;assert(!oc_dm_boot(&s,api())&&s.reserve_attempts==2);close_state(&s);
 reset();reservation_mode=4;assert(!oc_dm_boot(&s,api())&&s.reserve_attempts==2&&s.base==BASE);close_state(&s);
 reset();reservation_mode=4;fail_call=2;assert(oc_dm_boot(&s,api())&&s.reservation_held&&!s.enabled&&owned&&!held);
 fail_call=0;assert(!unmap((void*)(uintptr_t)s.base,s.window_bytes));
 /* Repeated mixed-domain allocation/retirement; physical0 is a valid offset. */
 reset();assert(!oc_dm_boot(&s,api()));
 for(unsigned i=0;i<200;i++){
  uint64_t at=BASE+OC_DM_PRIVATE+(i%32)*2*OC_DM_PAGE;int type=i%2?0:3;
  assert(!oc_dm_map(&s,i+1,at,OC_DM_PAGE,OC_DM_PAGE,type,&p));assert(held==OC_DM_PRIVATE+OC_DM_PAGE);
  assert(oc_dm_retire(&s,at,OC_DM_PAGE,p,true));assert(held==OC_DM_PRIVATE);
 }
 assert(s.maps==200&&s.retires==200&&!s.live);close_state(&s);
 /* Real guard contract: one RO first-page alias, no extra allocation, no main
    metadata overwrite, no physical release until alias AND primary revoked. */
 reset();assert(!oc_dm_boot(&s,api()));a=BASE+64*1024*1024;
 assert(!oc_dm_map(&s,500,a,2*1024*1024,OC_DM_PAGE,0,&p));before=np;
 assert(!oc_dm_guard(&s,500,a+2*1024*1024,OC_DM_PAGE,0,&q)&&q==p&&np==before);
 assert(s.guard_maps==1&&s.live==2*1024*1024&&oc_dm_overlap(&s,a+2*1024*1024,OC_DM_PAGE));
 assert(!oc_dm_guard(&s,500,a+2*1024*1024,OC_DM_PAGE,0,&q)&&s.guard_maps==1);
 assert(oc_dm_guard(&s,500,a+2*1024*1024+OC_DM_PAGE,OC_DM_PAGE,0,&q));
 assert(oc_dm_map(&s,501,a+2*1024*1024,OC_DM_PAGE,OC_DM_PAGE,0,&q)==-EEXIST);
 before=calls;assert(!oc_dm_retire(&s,a,2*1024*1024,p,false)&&calls==before);
 fail_fixed=true;assert(!oc_dm_retire(&s,a,2*1024*1024,p,true)&&s.live==2*1024*1024);fail_fixed=false;
 /* Alias revoke succeeds, primary revoke fails: physical remains owned. */
 fail_call=calls+3;assert(!oc_dm_retire(&s,a,2*1024*1024,p,true)&&s.chunks->guard_reserved&&s.live==2*1024*1024);fail_call=0;
 fail_release=true;assert(!oc_dm_retire(&s,a,2*1024*1024,p,true)&&s.live==2*1024*1024);fail_release=false;
 assert(oc_dm_retire(&s,a,2*1024*1024,p,true)&&s.live==0);close_state(&s);
 /* Refused alias does not free or revoke primary; cleanup retries exact guard. */
 reset();assert(!oc_dm_boot(&s,api()));assert(!oc_dm_map(&s,600,a,2*1024*1024,OC_DM_PAGE,3,&p));
 fail_map=fail_fixed=true;assert(oc_dm_guard(&s,600,a+2*1024*1024,OC_DM_PAGE,3,&q)&&s.live==2*1024*1024);
 fail_map=fail_fixed=false;assert(!query(a,OC_DM_PAGE,OC_DM_PROT));assert(oc_dm_retire(&s,a,2*1024*1024,p,true));close_state(&s);
 /* Broken FIXED alias cannot be reclaimed using only the expected address. */
 reset();assert(!oc_dm_boot(&s,api()));assert(!oc_dm_map(&s,700,a,2*1024*1024,OC_DM_PAGE,0,&p));wrong_map_call=calls+1;
 assert(oc_dm_guard(&s,700,a+2*1024*1024,OC_DM_PAGE,0,&q)&&s.chunks->uncertain);
 before=calls;assert(!oc_dm_retire(&s,a,2*1024*1024,p,true)&&calls==before);
 assert(!unmap((void*)(uintptr_t)s.base,s.window_bytes));assert(!release(p,2*1024*1024));assert(!release(s.private_physical,OC_DM_PRIVATE));free(s.chunks);

 printf("DEMAND_MEMORY_REFERENCE_PASS bootstrapFailurePoints=%u preferredVirtualWindowBytes=%llu initialPhysicalBytes=%llu nonzeroHintPageAlignment=true boundedReservationAttempts=12 smallerVirtualWindow=true crossHigh32WindowRejectedAndReleased=true failedCleanupRetainsReservation=true firstPageAliasCPUFixtures=true guardHasNoExtraPhysicalBacking=true aliasAndPrimaryRevokeBeforeRelease=true simultaneousOnionGarlic=false exactOwnerAndBounds=true noEarlyGpuReuse=true failedReservationOrReleaseRetainsOwnership=true brokenFixedContractQuarantined=true doubleReleaseRejected=true mapFailureRollback=true cycles=200 hostKernelFixturesOnly=true actualPs4=false\n",boot_calls,(unsigned long long)OC_DM_WINDOW,(unsigned long long)OC_DM_PRIVATE);
 return 0;
}
