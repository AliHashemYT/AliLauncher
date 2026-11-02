/* AliLauncher — created and maintained by AliHashemYT.
 * Minimal pre-JVM evidence. Only this isolated port-check directory is used.
 * No account, instance, game or save files are read or modified.
 */
#include <fcntl.h>
#include <orbis/libkernel.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static int ali25_early_fd=-1;
static uint64_t ali25_early_began;
static void ali25_early_event(const char* stage,int value){
    if(ali25_early_fd<0)return;
    char line[320];int n=snprintf(line,sizeof(line),"{\"elapsedUs\":%llu,\"stage\":\"%s\",\"value\":%d}\n",
        (unsigned long long)(sceKernelGetProcessTime()-ali25_early_began),stage,value);
    if(n>0&&(size_t)n<sizeof(line)){write(ali25_early_fd,line,(size_t)n);fsync(ali25_early_fd);}
}
static void ali25_early_open(uint64_t run){
    ali25_early_began=sceKernelGetProcessTime();
    mkdir("/data/ps4java",0700);mkdir("/data/ps4java/port263",0700);
    char path[256];snprintf(path,sizeof(path),"/data/ps4java/port263/j25-%llu-native-startup.jsonl",(unsigned long long)run);
    ali25_early_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_APPEND,0600);
    if(ali25_early_fd<0)return;
    char header[320];int n=snprintf(header,sizeof(header),"{\"buildId\":\"%s\",\"runId\":\"%llu\",\"appVersion\":\"0.14\",\"nativeBeforeJvm\":true}\n",ALI25_BUILD_ID,(unsigned long long)run);
    if(n>0&&(size_t)n<sizeof(header)){write(ali25_early_fd,header,(size_t)n);fsync(ali25_early_fd);}
    ali25_early_event("native-main-enter",0);
}
static void ali25_early_selected(const char* stage,int value){
    if(!strcmp(stage,"main-entered")||!strcmp(stage,"worker-create")||!strcmp(stage,"worker-entered")||
       !strncmp(stage,"hash-",5)||!strcmp(stage,"register-java25-JNI")||!strcmp(stage,"configure-java25")||
       !strncmp(stage,"JNI-CreateJavaVM-",17)||!strcmp(stage,"java25-probe-return")||
       !strncmp(stage,"java25-LWJGL-",13)||!strncmp(stage,"DestroyJavaVM-",14)||
       !strcmp(stage,"worker-join")||!strcmp(stage,"shell-exit-request")||!strcmp(stage,"bounded-runtime-test-timeout"))
        ali25_early_event(stage,value);
}
