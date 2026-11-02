#include "performance.h"
#include "abi.h"
#include <errno.h>
#include <stdatomic.h>
#include <string.h>
#include <limits.h>
#if defined(__ORBIS__) && !defined(PS4JAVA_PERFORMANCE_TEST)
#include <pthread.h>
#include <orbis/libkernel.h>
_Static_assert(sizeof(struct Proc_Stats)==sizeof(Ps4jPerfProcStats),"SDK Proc_Stats40");
_Static_assert(offsetof(struct Proc_Stats,td_tid)==4&&offsetof(struct Proc_Stats,user_cpu_usage_time)==8&&offsetof(struct Proc_Stats,system_cpu_usage_time)==24,"SDK stats offsets");
#endif
extern unsigned long long ps4java_mc_now_us(void);
#if defined(PS4JAVA_PERFORMANCE_TEST)
extern int ps4java_test_getrusage(int,void*);
extern void ps4java_test_getaffinity(uint64_t*);
extern int ps4java_test_cpu_usage(Ps4jPerfProcStats*,int32_t*);
extern int ps4java_test_thread_name(uint32_t,char*);
#define native_rusage ps4java_test_getrusage
#else
extern int native_rusage(int,void*) __asm__("getrusage");
#endif
#define GUARD UINT64_C(0x6ad80f37e512b9c4)
#define PERIOD_US UINT64_C(10000000)
#define MAX_THREADS 3072
#define MAX_JAVA 16
static _Atomic int affinity_state,thread_detail;
static struct {uint64_t mask;int canaries,valid,cores,cap;} affinity={0,0,0,0,1};
static atomic_flag sample_lock=ATOMIC_FLAG_INIT;
typedef struct {uint32_t tid;char name[64];int64_t user_s,user_ns,system_s,system_ns;uint64_t user_ns_total,system_ns_total,delta_ns;int delta_valid;} JavaThread;
static struct {
 int attempted,code,error,guards,tail,timeval_valid,available,delta_valid,io_delta_valid;
 uint64_t samples,wall_us,previous_wall,elapsed_us,user_us,system_us,cpu_delta_us;
 Ps4jPerfRusage usage,previous;int previous_valid;
 int64_t io_in,io_out,io_voluntary,io_involuntary;
 int thread_enabled,thread_code,thread_guards,thread_count,thread_count_valid,thread_name_queries,thread_truncated,thread_count_selected,thread_previous_count;
 uint64_t thread_sample_cost_us;unsigned thread_cursor;JavaThread threads[MAX_JAVA],previous_threads[MAX_JAVA];
} state;
static struct {uint64_t before;Ps4jPerfProcStats records[MAX_THREADS];uint64_t after;unsigned char tail[64];} thread_buffer;
static unsigned count_bits(uint64_t value){unsigned count=0;for(;value;value>>=1)count+=(unsigned)(value&1);return count;}
int ps4java_performance_processor_count(void){
 int saved=errno,expected=0;
 if(atomic_compare_exchange_strong_explicit(&affinity_state,&expected,1,memory_order_acq_rel,memory_order_acquire)){
  struct {uint64_t before,mask,after;unsigned char tail[64];} box;memset(&box,0xa5,sizeof(box));box.before=box.after=GUARD;box.mask=0;
  #if defined(PS4JAVA_PERFORMANCE_TEST)
  ps4java_test_getaffinity(&box.mask);
  #elif defined(__ORBIS__)
  scePthreadGetaffinity(pthread_self(),&box.mask);
  #endif
  affinity.canaries=box.before==GUARD&&box.after==GUARD;
  for(unsigned i=0;i<sizeof(box.tail);++i)if(box.tail[i]!=0xa5)affinity.canaries=0;
  affinity.valid=affinity.canaries&&box.mask&&!(box.mask&~UINT64_C(255));
  if(affinity.valid){affinity.mask=box.mask;affinity.cores=(int)count_bits(box.mask);affinity.cap=affinity.cores<3?affinity.cores:3;}
  atomic_store_explicit(&affinity_state,2,memory_order_release);
 }
 int cap=atomic_load_explicit(&affinity_state,memory_order_acquire)==2?affinity.cap:1;errno=saved;return cap;
}
void ps4java_native_performance_enable_thread_detail(int enabled){int saved=errno;atomic_store_explicit(&thread_detail,enabled!=0,memory_order_release);errno=saved;}
static int micros(Ps4jPerfTimeval t,uint64_t* out){
 if(t.seconds<0||t.microseconds<0||t.microseconds>=1000000||(uint64_t)t.seconds>(UINT64_MAX-(uint64_t)t.microseconds)/1000000)return 0;
 *out=(uint64_t)t.seconds*1000000+(uint64_t)t.microseconds;return 1;
}
static int nanos(Ps4jPerfTimespec t,uint64_t* out){
 if(t.seconds<0||t.nanoseconds<0||t.nanoseconds>=1000000000||(uint64_t)t.seconds>(UINT64_MAX-(uint64_t)t.nanoseconds)/1000000000)return 0;
 *out=(uint64_t)t.seconds*1000000000+(uint64_t)t.nanoseconds;return 1;
}
static int counters_valid(const Ps4jPerfRusage* p){
 int64_t fields[14];memcpy(fields,(const unsigned char*)p+32,sizeof(fields));for(unsigned i=0;i<14;++i)if(fields[i]<0)return 0;return 1;
}
static int io_monotonic(const Ps4jPerfRusage* a,const Ps4jPerfRusage* b){return a->inblock>=b->inblock&&a->oublock>=b->oublock&&a->nvcsw>=b->nvcsw&&a->nivcsw>=b->nivcsw;}
static void process_sample(uint64_t now){
 struct {uint64_t before[2];_Alignas(16) unsigned char data[512];uint64_t after[2];} box;memset(&box,0xa5,sizeof(box));box.before[0]=box.before[1]=box.after[0]=box.after[1]=GUARD;memset(box.data,0,sizeof(Ps4jPerfRusage));
 Ps4jPerfRusage sentinel={0};sentinel.user.seconds=sentinel.user.microseconds=sentinel.system.seconds=sentinel.system.microseconds=-1;memcpy(box.data,&sentinel,sizeof(sentinel));
 state.delta_valid=state.io_delta_valid=state.available=state.timeval_valid=0;state.cpu_delta_us=state.elapsed_us=0;
 errno=0;state.code=native_rusage(0,box.data);state.error=state.code?errno:0;state.guards=box.before[0]==GUARD&&box.before[1]==GUARD&&box.after[0]==GUARD&&box.after[1]==GUARD;state.tail=1;
 for(unsigned i=sizeof(Ps4jPerfRusage);i<sizeof(box.data);++i)if(box.data[i]!=0xa5)state.tail=0;
 if(state.code||!state.guards||!state.tail){state.previous_valid=0;return;}
 Ps4jPerfRusage current;memcpy(&current,box.data,sizeof(current));uint64_t user,system;
 state.timeval_valid=micros(current.user,&user)&&micros(current.system,&system)&&user<=UINT64_MAX-system;
 if(!state.timeval_valid||!counters_valid(&current)){state.previous_valid=0;return;}
 state.usage=current;state.user_us=user;state.system_us=system;state.available=1;
 if(state.previous_valid&&now>state.previous_wall){
  uint64_t old_u,old_s;int ok=micros(state.previous.user,&old_u)&&micros(state.previous.system,&old_s)&&user>=old_u&&system>=old_s;
  if(ok){state.cpu_delta_us=(user-old_u)+(system-old_s);state.elapsed_us=now-state.previous_wall;state.delta_valid=1;}
  state.io_delta_valid=io_monotonic(&current,&state.previous);
  if(state.io_delta_valid){state.io_in=current.inblock-state.previous.inblock;state.io_out=current.oublock-state.previous.oublock;state.io_voluntary=current.nvcsw-state.previous.nvcsw;state.io_involuntary=current.nivcsw-state.previous.nivcsw;}
 }
 /* Keep previous counters for JSON delta fields until after this sample is printed. */
}
static int stats_call(Ps4jPerfProcStats* p,int32_t* n){
 #if defined(PS4JAVA_PERFORMANCE_TEST)
 return ps4java_test_cpu_usage(p,n);
 #elif defined(__ORBIS__)
 return sceKernelGetCpuUsage((struct Proc_Stats*)p,n);
 #else
 (void)p;(void)n;return -1;
 #endif
}
static int name_call(uint32_t tid,char* name){
 #if defined(PS4JAVA_PERFORMANCE_TEST)
 return ps4java_test_thread_name(tid,name);
 #elif defined(__ORBIS__)
 return sceKernelGetThreadName(tid,name);
 #else
 (void)tid;(void)name;return -1;
 #endif
}
static void thread_sample(uint64_t now){
 state.thread_enabled=atomic_load_explicit(&thread_detail,memory_order_acquire);state.thread_count_selected=state.thread_name_queries=state.thread_truncated=state.thread_guards=state.thread_count_valid=0;state.thread_code=-1;state.thread_count=0;state.thread_sample_cost_us=0;
 if(!state.thread_enabled){state.thread_previous_count=0;return;}
 uint64_t started=ps4java_mc_now_us();memset(&thread_buffer,0xa5,sizeof(thread_buffer));thread_buffer.before=thread_buffer.after=GUARD;
 struct {uint64_t before;int32_t count;uint32_t padding;uint64_t after;} count={GUARD,MAX_THREADS,0xa5a5a5a5,GUARD};state.thread_code=stats_call(thread_buffer.records,&count.count);
 state.thread_guards=count.before==GUARD&&count.after==GUARD&&count.padding==0xa5a5a5a5&&thread_buffer.before==GUARD&&thread_buffer.after==GUARD;
 for(unsigned i=0;i<sizeof(thread_buffer.tail);++i)if(thread_buffer.tail[i]!=0xa5)state.thread_guards=0;
 state.thread_count=count.count;
 if(state.thread_code||!state.thread_guards||count.count<0||count.count>MAX_THREADS){state.thread_previous_count=0;return;}
 state.thread_count_valid=1;
 if(!count.count){state.thread_previous_count=0;return;}
 unsigned first=state.thread_cursor%(unsigned)count.count,scanned=0;
 while(scanned<(unsigned)count.count&&state.thread_name_queries<256&&state.thread_count_selected<MAX_JAVA){
  if(ps4java_mc_now_us()-started>50000){state.thread_truncated=1;break;}
  Ps4jPerfProcStats* p=&thread_buffer.records[(first+scanned)%(unsigned)count.count];++scanned;
  struct {uint64_t before;char name[64];uint64_t after;} name;memset(&name,0xa5,sizeof(name));name.before=name.after=GUARD;++state.thread_name_queries;
  int code=name_call(p->tid,name.name);
  if(name.before!=GUARD||name.after!=GUARD){state.thread_guards=0;state.thread_count_selected=0;break;}
  char* end=memchr(name.name,0,sizeof(name.name));if(code||!end||end-name.name<6||strncmp(name.name,"Java: ",6))continue;
  if(end-name.name>31)continue;int safe=1;for(char* q=name.name;q<end;++q)if((unsigned char)*q<32||(unsigned char)*q>126||*q=='"'||*q=='\\')safe=0;
  uint64_t user,system;if(!safe||!nanos(p->user,&user)||!nanos(p->system,&system)||user>UINT64_MAX-system)continue;
  JavaThread* row=&state.threads[state.thread_count_selected++];memset(row,0,sizeof(*row));row->tid=p->tid;memcpy(row->name,name.name,(size_t)(end-name.name)+1);row->user_s=p->user.seconds;row->user_ns=p->user.nanoseconds;row->system_s=p->system.seconds;row->system_ns=p->system.nanoseconds;row->user_ns_total=user;row->system_ns_total=system;
  if(state.delta_valid)for(int i=0;i<state.thread_previous_count;++i){JavaThread* prev=&state.previous_threads[i];if(prev->tid==row->tid&&!strcmp(prev->name,row->name)&&user>=prev->user_ns_total&&system>=prev->system_ns_total){row->delta_valid=1;row->delta_ns=(user-prev->user_ns_total)+(system-prev->system_ns_total);break;}}
 }
 state.thread_cursor=(first+scanned)%(unsigned)count.count;if(scanned<(unsigned)count.count)state.thread_truncated=1;
 uint64_t finished=ps4java_mc_now_us();if(finished>=started)state.thread_sample_cost_us=finished-started;
 (void)now;
}
static void sample_unlocked(uint64_t now){
 if(state.attempted&&now>=state.wall_us&&now-state.wall_us<PERIOD_US)return;
 state.wall_us=now;state.attempted=1;++state.samples;process_sample(now);thread_sample(now);
}
static void commit_previous(void){
 if(state.available){state.previous=state.usage;state.previous_wall=state.wall_us;state.previous_valid=1;}
 if(state.thread_guards){memcpy(state.previous_threads,state.threads,sizeof(state.previous_threads));state.thread_previous_count=state.thread_count_selected;}else state.thread_previous_count=0;
}
void ps4java_native_performance_sample(uint64_t now){int saved=errno;if(!atomic_flag_test_and_set_explicit(&sample_lock,memory_order_acquire)){uint64_t before=state.samples;sample_unlocked(now);if(state.samples!=before)commit_previous();atomic_flag_clear_explicit(&sample_lock,memory_order_release);}errno=saved;}
void ps4java_native_performance_json(FILE* f){
 int saved=errno;
 if(atomic_flag_test_and_set_explicit(&sample_lock,memory_order_acquire)){fputs(",\"nativePerformance\":{\"sampleBusy\":true,\"processCpuAvailable\":false}",f);errno=saved;return;}
 uint64_t before=state.samples;sample_unlocked(ps4java_mc_now_us());int fresh=state.samples!=before;int aff_ready=atomic_load_explicit(&affinity_state,memory_order_acquire)==2;
 fprintf(f,",\"nativePerformance\":{\"sampleBusy\":false,\"sampleCount\":%llu,\"sampleMonotonicUs\":%llu,\"periodUs\":10000000,\"rusageWho\":0,\"rusageNativeBytes\":144,\"rusageBufferBytes\":512,\"rusageCode\":%d,\"rusageErrno\":%d,\"rusageCanaries\":%s,\"rusageTailUnchanged\":%s,\"rusageTimevalsValid\":%s,\"processCpuAvailable\":%s,\"processDeltaValid\":%s,\"intervalUs\":%llu,\"affinityObserved\":%s,\"affinityMask\":%llu,\"affinityCores\":%d,\"processorCap\":%d,\"cpuAffinityChanged\":false",(unsigned long long)state.samples,(unsigned long long)state.wall_us,state.code,state.error,state.guards?"true":"false",state.tail?"true":"false",state.timeval_valid?"true":"false",state.available?"true":"false",state.delta_valid?"true":"false",(unsigned long long)state.elapsed_us,aff_ready&&affinity.valid?"true":"false",(unsigned long long)(aff_ready?affinity.mask:0),aff_ready?affinity.cores:0,aff_ready?affinity.cap:1);
 if(state.available)fprintf(f,",\"processUserCpuUs\":%llu,\"processSystemCpuUs\":%llu,\"maxRssKernelRaw\":%lld,\"blockInputOperations\":%lld,\"blockOutputOperations\":%lld,\"voluntaryContextSwitches\":%lld,\"involuntaryContextSwitches\":%lld",(unsigned long long)state.user_us,(unsigned long long)state.system_us,(long long)state.usage.maxrss,(long long)state.usage.inblock,(long long)state.usage.oublock,(long long)state.usage.nvcsw,(long long)state.usage.nivcsw);
 if(state.delta_valid){double cores=100.0*(double)state.cpu_delta_us/(double)state.elapsed_us;fprintf(f,",\"processCpuDeltaUs\":%llu,\"processCpuPercentCoreEquivalent\":%.6f",(unsigned long long)state.cpu_delta_us,cores);if(aff_ready&&affinity.valid)fprintf(f,",\"processCpuPercentOfObservedAffinity\":%.6f",cores/affinity.cores);}
 fprintf(f,",\"ioDeltaValid\":%s",state.io_delta_valid?"true":"false");
 if(state.io_delta_valid)fprintf(f,",\"blockInputDelta\":%lld,\"blockOutputDelta\":%lld,\"voluntaryContextSwitchDelta\":%lld,\"involuntaryContextSwitchDelta\":%lld",(long long)state.io_in,(long long)state.io_out,(long long)state.io_voluntary,(long long)state.io_involuntary);
 fprintf(f,",\"javaNamedThreadCounters\":{\"enabled\":%s,\"scope\":\"Java_prefix_filter_only_not_pid_certified_no_system_names_or_idle_inference\",\"code\":%d,\"canaries\":%s,\"countValid\":%s,\"reportedRecords\":%d,\"nameQueries\":%d,\"truncated\":%s,\"sampleCostUs\":%llu,\"rows\":[",state.thread_enabled?"true":"false",state.thread_code,state.thread_guards?"true":"false",state.thread_count_valid?"true":"false",state.thread_count,state.thread_name_queries,state.thread_truncated?"true":"false",(unsigned long long)state.thread_sample_cost_us);
 for(int i=0;i<state.thread_count_selected;++i){JavaThread* p=&state.threads[i];if(i)fputc(',',f);fprintf(f,"{\"tid\":%u,\"name\":\"%s\",\"userSeconds\":%lld,\"userNanoseconds\":%lld,\"systemSeconds\":%lld,\"systemNanoseconds\":%lld,\"deltaValid\":%s",p->tid,p->name,(long long)p->user_s,(long long)p->user_ns,(long long)p->system_s,(long long)p->system_ns,p->delta_valid?"true":"false");if(p->delta_valid)fprintf(f,",\"cpuDeltaNs\":%llu",(unsigned long long)p->delta_ns);fputc('}',f);}
 fputs("]},\"scope\":\"Self_process_user_and_system_CPU_core_equivalents_can_exceed100_block_IO_operations_not_bytes_or_GPU_busy\"}",f);
 if(fresh)commit_previous();atomic_flag_clear_explicit(&sample_lock,memory_order_release);errno=saved;
}
