#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <assert.h>
struct amdgpu_va {uint64_t base,size;bool retired;struct amdgpu_va *next;};
#include "gpu_va_policy.h"
#include "gpu_vm_alignment.h"
static uint32_t random_state=203;
static unsigned random_next(void){random_state=random_state*1664525u+1013904223u;return random_state;}
static unsigned trace(bool promote){
 enum{COUNT=192};struct amdgpu_va *head=NULL,*handles[COUNT]={0};unsigned failures=0;
 random_state=203;
 for(unsigned iteration=0;iteration<20000;iteration++){
  unsigned index=random_next()%COUNT;
  if(handles[index]){struct amdgpu_va **link=&head;while(*link!=handles[index])link=&(*link)->next;*link=handles[index]->next;free(handles[index]);handles[index]=NULL;}
  if(random_next()%3==0)continue;
  uint64_t size=(64+(random_next()%1500))*16384ull;
  unsigned required=16384u<<(random_next()%4),alignment=oc_orbis_vm_alignment(required,16384);
  if(promote&&size>=2097152&&alignment<2097152)alignment=2097152;
  struct oc_va_stats stats;uint64_t address=0;struct amdgpu_va **link=oc_va_choose(&head,0,992ull*1024*1024,size+16384,alignment,0,0,&address,&stats);
  if(!link){failures++;continue;}
  struct amdgpu_va *node=calloc(1,sizeof(*node));node->base=address;node->size=size+16384;node->next=*link;*link=node;handles[index]=node;
  assert((address&(required-1))==0&&(address&16383)==0);
 }
 while(head){struct amdgpu_va *next=head->next;free(head);head=next;}return failures;
}
int main(void){
 for(unsigned alignment=1;alignment<=67108864;alignment*=2){unsigned result=oc_orbis_vm_alignment(alignment,16384);assert(result>=alignment&&result>=16384);if(alignment>=16384)assert(result==alignment);}
 unsigned old_failures=trace(true),new_failures=trace(false);
 assert(new_failures<old_failures);
 printf("VM_ALIGNMENT_REFERENCE_PASS explicitRequirementsPreserved=true pageFloorPreserved=true syntheticRequests=20000 legacyAlignmentFailures=%u requiredAlignmentFailures=%u physicalPs4=false fpsMeasured=false\n",old_failures,new_failures);
}
