#include "console_probe.h"
#include <errno.h>
#include <stdio.h>
namespace {
bool same_identity(const Ps4jvmNioMetadata& a,const Ps4jvmNioMetadata& b) {
    return a.device==b.device && a.inode==b.inode;
}
bool same_metadata(const Ps4jvmNioMetadata& a,const Ps4jvmNioMetadata& b) {
    return same_identity(a,b) && a.mode==b.mode && a.rdevice==b.rdevice && a.links==b.links &&
        a.uid==b.uid && a.gid==b.gid && a.bytes==b.bytes &&
        a.access_seconds==b.access_seconds && a.access_nanoseconds==b.access_nanoseconds &&
        a.modified_seconds==b.modified_seconds && a.modified_nanoseconds==b.modified_nanoseconds &&
        a.changed_seconds==b.changed_seconds && a.changed_nanoseconds==b.changed_nanoseconds;
}
}
extern "C" int ps4jvm_nio_metadata_probe(const char* first,int64_t first_bytes,const char* second,
                                        int64_t second_bytes,Ps4NioMetadataReport* r) {
    if(!r)return EINVAL;
    *r={};for(int& code:r->case_codes)code=ENOSYS;
    if(!first||!second||first_bytes<=0||second_bytes<=0)return EINVAL;
    int code=ps4jvm_nio_read_metadata(first,&r->first);
    if(!code && ((r->first.mode&0170000)!=0100000 || r->first.bytes!=first_bytes))code=EPROTO;
    r->case_codes[0]=code;if(code)return code;++r->completed_cases;
    code=ps4jvm_nio_read_metadata(first,&r->repeated);
    if(!code && !same_metadata(r->first,r->repeated))code=EPROTO;
    r->case_codes[1]=code;if(code)return code;++r->completed_cases;
    code=ps4jvm_nio_read_metadata(second,&r->second);
    if(!code && ((r->second.mode&0170000)!=0100000 || r->second.bytes!=second_bytes))code=EPROTO;
    r->case_codes[2]=code;if(code)return code;++r->completed_cases;
    code=same_identity(r->first,r->second)?EPROTO:0;
    r->case_codes[3]=code;if(code)return code;++r->completed_cases;
    return 0;
}
extern "C" int ps4jvm_nio_metadata_format(const Ps4NioMetadataReport* r,int code,char* output,size_t capacity) {
    if(!r||!output||!capacity)return EINVAL;
    const bool proven=!code && r->completed_cases==4 && !r->case_codes[0] && !r->case_codes[1] &&
        !r->case_codes[2] && !r->case_codes[3] && same_metadata(r->first,r->repeated) &&
        !same_identity(r->first,r->second) && (r->first.mode&0170000)==0100000 &&
        (r->second.mode&0170000)==0100000 && r->first.bytes>0 && r->second.bytes>0;
    int count=snprintf(output,capacity,
        "{\"status\":\"%s\",\"code\":%d,\"completedCases\":%u,\"caseCodes\":[%d,%d,%d,%d],"
        "\"identityStableAndDistinct\":%s,\"first\":{\"device\":%u,\"inode\":%u,\"mode\":%u,\"links\":%u,\"uid\":%u,\"gid\":%u,\"rdevice\":%u,\"bytes\":%lld,\"atimeSec\":%lld,\"atimeNsec\":%lld,\"mtimeSec\":%lld,\"mtimeNsec\":%lld,\"ctimeSec\":%lld,\"ctimeNsec\":%lld},"
        "\"second\":{\"device\":%u,\"inode\":%u,\"mode\":%u,\"links\":%u,\"uid\":%u,\"gid\":%u,\"rdevice\":%u,\"bytes\":%lld,\"atimeSec\":%lld,\"atimeNsec\":%lld,\"mtimeSec\":%lld,\"mtimeNsec\":%lld,\"ctimeSec\":%lld,\"ctimeNsec\":%lld},"
        "\"jniExecuted\":false,\"javaNioMetadataVerified\":false,\"jarClasspathVerified\":false}",
        proven?"passed":"failed",code,r->completed_cases,r->case_codes[0],r->case_codes[1],r->case_codes[2],r->case_codes[3],proven?"true":"false",
        r->first.device,r->first.inode,r->first.mode,(unsigned)r->first.links,r->first.uid,r->first.gid,r->first.rdevice,(long long)r->first.bytes,
        (long long)r->first.access_seconds,(long long)r->first.access_nanoseconds,(long long)r->first.modified_seconds,(long long)r->first.modified_nanoseconds,(long long)r->first.changed_seconds,(long long)r->first.changed_nanoseconds,
        r->second.device,r->second.inode,r->second.mode,(unsigned)r->second.links,r->second.uid,r->second.gid,r->second.rdevice,(long long)r->second.bytes,
        (long long)r->second.access_seconds,(long long)r->second.access_nanoseconds,(long long)r->second.modified_seconds,(long long)r->second.modified_nanoseconds,(long long)r->second.changed_seconds,(long long)r->second.changed_nanoseconds);
    if(count<0 || (size_t)count>=capacity){output[0]=0;return ERANGE;}
    return 0;
}
