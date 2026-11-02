/* Read-only pool census and fixed-storage kernel-boundary accounting. Never wraps malloc/free. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include "direct_heap.h"
#if defined(MEMORY_CENSUS_REFERENCE)
#include "kernel_reference_api.h"
#else
#include <orbis/libkernel.h>
#endif
extern "C" int available_direct(uint64_t,uint64_t,uint64_t,uint64_t*,uint64_t*) __asm__("sceKernelAvailableDirectMemorySize");
extern "C" int32_t __real_sceKernelAllocateDirectMemory(int64_t,int64_t,size_t,size_t,int32_t,int64_t*);
extern "C" int32_t __real_sceKernelReleaseDirectMemory(int64_t,size_t);
extern "C" int32_t __real_sceKernelMapDirectMemory(void**,size_t,int32_t,int32_t,int64_t,size_t);
extern "C" int32_t __real_sceKernelMunmap(void*,size_t);
extern "C" int32_t __real_sceKernelReserveVirtualRange(void**,size_t,int32_t,size_t);
namespace {
constexpr unsigned N=2048,F=16;constexpr uint64_t PAGE=16384,GUARD=UINT64_C(0xb15406e9753e228a);
struct Allocation{uint64_t start,bytes,id,caller;int type;};
struct Mapping{uint64_t address,bytes,physical,id;int prot;};
struct Failure{uint64_t bytes,caller;int code,operation;};
static Allocation allocations[N];static Mapping mappings[N];static Failure failures[F];
static uint64_t sequence,live,peak,total,freed,overflow,unknown_release,unknown_unmap,failure_count,invalid_outputs;
static uint64_t scanout[8];static unsigned scanout_count;static int scanout_handle=-1;static int spin;
struct Lock{Lock(){while(__atomic_exchange_n(&spin,1,__ATOMIC_ACQUIRE))__builtin_ia32_pause();}~Lock(){__atomic_store_n(&spin,0,__ATOMIC_RELEASE);}};
bool span(uint64_t a,uint64_t n){return n&&a<=UINT64_MAX-n;}
void fail(int op,int code,uint64_t bytes,uint64_t caller){Lock l;failures[failure_count++%F]={bytes,caller,code,op};}
void allocated(int64_t at,size_t bytes,int type,uint64_t caller){Lock l;if(at<0||!span(at,bytes)){++invalid_outputs;return;}unsigned i=0;for(;i<N&&allocations[i].bytes;i++){}if(i==N){++overflow;return;}allocations[i]={uint64_t(at),bytes,++sequence,caller,type};live+=bytes;total+=bytes;if(live>peak)peak=live;}
uint64_t cutoff(){Lock l;return sequence;}
void released(uint64_t at,uint64_t bytes,uint64_t before){Lock l;bool found=false;if(!span(at,bytes)){++invalid_outputs;return;}
 for(unsigned i=0;i<N;i++){Allocation& r=allocations[i];if(!r.bytes||r.id>before||at>=r.start+r.bytes||r.start>=at+bytes)continue;found=true;
  uint64_t begin=at>r.start?at:r.start,end=at+bytes<r.start+r.bytes?at+bytes:r.start+r.bytes,n=end-begin;
  if(begin>r.start&&end<r.start+r.bytes){unsigned j=0;for(;j<N&&allocations[j].bytes;j++){}if(j==N){++overflow;continue;}allocations[j]={end,r.start+r.bytes-end,r.id,r.caller,r.type};r.bytes=begin-r.start;}
  else if(begin==r.start){r.start=end;r.bytes-=n;}else r.bytes-=n;live-=n;freed+=n;
 }if(!found)++unknown_release;
}
void mapped(void* address,size_t bytes,int64_t physical,int prot){Lock l;if(!address||physical<0||!span(uintptr_t(address),bytes)||!span(physical,bytes)){++invalid_outputs;return;}unsigned i=0;for(;i<N&&mappings[i].bytes;i++){}if(i==N){++overflow;return;}mappings[i]={uintptr_t(address),bytes,uint64_t(physical),++sequence,prot};}
void unmapped(uint64_t at,uint64_t bytes,uint64_t before,bool count_unknown=true){Lock l;bool found=false;if(!span(at,bytes))return;
 for(unsigned i=0;i<N;i++){Mapping& r=mappings[i];if(!r.bytes||r.id>before||at>=r.address+r.bytes||r.address>=at+bytes)continue;found=true;uint64_t begin=at>r.address?at:r.address,end=at+bytes<r.address+r.bytes?at+bytes:r.address+r.bytes,n=end-begin;
  if(begin>r.address&&end<r.address+r.bytes){unsigned j=0;for(;j<N&&mappings[j].bytes;j++){}if(j==N){++overflow;continue;}mappings[j]={end,r.address+r.bytes-end,r.physical+end-r.address,r.id,r.prot};r.bytes=begin-r.address;}
  else if(begin==r.address){r.address=end;r.physical+=n;r.bytes-=n;}else r.bytes-=n;
 }if(!found&&count_unknown)++unknown_unmap;
}
struct Census{uint64_t capacity,free,largest,spans,calls;int complete,code,guards;};
Census census(){Census c={};c.capacity=sceKernelGetDirectMemorySize();c.guards=1;struct Range{uint64_t a,b;} pending[513]={{0,c.capacity}};unsigned count=1;
 if(!c.capacity||c.capacity%PAGE){c.code=EPROTO;return c;}
 while(count&&c.calls<512){Range r=pending[--count];if(r.a==r.b)continue;struct Box{uint64_t pre,value,post;}address={GUARD,UINT64_MAX,GUARD},size={GUARD,UINT64_MAX,GUARD};int code=available_direct(r.a,r.b,PAGE,&address.value,&size.value);++c.calls;
  if(address.pre!=GUARD||address.post!=GUARD||size.pre!=GUARD||size.post!=GUARD){c.guards=0;c.code=EFAULT;return c;}
  if(uint32_t(code)==0x8002000cU||code==ENOMEM||code==-ENOMEM)continue;
  if(code){c.code=code;return c;}
  uint64_t at=address.value,n=size.value;if(!n||at<r.a||at>r.b||n>r.b-at||at%PAGE||n%PAGE){c.code=EPROTO;return c;}
  c.free+=n;++c.spans;if(n>c.largest)c.largest=n;
  if(at>r.a)pending[count++]={r.a,at};if(at+n<r.b)pending[count++]={at+n,r.b};
 }c.complete=count==0;if(!c.complete)c.code=EAGAIN;return c;
}
struct Extent{uint64_t a,b;};
uint64_t unique(Extent* e,unsigned n){for(unsigned i=1;i<n;i++){Extent v=e[i];unsigned j=i;while(j&&e[j-1].a>v.a){e[j]=e[j-1];--j;}e[j]=v;}uint64_t sum=0,a=0,b=0;for(unsigned i=0;i<n;i++){if(!i){a=e[i].a;b=e[i].b;}else if(e[i].a<=b){if(e[i].b>b)b=e[i].b;}else{sum+=b-a;a=e[i].a;b=e[i].b;}}return n?sum+b-a:0;}
}
extern "C" int32_t __wrap_sceKernelAllocateDirectMemory(int64_t a,int64_t b,size_t n,size_t align,int32_t type,int64_t* out){int32_t code=__real_sceKernelAllocateDirectMemory(a,b,n,align,type,out);int saved=errno;uint64_t caller=uintptr_t(__builtin_return_address(0));if(code)fail(1,code,n,caller);else if(out)allocated(*out,n,type,caller);errno=saved;return code;}
extern "C" int32_t __wrap_sceKernelReleaseDirectMemory(int64_t at,size_t n){int saved=errno;uint64_t before=cutoff();errno=saved;int32_t code=__real_sceKernelReleaseDirectMemory(at,n);saved=errno;if(code)fail(3,code,n,uintptr_t(__builtin_return_address(0)));else released(at,n,before);errno=saved;return code;}
/* A successful FIXED map/reservation replaces old virtual views. Record the
 * kernel outcome after the call, preserving concurrent newer IDs and errno.
 * This changes telemetry only, never mapping permissions or actual allocation. */
