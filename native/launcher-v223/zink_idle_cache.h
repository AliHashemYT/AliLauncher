/* Bound only unused reusable BO cache. Live resources and the GPU arena are not capped. */
#ifndef ORBISCRAFT_ZINK_IDLE_CACHE_H
#define ORBISCRAFT_ZINK_IDLE_CACHE_H
#include <stdint.h>
static uint64_t oc_zink_idle_cache_budget(uint64_t total_heap_bytes)
{
   const uint64_t normal = total_heap_bytes / 8;
   const uint64_t unused_limit = 32ull * 1024 * 1024;
   return normal < unused_limit ? normal : unused_limit;
}
#endif
