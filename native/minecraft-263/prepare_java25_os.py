"""Explicit JDK25 BSD/x86 signal-context overlay; upstream remains immutable."""
from common import *
import re
def prepare(out):
    src=SOURCE/'src/hotspot/os_cpu/bsd_x86/os_bsd_x86.cpp'
    text=src.read_text(encoding='utf8')
    text='// AliLauncher by AliHashemYT: Orbis-only port overlay, upstream notices retained.\n#include "context.hpp"\n'+text
    # Desktop BSD queries/fpstate layouts must never be guessed on Orbis.
    for header in ['sys/sysctl.h','machine/fpu.h','sys/procctl.h']:
        text=re.sub(r'^(#\s*include <'+re.escape(header)+r'>)\s*$',r'#ifndef __ORBIS__\n\1\n#endif',text,flags=re.M)
    text=text.replace('#ifdef __FreeBSD__','#if defined(__FreeBSD__) && !defined(__ORBIS__)')
    text=text.replace('#  ifdef __FreeBSD__','#  if defined(__FreeBSD__) && !defined(__ORBIS__)')
    needle='  uc->context_pc = (intptr_t)pc ;';assert text.count(needle)==1
    text=text.replace(needle,'  ps4java_c1_context_set_pc(uc, (uintptr_t)pc);')
    offsets=dict(pc=28,sp=31,fp=17,rip=28,rsp=31,rbp=17,rax=15,rbx=16,rcx=12,rdx=11,rsi=10,rdi=9,r8=13,r9=14,r10=18,r11=19,r12=20,r13=21,r14=22,r15=23,flags=30,err=27,trapno=24)
    text=text.replace('uc->REG_BCP','ps4java_c1_context_get(uc, 21)')
    text=text.replace('print_location(st, uc->context_##id);','print_location(st, ps4java_c1_context_get(uc, PS4JAVA_CONTEXT_WORD_##id));')
    for name,word in offsets.items():text=re.sub(r'uc->context_'+name+r'\b','ps4java_c1_context_get(uc, '+str(word)+')',text)
    text='\n'.join('#define PS4JAVA_CONTEXT_WORD_'+name+' '+str(word) for name,word in offsets.items())+'\n'+text
    signature='bool PosixSignals::pd_hotspot_signal_handler(int sig, siginfo_t* info,\n                                             ucontext_t* uc, JavaThread* thread) {'
    assert text.count(signature)==1
    text=text.replace(signature,signature+'\n  if (uc != nullptr && !ps4java_c1_context_valid(uc)) return false;')
    target=out/'os_bsd_x86.cpp';target.write_text(text,encoding='utf8')
    return dict(upstream=bind(src),overlay=bind(target),context=bind(ROOT/'native/hotspot-c1-orbis-v4/context.hpp'),
        newRuntimeSignalRecoveryPhysicallyVerified=False,desktopBsdLayoutsAssumed=False)
