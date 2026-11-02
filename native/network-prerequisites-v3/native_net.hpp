#ifndef PS4JAVA_NATIVE_NET_SETUP_HPP
#define PS4JAVA_NATIVE_NET_SETUP_HPP
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <errno.h>
#include <orbis/Net.h>
#include <orbis/Sysmodule.h>

struct Ps4NetSetup {
    int code=ECANCELED, module_code=ECANCELED, init_code=ECANCELED, pool_id=-1;
    bool module_invoked=false, module_returned=false;
    bool init_invoked=false, init_returned=false;
    bool pool_invoked=false, pool_returned=false, pool_release_issued=false;
};
inline void ps4java_net_code(void(*stage)(const char*),const char* label,int value) {
    if(!stage)return;
    char line[112];snprintf(line,sizeof(line),"%s %d",label,value);stage(line);
}
inline int ps4java_net_acquire(Ps4NetSetup& value,void(*stage)(const char*)) {
    if(value.module_invoked)return EINVAL;
    if(stage)stage("Native SceNet module load begin");
    value.module_invoked=true;
    value.module_code=static_cast<int32_t>(sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_NET));
    value.module_returned=true;
    ps4java_net_code(stage,"Native SceNet module load code",value.module_code);
    // Import stubs alone do not initialize this firmware service. Preserve all
    // nonzero results and never enter Net/DNS after a failed module load.
    if(value.module_code)return value.code=EIO;
    if(stage)stage("Native SceNet initialization begin");
    value.init_invoked=true;value.init_code=sceNetInit();value.init_returned=true;
    ps4java_net_code(stage,"Native SceNet initialization code",value.init_code);
    // Do not guess which nonzero firmware codes might mean already initialized.
    // A nonzero result is preserved and prevents an unchecked DNS call.
    if(value.init_code)return value.code=EIO;
    if(stage)stage("Native SceNet pool creation begin");
    value.pool_invoked=true;value.pool_id=sceNetPoolCreate("ps4java-dns",256*1024,0);value.pool_returned=true;
    ps4java_net_code(stage,"Native SceNet pool id",value.pool_id);
    return value.code=value.pool_id<0?EIO:0;
}
inline void ps4java_net_release(Ps4NetSetup& value,void(*stage)(const char*)) {
    if(value.pool_id<0||value.pool_release_issued)return;
    if(stage)stage("Native SceNet pool release begin");
    sceNetPoolDestroy(value.pool_id);value.pool_release_issued=true;
    // The pinned public SDK declares this API void. Record return from the
    // call, without inventing a successful firmware cleanup return code.
    if(stage)stage("Native SceNet pool release returned");
}
#endif
