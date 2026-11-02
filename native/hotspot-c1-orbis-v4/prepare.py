"""Create an explicit upstream patch overlay; never rewrite .deps sources."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
source=ROOT/'.deps/openjdk17-bsd/src/hotspot/os_cpu/bsd_x86/os_bsd_x86.cpp'
target=HERE/'os_bsd_x86.cpp';assert not target.exists()
text=source.read_text(encoding='utf-8')
text='#include "context.hpp"\n'+text
old='  uc->context_pc = (intptr_t)pc ;'
assert text.count(old)==1
text=text.replace(old,'  ps4java_c1_context_set_pc(uc, (uintptr_t)pc);')
offsets=dict(pc=28,sp=31,fp=17,rip=28,rsp=31,rbp=17,rax=15,rbx=16,rcx=12,rdx=11,rsi=10,rdi=9,r8=13,r9=14,r10=18,r11=19,r12=20,r13=21,r14=22,r15=23,flags=30,err=27,trapno=24)
for name,word in sorted(offsets.items(),key=lambda p:-len(p[0])):
 text=re.sub(r'uc->context_'+name+r'\b','ps4java_c1_context_get(uc, '+str(word)+')',text)
# Reject invalid contexts before existing handler inspects stack/code addresses.
signature='bool PosixSignals::pd_hotspot_signal_handler(int sig, siginfo_t* info,\n                                             ucontext_t* uc, JavaThread* thread) {'
assert text.count(signature)==1
text=text.replace(signature,signature+'\n  if (uc != NULL && !ps4java_c1_context_valid(uc)) return false;')
target.write_text(text,encoding='utf-8',newline='\n');print(target)
