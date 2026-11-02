#include "realpath.h"
#include "../nio-mutation-v2/mutation.h"
#include <errno.h>
#include <string.h>
extern "C" int ps4jvm_nio_realpath(const char* path,char* output,size_t capacity,size_t* bytes) {
    if(bytes)*bytes=0;
    if(output && capacity)output[0]=0;
    if(!path || !output || !capacity || !bytes)return EINVAL;
    size_t length=0;
    while(length<PS4JVM_NIO_PATH_BYTES && path[length])++length;
    if(length==PS4JVM_NIO_PATH_BYTES)return ENAMETOOLONG;
    // The Unix Java caller supplies toAbsolutePath(). No fabricated cwd.
    if(!length || path[0]!='/')return EINVAL;
    char resolved[PS4JVM_NIO_PATH_BYTES]={'/',0};size_t used=1;
    Ps4jvmNioMetadata attrs={};
    int code=ps4jvm_mut_lstat(resolved,&attrs);
    if(code)return code;
    if((attrs.mode&0170000)!=0040000)return ENOTDIR;
    size_t cursor=1;
    while(cursor<length) {
        while(cursor<length && path[cursor]=='/')++cursor;
        if(cursor==length)break;
        // Even dot/dotdot require an existing directory prefix: /file/..
        // and /missing/../file must never become a successful lexical answer.
        if((attrs.mode&0170000)!=0040000)return ENOTDIR;
        const size_t begin=cursor;
        while(cursor<length && path[cursor]!='/')++cursor;
        const size_t count=cursor-begin;
        if(count==1 && path[begin]=='.')continue;
        if(count==2 && path[begin]=='.' && path[begin+1]=='.') {
            if(used>1) {
                while(used>1 && resolved[used-1]!='/')--used;
                if(used>1)--used;
                resolved[used]=0;
            }
            // All ancestors were already checked as real directories.
            attrs.mode=0040000;continue;
        }
        const size_t separator=used>1?1:0;
        if(used+separator+count>=sizeof(resolved))return ENAMETOOLONG;
        if(separator)resolved[used++]='/';
        memcpy(resolved+used,path+begin,count);used+=count;resolved[used]=0;
        code=ps4jvm_mut_lstat(resolved,&attrs);
        if(code)return code;
        // readlink has not been ported. Explicitly reject links instead of
        // following a different file or claiming complete POSIX realpath.
        if((attrs.mode&0170000)==0120000)return ENOTSUP;
    }
    if(path[length-1]=='/' && (attrs.mode&0170000)!=0040000)return ENOTDIR;
    if(used+1>capacity)return ERANGE;
    memcpy(output,resolved,used+1);*bytes=used;return 0;
}
