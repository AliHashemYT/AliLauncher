"""Produce additive Zero overlays from exact preserved 1.64 VM sources."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
base=json.loads((ROOT/'artifacts/hotspot-world-o3-safe-v3.json').read_text(encoding='utf-8'))
u=next(u for u in base['units'] if u['member']=='zero-hotspot-primitives.o')
source=Path(u['source']['path']);assert hashlib.sha256(source.read_bytes()).hexdigest()==u['source']['sha256']
target=HERE/'primitives-progress.cpp';assert not target.exists()
text=source.read_text(encoding='utf-8')
text='#include "progress.h"\n'+text
old='  const int code = scePthreadRename(scePthreadSelf(), native_name);'
assert text.count(old)==1
text=text.replace(old,old+'\n  ps4java_exec_progress_register((uintptr_t)Thread::current_or_null(), (uint32_t)scePthreadGetthreadid(), name);')
target.write_text(text,encoding='utf-8',newline='\n')
unit=next(u for u in base['units'] if u['member']=='share-interpreter-zero-bytecodeInterpreter.o')
source=Path(unit['source']['path']);assert hashlib.sha256(source.read_bytes()).hexdigest()==unit['source']['sha256']
text=source.read_text(encoding='utf-8');text='#include "progress.h"\n'+text
old='#define DO_BACKEDGE_CHECKS(skip, branch_pc)'
assert text.count(old)==1
replacement=r'''// Per-thread batching adds no allocation, locks, syscalls, JNI or safepoint.
// A negative branch can loop without forward application progress; label it
// as execution only. This observer NEVER controls shutdown or game state.
static __thread unsigned ps4java_progress_backedges;
#define DO_BACKEDGE_CHECKS(skip, branch_pc) do { \
  if ((skip) < 0 && ((++ps4java_progress_backedges & 4095u) == 0)) { \
    Method* sampled = istate->method(); \
    Symbol* holder = sampled->method_holder()->name(); \
    Symbol* method_name = sampled->name(); \
    ps4java_exec_progress_tick(holder->bytes(), holder->utf8_length(), \
                              method_name->bytes(), method_name->utf8_length(), \
                              (int)((branch_pc)-sampled->code_base())); \
  } \
} while (0)'''
text=text.replace(old,replacement)
target=HERE/'bytecodeInterpreter-progress.cpp';assert not target.exists();target.write_text(text,encoding='utf-8',newline='\n')
print('Two new overlays created; existing VM sources and archive unchanged.')
