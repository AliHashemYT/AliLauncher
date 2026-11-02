#include "performance.h"
#include "abi.h"
#include <assert.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
static int mode,rusage_calls,affinity_calls,stats_calls,name_calls;static uint64_t now;
unsigned long long ps4java_mc_now_us(void){return now;}
void ps4java_test_getaffinity(uint64_t* p){++affinity_calls;*p=mode==16?0:mode==17?1:mode==18?3:mode==19?256:63;if(mode==20)p[-1]^=1;errno=42;}
int ps4java_test_getrusage(int who,void* pointer){
 assert(who==0);++rusage_calls;unsigned char* raw=pointer;int cycle=rusage_calls-1;
 if(mode==2||mode==15){errno=mode==15?0:5;return -1;}
 if(mode==6)return 0;
 if(mode==13){memset(pointer,0,272);return 0;}
 Ps4jPerfRusage p={0};p.user.seconds=cycle?(mode==1?21:6):1;p.system.seconds=cycle?(mode==1?5:3):0;p.system.microseconds=cycle?(mode==1?500000:0):500000;
 p.maxrss=1234;p.minflt=10;p.majflt=2;p.inblock=11+3*cycle;p.oublock=22+5*cycle;p.nvcsw=33+7*cycle;p.nivcsw=44+11*cycle;
 if(mode==7)p.user.microseconds=1000000;if(mode==8)p.user.seconds=-1;if(mode==9)p.maxrss=-1;if(mode==10&&cycle)p.user.seconds=0;if(mode==12)p.user.seconds=INT64_MAX;if(mode==14&&cycle)p.inblock=0;
 if(mode==37)p.inblock=p.oublock=p.nvcsw=p.nivcsw=0;
 memcpy(pointer,&p,mode==36?16:sizeof(p));if(mode==3)raw[144]=0;if(mode==4)raw[-8]^=1;if(mode==5)raw[512]^=1;errno=99;return 0;
}
int ps4java_test_cpu_usage(Ps4jPerfProcStats* p,int32_t* n){
 ++stats_calls;assert(*n==3072);if(mode==22)return -38;if(mode==23){*n=3073;return 0;}if(mode==24){*n=-1;return 0;}
 if(mode==25)((uint32_t*)n)[1]^=1;if(mode==26)((unsigned char*)p)[3072*40]^=1;
 *n=mode==31?40:mode==32?600:mode==38?0:2;
 for(int i=0;i<*n;++i){memset(&p[i],0,sizeof(p[i]));p[i].tid=(uint32_t)(i+10);p[i].user.seconds=rusage_calls>1?6:1;p[i].user.nanoseconds=100000000;p[i].system.seconds=rusage_calls>1?1:0;p[i].system.nanoseconds=200000000;if(mode==29)p[i].user.nanoseconds=1000000000;if(mode==35&&rusage_calls>1)p[i].user.seconds=0;}
 return 0;
}
int ps4java_test_thread_name(uint32_t tid,char* p){
 ++name_calls;if(mode==33)return -1;if(mode==28){memset(p,'X',64);memcpy(p,"Java: ",6);return 0;}
 const char* name=tid==10?"Java: Render thread":"SceIdleCpu0";
 if(mode==30||mode==32)name="SceIdleCpu0";
 if(mode==31){snprintf(p,64,"Java: Worker-Main-%u",tid);return 0;}
 if(mode==39)name="Java: bad\\name";
 strcpy(p,name);if(mode==27)p[64]^=1;errno=17;return 0;
}
static void emit(void){errno=75;fputs("{\"injectedReference\":true",stdout);ps4java_native_performance_json(stdout);assert(errno==75);printf(",\"fixtureCalls\":{\"rusage\":%d,\"affinity\":%d,\"threadStats\":%d,\"threadName\":%d}}\n",rusage_calls,affinity_calls,stats_calls,name_calls);}
int main(int argc,char** argv){
 assert(argc==2);mode=atoi(argv[1]);errno=75;int cap=ps4java_performance_processor_count();assert(errno==75);assert(cap==ps4java_performance_processor_count()&&affinity_calls==1);ps4java_native_performance_enable_thread_detail(mode!=34);assert(errno==75);
 now=1000000;if(mode==41)ps4java_native_performance_sample(now);emit();now=1500000;emit();assert(rusage_calls==1);
 now=mode==11?500000:11000000;if(mode==41)ps4java_native_performance_sample(now);emit();assert(rusage_calls==2);now+=1000;emit();assert(rusage_calls==2);return 0;
}
