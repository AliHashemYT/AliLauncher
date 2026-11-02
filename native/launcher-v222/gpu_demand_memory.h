/* OrbisCraft demand-backed GPU memory. Original implementation; public OpenOrbis API.
 * Caller serializes this state. A successful GPU-idle retirement is a precondition
 * of oc_dm_retire, not something this allocator is allowed to infer. */
#ifndef ORBISCRAFT_GPU_DEMAND_MEMORY_H
#define ORBISCRAFT_GPU_DEMAND_MEMORY_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>

#define OC_DM_PAGE 16384ull
#define OC_DM_WINDOW (2ull*1024*1024*1024)
#define OC_DM_HINT 0x1000000000ull
#define OC_DM_PRIVATE (OC_DM_PAGE+32ull*1024*1024)
#define OC_DM_FIXED 0x10
#define OC_DM_PROT 0x33
#define OC_DM_GUARD_PROT 0x11
#define OC_DM_PIECE (8ull*1024*1024)
#define OC_DM_MAX_PIECES 1024u
struct oc_dm_api {
 int (*reserve)(void **,uint64_t,int,uint64_t);
 int (*allocate)(uint64_t,uint64_t,int,int64_t*);
 int (*map)(void **,uint64_t,int,int,int64_t,uint64_t);
 int (*release)(int64_t,uint64_t);
 int (*unmap)(void *,uint64_t);
 int (*query)(uint64_t,uint64_t,int);
 bool (*probe)(uint64_t,uint32_t);
 bool (*alias_probe)(uint64_t,uint64_t,uint32_t);
 int onion,garlic;
};
struct oc_dm_piece {uint64_t address,bytes;int64_t physical;bool released;struct oc_dm_piece *next;};
struct oc_dm_chunk {uint64_t address,bytes,owner;int64_t physical;int type;bool reserved,uncertain;uint64_t guard_address;bool guard_reserved;struct oc_dm_piece *pieces;struct oc_dm_chunk *next;};
struct oc_dm_state {
 struct oc_dm_api api;uint64_t base,end,window_bytes;int64_t private_physical;bool enabled,reservation_held;
 unsigned reserve_attempts;uint64_t accepted_hint,accepted_alignment;
 struct oc_dm_chunk *chunks;
 uint64_t live,peak,allocated,released,onion_bytes,garlic_bytes,maps,retires;
 uint64_t allocation_errors,map_errors,reserve_errors,release_errors,guard_maps,guard_errors,validation_errors;
 uint64_t split_attempts,split_recoveries,split_failures,split_segments,split_live,split_peak;
 uint64_t last_contiguous_failed_bytes;int last_contiguous_code;
 int last_code;unsigned last_stage;
};
static bool oc_dm_fits(uint64_t a,uint64_t n,uint64_t lo,uint64_t hi){return n&&a>=lo&&a<hi&&n<=hi-a;}
static bool oc_dm_overlap(struct oc_dm_state *s,uint64_t a,uint64_t n){
 if(!n||a>UINT64_MAX-n)return true;
 for(struct oc_dm_chunk*p=s->chunks;p;p=p->next){
  if(a<p->address+p->bytes&&p->address<a+n)return true;
  if(p->guard_address&&a<p->guard_address+OC_DM_PAGE&&p->guard_address<a+n)return true;
 }
 return false;
}
static int oc_dm_error(struct oc_dm_state*s,unsigned stage,int code){s->last_stage=stage;s->last_code=code;return code?code:-EIO;}
static void oc_dm_added(struct oc_dm_state*s,int type,uint64_t n){
 s->live+=n;s->allocated+=n;if(s->live>s->peak)s->peak=s->live;
 if(type==s->api.garlic)s->garlic_bytes+=n;else s->onion_bytes+=n;
}
static void oc_dm_removed(struct oc_dm_state*s,int type,uint64_t n){
 s->live-=n;s->released+=n;
 if(type==s->api.garlic)s->garlic_bytes-=n;else s->onion_bytes-=n;
}
static bool oc_dm_reserve_at(struct oc_dm_state*s,uint64_t a,uint64_t n){
 void *at=(void*)(uintptr_t)a;int e=s->api.reserve(&at,n,OC_DM_FIXED,OC_DM_PAGE);
 if(e||at!=(void*)(uintptr_t)a||s->api.query(a,n,0)){
  s->reserve_errors++;oc_dm_error(s,7,e?e:-EFAULT);return false;
 }
 return true;
}
/* Validate replacing a direct mapping with an inaccessible reservation before
 * enabling the new mode. Only two16KiB physical pages are tried, sequentially, each with a real read-only alias.
 * The large window is a reservation, never a2GiB physical allocation/map. */
