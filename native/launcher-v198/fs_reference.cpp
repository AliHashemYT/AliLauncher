#include "orbis_fs.h"
#include "kernel_api.h"
#include "copy_file.h"
#include <vector>
#include <assert.h>
#include <string.h>
#include <errno.h>
#include <stdio.h>
#include <stdint.h>
static int calls,flagsSeen,modeSeen,fault,reads,writes;static size_t cursor;
static std::vector<unsigned char> source,destination;
static size_t encoded(int code){return (size_t)(int64_t)(int32_t)(0x80020000U|code);}
extern "C" int ps4jvm_fs_kernel_open(const char*,int flags,uint32_t mode){calls++;flagsSeen=flags;modeSeen=mode;return fault==1?(int)encoded(EEXIST):7;}
extern "C" int ps4jvm_fs_kernel_close(int){return 0;}
extern "C" int ps4jvm_fs_kernel_getdents(int,char*,int){return 0;}
extern "C" int ps4jvm_fs_kernel_access(const char*,int,int*code){*code=0;return 0;}
extern "C" size_t ps4jvm_fs_kernel_read(int,void*p,size_t bytes){reads++;if(fault==2)return encoded(EIO);size_t n=source.size()-cursor;if(n>bytes)n=bytes;if(n>7001)n=7001;memcpy(p,source.data()+cursor,n);cursor+=n;return n;}
extern "C" size_t ps4jvm_fs_kernel_write(int,const void*p,size_t n){writes++;if(fault==3)return encoded(ENOSPC);if(fault==4)return 0;if(n>91)n=91;const auto*b=(const unsigned char*)p;destination.insert(destination.end(),b,b+n);return n;}
int main(int argc,char**){
 int fd=-1;const int flags=0x1|0x200|0x800;calls=0;
 int code=ps4jvm_fs_open("/config/NCR-Client.json",flags,0100644,&fd);
 if(argc>1){assert(code==EINVAL&&fd==-1&&calls==0);puts("OLD_COPY_MODE_REJECTION_REPRODUCED");return 0;}
 assert(!code&&fd==7&&calls==1&&modeSeen==0644&&flagsSeen==flags);
 assert(!ps4jvm_fs_open("/config/x",flags,0600,&fd)&&modeSeen==0600);
 assert(ps4jvm_fs_open("/config/x",flags,-1,&fd)==EINVAL&&fd==-1);
 assert(ps4jvm_fs_open("/config/x",flags,0200000,&fd)==EINVAL);
 fault=1;assert(ps4jvm_fs_open("/config/existing",flags,0100644,&fd)==EEXIST&&fd==-1);fault=0;
 source.resize(200013);for(size_t n=0;n<source.size();n++)source[n]=(unsigned char)(n*17+3);
 assert(!orbiscraft_copy_bytes(8,7,nullptr)&&destination==source&&reads>20&&writes>2000);
 cursor=0;destination.clear();fault=2;assert(orbiscraft_copy_bytes(8,7,nullptr)==EIO&&destination.empty());
 cursor=0;fault=3;assert(orbiscraft_copy_bytes(8,7,nullptr)==ENOSPC);
 cursor=0;fault=4;assert(orbiscraft_copy_bytes(8,7,nullptr)==EIO);
 fault=0;volatile jint cancel=1;assert(orbiscraft_copy_bytes(8,7,&cancel)==ECANCELED);
 assert(orbiscraft_copy_bytes(-1,7,nullptr)==EBADF);
 puts("NIO_COPY_PASS statTypeStripped=true permissionsPreserved=true exclusiveAndErrorsPreserved=true partialReadWriteExact=true cancellation=true zeroWriteRejected=true");
}
