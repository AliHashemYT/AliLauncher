#include <errno.h>
#include <fcntl.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
extern "C" int __wrap_open(const char*,int,...);
static int legacyCode=0,kernelCode=0,kernelCalls=0,reports=0,passedMode=0,passedFlags=0;
extern "C" int test_legacy_open(const char*p,int flags,int mode){passedMode=mode;passedFlags=flags;if(legacyCode){errno=legacyCode;return -1;}return 123;}
extern "C" int ps4jvm_fs_open(const char*p,int flags,int mode,int*fd){assert(p[0]=='/');kernelCalls++;assert(flags==passedFlags&&mode==passedMode);*fd=kernelCode?-1:789;return kernelCode;}
extern "C" void orbiscraft_file_open_recovery(int a,int b,int flags){assert(a==EMFILE&&b==kernelCode&&flags==passedFlags);reports++;errno=EIO;}
int main(){
 assert(__wrap_open("/read",O_RDONLY)==123&&passedMode==0&&kernelCalls==0);
 assert(__wrap_open("/write",O_CREAT|O_EXCL|O_WRONLY,0600)==123&&passedMode==0600&&kernelCalls==0);
 legacyCode=ENOENT;assert(__wrap_open("/missing",O_RDONLY)==-1&&errno==ENOENT&&kernelCalls==0);
 legacyCode=EMFILE;assert(__wrap_open("relative",O_RDONLY)==-1&&kernelCalls==0);
 assert(__wrap_open("/read",O_RDONLY)==789&&kernelCalls==1&&reports==1&&errno==EMFILE);
 assert(__wrap_open("/create",O_CREAT|O_EXCL|O_WRONLY,0640)==789&&passedMode==0640);
 kernelCode=EMFILE;assert(__wrap_open("/real-limit",O_RDONLY)==-1&&errno==EMFILE);
 kernelCode=EACCES;assert(__wrap_open("/denied",O_RDONLY)==-1&&errno==EACCES);
 kernelCode=EEXIST;assert(__wrap_open("/exclusive",O_CREAT|O_EXCL|O_WRONLY,0600)==-1&&errno==EEXIST);
 puts("OPEN_RECOVERY_PASS normalUntouched=true missingUnchanged=true absoluteOnly=true flagsModePreserved=true realKernelErrorsPreserved=true errnoSurvivesLogging=true physicalPS4=false");
}

extern "C" unsigned long long ps4java_mc_now_us(){return 0;}
extern "C" int __real_close(int){return 0;}
#include <unistd.h>
extern "C" ssize_t __real_read(int,void*,size_t){return 0;}
extern "C" ssize_t __real_write(int,const void*,size_t n){return n;}
extern "C" ssize_t __real_pread(int,void*,size_t,off_t){return 0;}
extern "C" ssize_t __real_pwrite(int,const void*,size_t n,off_t){return n;}