static int oc_dm_boot(struct oc_dm_state*s,struct oc_dm_api api){
 *s=(struct oc_dm_state){0};s->api=api;void *at=NULL;int e=-ENOMEM;
 /* 211's NULL hint / 2GiB alignment was refused on physical FW11.00.
  * Use ordinary page alignment and nonfixed hints; never replace a region
  * belonging to another allocator. Keep each accepted aperture in ONE high32
  * window, irrespective of whether the kernel honors the hint. Smaller VA
  * windows are address-space fallbacks only, never eager physical commitments. */
 const uint64_t sizes[]={OC_DM_WINDOW,1792ull*1024*1024,1536ull*1024*1024};
 const uint64_t hints[]={OC_DM_HINT,OC_DM_HINT+(1ull<<32),OC_DM_HINT+2*(1ull<<32),0x200000000ull};
 for(unsigned size=0;size<sizeof(sizes)/sizeof(sizes[0]);size++){
  for(unsigned h=0;h<sizeof(hints)/sizeof(hints[0]);h++){
   at=(void*)(uintptr_t)hints[h];s->reserve_attempts++;
   e=api.reserve(&at,sizes[size],0,OC_DM_PAGE);
   if(e){oc_dm_error(s,1,e);continue;}
   uint64_t base=(uintptr_t)at;s->base=base;s->window_bytes=sizes[size];s->reservation_held=true;
   if(base&&base<=UINT64_MAX-sizes[size]&&(base>>32)==((base+sizes[size]-1)>>32)&&base+sizes[size]<=(1ull<<47)){
    s->end=base+sizes[size];s->accepted_hint=hints[h];s->accepted_alignment=OC_DM_PAGE;goto reserved;
   }
   oc_dm_error(s,2,-ERANGE);e=api.unmap(at,sizes[size]);
   if(e)return oc_dm_error(s,10,e);
   s->base=s->end=s->window_bytes=0;s->reservation_held=false;
  }
 }
 return s->last_code?s->last_code:-ENOMEM;
reserved:
 ;uint64_t base=s->base;
 int64_t physical=0;bool physical_held=false;uint64_t physical_bytes=OC_DM_PAGE,probe=base+OC_DM_PRIVATE;
 for(unsigned i=0;i<2;i++){
  e=api.allocate(OC_DM_PAGE,OC_DM_PAGE,i?api.garlic:api.onion,&physical);
  if(e){oc_dm_error(s,3,e);goto fail;}
  physical_held=true;void *mapped=(void*)(uintptr_t)probe;
  e=api.map(&mapped,OC_DM_PAGE,OC_DM_PROT,OC_DM_FIXED,physical,OC_DM_PAGE);
  /* A broken FIXED contract leaves an unknown mapping. Retain both physical
   * pages and the reservation until process exit; never enable legacy fallback. */
  if(mapped!=(void*)(uintptr_t)probe)return oc_dm_error(s,6,e?e:-EFAULT);
  if(e||mapped!=(void*)(uintptr_t)probe||api.query(probe,OC_DM_PAGE,OC_DM_PROT)||!api.probe(probe,0xc0ffee00u+i)){
   oc_dm_error(s,4,e?e:-EFAULT);goto fail;
  }
  /* RADV VM_PAD_1PAGE maps the first physical page a second time, read-only.
   * Verify coherent aliases in BOTH cache domains, not merely two successful maps. */
  void *alias=(void*)(uintptr_t)(probe+OC_DM_PAGE);
  e=api.map(&alias,OC_DM_PAGE,OC_DM_GUARD_PROT,OC_DM_FIXED,physical,OC_DM_PAGE);
  if(alias!=(void*)(uintptr_t)(probe+OC_DM_PAGE))return oc_dm_error(s,6,e?e:-EFAULT);
  if(e||api.query(probe+OC_DM_PAGE,OC_DM_PAGE,OC_DM_GUARD_PROT)||
     !api.alias_probe(probe,probe+OC_DM_PAGE,0x5a13c000u+i)){
   oc_dm_error(s,15,e?e:-EFAULT);goto fail;
  }
  if(!oc_dm_reserve_at(s,probe,2*OC_DM_PAGE))goto fail;
  e=api.release(physical,OC_DM_PAGE);if(e){oc_dm_error(s,5,e);goto fail;}physical_held=false;
 }
 physical_bytes=OC_DM_PRIVATE;
 e=api.allocate(OC_DM_PRIVATE,2ull*1024*1024,api.onion,&physical);
 if(e){oc_dm_error(s,8,e);goto fail;}
 physical_held=true;void *private_at=at;
 e=api.map(&private_at,OC_DM_PRIVATE,OC_DM_PROT,OC_DM_FIXED,physical,2ull*1024*1024);
 if(private_at!=at)return oc_dm_error(s,6,e?e:-EFAULT);
 if(e||private_at!=at||api.query(base,OC_DM_PRIVATE,OC_DM_PROT)){
  oc_dm_error(s,9,e?e:-EFAULT);goto fail;
 }
 s->private_physical=physical;s->last_stage=0;s->last_code=0;s->enabled=true;return 0;
fail:
 /* Before any GPU use: unmap the whole owned reservation before releasing a
  * mapped probe/private chunk. If cleanup is refused, do not free its pages. */
 e=api.unmap(at,s->window_bytes);
 if(e)return oc_dm_error(s,10,e);
 if(physical_held){e=api.release(physical,physical_bytes);if(e)return oc_dm_error(s,11,e);}
 s->base=s->end=s->window_bytes=0;s->reservation_held=false;return s->last_code?s->last_code:-EIO;
}
/* Fragmented physical backing is attempted ONLY after a monolithic allocation
 * failed. GPU virtual addresses, requested bytes and resource alignment stay
 * unchanged. All pieces are obtained before mapping; no allocation is reported
 * successful until every virtual page has real backing. */
