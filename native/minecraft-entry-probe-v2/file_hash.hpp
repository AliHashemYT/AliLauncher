#ifndef PS4JAVA_ENTRY_FILE_HASH_HPP
#define PS4JAVA_ENTRY_FILE_HASH_HPP
#include "probe_sha256.h"
#include <stdio.h>
#include <errno.h>

// Hash the complete bounded input. Errors, length changes and close failures
// all reject it. The JNI caller supplies its pinned client size and digest.
inline int ps4java_entry_file_hash(const char* path, uint64_t expected,
                                  const char* sha, uint64_t* observed) {
    if(!path || !sha || !observed || strlen(sha)!=64) return EINVAL;
    *observed=0;
    FILE* input=fopen(path,"rb");
    if(!input) return errno>0?errno:EIO;
    Ps4ProbeSha256 digest;
    unsigned char buffer[16384];
    int code=0;
    for(;;) {
        const size_t n=fread(buffer,1,sizeof(buffer),input);
        if(n) {
            if(n>expected-*observed) {code=EPROTO;break;}
            digest.update(buffer,n);*observed+=n;
        }
        if(n<sizeof(buffer)) {
            if(ferror(input)) code=errno>0?errno:EIO;
            break;
        }
    }
    if(fclose(input) && !code) code=errno>0?errno:EIO;
    if(!code) {
        char hex[65];digest.finish(hex);
        if(*observed!=expected || strcmp(hex,sha)) code=EPROTO;
    }
    return code;
}
#endif
