/* OrbisCraft GPU VA placement. No physical allocation, mapping or fence shortcuts. */
#ifndef ORBISCRAFT_GPU_VA_POLICY_H
#define ORBISCRAFT_GPU_VA_POLICY_H
#include <stdint.h>
#include <stdbool.h>
#include <limits.h>
struct oc_va_stats { uint64_t live, retired, free_bytes, largest; unsigned live_ranges, retired_ranges; };
static uint64_t oc_va_align(uint64_t value,uint64_t align) {
   if (!align || (align & (align-1)) || value > UINT64_MAX-(align-1)) return UINT64_MAX;
   return (value+align-1)&~(align-1);
}
/* Caller holds the original VA lock. Retired ranges count as occupied until the
 * original GPU completion rule releases them. Best fit preserves large holes. */
static struct amdgpu_va **oc_va_choose(struct amdgpu_va **head,uint64_t base,uint64_t limit,
 uint64_t size,uint64_t alignment,uint64_t required,uint64_t floor,uint64_t *address,
 struct oc_va_stats *stats) {
   *stats=(struct oc_va_stats){0};
   struct amdgpu_va **best=NULL,**link=head;
   uint64_t cursor=base,best_waste=UINT64_MAX;
   for (;;) {
      struct amdgpu_va *node=*link;
      uint64_t end=node && node->base<limit ? node->base:limit;
      if(end>cursor){
         uint64_t hole=end-cursor;stats->free_bytes+=hole;if(hole>stats->largest)stats->largest=hole;
         uint64_t start=required?required:oc_va_align(cursor>floor?cursor:floor,alignment);
         if(start>=cursor&&start<end&&size<=end-start&&(!required||(start&(alignment-1))==0)){
            uint64_t waste=hole-size;
            if(!best||waste<best_waste){best=link;best_waste=waste;*address=start;}
         }
      }
      if(!node||node->base>=limit)break;
      if(node->retired){stats->retired+=node->size;stats->retired_ranges++;}
      else{stats->live+=node->size;stats->live_ranges++;}
      uint64_t next=node->size>limit-node->base?limit:node->base+node->size;
      if(next>cursor)cursor=next;
      link=&node->next;
   }
   return best;
}
#endif
