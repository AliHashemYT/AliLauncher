#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
struct amdgpu_va {uint64_t base,size;bool retired;struct amdgpu_va *next;};
#include "gpu_va_policy.h"
static uint32_t rng=202;
static unsigned next(void){rng=rng*1664525u+1013904223u;return rng;}
int main(void){
 struct amdgpu_va first={16,8,false,NULL},second={29,3,false,NULL};first.next=&second;
 struct amdgpu_va *head=&first;uint64_t address=999;struct oc_va_stats stats;
 struct amdgpu_va **slot=oc_va_choose(&head,0,32,5,1,0,0,&address,&stats);
 assert(slot==&first.next&&address==24); /* Best fit leaves the large leading hole available. */
 assert(stats.live==11&&stats.free_bytes==21&&stats.largest==16);
 first.retired=true;slot=oc_va_choose(&head,0,32,16,1,0,0,&address,&stats);
 assert(slot==&head&&address==0&&stats.retired==8); /* Retired still occupied. */
 assert(!oc_va_choose(&head,0,32,17,1,0,0,&address,&stats));
 assert(!oc_va_choose(&head,0,32,2,4,25,0,&address,&stats)); /* Exact alignment constraint. */
 assert(oc_va_choose(&head,0,32,4,4,24,0,&address,&stats)==&first.next&&address==24);
 assert(!oc_va_choose(&head,0,32,5,1,0,28,&address,&stats));
 assert(oc_va_align(UINT64_MAX,16)==UINT64_MAX&&oc_va_align(5,3)==UINT64_MAX);
 for(unsigned test=0;test<30000;test++){
  enum{N=256};unsigned char used[N]={0};struct amdgpu_va nodes[N],*list=NULL,**tail=&list;unsigned count=0;
  for(unsigned i=0;i<N;){if(next()%3){i++;continue;}unsigned len=1+next()%12;if(i+len>N)len=N-i;
   nodes[count]=(struct amdgpu_va){i,len,(next()%3)==0,NULL};*tail=&nodes[count];tail=&nodes[count].next;count++;
   for(unsigned j=i;j<i+len;j++)used[j]=1;i+=len;
  }
  uint64_t length=1+next()%35,align=1ull<<(next()%5),floor=next()%25;
  uint64_t required=next()%5==0?1+next()%(N-1):0;
  bool possible=false;uint64_t expectedFree=0,largest=0,hole=0,live=0,retired=0;
  for(unsigned i=0;i<N;i++){
   if(!used[i]){expectedFree++;hole++;if(hole>largest)largest=hole;}else hole=0;
   if(i+length>N||(i&(align-1))||i<floor||(required&&i!=required))continue;
   bool fit=true;for(unsigned j=i;j<i+length;j++)if(used[j])fit=false;
   if(fit)possible=true;
  }
  /* Exact replay ignores the high-water floor, just like the production caller. */
  if(required)floor=0;
  possible=false;
  for(unsigned i=0;i<N;i++)if(i+length<=N&&!(i&(align-1))&&i>=floor&&(!required||i==required)){
   bool fit=true;for(unsigned j=i;j<i+length;j++)if(used[j])fit=false;if(fit)possible=true;
  }
  for(struct amdgpu_va *n=list;n;n=n->next)if(n->retired)retired+=n->size;else live+=n->size;
  slot=oc_va_choose(&list,0,N,length,align,required,floor,&address,&stats);
  assert((slot!=NULL)==possible&&stats.free_bytes==expectedFree&&stats.largest==largest&&stats.live==live&&stats.retired==retired);
  if(slot){assert(address+length<=N&&!(address&(align-1))&&(!required||address==required));for(unsigned j=address;j<address+length;j++)assert(!used[j]);}
 }
 puts("GPU_VA_REFERENCE_PASS randomized=30000 retiredNeverReused=true replayAlignmentBounds=true bestFitPreservesLargeHoles=true physicalGpu=false");
}