static int oc_dm_split(struct oc_dm_state*s,struct oc_dm_chunk*p,uint64_t alignment,int64_t*out){
 s->split_attempts++;p->reserved=true;struct oc_dm_piece **tail=&p->pieces;uint64_t remaining=p->bytes,a=p->address;
 uint64_t limit=alignment>OC_DM_PIECE?alignment:OC_DM_PIECE;unsigned count=0;int e=-ENOMEM;
 while(remaining){
  if(count==OC_DM_MAX_PIECES){e=oc_dm_error(s,19,-E2BIG);goto rollback;}
  struct oc_dm_piece *q=calloc(1,sizeof(*q));if(!q){e=oc_dm_error(s,19,-ENOMEM);goto rollback;}
  q->address=a;
  for(;;){
   q->bytes=remaining<limit?remaining:limit;
   e=s->api.allocate(q->bytes,alignment,p->type,&q->physical);
   if(!e)break;
   s->allocation_errors++;oc_dm_error(s,19,e);
   /* Bounded power-of-two reduction, retaining the requested physical alignment.
    * A final short tail may be smaller than alignment but is still page sized. */
   if(q->bytes<=alignment){free(q);goto rollback;}
   limit=q->bytes/2;limit-=limit%alignment;if(limit<alignment)limit=alignment;
  }
  *tail=q;tail=&q->next;count++;s->split_segments++;s->split_live++;
  if(s->split_live>s->split_peak)s->split_peak=s->split_live;
  oc_dm_added(s,p->type,q->bytes);a+=q->bytes;remaining-=q->bytes;
 }
 p->physical=p->pieces->physical;
 for(struct oc_dm_piece*q=p->pieces;q;q=q->next){
  void *at=(void*)(uintptr_t)q->address;
  e=s->api.map(&at,q->bytes,OC_DM_PROT,OC_DM_FIXED,q->physical,OC_DM_PAGE);
  if(e||at!=(void*)(uintptr_t)q->address){
   s->map_errors++;oc_dm_error(s,20,e?e:-EFAULT);if(!e)e=-EFAULT;
   if(at!=(void*)(uintptr_t)q->address){p->uncertain=true;goto quarantine;}
   /* Even a refused FIXED call can have touched its target: revoke ALL views
    * before releasing any piece, including previously successful maps. */
   if(!oc_dm_reserve_at(s,p->address,p->bytes))goto quarantine;
   p->reserved=true;goto rollback;
  }
 }
 p->reserved=false;p->next=s->chunks;s->chunks=p;s->maps++;s->split_recoveries++;
 s->last_stage=0;s->last_code=0;*out=p->physical;return 0;
rollback:
 /* Before mapping, these pages have no views. After mapping, the checked full
  * revoke above is mandatory. Partial release failures retain exact ownership. */
 for(struct oc_dm_piece*q=p->pieces;q;q=q->next){
  if(q->released)continue;
  int r=s->api.release(q->physical,q->bytes);
  if(r){s->release_errors++;oc_dm_error(s,21,r);continue;}
  q->released=true;s->split_live--;oc_dm_removed(s,p->type,q->bytes);
 }
 for(struct oc_dm_piece*q=p->pieces;q;q=q->next)if(!q->released)goto quarantine;
 while(p->pieces){struct oc_dm_piece*q=p->pieces;p->pieces=q->next;free(q);}
 free(p);s->split_failures++;return e?e:-EIO;
quarantine:
 if(p->pieces)p->physical=p->pieces->physical;
 p->next=s->chunks;s->chunks=p;s->split_failures++;return e?e:-EIO;
}
/* One primary mapping per BO plus the checked RADV first-page guard below. Neither unknown aliases nor live overlaps
 * are made to look successful. All alignment and arithmetic is checked first. */