extern "C" int32_t __wrap_sceKernelMapDirectMemory(void** out,size_t n,int32_t prot,int32_t flags,int64_t physical,size_t align){int saved=errno;uint64_t before=cutoff();errno=saved;int32_t code=__real_sceKernelMapDirectMemory(out,n,prot,flags,physical,align);saved=errno;if(code)fail(4,code,n,uintptr_t(__builtin_return_address(0)));else if(out){if(flags&0x10)unmapped(uintptr_t(*out),n,before,false);mapped(*out,n,physical,prot);}errno=saved;return code;}
extern "C" int32_t __wrap_sceKernelReserveVirtualRange(void** out,size_t n,int32_t flags,size_t align){int saved=errno;uint64_t before=cutoff();errno=saved;int32_t code=__real_sceKernelReserveVirtualRange(out,n,flags,align);saved=errno;if(code)fail(6,code,n,uintptr_t(__builtin_return_address(0)));else if(out&&(flags&0x10))unmapped(uintptr_t(*out),n,before,false);errno=saved;return code;}
extern "C" int32_t __wrap_sceKernelMunmap(void* p,size_t n){int saved=errno;uint64_t before=cutoff();errno=saved;int32_t code=__real_sceKernelMunmap(p,n);saved=errno;if(code)fail(5,code,n,uintptr_t(__builtin_return_address(0)));else unmapped(uintptr_t(p),n,before);errno=saved;return code;}
extern "C" void ps4java_memory_scanout(int handle,void*const* addresses,int n){int saved=errno;{Lock l;scanout_handle=handle;scanout_count=n>0&&n<=8?unsigned(n):0;for(unsigned i=0;i<scanout_count;i++)scanout[i]=uintptr_t(addresses[i]);}errno=saved;}
extern "C" void ps4java_memory_scanout_close(int handle){int saved=errno;{Lock l;if(handle==scanout_handle){scanout_count=0;scanout_handle=-1;}}errno=saved;}
extern "C" void ps4java_memory_census_json(FILE* f){
 int saved=errno;Census c=census();uint64_t known,pk,all,done,ov,unknown,unmap_unknown,errors,bad,gpu=0,display=0;unsigned active=0;Failure fs[F];Extent ranges[N],display_ranges[8];unsigned nr=0,nd=0;
 {Lock l;known=live;pk=peak;all=total;done=freed;ov=overflow;unknown=unknown_release;unmap_unknown=unknown_unmap;errors=failure_count;bad=invalid_outputs;memcpy(fs,failures,sizeof(fs));for(auto& r:allocations)if(r.bytes)++active;
  for(auto& m:mappings)if(m.bytes){if(m.prot&0x30)ranges[nr++]={m.physical,m.physical+m.bytes};for(unsigned i=0;i<scanout_count;i++)if(scanout[i]>=m.address&&scanout[i]<m.address+m.bytes&&nd<8){bool exists=false;for(unsigned j=0;j<nd;j++)if(display_ranges[j].a==m.physical&&display_ranges[j].b==m.physical+m.bytes)exists=true;if(!exists)display_ranges[nd++]={m.physical,m.physical+m.bytes};}}
 }gpu=unique(ranges,nr);display=unique(display_ranges,nd);Ps4JavaDirectStats heap={};ps4java_direct_stats(&heap);
 fprintf(f,",\"physicalMemoryCensus\":{\"directCapacityBytes\":%llu,\"directFreeBytesAcrossSpans\":%llu,\"directLargestObservedBytes\":%llu,\"freeSpanCount\":%llu,\"queryCalls\":%llu,\"queryCode\":%d,\"complete\":%s,\"canaries\":%s,\"trackedDirectLiveBytes\":%llu,\"trackedDirectPeakBytes\":%llu,\"trackedAllocatedBytes\":%llu,\"trackedReleasedBytes\":%llu,\"activeDirectAllocations\":%u,\"javaDirectPhysicalHeldBytes\":%llu,\"gpuAccessiblePhysicalMappedBytes\":%llu,\"scanoutPhysicalMappedBytes\":%llu,\"registryOverflow\":%llu,\"unmatchedReleaseCalls\":%llu,\"unmatchedUnmapCalls\":%llu,\"invalidOutputs\":%llu,\"failureCount\":%llu,\"failures\":[",(unsigned long long)c.capacity,(unsigned long long)c.free,(unsigned long long)c.largest,(unsigned long long)c.spans,(unsigned long long)c.calls,c.code,c.complete?"true":"false",c.guards?"true":"false",(unsigned long long)known,(unsigned long long)pk,(unsigned long long)all,(unsigned long long)done,active,(unsigned long long)heap.held_bytes,(unsigned long long)gpu,(unsigned long long)display,(unsigned long long)ov,(unsigned long long)unknown,(unsigned long long)unmap_unknown,(unsigned long long)bad,(unsigned long long)errors);
 for(unsigned i=0;i<F&&i<errors;i++)fprintf(f,"%s{\"operation\":%d,\"rawCode\":%d,\"bytes\":%llu,\"caller\":%llu}",i?",":"",fs[i].operation,fs[i].code,(unsigned long long)fs[i].bytes,(unsigned long long)fs[i].caller);
 fprintf(f,"],\"poolUsedBytesWhenComplete\":%llu,\"scope\":\"non_atomic_pool_scan;_mapped_GPU_and_scanout_are_subsets_not_additive;_Vulkan_logical_bytes_must_not_be_added_to_physical_backing;_untracked_pool_use_includes_native_system_modules_not_certified_all_GPU;_no_malloc_hooks_no_GPU_cap\"}",(unsigned long long)(c.complete&&c.free<=c.capacity?c.capacity-c.free:0));errno=saved;
}
