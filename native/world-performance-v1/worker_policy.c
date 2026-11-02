#include <stdint.h>
/* Pool sizing only. Does not change thread affinity or assume all console cores. */
int ps4java_world_worker_processors(uint64_t mask,int query_succeeded,int canaries_ok) {
    if(!query_succeeded||!canaries_ok||!mask||(mask&~UINT64_C(255)))return 1;
    unsigned available=0;for(unsigned bit=0;bit<8;++bit)available+=(unsigned)((mask>>bit)&1U);
    /* Three reported CPUs give Minecraft two background workers; leave at least
       one observed core outside that pool/render/server scheduling footprint. */
    if(available>=5)return 3;
    if(available>=3)return 2;
    return 1;
}
