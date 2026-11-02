/* Injected PC endpoints: no firmware, GPU, module loading or recovery. */
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include "module_shape.h"
static unsigned checks,cases,steps,submits,flushes,dlsyms,infos,mappings;
#define CHECK(x) do {++checks;assert(x);} while(0)
enum Mode {
 BASE,LIST_ERROR,COUNT_UNSET,COUNT_ZERO,COUNT_LARGE,LIST_BEFORE,LIST_AFTER,
 COUNT_BEFORE,COUNT_AFTER,BAD_HANDLE,DUPLICATE_HANDLE,
 INFO_ERROR,INFO_BEFORE,INFO_AFTER,INFO_SIZE,INFO_UNTERMINATED,INFO_EMPTY,
 SEG_ZERO_COUNT,SEG_LARGE_COUNT,SEG_LOW,SEG_ZERO_BYTES,SEG_OVERFLOW,
 UNNAMED_MODULE,FLUSH_ERROR,FLUSH_NULL,SUBMIT_ERROR,SUBMIT_NULL,
 FLUSH_OUTSIDE,SUBMIT_OUTSIDE,SPLIT_MODULES,AMBIGUOUS_PAIR,
 MAP_FLUSH_ERROR,MAP_SUBMIT_ERROR,MAP_NOT_EXEC,MAP_BEGIN_AFTER,
 MAP_END_EQUAL,MAP_END_BEFORE,MAP_GUARD_BEFORE,MAP_GUARD_AFTER,MAP_PAD,
 SIZE_ZERO,HANDLE_ZERO,FOUR_SEGMENTS,LATE_NAME_NUL,FIRST_INFO_ERROR,
 FIRST_PARTIAL_PAIR,EXCLUSIVE_END,
 MODE_COUNT
};
static enum Mode mode;
static int32_t returned;
static uint32_t expected_count;
static void **expected_dcb,**expected_ccb;
static uint32_t *expected_sizes,*expected_ccb_sizes;
static const char* expected_log;
static unsigned logged;
static void corrupt(void* p){const uint64_t zero=0;memcpy(p,&zero,sizeof(zero));}
void ps4java_gpu_trace(const char *name,int stage,int code){
 if(stage==0){
  static const char* allowed[]={"before-gnm-module-list","after-gnm-module-list",
   "gnm-module-list-canaries","gnm-module-list-count","gnm-module-candidate",
   "gnm-module-info","gnm-module-info-validation","resolve-sceGnmFlushGarlic",
   "resolve-sceGnmSubmitCommandBuffers","gnm-module-entry-containment",
   "validate-sceGnmFlushGarlic-address","validate-sceGnmSubmitCommandBuffers-address",
   "gnm-module-pair-found","gnm-module-pair-ambiguous"};
  unsigned found=0;for(unsigned i=0;i<sizeof(allowed)/sizeof(*allowed);++i)found|=!strcmp(name,allowed[i]);
  CHECK(found);
  if(!strcmp(name,"gnm-module-list-count"))CHECK(code>0 && code<=256);
  if(!strcmp(name,"gnm-module-pair-ambiguous"))CHECK(code==EEXIST);
  return;
 }
 const char* expected[]={"before-sceGnmFlushGarlic","after-sceGnmFlushGarlic",
  "before-sceGnmSubmitCommandBuffers","after-sceGnmSubmitCommandBuffers"};
 CHECK(stage==5 && steps<4 && !strcmp(name,expected[steps]));
 CHECK(code==(steps==3?returned:0));++steps;
}
void __real_sceGnmFlushGarlic(void){CHECK(steps==1);++flushes;}
int32_t __real_sceGnmSubmitCommandBuffers(uint32_t count,void* dcb[],uint32_t* sizes,void* ccb[],uint32_t* ccb_sizes){
 CHECK(steps==3 && count==expected_count && dcb==expected_dcb && sizes==expected_sizes && ccb==expected_ccb && ccb_sizes==expected_ccb_sizes);
 ++submits;return returned;
}
void ps4java_gpu_driver_log(int level,const char* tag,const char* format,va_list args){
 char text[256];CHECK(level==2 && !strcmp(tag,"test"));
 int n=vsnprintf(text,sizeof(text),format,args);CHECK(n>=0 && (unsigned)n<sizeof(text) && !strcmp(text,expected_log));++logged;
}
void mesa_log_v(int level,const char* tag,const char* format,va_list args){
 char text[256];CHECK(level==2 && !strcmp(tag,"test"));
 int n=vsnprintf(text,sizeof(text),format,args);CHECK(n>=0 && (unsigned)n<sizeof(text) && !strcmp(text,expected_log));++logged;
}
int32_t sceKernelGetModuleList(uint32_t* handles,size_t capacity,size_t* count){
 CHECK(handles && count && capacity==256 && *count==SIZE_MAX);
 for(size_t i=0;i<capacity;++i)CHECK(handles[i]==0);
 if(mode==LIST_ERROR)return -5;
 handles[0]=1;handles[1]=mode==HANDLE_ZERO?0:28;*count=2;
 if(mode==COUNT_UNSET)*count=SIZE_MAX;
 if(mode==COUNT_ZERO)*count=0;
 if(mode==COUNT_LARGE)*count=257;
 if(mode==LIST_BEFORE)corrupt((char*)handles-8);
 if(mode==LIST_AFTER)corrupt(handles+256);
 if(mode==COUNT_BEFORE)corrupt((char*)count-8);
 if(mode==COUNT_AFTER)corrupt(count+1);
 if(mode==BAD_HANDLE)handles[1]=UINT32_MAX;
 if(mode==DUPLICATE_HANDLE)handles[1]=1;
 if(mode==SPLIT_MODULES || mode==AMBIGUOUS_PAIR || mode==FIRST_INFO_ERROR || mode==FIRST_PARTIAL_PAIR){handles[1]=27;handles[2]=28;*count=3;}
 return 0;
}
static void real_segments(GpuModuleInfo* info){
 info->segmentCount=2;
 info->segments[0]=(GpuModuleSegment){(uint64_t)(uintptr_t)&__real_sceGnmFlushGarlic,1,5};
 info->segments[1]=(GpuModuleSegment){(uint64_t)(uintptr_t)&__real_sceGnmSubmitCommandBuffers,1,5};
}
int32_t raw_gpu_module_info(uint32_t handle,GpuModuleInfo* info){
 CHECK((handle==1 || handle==27 || handle==28 || (mode==HANDLE_ZERO && !handle)) && info && info->size==sizeof(*info));
 CHECK(info->segmentCount==0 && info->name[0]==0);++infos;
 if(handle==27 && mode==FIRST_INFO_ERROR)return -17;
 if(handle!=1 && mode==INFO_ERROR)return -18;
 info->size=sizeof(*info);strcpy(info->name,handle==1?"libSceOtherDriver":"libSceGnmDriver");real_segments(info);
 if(handle==1)return 0;
 if(mode==INFO_BEFORE)corrupt((char*)info-8);
 if(mode==INFO_AFTER)corrupt((char*)info+sizeof(*info));
 if(mode==INFO_SIZE)info->size=sizeof(*info)-8;
 if(mode==INFO_UNTERMINATED)memset(info->name,'X',sizeof(info->name));
 if(mode==INFO_EMPTY)info->name[0]=0;
 if(mode==SEG_ZERO_COUNT)info->segmentCount=0;
 if(mode==SEG_LARGE_COUNT)info->segmentCount=5;
 if(mode==SEG_LOW)info->segments[0].start=16383;
 if(mode==SEG_ZERO_BYTES)info->segments[0].bytes=0;
 if(mode==SEG_OVERFLOW){info->segments[0].start=UINT64_MAX;info->segments[0].bytes=2;}
 if(mode==UNNAMED_MODULE)strcpy(info->name,"libSceOtherDriver");
 if(mode==FLUSH_OUTSIDE)info->segments[0].start+=2;
 if(mode==SUBMIT_OUTSIDE)info->segments[1].start+=2;
 if(mode==EXCLUSIVE_END){info->segments[0].start-=1;info->segments[0].bytes=1;}
 if(mode==SIZE_ZERO)info->size=0;
 if(mode==FOUR_SEGMENTS){info->segmentCount=4;info->segments[2]=(GpuModuleSegment){0x8000,1,1};info->segments[3]=(GpuModuleSegment){0x9000,1,1};}
 if(mode==LATE_NAME_NUL){memset(info->name,'X',sizeof(info->name));memcpy(info->name+sizeof(info->name)-10,"GnmDriver",9);info->name[sizeof(info->name)-1]=0;}
 return 0;
}
int32_t sceKernelDlsym(int32_t handle,const char* name,void** result){
 CHECK((handle==27 || handle==28 || (mode==HANDLE_ZERO && !handle)) && result && !*result);++dlsyms;
 int flush=!strcmp(name,"sceGnmFlushGarlic");CHECK(flush || !strcmp(name,"sceGnmSubmitCommandBuffers"));
 if(mode==SPLIT_MODULES && ((handle==27 && !flush) || (handle==28 && flush)))return -9;
 if(mode==FIRST_PARTIAL_PAIR && handle==27 && !flush)return -9;
 if(mode==(flush?FLUSH_ERROR:SUBMIT_ERROR))return -9;
 if(mode==(flush?FLUSH_NULL:SUBMIT_NULL))return 0;
 *result=flush?(void*)&__real_sceGnmFlushGarlic:(void*)&__real_sceGnmSubmitCommandBuffers;
 return 0;
}
int32_t sceKernelQueryMemoryProtection(void* entry,void** begin,void** end,int32_t* protection){
 CHECK(entry && begin && end && protection && !*begin && !*end && !*protection);++mappings;
 int flush=entry==(void*)&__real_sceGnmFlushGarlic;
 CHECK(flush || entry==(void*)&__real_sceGnmSubmitCommandBuffers);
 if(mode==(flush?MAP_FLUSH_ERROR:MAP_SUBMIT_ERROR))return -11;
 *begin=entry;*end=(char*)entry+1;*protection=mode==MAP_NOT_EXEC?3:5;
 if(mode==MAP_BEGIN_AFTER)*begin=(char*)entry+1;
 if(mode==MAP_END_EQUAL)*end=entry;
 if(mode==MAP_END_BEFORE)*end=(char*)entry-1;
 if(mode==MAP_GUARD_BEFORE)corrupt((char*)begin-8);
 if(mode==MAP_GUARD_AFTER)corrupt((char*)begin+24);
 if(mode==MAP_PAD){uint32_t zero=0;memcpy(protection+1,&zero,sizeof(zero));}
 return 0;
}
extern int ps4java_gpu_submission_resolve(void);
extern void __wrap_mesa_log(int,const char*,const char*,...);
extern void __wrap_sceGnmFlushGarlic(void);
extern int32_t __wrap_sceGnmSubmitCommandBuffers(uint32_t,void*[],uint32_t*,void*[],uint32_t*);
static int resolves(enum Mode next){mode=next;dlsyms=infos=mappings=0;++cases;int result=ps4java_gpu_submission_resolve();CHECK(flushes==0 && submits==0);return result;}
int main(void){
 CHECK(sizeof(GpuModuleInfo)==352 && offsetof(GpuModuleInfo,segmentCount)==328);
 for(enum Mode negative=LIST_ERROR;negative<=MAP_PAD;negative=(enum Mode)(negative+1)){
  int result=resolves(negative);CHECK(result!=0);
  if(negative==UNNAMED_MODULE || (negative>=INFO_SIZE && negative<=SEG_OVERFLOW))CHECK(dlsyms==0);
  if(negative==LIST_ERROR)CHECK(result==-5 && infos==0);
  if(negative==COUNT_UNSET || negative==COUNT_ZERO || negative==COUNT_LARGE)CHECK(result==EOVERFLOW && infos==0);
  if(negative==BAD_HANDLE || negative==DUPLICATE_HANDLE)CHECK(result==EPROTO && infos==0);
  if((negative>=LIST_BEFORE && negative<=COUNT_AFTER) || negative==INFO_BEFORE || negative==INFO_AFTER)CHECK(result==EFAULT);
  if(negative>=MAP_FLUSH_ERROR && negative<=MAP_PAD)CHECK(result==ENOENT);
  if(negative==AMBIGUOUS_PAIR)CHECK(result==EEXIST && dlsyms==4 && mappings==4);
 }
 CHECK(resolves(EXCLUSIVE_END)!=0 && mappings==0);
 enum Mode good[]={BASE,SIZE_ZERO,HANDLE_ZERO,FOUR_SEGMENTS,LATE_NAME_NUL,FIRST_INFO_ERROR,FIRST_PARTIAL_PAIR};
 for(unsigned i=0;i<sizeof(good)/sizeof(*good);++i){CHECK(resolves(good[i])==0 && mappings==2);CHECK(dlsyms==(good[i]==FIRST_PARTIAL_PAIR?4:2));}
 static void* draw[3]={(void*)0x10000,(void*)0x20000,(void*)0x30000};
 static void* compute[3]={(void*)0x40000,(void*)0x50000,(void*)0x60000};
 static uint32_t sizes[3]={8,16,24},ccb_sizes[3]={4,12,20};
 int32_t results[]={0,-1,INT32_MIN,INT32_MAX};
 for(unsigned i=0;i<sizeof(results)/sizeof(*results);++i){
  ++cases;steps=0;returned=results[i];expected_count=i;expected_dcb=i?draw:NULL;expected_sizes=i?sizes:NULL;
  expected_ccb=i?compute:NULL;expected_ccb_sizes=i?ccb_sizes:NULL;
  __wrap_sceGnmFlushGarlic();CHECK(__wrap_sceGnmSubmitCommandBuffers(expected_count,expected_dcb,expected_sizes,expected_ccb,expected_ccb_sizes)==returned && steps==4);
 }
 ++cases;expected_log="value=123";__wrap_mesa_log(2,"test","value=%d",123);CHECK(logged==2);
 ++cases;expected_log="value=-47 text=abcdef ratio=1.25 big=9223372036854775807";
 __wrap_mesa_log(2,"test","value=%d text=%s ratio=%.2f big=%lld",-47,"abcdef",1.25,9223372036854775807LL);CHECK(logged==4);
 CHECK(submits==4 && flushes==4);
 printf("{\"cases\":%u,\"checks\":%u}\n",cases,checks);return 0;
}
