// AliLauncher by AliHashemYT. 2.79: the parallel collector asks for groups of memory. The PS4 has one, as os_bsd.cpp says for every BSD.
#include "runtime/os.hpp"
void os::numa_make_global(char*, size_t) {}
void os::numa_make_local(char*, size_t, int) {}
int os::numa_get_group_id() { return 0; }
size_t os::numa_get_leaf_groups(uint* ids, size_t size) { if (size == 0) { return 0; } ids[0] = 0; return 1; }
bool os::numa_get_group_ids_for_range(const void**, int*, size_t) { return false; }
