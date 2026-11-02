/* Fatal record only: no recovery, allocation, stdio or mutex in the handler. */
#include "fault.h"
#include "../../openjdk/orbis_signal_context.h"
#ifdef PS4JAVA_GPU_FAULT_REFERENCE
#include "fault_reference_platform.h"
#else
#include <orbis/libkernel.h>
#endif
#include <unistd.h>
#include <signal.h>
#include <stddef.h>
#include <stdatomic.h>
#include <errno.h>
#include <string.h>
struct Mask { uint32_t bits[4]; };
struct Action { void (*handler)(int,void*,void*);int32_t flags;struct Mask mask; };
_Static_assert(sizeof(struct Action)==32 && offsetof(struct Action,mask)==12,"Public BSD action layout");
extern int native_action(int,const struct Action*,struct Action*) __asm__("sigaction");
static int fault_descriptor=-1;
static uintptr_t main_address;
static const char* identity;
static uint64_t run;
static atomic_flag busy=ATOMIC_FLAG_INIT;
static struct Action saved_actions[6];
static size_t saved_count;
struct Buffer { char text[768];size_t count; };
static void literal(struct Buffer* b,const char* text){while(*text && b->count<sizeof(b->text))b->text[b->count++]=*text++;}
static void number(struct Buffer* b,uint64_t value){char digits[21];size_t n=0;do{digits[n++]=(char)('0'+value%10);value/=10;}while(value);while(n && b->count<sizeof(b->text))b->text[b->count++]=digits[--n];}
static void address(struct Buffer* b,uint64_t value){literal(b,"\"0x");for(int i=15;i>=0;--i){char digit="0123456789abcdef"[(value>>(i*4))&15];if(b->count<sizeof(b->text))b->text[b->count++]=digit;}literal(b,"\"");}
static void callback(int signal,void* info,void* context){
    if(!atomic_flag_test_and_set_explicit(&busy,memory_order_relaxed)){
        Ps4jvmSignalContext observed={0};int code=ps4jvm_read_signal_context(context,PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES,&observed);
        struct Buffer b={{0},0};literal(&b,"{\"schema\":1,\"appVersion\":\"1.16\",\"buildId\":\"");literal(&b,identity);
        literal(&b,"\",\"runId\":\"");number(&b,run);literal(&b,"\",\"signal\":");number(&b,(unsigned)signal);
        literal(&b,",\"contextCode\":");number(&b,(unsigned)code);
        literal(&b,",\"mainAddress\":");address(&b,main_address);
        literal(&b,",\"pc\":");address(&b,observed.pc);literal(&b,",\"sp\":");address(&b,observed.sp);
        literal(&b,",\"fp\":");address(&b,observed.fp);literal(&b,",\"faultAddress\":");
        uintptr_t fault=0;if(info)memcpy(&fault,(const char*)info+24,sizeof(fault));address(&b,fault);
        literal(&b,",\"recoveryAttempted\":false}\n");
        if(fault_descriptor>=0){(void)sceKernelWrite(fault_descriptor,b.text,b.count);(void)fsync(fault_descriptor);}
    }
    /* SA_RESETHAND has restored the default. Queue that same fatal signal;
       returning from the handler delivers it after its current mask is lifted. */
    (void)kill(getpid(),signal);
}
int ps4java_gpu_fault_install(int descriptor,uintptr_t main_anchor,const char* build_id,uint64_t run_id){
    if(descriptor<0 || !main_anchor || !build_id)return EINVAL;
    fault_descriptor=descriptor;main_address=main_anchor;identity=build_id;run=run_id;
    const int signals[]={4,6,8,10,11,12};
    struct Action previous[6];size_t installed=0;int failure=0;
    for(size_t i=0;i<sizeof(signals)/sizeof(signals[0]);++i){
        memset(&previous[i],0,sizeof(previous[i]));int code=native_action(signals[i],NULL,&previous[i]);
        if(code){failure=code;break;}
        if(previous[i].handler!=NULL){failure=EBUSY;break;}
        struct Action next;memset(&next,0,sizeof(next));next.handler=callback;next.flags=0x40|0x04;
        code=native_action(signals[i],&next,NULL);if(code){failure=code;break;}++installed;
        struct Action readback;memset(&readback,0,sizeof(readback));code=native_action(signals[i],NULL,&readback);
        if(code || readback.handler!=callback || (readback.flags&0x44)!=0x44){failure=code?code:EPROTO;break;}
    }
    if(failure){
        while(installed){--installed;int restored=native_action(signals[installed],&previous[installed],NULL);if(restored)return restored;}
        return failure;
    }
    memcpy(saved_actions,previous,sizeof(previous));saved_count=installed;return 0;
}

int ps4java_gpu_fault_restore(void){
    const int signals[]={4,6,8,10,11,12};
    if(saved_count!=6)return EINVAL;
    for(size_t i=0;i<saved_count;++i){struct Action current={0};int code=native_action(signals[i],NULL,&current);
        if(code)return code;if(current.handler!=callback)return EBUSY;}
    for(size_t i=0;i<saved_count;++i){int code=native_action(signals[i],&saved_actions[i],NULL);if(code)return code;}
    for(size_t i=0;i<saved_count;++i){struct Action current={0};int code=native_action(signals[i],NULL,&current);if(code)return code;
        if(current.handler!=saved_actions[i].handler || current.flags!=saved_actions[i].flags || memcmp(&current.mask,&saved_actions[i].mask,sizeof(current.mask)))return EPROTO;}
    saved_count=0;fault_descriptor=-1;return 0;
}
