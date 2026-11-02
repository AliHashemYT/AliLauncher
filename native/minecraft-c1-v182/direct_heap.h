#ifndef PS4JAVA_DIRECT_HEAP_H
#define PS4JAVA_DIRECT_HEAP_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Callback results are normalized errno values; zero alone means success.
 * Production binds only the public OpenOrbis kernel entry points. Tests bind
 * a separate host implementation; its evidence never counts as hardware. */
typedef struct {
    int (*allocate)(size_t,size_t,int64_t*);
    int (*map)(void**,size_t,int64_t,size_t);
    int (*protect)(void*,size_t,int);
    int (*unmap)(void*,size_t);
    int (*release)(int64_t,size_t);
} Ps4JavaDirectOps;
typedef struct {
    uint64_t allocations,maps,protects,unmaps,releases,held_bytes,peak_held_bytes;
    uint64_t live_regions,quarantined_regions,zeroed_bytes,uncommitted_bytes;
    int configured,last_error;
} Ps4JavaDirectStats;
enum { PS4JAVA_DIRECT_NOT_OWNED=-1 };
int ps4java_direct_initialize(const Ps4JavaDirectOps*);
void* ps4java_direct_reserve(size_t,int*);
void* ps4java_direct_reserve_at(size_t,void*,int*);
void ps4java_direct_address_stats(uint64_t*,uint64_t*);
int ps4java_direct_protect(void*,size_t,int);
int ps4java_direct_uncommit(void*,size_t);
int ps4java_direct_release(void*,size_t);
void ps4java_direct_stats(Ps4JavaDirectStats*);
#ifdef __cplusplus
}
#endif
#endif
