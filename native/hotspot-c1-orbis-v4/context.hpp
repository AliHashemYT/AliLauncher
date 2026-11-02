#ifndef PS4JAVA_C1_ORBIS_CONTEXT_HPP
#define PS4JAVA_C1_ORBIS_CONTEXT_HPP
#include <stdint.h>
#include <stddef.h>
// This is a bounded view of the FW11.00 signal prefix observed by existing
// console probes. It deliberately defines no SDK or FP-state structure.
static inline bool ps4java_c1_context_valid(const void* context) {
  uintptr_t address=(uintptr_t)context;
  if(address<16384 || address%8 || address>UINTPTR_MAX-272)return false;
  const volatile uint64_t* w=(const volatile uint64_t*)context;
  return w[29]==0x43 && w[32]==0x3b && w[33]==1152 &&
         w[28]>=16384 && w[31]>=16384 && (!w[17] || w[17]>=16384);
}
static inline uintptr_t ps4java_c1_context_get(const void* context,unsigned word) {
  if(word<8 || word>33 || !ps4java_c1_context_valid(context))return 0;
  return ((const volatile uint64_t*)context)[word];
}
static inline bool ps4java_c1_context_set_pc(void* context,uintptr_t pc) {
  if(pc<16384 || !ps4java_c1_context_valid(context))return false;
  ((volatile uint64_t*)context)[28]=pc;
  return true;
}
#endif
