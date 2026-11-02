#include "proof.h"
#include "kernels.h"
#include <string.h>
#include <errno.h>
static struct {uint64_t before;uint64_t data[PS4JAVA_PROOF_DATA_WORDS];uint64_t after;} guarded_data;
static const uint64_t sentinel=UINT64_C(0xa71c9f4b8d3265e0);
static uint64_t rol(uint64_t x,unsigned n){return (x<<n)|(x>>(64-n));}
static uint64_t ror(uint64_t x,unsigned n){return (x>>n)|(x<<(64-n));}
__attribute__((noinline)) uint64_t ps4java_jit_reference(unsigned kernel,uint64_t x,uint64_t count,const uint64_t* data){
 for(uint64_t i=0;i<count;++i){
  if(kernel==0){x^=UINT64_C(0x9e3779b97f4a7c15);x=rol(x,13);x=x*UINT64_C(1664525)+UINT64_C(1013904223);}
  else if(kernel==1){if(x&1)x=ror(x,7)+UINT64_C(0x5bd1e995);else x=rol(x,9)^UINT64_C(0x27d4eb2d);x+=i;}
  else{x^=((volatile const uint64_t*)data)[i&4095];x=rol(x,11);x+=i;}
 }
 return x;
}
static int invoke(const Ps4JavaJitProofOps* o,Ps4JavaJitProofReport* r,void* pc,uint64_t seed,uint64_t count,uint64_t* value){
 int fault=0;int code=o->execute(pc,seed,count,guarded_data.data,value,&fault);++r->executions;if(fault)r->fault_signal=(unsigned)fault;if(!code)r->generated_code_executed=1;return code;
}
int ps4java_jit_proof_run(Ps4JavaJitProofReport* r,const Ps4JavaJitProofOps* o,void(*stage)(const char*)){
 if(!r||!o||!o->map_rw||!o->protect||!o->query||!o->unmap||!o->clock_us||!o->guard_begin||!o->execute||!o->guard_end)return EINVAL;
 memset(r,0,sizeof(*r));r->started=1;r->map_code=r->rx_code=r->query_code=r->restore_rw_code=r->unmap_code=r->guard_begin_code=r->guard_end_code=-1;
 int saved_errno=errno,guarded=0;uint64_t begun=o->clock_us();const size_t prefix=128;void* memory=0;r->benchmark_iterations=131072;r->benchmark_repetitions=8;r->code_bytes=sizeof(ps4java_proof_code);
 guarded_data.before=guarded_data.after=sentinel;for(unsigned i=0;i<PS4JAVA_PROOF_DATA_WORDS;++i)guarded_data.data[i]=((uint64_t)i*UINT64_C(0x9e3779b97f4a7c15))^UINT64_C(0x243f6a8885a308d3);
 if(stage)stage("JIT standalone RW allocation begin");memory=o->map_rw(PS4JAVA_PROOF_MAP_BYTES,&r->map_code);if(!memory||memory==(void*)(uintptr_t)UINTPTR_MAX||r->map_code){r->code=r->map_code?r->map_code:ENOMEM;goto done;}
 memset(memory,0xa7,PS4JAVA_PROOF_MAP_BYTES);memcpy((char*)memory+prefix,ps4java_proof_code,sizeof(ps4java_proof_code));
 r->rx_code=o->protect(memory,PS4JAVA_PROOF_MAP_BYTES,5);if(r->rx_code){r->code=r->rx_code;goto cleanup;}
 {struct {uint64_t before;void* begin;void* end;int32_t protection;uint32_t padding;uint64_t after;} query={sentinel,0,0,0,0x12468ace,sentinel};r->query_code=o->query(memory,&query.begin,&query.end,&query.protection);r->query_canaries=query.before==sentinel&&query.after==sentinel&&query.padding==0x12468ace;r->query_contains=r->query_canaries&&!r->query_code&&(uintptr_t)query.begin<=(uintptr_t)memory&&(uintptr_t)query.end>=(uintptr_t)memory+PS4JAVA_PROOF_MAP_BYTES;r->observed_protection=query.protection;
  if(r->query_code||!r->query_contains||(query.protection&7)!=5){r->code=r->query_code?r->query_code:EACCES;goto cleanup;}}
 if(stage)stage("JIT standalone permission checked; guarded execution begin");r->guard_begin_code=o->guard_begin((char*)memory+prefix,sizeof(ps4java_proof_code));if(r->guard_begin_code){r->code=r->guard_begin_code;goto cleanup;}guarded=1;
 {uint64_t value=0;int code=invoke(o,r,(char*)memory+prefix+PS4JAVA_PROOF_CONSTANT,0,0,&value);if(code||value!=UINT64_C(0x6a09e667f3bcc909)){r->code=code?code:EPROTO;goto cleanup;}++r->checks;}
 {const uint64_t counts[]={0,1,2,3,7,31,256,4096};const uint64_t seeds[]={0,1,UINT64_C(0xffffffffffffffff),UINT64_C(0x89abcdef01234567)};const unsigned offsets[]={PS4JAVA_PROOF_INTEGER,PS4JAVA_PROOF_BRANCH,PS4JAVA_PROOF_MEMORY};
  for(unsigned kernel=0;kernel<3;++kernel)for(unsigned s=0;s<4;++s)for(unsigned n=0;n<8;++n){uint64_t value=0,expected=ps4java_jit_reference(kernel,seeds[s],counts[n],guarded_data.data);int code=invoke(o,r,(char*)memory+prefix+offsets[kernel],seeds[s],counts[n],&value);if(code||value!=expected){r->code=code?code:EPROTO;goto cleanup;}++r->checks;}
  if(stage)stage("JIT standalone correctness passed; bounded microbenchmark begin");
  for(unsigned kernel=0;kernel<3;++kernel){
   uint64_t native_sum=0,generated_sum=0,stamp=o->clock_us();
   for(uint64_t rep=0;rep<r->benchmark_repetitions;++rep)native_sum^=ps4java_jit_reference(kernel,UINT64_C(0x89abcdef01234567)^rep,r->benchmark_iterations,guarded_data.data);r->native_us[kernel]=o->clock_us()-stamp;
   stamp=o->clock_us();for(uint64_t rep=0;rep<r->benchmark_repetitions;++rep){uint64_t value=0;int code=invoke(o,r,(char*)memory+prefix+offsets[kernel],UINT64_C(0x89abcdef01234567)^rep,r->benchmark_iterations,&value);if(code){r->code=code;goto cleanup;}generated_sum^=value;}r->generated_us[kernel]=o->clock_us()-stamp;r->native_checksums[kernel]=native_sum;r->generated_checksums[kernel]=generated_sum;
   if(native_sum!=generated_sum){r->code=EPROTO;goto cleanup;}++r->checks;
   if(o->clock_us()-begun>UINT64_C(2000000)){r->code=ETIMEDOUT;goto cleanup;}
  }
 }
cleanup:
 if(guarded){r->guard_end_code=o->guard_end();if(!r->code&&r->guard_end_code)r->code=r->guard_end_code;}
 if(memory&&memory!=(void*)(uintptr_t)UINTPTR_MAX){
  r->code_unchanged=!memcmp((char*)memory+prefix,ps4java_proof_code,sizeof(ps4java_proof_code));for(size_t i=0;i<prefix;++i)if(((unsigned char*)memory)[i]!=0xa7)r->code_unchanged=0;for(size_t i=PS4JAVA_PROOF_MAP_BYTES-128;i<PS4JAVA_PROOF_MAP_BYTES;++i)if(((unsigned char*)memory)[i]!=0xa7)r->code_unchanged=0;
  r->restore_rw_code=o->protect(memory,PS4JAVA_PROOF_MAP_BYTES,3);r->unmap_code=o->unmap(memory,PS4JAVA_PROOF_MAP_BYTES);if(!r->code&&r->restore_rw_code)r->code=r->restore_rw_code;if(!r->code&&r->unmap_code)r->code=r->unmap_code;
 }
done:
 r->data_canaries=guarded_data.before==sentinel&&guarded_data.after==sentinel;if(!r->code&&(!r->code_unchanged||!r->data_canaries))r->code=EFAULT;r->total_us=o->clock_us()-begun;if(stage)stage(r->code?"JIT standalone proof failed; runtime JIT remains disabled":"JIT standalone code proof passed; runtime JIT remains disabled");errno=saved_errno;return r->code;
}
void ps4java_jit_proof_json(FILE* f,const Ps4JavaJitProofReport* r){
 fprintf(f,",\"jitExecutionProof\":{\"code\":%d,\"started\":%s,\"mapRwCode\":%d,\"transitionRxCode\":%d,\"queryCode\":%d,\"queryCanaries\":%s,\"queryContainsCode\":%s,\"observedProtection\":%d,\"guardBeginCode\":%d,\"guardEndCode\":%d,\"restoreRwCode\":%d,\"unmapCode\":%d,\"checks\":%u,\"executions\":%u,\"faultSignal\":%u,\"codeUnchanged\":%s,\"dataCanaries\":%s,\"generatedCodeExecuted\":%s,\"hotspotJitEnabled\":false,\"javaObjectsTouched\":false,\"codeBytes\":%llu,\"benchmarkIterations\":%llu,\"benchmarkRepetitions\":%llu,\"totalMicroseconds\":%llu,\"kernels\":[",r->code,r->started?"true":"false",r->map_code,r->rx_code,r->query_code,r->query_canaries?"true":"false",r->query_contains?"true":"false",r->observed_protection,r->guard_begin_code,r->guard_end_code,r->restore_rw_code,r->unmap_code,r->checks,r->executions,r->fault_signal,r->code_unchanged?"true":"false",r->data_canaries?"true":"false",r->generated_code_executed?"true":"false",(unsigned long long)r->code_bytes,(unsigned long long)r->benchmark_iterations,(unsigned long long)r->benchmark_repetitions,(unsigned long long)r->total_us);
 const char* names[]={"integer","branch","memory"};for(unsigned i=0;i<3;++i)fprintf(f,"%s{\"name\":\"%s\",\"nativeMicroseconds\":%llu,\"generatedMicroseconds\":%llu,\"nativeChecksum\":\"%016llx\",\"generatedChecksum\":\"%016llx\"}",i?",":"",names[i],(unsigned long long)r->native_us[i],(unsigned long long)r->generated_us[i],(unsigned long long)r->native_checksums[i],(unsigned long long)r->generated_checksums[i]);fputs("]}",f);
}
