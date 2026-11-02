// Orbis uses the BSD resource number, not the SDK compatibility header's Linux 7.
// Public ABI: FreeBSD releng/9.0 sys/sys/resource.h (RLIMIT_NOFILE=8, two u64).
#include "file_budget.h"
#include <stdint.h>
#include <stdio.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
#include <time.h>
#include <atomic>
#include <sys/stat.h>
struct Limit {uint64_t soft,hard;};
static_assert(sizeof(Limit)==16,"BSD rlimit ABI");
#ifdef ORBIS_FILE_BUDGET_REFERENCE
extern "C" int test_getlimit(int,Limit*);
extern "C" int test_setlimit(int,const Limit*);
#define raw_getlimit test_getlimit
#define raw_setlimit test_setlimit
#else
extern "C" int raw_getlimit(int,Limit*) __asm__("getrlimit");
extern "C" int raw_setlimit(int,const Limit*) __asm__("setrlimit");
#endif
static constexpr uint64_t guard=0x894d697372736a21ULL;
static int logFd=-1;
static bool readLimit(Limit&l){
 struct {uint64_t before;Limit value;uint64_t after;}g={guard,{UINT64_MAX,UINT64_MAX},guard};
 int c=raw_getlimit(8,&g.value);
 if(c||g.before!=guard||g.after!=guard||!g.value.soft||g.value.soft>g.value.hard||g.value.hard>INT64_MAX)return false;
 l=g.value;return true;
}
static int admit(Limit&before,Limit&after){
 if(!readLimit(before))return EPROTO;
 after=before;uint64_t target=before.hard<1024?before.hard:1024;
 if(before.soft>=target)return 0;
 Limit next={target,before.hard};errno=0;int c=raw_setlimit(8,&next);
 if(c)return errno?errno:EIO;
 if(!readLimit(after)||after.soft!=target||after.hard!=before.hard)return EPROTO;
 return 0;
}
static void snapshot(int stage,char*out,size_t bound){
 Limit l={};bool known=readLimit(l);int openCount=0,highest=-1,unknown=0;
 int end=known?(int)(l.soft<4096?l.soft:4096):1024;
 for(int fd=0;fd<end;fd++){errno=0;if(fcntl(fd,F_GETFD,0)>=0){openCount++;highest=fd;}else if(errno!=EBADF)unknown++;}
 snprintf(out,bound,"{\"stage\":%d,\"limitKnown\":%s,\"soft\":%llu,\"hard\":%llu,\"openDescriptors\":%d,\"highestDescriptor\":%d,\"scanned\":%d,\"censusComplete\":%s,\"queryErrors\":%d}",stage,known?"true":"false",(unsigned long long)l.soft,(unsigned long long)l.hard,openCount,highest,end,known&&l.soft<=4096?"true":"false",unknown);
 if(logFd>=0){(void)write(logFd,out,strlen(out));(void)write(logFd,"\n",1);(void)fsync(logFd);}
}
extern "C" unsigned long long ps4java_gpu_nio_run_id();
extern "C" int orbiscraft_files_prepare(){
 mkdir("/data/ps4java/gpu-probe",0700);
 char path[256];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v226-%llu-file-budget.jsonl",ps4java_gpu_nio_run_id());
 logFd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);
 Limit before={},after={};int result=admit(before,after);char row[512];
 snprintf(row,sizeof(row),"{\"operation\":\"soft_file_limit\",\"code\":%d,\"beforeSoft\":%llu,\"afterSoft\":%llu,\"hard\":%llu,\"hardLimitChangeRequested\":false}",result,(unsigned long long)before.soft,(unsigned long long)after.soft,(unsigned long long)before.hard);
 if(logFd>=0){(void)write(logFd,row,strlen(row));(void)write(logFd,"\n",1);}
 snapshot(0,row,sizeof(row));return result;
}
static jstring JNICALL capture(JNIEnv*env,jclass,jint stage){char row[512];snapshot(stage,row,sizeof(row));return env->NewStringUTF(row);}
extern "C" int orbiscraft_files_register(JNIEnv*env){
 jclass c=env->FindClass("org/ps4java/launch/FileBudget");if(!c)return ENOENT;
 JNINativeMethod methods[]={{(char*)"snapshot",(char*)"(I)Ljava/lang/String;",(void*)capture}};
 int result=env->RegisterNatives(c,methods,sizeof(methods)/sizeof(methods[0]));env->DeleteLocalRef(c);return result;
}

extern "C" void orbiscraft_file_open_recovery(int primary,int fallback,int flags){
 static std::atomic<unsigned> count{0};unsigned n=count.fetch_add(1);if(n>=8)return;
 int saved=errno;char row[640];
 snprintf(row,sizeof(row),"{\"operation\":\"java_io_open_recovery\",\"primaryErrno\":%d,\"kernelBackendErrno\":%d,\"flags\":%d,\"sequence\":%u}\n",primary,fallback,flags,n+1);
 if(logFd>=0)(void)write(logFd,row,strlen(row));snapshot(8,row,sizeof(row));errno=saved;
}
