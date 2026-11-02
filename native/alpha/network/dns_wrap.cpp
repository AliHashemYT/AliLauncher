// AliLauncher — created and maintained by AliHashemYT.
// Link the alpha engine with --wrap=ps4java_dns_configure. This replaces the
// historical developer-router arguments without editing the frozen runtime.
#include "dns_config.h"
#include <errno.h>
extern "C" int __real_ps4java_dns_configure(const char*,const char*,void(*)(const char*));
extern "C" int __wrap_ps4java_dns_configure(const char*,const char*,void(*stage)(const char*)){
    AliDnsConfig config={true,{0},{0}};
    int code=ali_dns_read("/data/ps4java/launcher/v1/network-public.ini",&config);
    if(code==ENOENT)code=ali_dns_read("/app0/launcher/network-default.ini",&config);
    if(code==ENOENT)code=0; // no private LAN address or public resolver is assumed
    if(code){if(stage)stage("Application DNS configuration invalid; no resolver selected");return code;}
    if(stage)stage(config.system?"Application DNS: existing system resolver":"Application DNS: explicit user override");
    return __real_ps4java_dns_configure(config.system?nullptr:config.primary,
        config.system||!*config.secondary?nullptr:config.secondary,stage);
}
