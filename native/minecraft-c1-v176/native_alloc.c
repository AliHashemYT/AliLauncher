/* Bounded requested-byte accounting at linked libc call sites. No allocator ABI guesses. */
#include <stdlib.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
enum { SLOTS=65536 };
static struct { void *p; size_t size; } slots[SLOTS];
static atomic_flag lock=ATOMIC_FLAG_INIT;
static uint64_t live,peak,allocations,failures,overflow,unknown,requested;
static void enter(void){while(atomic_flag_test_and_set_explicit(&lock,memory_order_acquire)){} }
static void leave(void){atomic_flag_clear_explicit(&lock,memory_order_release);}
static unsigned hash(void* p){return (unsigned)(((uintptr_t)p>>4)*UINT64_C(11400714819323198485))&(SLOTS-1);}
static unsigned occupied;
static void record(void* p,size_t size){
 if(!p)return;unsigned start=hash(p);
 for(unsigned j=0;j<SLOTS;j++){
  unsigned i=(start+j)&(SLOTS-1);
  if(slots[i].p==p){live-=slots[i].size;slots[i].size=size;live+=size;if(live>peak)peak=live;return;}
  if(!slots[i].p){if(occupied>=SLOTS/2){++overflow;return;}slots[i].p=p;slots[i].size=size;++occupied;live+=size;if(live>peak)peak=live;return;}
 }++overflow;
}
static void forget(void* p){
 if(!p)return;unsigned start=hash(p);
 for(unsigned j=0;j<SLOTS;j++){
  unsigned i=(start+j)&(SLOTS-1);if(!slots[i].p)break;
  if(slots[i].p==p){
   live-=slots[i].size;--occupied;unsigned hole=i,k=(i+1)&(SLOTS-1);
   while(slots[k].p){unsigned home=hash(slots[k].p);
    if(((k-home)&(SLOTS-1))>=((k-hole)&(SLOTS-1))){slots[hole]=slots[k];hole=k;}
    k=(k+1)&(SLOTS-1);
   }slots[hole].p=0;slots[hole].size=0;return;
  }
 }++unknown;
}
extern void* __real_malloc(size_t);
extern void* __real_calloc(size_t,size_t);
extern void* __real_realloc(void*,size_t);
extern void __real_free(void*);
extern void* __real_memalign(size_t,size_t);
static void allocated(void* p,size_t n){enter();++allocations;requested+=n;if(!p&&n)++failures;record(p,n);leave();}
void* __wrap_malloc(size_t n){void* p=__real_malloc(n);int e=errno;allocated(p,n);errno=e;return p;}
void* __wrap_calloc(size_t n,size_t s){void* p=__real_calloc(n,s);int e=errno;allocated(p,n&&s>SIZE_MAX/n?SIZE_MAX:n*s);errno=e;return p;}
void* __wrap_memalign(size_t a,size_t n){void* p=__real_memalign(a,n);int e=errno;allocated(p,n);errno=e;return p;}
void __wrap_free(void* p){int e=errno;enter();forget(p);leave();errno=e;__real_free(p);}
void* __wrap_realloc(void* old,size_t n){
 /* A null zero-size result has allocator-dependent ownership: retain the accounting entry conservatively. */
 enter();void* p=__real_realloc(old,n);int e=errno;++allocations;requested+=n;
 if(p){forget(old);record(p,n);}else if(n)++failures;leave();errno=e;return p;
}
void ps4java_native_alloc_json(FILE* f){
 uint64_t l,p,a,e,o,u,r;enter();l=live;p=peak;a=allocations;e=failures;o=overflow;u=unknown;r=requested;leave();
 fprintf(f,",\"nativeAllocations\":{\"liveRequestedBytes\":%llu,\"peakRequestedBytes\":%llu,\"allocationCalls\":%llu,\"allocationFailures\":%llu,\"trackingOverflow\":%llu,\"untrackedFrees\":%llu,\"totalRequestedBytes\":%llu,\"scope\":\"bounded_linked_libc_call_sites_requested_bytes_not_allocator_usable_resident_or_total_process_memory\"}",(unsigned long long)l,(unsigned long long)p,(unsigned long long)a,(unsigned long long)e,(unsigned long long)o,(unsigned long long)u,(unsigned long long)r);
}
