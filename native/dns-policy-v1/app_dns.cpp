#include "app_dns.h"
#include <stddef.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <netdb.h>
#include <orbis/Net.h>

namespace {
int ready=0,configuration_code=ECANCELED,active=0;
unsigned char servers[2][4]={};char names[2][16]={};
int calls=0,overrides=0,real_calls=0,gai_calls=0,gai_returned=0,gai_ok=0,last_gai=0,last_errno=0;
void(*stage_callback)(const char*)=nullptr;
int load(const int& value){return __atomic_load_n(&value,__ATOMIC_RELAXED);}
bool address(const char* text,unsigned char* bytes,char* normalized) {
    if(!text)return false;size_t length=0;while(length<16&&text[length])++length;
    if(length<7||length>=16)return false;
    size_t pos=0;
    for(int part=0;part<4;++part) {
        unsigned value=0;size_t start=pos;
        while(pos<length&&text[pos]>='0'&&text[pos]<='9') {
            value=value*10+static_cast<unsigned>(text[pos++]-'0');
            if(pos-start>3||value>255)return false;
        }
        if(pos==start||(pos-start>1&&text[start]=='0'))return false;
        bytes[part]=static_cast<unsigned char>(value);
        if(part<3){if(pos>=length||text[pos++]!='.')return false;}
        else if(pos!=length)return false;
    }
    if(bytes[0]==0||bytes[0]==127||bytes[0]>=224)return false;
    memcpy(normalized,text,length+1);return true;
}
}
extern "C" int ps4java_dns_configure(const char* primary,const char* secondary,void(*stage)(const char*)) {
    int expected=0;
    if(!__atomic_compare_exchange_n(&ready,&expected,-1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return EALREADY;
    stage_callback=stage;
    if(!primary&&!secondary)configuration_code=0;
    else if(!address(primary,servers[0],names[0]) ||
            (secondary&&!address(secondary,servers[1],names[1])))configuration_code=EINVAL;
    else if(secondary&&!memcmp(servers[0],servers[1],4))configuration_code=EINVAL;
    else {active=secondary?2:1;configuration_code=0;}
    __atomic_store_n(&ready,1,__ATOMIC_RELEASE);return configuration_code;
}
extern "C" int32_t __real_sceNetGetDnsInfo(OrbisNetDnsInfo*,int32_t);
extern "C" int32_t __wrap_sceNetGetDnsInfo(OrbisNetDnsInfo* output,int32_t flags) {
    __atomic_fetch_add(&calls,1,__ATOMIC_RELAXED);
    if(__atomic_load_n(&ready,__ATOMIC_ACQUIRE)==1&&configuration_code==0&&active&&flags==0) {
        if(!output){errno=EINVAL;return -1;}
        OrbisNetDnsInfo value={};memcpy(&value.primary_dns,servers[0],4);
        if(active==2)memcpy(&value.secondary_dns,servers[1],4);
        *output=value;__atomic_fetch_add(&overrides,1,__ATOMIC_RELAXED);return active;
    }
    // Failed explicit configuration must not silently use another resolver.
    if(__atomic_load_n(&ready,__ATOMIC_ACQUIRE)==1&&configuration_code){errno=EINVAL;return -1;}
    __atomic_fetch_add(&real_calls,1,__ATOMIC_RELAXED);return __real_sceNetGetDnsInfo(output,flags);
}
extern "C" int __real_getaddrinfo(const char*,const char*,const struct addrinfo*,struct addrinfo**);
extern "C" int __wrap_getaddrinfo(const char* node,const char* service,const struct addrinfo* hints,struct addrinfo** output) {
    __atomic_fetch_add(&gai_calls,1,__ATOMIC_RELAXED);
    if(stage_callback)stage_callback("Application getaddrinfo begin");
    int code=__real_getaddrinfo(node,service,hints,output),saved=errno;
    __atomic_fetch_add(&gai_returned,1,__ATOMIC_RELAXED);
    if(!code)__atomic_fetch_add(&gai_ok,1,__ATOMIC_RELAXED);
    __atomic_store_n(&last_gai,code,__ATOMIC_RELAXED);
    __atomic_store_n(&last_errno,code==EAI_SYSTEM?saved:0,__ATOMIC_RELAXED);
    if(stage_callback){char line[112];snprintf(line,sizeof(line),"Application getaddrinfo returned code %d errno %d",code,code==EAI_SYSTEM?saved:0);stage_callback(line);}
    errno=saved;return code;
}
extern "C" void ps4java_dns_report(Ps4ApplicationDnsReport* output) {
    if(!output)return;Ps4ApplicationDnsReport value={};
    value.configured=__atomic_load_n(&ready,__ATOMIC_ACQUIRE)==1;
    value.code=configuration_code;value.override_active=active;
    value.wrapper_calls=load(calls);value.override_calls=load(overrides);value.real_calls=load(real_calls);
    value.gai_calls=load(gai_calls);value.gai_returned=load(gai_returned);value.gai_successes=load(gai_ok);
    value.last_gai_code=load(last_gai);value.last_gai_errno=load(last_errno);
    memcpy(value.primary,names[0],16);memcpy(value.secondary,names[1],16);*output=value;
}
