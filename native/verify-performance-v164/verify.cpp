#include <jni.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>
#include "../minecraft-interactive-v1/session_policy.h"

static int assertions, cases, failures;
#define CHECK(x) do { ++assertions; if (!(x)) { ++failures; printf("FAIL line %d: %s\n", __LINE__, #x); } } while (0)
static int step, inject, pending, described, cleared, pushes, pops, fast, getCalls, setCalls;
static int arithmeticResult, badResult, badChecks, badChecksum, badRaw, badBuffer;
static int failOpen, failWrite, failFlush, failClose, mismatchGet;
static int opens, writes, flushes, closes;
static char captured[8192], openedPath[300];
static bool tick() { ++step; if (step != inject) return false; pending=1; return true; }
static jint JNICALL push(JNIEnv*,jint n) { CHECK(n==16); ++pushes; return tick() ? -1 : 0; }
static jobject JNICALL pop(JNIEnv*,jobject x) { CHECK(x==nullptr); ++pops; tick(); return nullptr; }
static jboolean JNICALL checkException(JNIEnv*) { return pending ? JNI_TRUE : JNI_FALSE; }
static void JNICALL describeException(JNIEnv*) { ++described; CHECK(pending); }
static void JNICALL clearException(JNIEnv*) { ++cleared; pending=0; }
static jclass JNICALL findClass(JNIEnv*,const char* name) {
  CHECK(!strcmp(name,"PerformanceBenchmarkCapture") || !strcmp(name,"org/ps4java/launch/FloatBitsProbe"));
  return tick() ? nullptr : reinterpret_cast<jclass>(!strcmp(name,"PerformanceBenchmarkCapture") ? 1 : 2);
}
static jmethodID JNICALL method(JNIEnv*,jclass cls,const char* name,const char* sig) {
  int id=0;
  if (!strcmp(name,"run")) { id=cls==reinterpret_cast<jclass>(1)?1:2; CHECK(!strcmp(sig,id==1?"(Ljava/lang/String;)I":"()I")); }
  if (!strcmp(name,"lastRawBitRoundtripNs")) { id=3; CHECK(!strcmp(sig,"()J")); }
  if (!strcmp(name,"lastDirectBufferPutFloatNs")) { id=4; CHECK(!strcmp(sig,"()J")); }
  if (!strcmp(name,"lastChecksum")) { id=5; CHECK(!strcmp(sig,"()J")); }
  if (!strcmp(name,"lastChecks")) { id=6; CHECK(!strcmp(sig,"()I")); }
  CHECK(id); return tick()?nullptr:reinterpret_cast<jmethodID>(static_cast<uintptr_t>(id));
}
static jstring JNICALL newString(JNIEnv*,const char* value) {
  CHECK(!strcmp(value,"/data/ps4java/gpu-probe/v164-123-cpu-benchmarks.jsonl"));
  return tick()?nullptr:reinterpret_cast<jstring>(3);
}
static jint JNICALL callInt(JNIEnv*,jclass cls,jmethodID id,va_list args) {
  if (tick()) return 0;
  switch(reinterpret_cast<uintptr_t>(id)) {
    case 1: CHECK(cls==reinterpret_cast<jclass>(1)); CHECK(va_arg(args,jstring)==reinterpret_cast<jstring>(3)); return arithmeticResult;
    case 2: CHECK(cls==reinterpret_cast<jclass>(2)); return badResult?95:96;
    case 6: return badChecks?95:96;
  }
  CHECK(false); return 0;
}
static jlong JNICALL callLong(JNIEnv*,jclass,jmethodID id,va_list) {
  if (tick()) return 0;
  switch(reinterpret_cast<uintptr_t>(id)) {
    case 3: return badRaw?0:100+fast;
    case 4: return badBuffer?0:200+fast;
    case 5: return badChecksum?9516446150655LL:9516446150656LL;
  }
  CHECK(false); return 0;
}
extern "C" int ps4java_zero_fastbits_set_enabled(int v) { ++setCalls; fast=!!v; return fast; }
extern "C" int ps4java_zero_fastbits_get_enabled(void) { ++getCalls; return getCalls==mismatchGet?!fast:fast; }
extern "C" unsigned long long ps4java_mc_run_id(void) { return 123; }
static FILE* fakeOpen(const char* path,const char* mode) {
  ++opens; CHECK(!strcmp(mode,"ab")); snprintf(openedPath,sizeof(openedPath),"%s",path);
  return failOpen?nullptr:reinterpret_cast<FILE*>(1);
}
static int fakePrint(FILE* f,const char* format,...) {
  CHECK(f==reinterpret_cast<FILE*>(1)); ++writes;
  va_list args;va_start(args,format); size_t used=strlen(captured);int n=vsnprintf(captured+used,sizeof(captured)-used,format,args);va_end(args);
  return failWrite?-1:n;
}
static int fakeFlush(FILE* f) { CHECK(f==reinterpret_cast<FILE*>(1)); ++flushes; return failFlush?-1:0; }
static int fakeClose(FILE* f) { CHECK(f==reinterpret_cast<FILE*>(1)); ++closes; return failClose?-1:0; }
#define fopen fakeOpen
#define fprintf fakePrint
#define fflush fakeFlush
#define fclose fakeClose
#include "../performance-session-v164/benchmarks.cpp"
#undef fopen
#undef fprintf
#undef fflush
#undef fclose

