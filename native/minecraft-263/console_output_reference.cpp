// PC fixture: execute production capture with an injected original IO helper.
#include <sys/types.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
extern "C" void ali25_console_configure(int);
extern "C" ssize_t __wrap_handleWrite(int,const void*,int);
namespace {int calls;const void* expectedData;int expectedFd,expectedCount;}
static void check(bool ok){if(!ok){fprintf(stderr,"CONSOLE_CAPTURE_FAILED calls=%d\n",calls);exit(2);}}
extern "C" ssize_t __real_handleWrite(int fd,const void* data,int count){
    check(errno==EAGAIN&&fd==expectedFd&&data==expectedData&&count==expectedCount);++calls;errno=ENOSPC;return -7;
}
static void invoke(int fd,const void* data,int count){
    expectedFd=fd;expectedData=data;expectedCount=count;errno=EAGAIN;
    check(__wrap_handleWrite(fd,data,count)==-7&&errno==ENOSPC);
}
int main(int argc,char** argv){
    check(argc==2);int fd=open(argv[1],O_CREAT|O_WRONLY|O_TRUNC|O_BINARY,0600);check(fd>2);ali25_console_configure(fd);
    invoke(1,"out\n",4);invoke(2,"UnsatisfiedLinkError: actual byte capture\n",40);
    invoke(7,"secret-other-file",17);invoke(2,nullptr,1);invoke(2,"",0);invoke(2,"",-1);
    char block[4096];memset(block,'X',sizeof(block));for(int i=0;i<300;++i)invoke(2,block,sizeof(block));
    check(calls==306&&lseek(fd,0,SEEK_CUR)==1024*1024);close(fd);
    fd=open(argv[1],O_RDONLY|O_BINARY);check(fd>=0);char first[44];check(read(fd,first,sizeof(first))==sizeof(first));close(fd);
    check(!memcmp(first,"out\nUnsatisfiedLinkError: actual byte capture\n",44));
    puts("CONSOLE_CAPTURE_REFERENCE_OK quota=1048576 original_calls=306 errno_and_results_preserved");
}
