#include "proof.h"
#include "../openjdk/orbis_zero_sigjmp.h"
#include "../openjdk/orbis_zero_signals.h"
#include "../openjdk/orbis_signal_context.h"
#include <errno.h>
#include <string.h>
#include <signal.h>
#include <unistd.h>
extern "C" void* mmap(void*,size_t,int,int,int,int64_t);
extern "C" int mprotect(void*,size_t,int);
extern "C" int munmap(void*,size_t);
extern "C" int proof_action(int,const Ps4jvmZeroSignalAction*,Ps4jvmZeroSignalAction*) __asm__("sigaction");
extern "C" int proof_mask(int,const Ps4jvmZeroSignalMask*,Ps4jvmZeroSignalMask*) __asm__("pthread_sigmask");
extern "C" int proof_query(void*,void**,void**,int32_t*) __asm__("sceKernelQueryMemoryProtection");
extern "C" unsigned long long ps4java_mc_now_us(void);
namespace {
const uint64_t sentinel=UINT64_C(0x6cb7d195e48a203f);
const int signals[]={4,10,11};
Ps4JavaJitProofReport report;
Ps4jvmZeroSignalAction saved_actions[3];
Ps4jvmZeroSignalMask saved_mask;
unsigned installed;int mask_changed;
uintptr_t code_begin,code_end;
__thread Ps4jvmZeroJumpBuffer jump;
__thread volatile sig_atomic_t armed,fault;
bool mask_equal(const Ps4jvmZeroSignalMask&a,const Ps4jvmZeroSignalMask&b){return !memcmp(&a,&b,sizeof(a));}
bool action_equal(const Ps4jvmZeroSignalAction&a,const Ps4jvmZeroSignalAction&b){return a.handler==b.handler&&a.flags==b.flags&&mask_equal(a.mask,b.mask);}
int query_mask(Ps4jvmZeroSignalMask* out){
 struct {uint64_t before;Ps4jvmZeroSignalMask value;uint64_t after;} a={sentinel,{},sentinel},b=a;memset(&a.value,0xa5,sizeof(a.value));memset(&b.value,0x5a,sizeof(b.value));int ca=proof_mask(3,0,&a.value),cb=proof_mask(3,0,&b.value);if(a.before!=sentinel||a.after!=sentinel||b.before!=sentinel||b.after!=sentinel)return EFAULT;if(ca||cb)return ca?ca:cb;if(!mask_equal(a.value,b.value))return ENOSYS;*out=a.value;return 0;
}
int query_action(int sig,Ps4jvmZeroSignalAction* out){
 struct {uint64_t before;Ps4jvmZeroSignalAction value;uint64_t after;} a={sentinel,{},sentinel},b=a;memset(&a.value,0xa5,sizeof(a.value));memset(&b.value,0x5a,sizeof(b.value));int ca=proof_action(sig,0,&a.value),cb=proof_action(sig,0,&b.value);if(a.before!=sentinel||a.after!=sentinel||b.before!=sentinel||b.after!=sentinel)return EFAULT;if(ca||cb)return ca?ca:cb;if(!action_equal(a.value,b.value))return ENOSYS;*out=a.value;return 0;
}
void handler(int sig,void*,void* context){
 Ps4jvmSignalContext decoded={};int code=ps4jvm_read_signal_context(context,PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES,&decoded);
 if(armed&&!code&&decoded.pc>=code_begin&&decoded.pc<code_end){armed=0;fault=sig;ps4jvm_zero_siglongjmp(&jump,1);}
 // A fault outside this thread's generated buffer belongs to the prior action.
 for(unsigned i=0;i<3;++i)if(signals[i]==sig){(void)proof_action(sig,&saved_actions[i],0);break;}
 (void)kill(getpid(),sig);
}
int end_guard(){
 int first=0;armed=0;while(installed){--installed;int code=proof_action(signals[installed],&saved_actions[installed],0);if(!first&&code)first=code;Ps4jvmZeroSignalAction observed={};code=query_action(signals[installed],&observed);if(!first&&(code||!action_equal(observed,saved_actions[installed])))first=code?code:EPROTO;}
 if(mask_changed){int code=proof_mask(3,&saved_mask,0);if(!first&&code)first=code;Ps4jvmZeroSignalMask observed={};code=query_mask(&observed);if(!first&&(code||!mask_equal(observed,saved_mask)))first=code?code:EPROTO;mask_changed=0;}
 code_begin=code_end=0;return first;
}
int begin_guard(void* p,size_t bytes){
 if(installed||mask_changed||!p||!bytes)return EBUSY;int code=query_mask(&saved_mask);if(code)return code;
 for(unsigned i=0;i<3;++i){code=query_action(signals[i],&saved_actions[i]);if(code)return code;if((uintptr_t)saved_actions[i].handler>1)return EBUSY;}
 code_begin=(uintptr_t)p;code_end=code_begin+bytes;if(code_end<code_begin)return EINVAL;
 for(unsigned i=0;i<3;++i){Ps4jvmZeroSignalAction desired={};desired.handler=handler;desired.flags=64;desired.mask=saved_mask;for(unsigned j=0;j<3;++j)ps4jvm_zero_sigdel(&desired.mask,signals[j]);code=proof_action(signals[i],&desired,0);if(code){int restore=end_guard();return restore?restore:code;}++installed;Ps4jvmZeroSignalAction observed={};code=query_action(signals[i],&observed);if(code||!action_equal(desired,observed)){int restore=end_guard();return restore?restore:code?code:EPROTO;}}
 Ps4jvmZeroSignalMask unblocked=saved_mask;for(unsigned i=0;i<3;++i)ps4jvm_zero_sigdel(&unblocked,signals[i]);mask_changed=1;code=proof_mask(3,&unblocked,0);if(code){int restore=end_guard();return restore?restore:code;}Ps4jvmZeroSignalMask observed={};code=query_mask(&observed);if(code||!mask_equal(observed,unblocked)){int restore=end_guard();return restore?restore:code?code:EPROTO;}return 0;
}
int execute(void* p,uint64_t seed,uint64_t count,const uint64_t* data,uint64_t* value,int* observed_fault){
 if(!installed||!p||(uintptr_t)p<code_begin||(uintptr_t)p>=code_end||!value||!observed_fault)return EINVAL;
 fault=0;int resumed=ps4jvm_zero_sigsetjmp(&jump,0);
 if(!resumed){armed=1;typedef uint64_t(*Kernel)(uint64_t,uint64_t,const uint64_t*);*value=((Kernel)p)(seed,count,data);armed=0;*observed_fault=0;return 0;}
 armed=0;*observed_fault=fault;return EFAULT;
}
void* map_rw(size_t bytes,int* code){errno=0;void* p=mmap(0,bytes,3,0x1002,-1,0);*code=p==(void*)(uintptr_t)UINTPTR_MAX||!p?(errno?errno:ENOMEM):0;return p;}
int protect(void*p,size_t bytes,int mode){errno=0;return mprotect(p,bytes,mode)?(errno?errno:EIO):0;}
int unmap(void*p,size_t bytes){errno=0;return munmap(p,bytes)?(errno?errno:EIO):0;}
uint64_t clock_us(){return ps4java_mc_now_us();}
}
extern "C" int ps4java_jit_execution_run(void(*stage)(const char*)){
 if(report.started)return EBUSY;const Ps4JavaJitProofOps ops={map_rw,protect,proof_query,unmap,clock_us,begin_guard,execute,end_guard};return ps4java_jit_proof_run(&report,&ops,stage);
}
extern "C" void ps4java_jit_execution_json(FILE* f){ps4java_jit_proof_json(f,&report);}
