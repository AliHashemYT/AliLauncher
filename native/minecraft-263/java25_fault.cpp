// AliLauncher by AliHashemYT. Bounded observation; never handles/retries faults.
#include "orbis_signal_context.h"
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#ifndef ALI25_FAULT_REFERENCE
#include <orbis/libkernel.h>
#endif
namespace {
int fd=-1;uintptr_t moduleBase;unsigned lastStage,entryRecords,fatalRecords,busy;
struct Buffer{char text[768];size_t used;};
void literal(Buffer& b,const char* p){while(*p&&b.used<sizeof(b.text))b.text[b.used++]=*p++;}
void number(Buffer& b,uint64_t n){char text[21];unsigned count=0;do{text[count++]=char('0'+n%10);n/=10;}while(n);while(count&&b.used<sizeof(b.text))b.text[b.used++]=text[--count];}
void hex(Buffer& b,uintptr_t n){literal(b,"\"0x");for(int i=15;i>=0;--i)if(b.used<sizeof(b.text))b.text[b.used++]="0123456789abcdef"[(n>>(i*4))&15];literal(b,"\"");}
}
extern "C" void ali25_fault_configure(int descriptor,uintptr_t base){fd=descriptor;moduleBase=base;}
extern "C" void ali25_fault_stage(unsigned stage){__atomic_store_n(&lastStage,stage,__ATOMIC_RELAXED);}
extern "C" void ali25_observe_fault(unsigned kind,int signal,void* info,void* context,uintptr_t caller,int detail){
    const int saved=errno;
    unsigned* count=kind==1?&entryRecords:&fatalRecords;
    if(fd<0||__atomic_fetch_add(count,1U,__ATOMIC_RELAXED)>=32||__atomic_exchange_n(&busy,1U,__ATOMIC_ACQUIRE)){errno=saved;return;}
    Ps4jvmSignalContext decoded={};int decodedCode=context?ps4jvm_read_signal_context(context,PS4JVM_SIGNAL_CONTEXT_PREFIX_BYTES,&decoded):EINVAL;
    uintptr_t address=0;int nativeCode=0;
    if(info){memcpy(&nativeCode,static_cast<char*>(info)+8,sizeof(nativeCode));memcpy(&address,static_cast<char*>(info)+24,sizeof(address));}
    Buffer b={{0},0};literal(b,"{\"kind\":");number(b,kind);literal(b,",\"signal\":");number(b,unsigned(signal));
    literal(b,",\"signalCodeBits\":");number(b,uint32_t(nativeCode));literal(b,",\"detailBits\":");number(b,uint32_t(detail));
    literal(b,",\"lastStage\":");number(b,__atomic_load_n(&lastStage,__ATOMIC_RELAXED));literal(b,",\"contextCode\":");number(b,unsigned(decodedCode));
    literal(b,",\"pc\":");hex(b,decoded.pc);literal(b,",\"sp\":");hex(b,decoded.sp);literal(b,",\"faultAddress\":");hex(b,address);
    literal(b,",\"caller\":");hex(b,caller);literal(b,",\"moduleBase\":");hex(b,moduleBase);
    literal(b,",\"pcOffset\":");hex(b,decoded.pc>=moduleBase?decoded.pc-moduleBase:0);
    literal(b,",\"callerOffset\":");hex(b,caller>=moduleBase?caller-moduleBase:0);literal(b,",\"recoveryAttempted\":false}\n");
#ifdef ALI25_FAULT_REFERENCE
    (void)write(fd,b.text,b.used);
#else
    (void)sceKernelWrite(fd,b.text,b.used);
#endif
    (void)fsync(fd);__atomic_store_n(&busy,0U,__ATOMIC_RELEASE);errno=saved;
}
#ifndef ALI25_FAULT_REFERENCE
extern "C" [[noreturn]] void __real_abort();
extern "C" [[noreturn]] void __real_exit(int);
extern "C" [[noreturn]] void __real__exit(int);
extern "C" [[noreturn]] void __wrap_abort(){ali25_observe_fault(3,0,nullptr,nullptr,uintptr_t(__builtin_return_address(0)),0);__real_abort();}
extern "C" [[noreturn]] void __wrap_exit(int code){ali25_observe_fault(4,0,nullptr,nullptr,uintptr_t(__builtin_return_address(0)),code);__real_exit(code);}
extern "C" [[noreturn]] void __wrap__exit(int code){ali25_observe_fault(5,0,nullptr,nullptr,uintptr_t(__builtin_return_address(0)),code);__real__exit(code);}
#endif