static int oc_dm_map(struct oc_dm_state*s,uint64_t owner,uint64_t a,uint64_t n,uint64_t alignment,int type,int64_t*out){
 if(!s->enabled||!owner||!out||!oc_dm_fits(a,n,s->base+OC_DM_PRIVATE,s->end)||
    (a&(OC_DM_PAGE-1))||(n&(OC_DM_PAGE-1))||!alignment||(alignment&(alignment-1))||
    (a&(alignment-1))){s->validation_errors++;return oc_dm_error(s,16,-EINVAL);}
 for(struct oc_dm_chunk*p=s->chunks;p;p=p->next){
  if(p->owner==owner&&p->address==a&&p->bytes==n&&p->type==type&&!p->reserved&&!p->uncertain){*out=p->physical;return 0;}
  if(p->owner==owner){s->validation_errors++;return oc_dm_error(s,16,-ENOTSUP);}
  if((a<p->address+p->bytes&&p->address<a+n)||(p->guard_address&&a<p->guard_address+OC_DM_PAGE&&p->guard_address<a+n)){s->validation_errors++;return oc_dm_error(s,16,-EEXIST);}
 }
 struct oc_dm_chunk *p=calloc(1,sizeof(*p));if(!p)return -ENOMEM;
 p->address=a;p->bytes=n;p->owner=owner;p->type=type;
 int e=s->api.allocate(n,alignment,type,&p->physical);
 if(e){
  s->allocation_errors++;s->last_contiguous_failed_bytes=n;s->last_contiguous_code=e;oc_dm_error(s,12,e);
  if(n>alignment&&n>OC_DM_PAGE)return oc_dm_split(s,p,alignment,out);
  free(p);return e;
 }
 void *at=(void*)(uintptr_t)a;e=s->api.map(&at,n,OC_DM_PROT,OC_DM_FIXED,p->physical,alignment);
 if(e||at!=(void*)(uintptr_t)a){
  s->map_errors++;oc_dm_error(s,13,e?e:-EFAULT);
  /* The API's checked startup contract maps FIXED exactly. A refused map may
   * still have touched the target, so revoke it before releasing physical pages. */
  if(at==(void*)(uintptr_t)a&&oc_dm_reserve_at(s,a,n)){
   int r=s->api.release(p->physical,n);if(!r){free(p);return e?e:-EFAULT;}s->release_errors++;
  }
  /* Retain ownership and VA on an uncertain cleanup; never reuse/free it. */
  p->reserved=true;p->uncertain=at!=(void*)(uintptr_t)a;p->next=s->chunks;s->chunks=p;oc_dm_added(s,type,n);
  return -EIO;
 }
 p->next=s->chunks;s->chunks=p;oc_dm_added(s,type,n);s->maps++;
 *out=p->physical;return 0;
}
/* RADV reserves one adjacent page and aliases the FIRST physical BO page there.
 * This is not extra backing, a padding buffer, or a successful unknown alias.
 * Caller checks bo_offset==0 and GPU read-only. Ownership survives every failure. */
