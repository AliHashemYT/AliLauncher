// AliLauncher by AliHashemYT: Java25 OS additions, independent of Java17.
#include "runtime/os.hpp"
#include "utilities/debug.hpp"
#include "orbis_os_bridge.h"
#include <stdint.h>
size_t os::vm_min_address(){return _vm_min_address_default;}
bool os::supports_map_sync(){return false;} // No verified DAX/MAP_SYNC path.
void os::pd_disclaim_memory(char*,size_t){
    // Advisory discard is not implemented. Preserve live data and reservation.
}
size_t os::pd_pretouch_memory(void*,void*,size_t page){
    return page; // Request genuine generic pretouch; do not claim work done.
}
void os::prepare_native_symbols(){} // Same empty implementation as upstream BSD.
void os::current_stack_base_and_size(address* base,size_t* size){
    Ps4jvmStackBounds bounds={};int code=ps4jvm_current_stack_bounds(&bounds);
    guarantee(!code&&base&&size,"Orbis Java25 current stack bounds unavailable");
    *base=reinterpret_cast<address>(bounds.bottom)+bounds.bytes;*size=bounds.bytes;
}
// Native thread CPU clocks are not supported by the reused clock adapter.
// is_thread_cpu_time_supported() remains false; -1 is the explicit error.
jlong os::current_thread_cpu_time(){return -1;}
jlong os::current_thread_cpu_time(bool){return -1;}
jlong os::thread_cpu_time(Thread*){return -1;}
size_t os::rss(){return 0;} // Unavailable sentinel, not measured resident usage.
