// Explicit small JNI-smoke budget, not a claim about free PS4 memory.
#include <stdint.h>
#include <stddef.h>
extern "C" uint64_t ps4java_selected_heap_bytes(){return 64ULL*1024*1024;}
extern "C" size_t ps4java_runtime_mapping_audit_bytes(){return 16U*1024*1024;}
extern "C" int ps4java_developer_mode(){return 0;} // No large game-heap stress.
