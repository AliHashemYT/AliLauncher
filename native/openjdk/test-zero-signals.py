"""Check the production Zero masks and signal transaction with injected imports.

Each failure case runs in a fresh process so retained delayed-signal handlers
cannot be reset by the test harness, matching the production one-shot rule.
"""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-zero-signals'
out.mkdir(parents=True, exist_ok=True)
fixture = out / 'reference.cpp'
fixture.write_text(r'''
#include "orbis_zero_signals.h"
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int mode, mask_sets, action_sets, sends, pauses, queries[32], mask_queries;
static Ps4jvmZeroSignalMask mask = {{1U<<29, 0x01002004, 0x03000204, 0x01020304}};
static Ps4jvmZeroSignalAction actions[32] = {};
static void other(int,void*,void*) {}
#define CHECK(condition) do { if (!(condition)) { printf("FAIL case %d line %d\n", mode,__LINE__); return 1; } } while (0)
static int action(int signal,const Ps4jvmZeroSignalAction* desired,Ps4jvmZeroSignalAction* previous) {
    if (signal<1 || signal>31) return EINVAL;
    if (!desired) {
        ++queries[signal];
        if (mode==1) return 0;
        if (mode==2) { previous->handler=actions[signal].handler; return 0; }
        if (mode==25 && signal==8) return EIO;
        if (mode==19 && signal==31 && action_sets==2) return 0;
        *previous=actions[signal];
        if ((mode==3 && signal==10) || (mode==26 && signal==31 && action_sets==1))
            *(uint64_t*)((char*)previous+sizeof(*previous))=0;
        if (mode==9 && signal==31 && action_sets==1) previous->flags=2;
        return 0;
    }
    if (signal!=31) return EINVAL;
    ++action_sets;
    if (mode==8 && action_sets==1) return EIO;
    if (mode==17 && action_sets==2) return EIO;
    actions[signal]=*desired;
    return 0;
}
static int set_mask(int how,const Ps4jvmZeroSignalMask* desired,Ps4jvmZeroSignalMask* previous) {
    if (how!=3) return EINVAL;
    if (!desired) {
        ++mask_queries;
        if (mode==5) return 0;
        if (mode==6) { previous->bits[0]=mask.bits[0]; return 0; }
        if (mode==24 && mask_sets==4) return EIO;
        *previous=mask;
        if (mode==7) *(uint64_t*)((char*)previous+sizeof(*previous))=0;
        return 0;
    }
    ++mask_sets;
    if (mode==10 && mask_sets==1) return 0;
    if (mode==11 && mask_sets==2) return EIO;
    if (mode==18 && mask_sets==3) return EIO;
    mask=*desired;
    return 0;
}
static int send_self(int signal) {
    ++sends;
    if (signal!=31 || ps4jvm_zero_sigmember(&mask,31)) return EPROTO;
    if (mode==12) return EIO;
    if (mode==13) return 0;
    int info=mode==15 ? 30 :31;
    alignas(8) uint64_t context[34]={};
    context[28]=0x400100; context[31]=0x900008; context[17]=0x900050;
    context[29]=mode==14 ? 0x33 :0x43;
    context[32]=0x3b; context[33]=1152; context[30]=0x202;
    uint64_t before[34]; memcpy(before,context,sizeof(context));
    errno=171;
    actions[31].handler(mode==16 ?30:signal,&info,context);
    if (mode==20) actions[31].handler(signal,&info,context);
    if (errno!=171 || memcmp(before,context,sizeof(context))) return EFAULT;
    return mode==21 ?EIO:0;
}
static void pause_micros(unsigned micros) { if (micros==1000) ++pauses; }
static int primitives() {
    struct { uint64_t before; Ps4jvmZeroSignalMask value; uint64_t after; } guarded;
    guarded.before=guarded.after=0x19ab28374650cd98ULL;
    memset(&guarded.value,0xa5,sizeof(guarded.value));
    CHECK(ps4jvm_zero_sigempty(&guarded.value)==0);
    for (unsigned i=0;i<4;++i) CHECK(guarded.value.bits[i]==0);
    CHECK(ps4jvm_zero_sigfill(&guarded.value)==0);
    for (unsigned i=0;i<4;++i) CHECK(guarded.value.bits[i]==UINT32_MAX);
    for (int signal=1;signal<=128;++signal) {
        CHECK(ps4jvm_zero_sigempty(&guarded.value)==0);
        CHECK(ps4jvm_zero_sigadd(&guarded.value,signal)==0);
        for (unsigned i=0;i<4;++i) CHECK(guarded.value.bits[i]==
            (i==unsigned((signal-1)/32) ? uint32_t(1)<<((signal-1)%32):0));
        CHECK(ps4jvm_zero_sigmember(&guarded.value,signal)==1);
        CHECK(ps4jvm_zero_sigdel(&guarded.value,signal)==0);
        CHECK(ps4jvm_zero_sigmember(&guarded.value,signal)==0);
    }
    const int bad[]={0,-1,129,INT32_MIN,INT32_MAX};
    for (int signal:bad) {
        Ps4jvmZeroSignalMask previous=guarded.value;
        errno=0; CHECK(ps4jvm_zero_sigadd(&guarded.value,signal)==-1 && errno==EINVAL);
        errno=0; CHECK(ps4jvm_zero_sigdel(&guarded.value,signal)==-1 && errno==EINVAL);
        errno=0; CHECK(ps4jvm_zero_sigmember(&guarded.value,signal)==-1 && errno==EINVAL);
        CHECK(memcmp(&previous,&guarded.value,sizeof(previous))==0);
    }
    CHECK(ps4jvm_zero_sigempty(nullptr)==-1 && errno==EINVAL);
    CHECK(ps4jvm_zero_sigfill(nullptr)==-1 && errno==EINVAL);
    CHECK(ps4jvm_zero_sigadd(nullptr,31)==-1 && errno==EINVAL);
    CHECK(ps4jvm_zero_sigdel(nullptr,31)==-1 && errno==EINVAL);
    CHECK(ps4jvm_zero_sigmember(nullptr,31)==-1 && errno==EINVAL);
    CHECK(guarded.before==0x19ab28374650cd98ULL && guarded.after==guarded.before);
    return 0;
}
int main(int argc,char**argv) {
    mode=argc>1 ?atoi(argv[1]):0;
    if (primitives()) return 1;
    Ps4jvmZeroSignalOps ops={action,set_mask,send_self,pause_micros};
    Ps4jvmZeroSignalReport report={};
    const Ps4jvmZeroSignalMask original=mask;
    if (mode==4) actions[31].handler=other;
    if (mode==23) actions[31].handler=(void(*)(int,void*,void*))1;
    const Ps4jvmZeroSignalAction previous=actions[31];
    if (mode==22) {
        CHECK(ps4jvm_zero_signal_preflight_with_ops(nullptr,&ops)==EINVAL);
        CHECK(ps4jvm_zero_signal_preflight_with_ops(&report,nullptr)==EINVAL);
        ops.send_self=nullptr;
        CHECK(ps4jvm_zero_signal_preflight_with_ops(&report,&ops)==EINVAL);
        CHECK(!sends && !mask_sets && !action_sets);
        puts("PASS invalid imports/output boundaries"); return 0;
    }
    const int result=ps4jvm_zero_signal_preflight_with_ops(&report,&ops);
    const int expected[]={0,ENOSYS,ENOSYS,EFAULT,EBUSY,ENOSYS,ENOSYS,EFAULT,EIO,EPROTO,
        EPROTO,EIO,EIO,ETIMEDOUT,EPROTO,EPROTO,EPROTO,EIO,EIO,ENOSYS,EPROTO,EIO,EINVAL,
        0,EIO,EIO,EFAULT};
    CHECK(mode>=0 && mode<27 && result==expected[mode]);
    if (mode==0 || mode==23) {
        CHECK(report.queried_signals==7 && report.delivered==1 && report.info_signal==31);
        CHECK(report.saved_pc==0x400100 && report.saved_sp==0x900008 && report.saved_fp==0x900050);
        CHECK(report.context_code==0 && report.canaries_intact && report.action_readback_matches && report.mask_readback_matches);
        CHECK(!report.handler_retained && !report.restore_action_code && !report.restore_mask_code && !report.restored_code);
        CHECK(memcmp(&mask,&original,sizeof(mask))==0);
        CHECK(actions[31].handler==previous.handler && actions[31].flags==previous.flags);
        CHECK(memcmp(&actions[31].mask,&previous.mask,sizeof(previous.mask))==0);
        CHECK(sends==1 && pauses==0);
    }
    if (mode==1 || mode==2 || mode==3 || mode==4 || mode==5 || mode==6 || mode==7 || mode==25)
        CHECK(!action_sets && !mask_sets && !sends);
    if (mode==8 || mode==9 || mode==10 || mode==11 || mode==26)
        CHECK(!sends && !report.handler_retained && memcmp(&mask,&original,sizeof(mask))==0);
    if (mode==12 || mode==13 || mode==17 || mode==18 || mode==19 || mode==24) {
        Ps4jvmZeroSignalReport second={};
        CHECK(ps4jvm_zero_signal_preflight_with_ops(&second,&ops)==EBUSY);
        if (mode==12 || mode==13 || mode==17 || mode==18) CHECK(report.handler_retained);
        if (mode==13) CHECK(pauses==100);
    }
    if (mode==14 || mode==15 || mode==16 || mode==20 || mode==21)
        CHECK(!report.handler_retained && memcmp(&mask,&original,sizeof(mask))==0);
    printf("PASS case %d: return %d; 128 mask positions and invalid boundaries\n",mode,result);
}
''')
compiler = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
exe = out / 'reference.exe'
command = [str(compiler), '-std=c++17', '-O2', '-static', '-DPS4JVM_ZERO_SIGNALS_REFERENCE=1',
    '-I', str(native), str(native/'orbis_zero_signals.cpp'), str(native/'orbis_signal_context.cpp'),
    str(fixture), '-o', str(exe)]