static Ps4JavaSessionStats mockStats;
extern "C" void ps4java_session_stats(Ps4JavaSessionStats* value) { *value=mockStats; }
#include "../performance-session-v164/recovery.c"
static JNINativeInterface_ table;
static JNIEnv_ env;
static void reset() {
  ++cases;state=State{};step=inject=pending=described=cleared=pushes=pops=fast=getCalls=setCalls=0;
  arithmeticResult=7;badResult=badChecks=badChecksum=badRaw=badBuffer=0;
  failOpen=failWrite=failFlush=failClose=mismatchGet=0;
  opens=writes=flushes=closes=0;captured[0]=openedPath[0]=0;
}
static int run() { return ps4java_performance_benchmarks(&env,nullptr); }
int main() {
  table.PushLocalFrame=push;table.PopLocalFrame=pop;table.ExceptionCheck=checkException;
  table.ExceptionDescribe=describeException;table.ExceptionClear=clearException;
  table.FindClass=findClass;table.GetStaticMethodID=method;table.NewStringUTF=newString;
  table.CallStaticIntMethodV=callInt;table.CallStaticLongMethodV=callLong;env.functions=&table;
  reset(); CHECK(ps4java_performance_benchmarks(nullptr,nullptr)==EINVAL);CHECK(!state.started);CHECK(!fast);
  reset(); CHECK(run()==0);CHECK(fast==1);CHECK(pushes==1&&pops==1);CHECK(step==22);CHECK(!pending);
  CHECK(opens==1&&writes==2&&flushes==1&&closes==1);CHECK(strstr(captured,"\"fastLeaf\":false"));CHECK(strstr(captured,"\"fastLeaf\":true"));
  CHECK(!strcmp(openedPath,"/data/ps4java/gpu-probe/v164-123-cpu-benchmarks.jsonl"));
  int total=step;CHECK(run()==EINVAL);CHECK(step==total);
  reset();arithmeticResult=-1;CHECK(run()==0);CHECK(fast);CHECK(state.arithmetic==-1);
  for (int n=1;n<=22;++n) {
    reset();inject=n;int code=run();CHECK(code==(n==1?ENOMEM:EPROTO));CHECK(!fast);CHECK(!pending);
    CHECK(described==1&&cleared==1);CHECK(pushes==1);CHECK(pops==(n==1?0:1));
  }
  for (int n=0;n<6;++n) {
    reset();if(n==0)arithmeticResult=6;if(n==1)badResult=1;if(n==2)badChecks=1;if(n==3)badChecksum=1;if(n==4)badRaw=1;if(n==5)badBuffer=1;
    CHECK(run()==EPROTO);CHECK(!fast);CHECK(pushes==1&&pops==1);CHECK(!pending);
  }
  for (int n=0;n<4;++n) {
    reset();if(n==0)failOpen=1;if(n==1)failWrite=1;if(n==2)failFlush=1;if(n==3)failClose=1;
    CHECK(run()==EIO);CHECK(!fast);CHECK(pops==1);CHECK(n==0?closes==0:closes==1);
  }
  for(int n=1;n<=3;++n) { reset();mismatchGet=n;CHECK(run()==EPROTO);CHECK(!fast);CHECK(pops==1); }
  // Exact and neighboring recovery thresholds, unset timestamps, clock regression,
  // and cleared-world behavior all use the production recovery implementation.
  struct Recovery { int seen;uint64_t title,world,now;int result; } r[]={
    {0,0,0,UINT64_MAX,0},{0,1,0,360000000,0},{0,1,0,360000001,1},{0,1,0,360000002,1},
    {0,100,0,99,0},{1,1,0,UINT64_MAX,0},{1,1,1,90000000,0},{1,1,1,90000001,2},
    {1,1,1,90000002,2},{1,1,100,99,0},{1,1,1,360000001,2},{0,0,1,90000001,0},
    {1,UINT64_MAX,UINT64_MAX,0,0},{0,UINT64_MAX,0,0,0}
  };
  for(const auto& sample:r) {++cases;mockStats={};mockStats.world_seen=sample.seen;mockStats.title_us=sample.title;mockStats.world_us=sample.world;CHECK(ps4java_world_diagnostic_recovery(sample.now)==sample.result);}
  printf("VERIFY_PERFORMANCE_V164 cases=%d assertions=%d failures=%d\n",cases,assertions,failures);
  return failures?1:0;
}
