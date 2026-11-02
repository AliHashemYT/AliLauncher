/* Single physical VideoOut lease. Retiring a lease never frees Vulkan images. */
#ifndef PS4JAVA_SCANOUT_OWNER_H
#define PS4JAVA_SCANOUT_OWNER_H
#include <stdint.h>
#include <stdbool.h>
typedef struct {
    void *owner;
    uint64_t generations, retirements, failures;
} Ps4JavaScanoutOwner;
/* Caller serializes create/destroy. A failed retirement retains the old lease. */
static inline bool ps4java_scanout_retire(Ps4JavaScanoutOwner *state,
                                        bool (*retire)(void *)) {
    if (!state->owner) return true;
    if (!retire(state->owner)) { ++state->failures; return false; }
    state->owner = 0; ++state->retirements; return true;
}
static inline void ps4java_scanout_claim(Ps4JavaScanoutOwner *state, void *owner) {
    state->owner = owner; ++state->generations;
}
#endif
