#pragma once
#include <stdint.h>
// Explicit bounded pairs. MaxMetaspaceSize includes class metadata; these are
// startup policies, not measured total RAM and not permission to grow Xmx.
// 2.71: 64/288 for 26.4 with Fabric. game_main.cpp asks for it since 2.68; without this line the VM refused to start.
inline bool ps4java_vm_metadata_supported(uint64_t classes,uint64_t metaspace){
 const uint64_t mib=UINT64_C(1024)*1024;
 return (classes==16*mib&&metaspace==128*mib)||
        (classes==64*mib&&metaspace==192*mib)||
        (classes==64*mib&&metaspace==288*mib);
}
