#include "handoff.h"
#include "shared_capability.h"
#include "store.h"
#include <orbis/SystemService.h>
#include <orbis/libkernel.h>
#include <sys/mman.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <vector>
#include <time.h>
#include <atomic>
#include <mutex>

// Volatile kernel shared memory, never an account token file or command-line token.
// Orbis cross-image namespace survival must still be physically verified.
static std::mutex accountMutex;
static std::vector<unsigned char> envelope;
static std::string prepared;
static std::atomic<bool> verified(false);
static std::atomic<long long> expiresEpochMs(0);
static const char* pending="/data/ps4java/launcher/v1/handoff-pending-ref.ini";
static void trace(const char*stage,int code,size_t bytes=0){
 static long long id=(long long)time(nullptr);
 char path[160];snprintf(path,sizeof(path),"/data/ps4java/launcher/v1/handoff-2.02-%lld-%d.jsonl",id,(int)getpid());
 FILE*f=fopen(path,"ab");if(f){fprintf(f,"{\"stage\":\"%s\",\"code\":%d,\"bytes\":%zu}\n",stage,code,bytes);fclose(f);}
}
static int sharedOpen(const char*name,bool create){int fd=shm_open(name,O_RDWR|(create?(O_CREAT|O_EXCL):0),0600);return fd<0?-errno:fd;}
static int sharedResize(int fd,size_t bytes){return sceKernelFtruncate(fd,(off_t)bytes);}
static int sharedValidate(int fd,size_t bytes){struct stat st={};if(fstat(fd,&st))return errno;if(st.st_uid!=geteuid()||(st.st_mode&0777)!=0600||!S_ISREG(st.st_mode)||st.st_size!=(off_t)bytes)return EACCES;return 0;}
static int sharedMap(int fd,size_t bytes,void**p){return sceKernelMmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0,p);}
static int sharedUnmap(void*p,size_t bytes){return sceKernelMunmap(p,bytes);}
static int sharedClose(int fd){return close(fd)?errno:0;}
static int sharedUnlink(const char*name){return shm_unlink(name)?errno:0;}
static int sharedRandom(unsigned char*p,size_t bytes){int fd=open("/dev/urandom",O_RDONLY);if(fd<0)return errno;size_t done=0;int code=0;while(done<bytes){ssize_t n=read(fd,p+done,bytes-done);if(n<0&&errno==EINTR)continue;if(n<=0){code=n<0?errno:EIO;break;}done+=(size_t)n;}int c=close(fd);return code?code:c?errno:0;}
static int64_t sharedNow(){return (int64_t)time(nullptr);}
static const AccountSharedOps ops={sharedOpen,sharedResize,sharedValidate,sharedMap,sharedUnmap,sharedClose,sharedUnlink,sharedRandom,sharedNow};
static void wipe(std::vector<unsigned char>&v){account_shared::erase(v.data(),v.size());v.clear();}
static void cleanupPending(const std::string&receiving){
 int fd=open(pending,O_RDONLY|O_NOFOLLOW);if(fd<0)return;struct stat st={};char name[96]={};
 bool safe=!fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_size>0&&st.st_size<95;
 ssize_t n=safe?read(fd,name,sizeof(name)-1):-1;close(fd);if(n<1)return;name[n]=0;name[strcspn(name,"\r\n")]=0;
 std::string value=name;if(account_shared::validName(value)&&value!=receiving){int code=account_shared::discard(ops,value);trace("stale_shared_capability_discarded",code);unlink(pending);}
}
static void clearUnlocked(){if(!prepared.empty()){account_shared::discard(ops,prepared);prepared.clear();unlink(pending);}wipe(envelope);verified=false;expiresEpochMs=0;}
extern "C" void orbiscraft_handoff_clear(){std::lock_guard<std::mutex> lock(accountMutex);clearUnlocked();}
extern "C" int orbiscraft_account_verified(){return verified?1:0;}
extern "C" int orbiscraft_account_current(){return verified.load()&&expiresEpochMs.load()>(long long)time(nullptr)*1000?1:0;}
static int prepareUnlocked(){
 if(!prepared.empty())return 0;if(envelope.empty())return ENOENT;
 cleanupPending("");int code=account_shared::prepare(ops,envelope,prepared);
 if(!code){code=lc_atomic(pending,(prepared+"\n").c_str());if(code){account_shared::discard(ops,prepared);prepared.clear();}}
 trace("shared_capability_prepare",code,envelope.size());return code;
}
extern "C" int orbiscraft_handoff_prepare(){std::lock_guard<std::mutex> lock(accountMutex);return prepareUnlocked();}
extern "C" int orbiscraft_handoff_init(int argc,const char*const*argv){
 std::lock_guard<std::mutex> lock(accountMutex);
 if(argc<0||argc>64||(argc&&!argv))return EINVAL;
 const char*prefix="--orbiscraft-account-shm=";std::string name;
 for(int n=0;n<argc;n++)if(argv[n]&&!strncmp(argv[n],prefix,strlen(prefix))){if(!name.empty())return EINVAL;name=argv[n]+strlen(prefix);}
 cleanupPending(name);
 if(name.empty()){trace("no_shared_capability_argument",0);return 0;}
 int code=account_shared::receive(ops,name,envelope);unlink(pending);trace("shared_capability_receive",code,envelope.size());return code;
}
static jbyteArray JNICALL consume(JNIEnv*env,jclass){
 std::lock_guard<std::mutex> lock(accountMutex);
 if(envelope.empty())return nullptr;
 jbyteArray result=env->NewByteArray((jsize)envelope.size());if(result)env->SetByteArrayRegion(result,0,(jsize)envelope.size(),(const jbyte*)envelope.data());
 // Retain only in this process's native memory for the normal game-to-launcher return.
 return result;
}
static void JNICALL publish(JNIEnv*env,jclass,jbyteArray value){
 std::lock_guard<std::mutex> lock(accountMutex);
 if(!prepared.empty()){account_shared::discard(ops,prepared);prepared.clear();unlink(pending);}
 jsize size=value?env->GetArrayLength(value):0;if(size<1||size>4096){env->ThrowNew(env->FindClass("java/io/IOException"),"Account handoff bounds");return;}
 wipe(envelope);envelope.resize((size_t)size);env->GetByteArrayRegion(value,0,size,(jbyte*)envelope.data());if(env->ExceptionCheck())wipe(envelope);
}
static void JNICALL markVerified(JNIEnv*,jclass,jlong expiry){verified=true;expiresEpochMs=expiry;}
static void JNICALL clear(JNIEnv*,jclass){orbiscraft_handoff_clear();}
extern "C" int orbiscraft_handoff_register(JNIEnv*env){
 jclass type=env->FindClass("org/ps4java/auth/LauncherAccount");if(!type)return ENOENT;
 JNINativeMethod methods[]={{(char*)"consume",(char*)"()[B",(void*)consume},{(char*)"publish",(char*)"([B)V",(void*)publish},{(char*)"clear",(char*)"()V",(void*)clear},{(char*)"markVerified",(char*)"(J)V",(void*)markVerified}};
 int code=env->RegisterNatives(type,methods,sizeof(methods)/sizeof(methods[0]));env->DeleteLocalRef(type);return code;
}
extern "C" int orbiscraft_handoff_exec(){
 std::lock_guard<std::mutex> lock(accountMutex);
 if(envelope.empty())return sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);
 int code=prepareUnlocked();if(code)return code;
 std::string argument="--orbiscraft-account-shm="+prepared;const char*arguments[]={"/app0/eboot.bin",argument.c_str(),nullptr};
 trace("loadexec_with_shared_capability",0);code=sceSystemServiceLoadExec("/app0/eboot.bin",arguments);if(!code)code=EIO;
 trace("loadexec_returned",code);account_shared::discard(ops,prepared);prepared.clear();unlink(pending);return code;
}
