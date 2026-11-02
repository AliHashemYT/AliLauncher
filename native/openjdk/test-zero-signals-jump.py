"""Execute the owned System V jump assembler and native BSD mask boundary."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
native = root/'native/openjdk'
out = root/'build/openjdk-zero-signals-jump'
out.mkdir(parents=True,exist_ok=True)
llvm = root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
sdk = root/'.deps/openorbis-0.5.4'
fixture = out/'reference.cpp'
fixture.write_text(r'''
#include "orbis_zero_sigjmp.h"
#include "orbis_zero_signals.h"
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int mode, sets, queries;
static Ps4jvmZeroSignalMask mask = {{0x00800000,0x11223344,0xA987BC23,0x92341111}};
#define CHECK(condition) do { if (!(condition)) { printf("FAIL case %d line %d\n",mode,__LINE__); return 1; } } while (0)
extern "C" int injected_mask(int,const Ps4jvmZeroSignalMask*,Ps4jvmZeroSignalMask*) __asm__("pthread_sigmask");
extern "C" int injected_mask(int how,const Ps4jvmZeroSignalMask* desired,Ps4jvmZeroSignalMask* previous) {
    if (how!=3) return EINVAL;
    if (!desired) {
        ++queries;
        if (mode==1) return 0;
        if (mode==2) { previous->bits[0]=mask.bits[0]; return 0; }
        if (mode==3) return EIO;
        if (mode==8 && sets>=2) return EIO;
        *previous=mask;
        if (mode==4) *(uint64_t*)((char*)previous+sizeof(*previous))=0;
        return 0;
    }
    ++sets;
    if (mode==5 && sets==1) return EIO;
    if (mode==6 && sets==2) return EIO;
    if (mode==7 && sets==2) return 0;
    mask=*desired;
    return 0;
}
extern "C" int PS4JVM_ZERO_SYSV ps4jvm_zero_jump_save_mask(Ps4jvmZeroJumpBuffer*);
extern "C" int PS4JVM_ZERO_SYSV ps4jvm_zero_jump_register_test();
int main(int argc,char**argv) {
    mode=argc>1?atoi(argv[1]):0;
    const Ps4jvmZeroSignalMask original=mask;
    Ps4jvmZeroJumpReport report={};
    CHECK(ps4jvm_zero_jump_probe(nullptr)==EINVAL);
    const int code=ps4jvm_zero_jump_probe(&report);
    const int expected[]={0,ENOSYS,ENOSYS,EIO,EFAULT,EIO,EIO,EPROTO,EIO};
    CHECK(mode>=0 && mode<9 && code==expected[mode]);
    if (!mode) {
        CHECK(report.cases_completed==2 && report.resumed_value==7 && report.mask_restored);
        CHECK(report.canaries_intact && !report.pair_mask_error && !report.cleanup_code);
        CHECK(memcmp(&mask,&original,sizeof(mask))==0);
        struct { uint64_t before; Ps4jvmZeroJumpBuffer value; uint64_t after; } guard={
            0xfe9012584ab36cd7ULL,{},0xfe9012584ab36cd7ULL};
        const int resumed=ps4jvm_zero_sigsetjmp(&guard.value,1);
        if (!resumed) ps4jvm_zero_siglongjmp(&guard.value,-42);
        CHECK(resumed==-42 && guard.value.save_mask==1 && !guard.value.mask_error);
        CHECK(guard.before==guard.after && guard.before==0xfe9012584ab36cd7ULL);
        CHECK(ps4jvm_zero_jump_register_test()==0);
    }
    if (mode==1 || mode==2 || mode==3 || mode==4) CHECK(!sets);
    if (mode==5 || mode==6 || mode==7 || mode==8) CHECK(memcmp(&mask,&original,sizeof(mask))==0);
    if (mode==6) CHECK(report.pair_mask_error==EIO && !report.mask_restored);
    if (mode==7) CHECK(!report.pair_mask_error && !report.mask_restored);
    printf("PASS owned System V jump case %d return %d\n",mode,code);
}
''')
register_fixture = out/'register-reference.S'
register_fixture.write_text(r'''
.text
.globl ps4jvm_zero_jump_register_test
ps4jvm_zero_jump_register_test:
    pushq %rbx
    pushq %rbp
    pushq %r12
    pushq %r13
    pushq %r14
    pushq %r15
    subq $104, %rsp
    movq $0x11020304, %rbx
    movq $0x22030405, %rbp
    movq $0x33040506, %r12
    movq $0x44050607, %r13
    movq $0x55060708, %r14
    movq $0x66070809, %r15
    movq %rsp, %rdi
    xorl %esi, %esi
    call ps4jvm_zero_sigsetjmp
    testl %eax, %eax
    jnz .Lregister_resume
    xorq %rbx, %rbx
    xorq %rbp, %rbp
    xorq %r12, %r12
    xorq %r13, %r13
    xorq %r14, %r14
    xorq %r15, %r15
    movq %rsp, %rdi
    movl $17, %esi
    call ps4jvm_zero_siglongjmp
.Lregister_resume:
    cmpl $17, %eax
    jne .Lregister_error
    cmpq $0x11020304, %rbx
    jne .Lregister_error
    cmpq $0x22030405, %rbp
    jne .Lregister_error
    cmpq $0x33040506, %r12
    jne .Lregister_error
    cmpq $0x44050607, %r13
    jne .Lregister_error
    cmpq $0x55060708, %r14
    jne .Lregister_error
    cmpq $0x66070809, %r15
    jne .Lregister_error
    xorl %eax, %eax
    jmp .Lregister_done
.Lregister_error:
    movl $1, %eax
.Lregister_done:
    addq $104, %rsp
    popq %r15
    popq %r14
    popq %r13
    popq %r12
    popq %rbp
    popq %rbx
    ret
''')
commands = []
assembly = native/'orbis_zero_sigjmp.S'
cpp = native/'orbis_zero_sigjmp.cpp'
target_obj = out/'orbis_zero_sigjmp.o'
target_asm = out/'orbis_zero_sigjmp_asm.o'
flags = [str(llvm/'clang++.exe'),'--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g',
    '-D_GNU_SOURCE=1','-fPIC','-fno-stack-protector','-fno-exceptions','-fno-rtti',
    '-isysroot',str(sdk),'-isystem',str(sdk/'include'),'-I',str(native)]
commands.append(flags+['-c',str(cpp),'-o',str(target_obj)])
commands.append([str(llvm/'clang.exe'),'--target=x86_64-pc-freebsd12-elf','-fPIC','-c',str(assembly),'-o',str(target_asm)])
exe = out/'reference.exe'
commands.append([str(llvm/'clang++.exe'),'-std=c++17','-O2','-static','-DPS4JVM_ZERO_JUMP_REFERENCE=1',
    '-DPS4JVM_ZERO_SIGNALS_REFERENCE=1','-I',str(native),str(cpp),str(assembly),
    str(native/'orbis_zero_signals.cpp'),str(native/'orbis_signal_context.cpp'),str(fixture),
    str(register_fixture),'-o',str(exe)])
for index,command in enumerate(commands):
    result = subprocess.run(command,capture_output=True,text=True)
    (out/f'compile-{index}.log').write_text(result.stdout+result.stderr)
    result.check_returncode()
cases = []
for case in range(9):
    result = subprocess.run([str(exe),str(case)],capture_output=True,text=True,timeout=10)
    cases.append({'case':case,'exitCode':result.returncode,'output':result.stdout.strip()})
    if result.returncode:
        print(result.stdout+result.stderr)
        result.check_returncode()
symbols = subprocess.run([str(llvm/'llvm-nm.exe'),str(target_asm)],capture_output=True,text=True,check=True).stdout
defined = ['sigsetjmp','siglongjmp','ps4jvm_zero_sigsetjmp','ps4jvm_zero_siglongjmp']
for name in defined:
    assert re.search(r' T '+name+r'$',symbols,re.M),name
sha = lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
report = {'schema':1,'status':'passed','target':'Owned System V x86-64 assembly / BSD 16-byte masks',
    'consoleTested':False,'javaExecuted':False,'nativeFaultGenerated':False,'vmInitializationEnabled':False,
    'transactionCases':len(cases),'cases':cases,'compileCommands':commands,
    'inputs':[{'path':str(path),'sha256':sha(path)} for path in (
        cpp,assembly,native/'orbis_zero_sigjmp.h',native/'orbis_zero_signals.h',
        native/'orbis_zero_signals.cpp',native/'orbis_signal_context.cpp',fixture,register_fixture)],
    'objects':[{'path':str(path),'sha256':sha(path)} for path in (target_obj,target_asm)],
    'publicPairedSymbols':defined,
    'calleeRegistersClobberedAndRestored':['RBX','RBP','R12','R13','R14','R15'],
    'scope':'Actual owned jump assembly executes on desktop with System V ABI; controlled direct jumps and injected native-mask lifecycle, no signals or faults',
    'limitations':['Controlled console no-fault jump remains pending','Native fault/Signal-handler longjmp remains unverified',
        'Mask restoration is attempted before jumping, as in POSIX libc; native probe rejects either API error or wrong restored mask']}
(root/'artifacts/openjdk-zero-signals-jump-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'PASS: {len(cases)} owned System V jump boundary cases; exact native paired symbols compiled')