static int oc_dm_guard(struct oc_dm_state*s,uint64_t owner,uint64_t a,uint64_t n,int type,int64_t*out){
 struct oc_dm_chunk *p=s->chunks;
 while(p&&p->owner!=owner)p=p->next;
 if(!s->enabled||!out||!p||p->reserved||p->uncertain||p->type!=type||n!=OC_DM_PAGE||
    a!=p->address+p->bytes||!oc_dm_fits(a,n,s->base+OC_DM_PRIVATE,s->end)){
  s->guard_errors++;return oc_dm_error(s,17,-EINVAL);
 }
 if(p->guard_address){
  if(p->guard_address==a&&!p->guard_reserved){*out=p->physical;return 0;}
  s->guard_errors++;return oc_dm_error(s,17,-EBUSY);
 }
 if(oc_dm_overlap(s,a,n)){s->guard_errors++;return oc_dm_error(s,17,-EEXIST);}
 p->guard_address=a;void *at=(void*)(uintptr_t)a;
 int e=s->api.map(&at,n,OC_DM_GUARD_PROT,OC_DM_FIXED,p->physical,OC_DM_PAGE);
 if(e||at!=(void*)(uintptr_t)a){
  s->guard_errors++;oc_dm_error(s,18,e?e:-EFAULT);
  if(at!=(void*)(uintptr_t)a){p->uncertain=true;return -EIO;}
  /* Only revoke the failed alias. Primary data and physical ownership remain. */
  p->guard_reserved=oc_dm_reserve_at(s,a,n);return e?e:-EFAULT;
 }
 s->guard_maps++;*out=p->physical;return 0;
}
static bool oc_dm_retire(struct oc_dm_state*s,uint64_t a,uint64_t n,int64_t physical,bool gpu_idle){
 if(!gpu_idle)return false;
 struct oc_dm_chunk **link=&s->chunks;
 while(*link&&((*link)->address!=a||(*link)->bytes!=n||(*link)->physical!=physical))link=&(*link)->next;
 if(!*link)return false;struct oc_dm_chunk*p=*link;
 if(p->uncertain)return false;
 /* Revoke the alias and primary before releasing their SHARED physical pages.
  * Retry partial cleanup; keep the whole VA/physical owner until both succeed. */
 if(p->guard_address&&!p->guard_reserved){
  if(!oc_dm_reserve_at(s,p->guard_address,OC_DM_PAGE))return false;
  p->guard_reserved=true;
 }
 if(!oc_dm_reserve_at(s,a,n))return false;p->reserved=true;
 if(p->pieces){
  bool all=true;
  for(struct oc_dm_piece*q=p->pieces;q;q=q->next){
   if(q->released)continue;
   int r=s->api.release(q->physical,q->bytes);
   if(r){s->release_errors++;oc_dm_error(s,21,r);all=false;continue;}
   q->released=true;s->split_live--;oc_dm_removed(s,p->type,q->bytes);
  }
  if(!all)return false;
  while(p->pieces){struct oc_dm_piece*q=p->pieces;p->pieces=q->next;free(q);}
  *link=p->next;s->retires++;free(p);return true;
 }
 int e=s->api.release(physical,n);
 if(e){s->release_errors++;oc_dm_error(s,14,e);return false;}
 *link=p->next;oc_dm_removed(s,p->type,n);s->retires++;
 free(p);return true;
}
#endif
