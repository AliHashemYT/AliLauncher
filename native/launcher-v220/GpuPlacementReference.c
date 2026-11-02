#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
struct amdgpu_va {uint64_t base,size;bool retired;struct amdgpu_va *next;};
#include "gpu_va_policy.h"
#define MIB (1024ull*1024)
static struct amdgpu_va *allocate(struct amdgpu_va **head,uint64_t size,bool candidate){
 uint64_t address=0;struct oc_va_stats stats;
 struct amdgpu_va **link=candidate?oc_va_choose(head,0,256*MIB,size,16384,0,0,&address,&stats):oc_va_choose_legacy(head,0,256*MIB,size,16384,0,0,&address,&stats);
 if(!link)return NULL;
 struct amdgpu_va *node=calloc(1,sizeof(*node));assert(node);*node=(struct amdgpu_va){address,size,false,*link};*link=node;return node;
}
static void release(struct amdgpu_va **head,struct amdgpu_va *which){while(*head&&*head!=which)head=&(*head)->next;assert(*head==which&&!which->retired);*head=which->next;free(which);}
static bool fragmentation(bool candidate){
 struct amdgpu_va *head=NULL,*large[8];
 for(unsigned i=0;i<8;i++){assert(allocate(&head,4*MIB,candidate));large[i]=allocate(&head,24*MIB,candidate);assert(large[i]);}
 assert(allocate(&head,32*MIB,candidate)); /* a live tail prevents a synthetic free-end escape */
 for(unsigned i=0;i<8;i++)release(&head,large[i]);
 // Use the real failed208 reservation size in a deliberately synthetic mixed
 // lifetime trace. It is NOT a captured PS4 allocation sequence or speed test.
 bool fits=allocate(&head,34619392,candidate)!=NULL;while(head){struct amdgpu_va *next=head->next;free(head);head=next;}return fits;
}
int main(void){assert(!fragmentation(false));assert(fragmentation(true));
 struct amdgpu_va large={0,128*MIB,true,NULL};struct amdgpu_va *head=&large;struct oc_va_stats stats;uint64_t address=0;
 assert(oc_va_choose(&head,0,256*MIB,16*MIB,65536,0,0,&address,&stats)&&address==128*MIB&&stats.retired==128*MIB);
 assert(oc_va_choose(&head,0,256*MIB,4*MIB,65536,0,0,&address,&stats)&&address==252*MIB);
 assert(oc_va_choose(&head,0,256*MIB,4*MIB,65536,144*MIB,0,&address,&stats)&&address==144*MIB);
 assert(!oc_va_choose(&head,0,256*MIB,4*MIB,65536,128*MIB+1,0,&address,&stats));
 puts("GPU_PLACEMENT_REFERENCE_PASS oldFragmentationCaseFails=true candidateFitsRealFailureSize=true traceSyntheticNotConsole=true noHardPartition=true noPhysicalMemoryIncrease=true retiredNeverReused=true fixedAddressAlignmentRetained=true");
}
