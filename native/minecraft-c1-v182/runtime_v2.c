#include "runtime.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/stat.h>
#if defined(PS4JAVA_RUNTIME_REFERENCE)
extern unsigned long long sceKernelGetProcessTime(void);
#define CONFIG_PATH "runtime.ini"
#else
#include <orbis/libkernel.h>
#define CONFIG_PATH "/data/ps4java/orbiscraft-1.82.ini"
#endif
#include <stdatomic.h>
static int developer,heap=2048,initial_heap=1024,cpu=4,width=1280,height=720,loaded,config_error;
static int overlay=0;
int ps4java_runtime_overlay(void){return overlay;}
static uint64_t boot_us;
static struct {char label[80];uint64_t us;} milestones[24];static _Atomic unsigned milestone_count;
int ps4java_runtime_load(void){
 if(loaded)return config_error;loaded=1;boot_us=sceKernelGetProcessTime();
 const char* path=CONFIG_PATH;struct stat st;
 if(stat(path,&st)){if(errno!=ENOENT)return config_error=errno;return 0;}
 if(!S_ISREG(st.st_mode)||st.st_size<0||st.st_size>4096)return config_error=EINVAL;
 FILE* f=fopen(path,"rb");if(!f)return config_error=errno;char line[160];unsigned seen=0;
 while(fgets(line,sizeof(line),f)){
  size_t n=strlen(line);while(n&&(line[n-1]=='\n'||line[n-1]=='\r'))line[--n]=0;
  if(!n||line[0]=='#')continue;char* eq=strchr(line,'=');if(!eq){config_error=EINVAL;break;}*eq++=0;unsigned bit=0;
  if(!strcmp(line,"mode")){bit=1;if(!strcmp(eq,"gameplay"))developer=0;else if(!strcmp(eq,"developer"))developer=1;else config_error=EINVAL;}
  else {char* end=0;long v=strtol(eq,&end,10);if(!*eq||*end){config_error=EINVAL;break;}
   if(!strcmp(line,"heapMiB")){bit=2;if(v==1024||v==1536||v==2048)heap=(int)v;else config_error=EINVAL;}
   else if(!strcmp(line,"processors")){bit=4;if(v>=3&&v<=6)cpu=(int)v;else config_error=EINVAL;}
   else if(!strcmp(line,"width")){bit=8;if(v==1280||v==1600||v==1920)width=(int)v;else config_error=EINVAL;}
   else if(!strcmp(line,"height")){bit=16;if(v==720||v==900||v==1080)height=(int)v;else config_error=EINVAL;}
   else if(!strcmp(line,"fpsOverlay")){bit=32;if(v>=0&&v<=2)overlay=(int)v;else config_error=EINVAL;}
   else if(!strcmp(line,"initialHeapMiB")){bit=64;if(v==128||v==512||v==768||v==1024)initial_heap=(int)v;else config_error=EINVAL;}
   else config_error=EINVAL;
  }
  if(seen&bit)config_error=EINVAL;seen|=bit;if(config_error)break;
 }
 if(ferror(f)&&!config_error)config_error=EIO;fclose(f);
 if(!((width==1280&&height==720)||(width==1600&&height==900)||(width==1920&&height==1080)))config_error=EINVAL;
 if(initial_heap>heap)config_error=EINVAL;
 return config_error;
}
int ps4java_developer_mode(void){return developer;}
int ps4java_runtime_heap_mib(void){return heap;}
int ps4java_runtime_initial_heap_mib(void){return initial_heap;}
int ps4java_runtime_cpu(void){return cpu;}
int ps4java_runtime_width(void){return width;}int ps4java_runtime_height(void){return height;}
uint64_t ps4java_runtime_mapping_audit_bytes(void){return developer?UINT64_C(134217728):UINT64_C(65536);}
void ps4java_startup_marker(const char* label){unsigned i=atomic_load_explicit(&milestone_count,memory_order_acquire);if(i>=24||!label)return;snprintf(milestones[i].label,sizeof(milestones[i].label),"%s",label);milestones[i].us=sceKernelGetProcessTime()-boot_us;atomic_store_explicit(&milestone_count,i+1,memory_order_release);}
void ps4java_runtime_json(FILE* f){
 fprintf(f,",\"runtimeMode\":{\"mode\":\"%s\",\"legacyProbesRequested\":%s,\"configCode\":%d,\"heapRequestedMiB\":%d,\"processorRequested\":%d,\"width\":%d,\"height\":%d,\"startupMarkers\":[",developer?"developer":"gameplay",developer?"true":"false",config_error,heap,cpu,width,height);
 unsigned count=atomic_load_explicit(&milestone_count,memory_order_acquire);for(unsigned i=0;i<count;i++)fprintf(f,"%s{\"stage\":\"%s\",\"elapsedUs\":%llu}",i?",":"",milestones[i].label,(unsigned long long)milestones[i].us);
 fprintf(f,"],\"initialHeapRequestedMiB\":%d,\"gameplayTimer\":false,\"4GiBHeapEnabled\":false}",initial_heap);
}