compiled = subprocess.run(command, capture_output=True, text=True)
(out/'reference-compile.log').write_text(compiled.stdout+compiled.stderr)
compiled.check_returncode()
cases = []
for case in range(27):
    result = subprocess.run([str(exe), str(case)], capture_output=True, text=True)
    cases.append({'case':case, 'exitCode':result.returncode, 'output':result.stdout.strip()})
    if result.returncode:
        print(result.stdout+result.stderr)
        result.check_returncode()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
report = {'schema':1, 'status':'passed', 'evidence':'desktop-injected-production-boundaries',
    'consoleTested':False, 'javaExecuted':False, 'vmInitializationEnabled':False,
    'maskPositionsChecked':128, 'transactionCases':len(cases), 'cases':cases,
    'compileCommand':command, 'inputs':[{'path':str(path),'sha256':sha(path)} for path in (
        native/'orbis_zero_signals.cpp', native/'orbis_zero_signals.h',
        native/'orbis_signal_context.cpp', native/'orbis_signal_context.h', fixture)],
    'scope':'Complete BSD-width masks, dual-sentinel action/mask queries, SIGUSR2 ownership/delivery/read-only-context and restoration; no actual signals on desktop'}
(root/'artifacts/openjdk-zero-signals-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'PASS: {len(cases)} signal transaction cases; all 128 BSD mask positions')
