// Executes the real SaveData adapter against host syscall/API doubles, never a console keystore claim.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <map>
#include <vector>
#include <string>
#include <mutex>
#include <cassert>
#include <jni.h>
#include <orbis/SaveData.h>
#include <orbis/Sysmodule.h>
#include <orbis/UserService.h>
static std::map<std::string,std::vector<unsigned char>> files;
struct File {std::string name;size_t at;};static std::map<int,File> descriptors;
static int nextFd=100,mounts=0,unmounts=0;static bool mounted=false;static int mountFailure=0,unmountFailure=0;static bool writeFailure=false;
static std::vector<int>mountSequence;static std::vector<uint32_t>mountModes;
static std::string name(const char*p){assert(p);std::string v=p;assert(v.rfind("/savedata0/",0)==0);assert(mounted);return v;}
static int testOpen(const char*p,int flags,...){std::string v=name(p);if(!(flags&O_CREAT)&&!files.count(v)){errno=ENOENT;return -1;}if(flags&O_TRUNC)files[v].clear();int fd=nextFd++;descriptors[fd]={v,0};return fd;}
static int testClose(int fd){assert(descriptors.erase(fd)==1);return 0;}
static ssize_t testRead(int fd,void*dst,size_t n){auto&f=descriptors.at(fd);auto&b=files[f.name];n=std::min(n,b.size()-f.at);memcpy(dst,b.data()+f.at,n);f.at+=n;return (ssize_t)n;}
static ssize_t testWrite(int fd,const void*src,size_t n){if(writeFailure){errno=ENOSPC;return -1;}auto&f=descriptors.at(fd);auto&b=files[f.name];n=std::min(n,size_t(7));b.resize(f.at+n);memcpy(b.data()+f.at,src,n);f.at+=n;return (ssize_t)n;}
static int testStat(int fd,struct stat*s){memset(s,0,sizeof(*s));s->st_mode=S_IFREG|0600;s->st_size=files[descriptors.at(fd).name].size();return 0;}
static int testFsync(int fd){assert(descriptors.count(fd));return 0;}
static int testUnlink(const char*p){if(!files.erase(name(p))){errno=ENOENT;return -1;}return 0;}
static int testRename(const char*a,const char*b){std::string from=name(a),to=name(b);assert(files.count(from));files[to]=files[from];files.erase(from);return 0;}
static FILE*testFopen(const char*,const char*){return nullptr;} // Public log writes intentionally disabled in this fixture.
extern "C" int32_t sceSaveDataInitialize3(int32_t){return 0;}
extern "C" int32_t sceSysmoduleLoadModuleInternal(OrbisSysModuleInternal){return 0;}
extern "C" int32_t sceUserServiceGetInitialUser(int32_t*u){*u=42;return 0;}
extern "C" int32_t sceSaveDataMount2(const OrbisSaveDataMount2*r,OrbisSaveDataMountResult*out){
 assert(!mounted&&r->userId==42&&!strcmp(r->dirName->data,"ORBISACCOUNT1")&&r->blocks==96&&(r->mountMode==34||r->mountMode==6||r->mountMode==2));mountModes.push_back(r->mountMode);
 if(!mountSequence.empty()){int c=mountSequence.front();mountSequence.erase(mountSequence.begin());if(c)return c;}
 if(mountFailure)return mountFailure;mounted=true;mounts++;strcpy(out->mountPathName,"/savedata0");return 0;
}
extern "C" int32_t sceSaveDataUmount(OrbisSaveDataMountPoint*p){assert(mounted&&!strcmp(p->data,"/savedata0"));if(unmountFailure)return unmountFailure;mounted=false;unmounts++;return 0;}
int lc_atomic(const char*,const char*){return 0;}
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
#define open testOpen
#define close testClose
#define read testRead
#define write testWrite
#define fstat testStat
#define fsync testFsync
#define unlink testUnlink
#define rename testRename
#define fopen testFopen
#undef LC_MAX
#include "platform_session.cpp"
#undef open
#undef close
#undef read
#undef write
#undef fstat
#undef fsync
#undef unlink
#undef rename
#undef fopen
int main(){
 std::vector<unsigned char>payload;assert(transaction(0,payload)==0&&mounts==2&&unmounts==2&&!mounted);
 assert(transaction(1,payload)==0&&payload.empty());
 mountModes.clear();mountSequence={(int32_t)0x809f0008U,0};assert(transaction(0,payload)==0);assert(mountModes==std::vector<uint32_t>({34,6,34}));
 mountModes.clear();mountSequence={(int32_t)0x809f0008U,(int32_t)0x809f0007U,0};assert(transaction(0,payload)==0);assert(mountModes==std::vector<uint32_t>({34,6,2,34}));
 std::vector<unsigned char>token(1234,0x6d);assert(transaction(2,token)==0&&!mounted);
 assert(transaction(1,payload)==0&&payload==token&&!mounted);erase(payload);
 writeFailure=true;std::vector<unsigned char>next(17,0x7f);assert(transaction(2,next)==ENOSPC&&!mounted);writeFailure=false;
 assert(transaction(1,payload)==0&&payload==token);erase(payload);
 assert(transaction(2,payload)==EINVAL&&!mounted);
 mountFailure=-123;assert(transaction(1,payload)==-123&&payload.empty());mountFailure=0;
 assert(transaction(3,payload)==0&&!mounted);assert(transaction(1,payload)==0&&payload.empty());
 assert(descriptors.empty()&&mounts==unmounts);erase(token);erase(next);
 puts("PLATFORM_NATIVE_REFERENCE_PASS realAdapter=true mountRemount=true partialWrites=true writeFailurePreservesOld=true atomicReplace=true delete=true descriptorsClosed=true nativeConsole=false encryptionVerified=false");
}
