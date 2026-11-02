"""Compile the native signal adapter and verify full-width POSIX definitions."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
native = root/'native/openjdk'
sdk = root/'.deps/openorbis-0.5.4'
llvm = root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
out = root/'build/openjdk-zero-signals'
out.mkdir(parents=True, exist_ok=True)
source = native/'orbis_zero_signals.cpp'
obj = out/'orbis_zero_signals.o'
ir = out/'orbis_zero_signals.ll'
flags = [str(llvm/'clang++.exe'), '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g',
    '-D_GNU_SOURCE=1', '-fPIC', '-fno-stack-protector', '-fno-exceptions', '-fno-rtti',
    '-isysroot', str(sdk), '-isystem', str(sdk/'include'), '-I', str(native)]
commands = [flags+['-c', str(source), '-o', str(obj)],
    flags+['-S','-emit-llvm',str(source),'-o',str(ir)]]
for index, command in enumerate(commands):
    result = subprocess.run(command,capture_output=True,text=True)
    (out/f'target-{index}.log').write_text(result.stdout+result.stderr)
    result.check_returncode()
ir_text = ir.read_text()
checks = {}
for name, byte_value in (('sigemptyset','0'),('sigfillset','-1')):
    match = re.search(r'^define[^\n]*@'+name+r'\([^\n]*\)[^\n]*\{(.*?)^\}',ir_text,re.S|re.M)
    assert match, name
    checks[f'{name}_writes_16_bytes'] = bool(re.search(
        r'@llvm\.memset\.p0\.i64\(.*i8 '+byte_value+r', i64 16,',match[1]))
    assert checks[f'{name}_writes_16_bytes'], name
symbols = subprocess.run([str(llvm/'llvm-nm.exe'), str(obj)], capture_output=True,text=True,check=True).stdout
for name in ('sigemptyset','sigfillset','sigaddset','sigdelset','sigismember','ps4jvm_zero_signal_preflight'):
    checks[f'defines_{name}'] = bool(re.search(r' T '+name+r'$',symbols,re.M))
    assert checks[f'defines_{name}'], name
for name in ('sigaction','pthread_sigmask','pthread_kill','pthread_self','ps4jvm_read_signal_context'):
    checks[f'uses_real_{name}'] = bool(re.search(r' U '+name+r'$',symbols,re.M))
    assert checks[f'uses_real_{name}'], name
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
inputs = [source,native/'orbis_zero_signals.h',native/'orbis_signal_context.h',
    native/'include/orbis_declared_compat.h',native/'include/orbis_hotspot_signal_abi.h',
    sdk/'include/signal.h',sdk/'include/bits/alltypes.h',sdk/'lib/libc.a']
source_commit = json.loads((native/'source.lock.json').read_text())['commit']
audit_sources = [
    ('src/hotspot/os/posix/signals_posix.cpp', 'Initial -Xrs still installs six fault/I/O handlers and SIGUSR2 suspend/resume; action flags are SA_SIGINFO|SA_RESTART'),
    ('src/hotspot/share/interpreter/zero/bytecodeInterpreter.cpp', 'Explicit safepoint polling, null checks and arithmetic error paths in the C++ interpreter'),
    ('src/hotspot/cpu/zero/zeroInterpreter_zero.cpp','Explicit safepoint/ZeroStack checks at native and interpreted transitions'),
    ('src/hotspot/cpu/zero/stack_zero.inline.hpp','Explicit Zero and ABI stack capacity checks precede interpreter allocations'),
    ('src/hotspot/os_cpu/bsd_zero/os_bsd_zero.cpp','Generic Zero signal handler returns false for unhandled native faults; PC rewrite remains ShouldNotCallThis'),
    ('src/hotspot/os/posix/safefetch_sigjmp.cpp','Zero SafeFetch uses per-thread jump buffers with sigsetjmp/longjmp instead of saved-PC rewriting'),
    ('src/hotspot/share/runtime/safefetch.hpp','ZERO selects SAFEFETCH_METHOD_SIGSETJMP'),
]
source_audit = []
for relative, finding in audit_sources:
    path = root/'.deps/openjdk17-bsd'/relative
    source_audit.append({'path':str(path),'sha256':sha(path),'finding':finding,
        'url':f'https://github.com/battleblow/jdk17u/blob/{source_commit}/{relative}'})
report = {'schema':1,'status':'compiled','target':'x86_64-pc-freebsd12-elf / OpenOrbis 0.5.4',
    'consoleTested':False,'javaExecuted':False,'vmInitializationEnabled':False,
    'sourceCommit':source_commit,'checks':checks,'compileCommands':commands,
    'inputs':[{'path':str(path),'sha256':sha(path)} for path in inputs],
    'object':{'path':str(obj),'sha256':sha(obj)}, 'llvmIr':{'path':str(ir),'sha256':sha(ir)},
    'upstreamAudit':source_audit,
    'primaryAbiReferences':[
        'https://github.com/freebsd/freebsd-src/blob/releng/9.0/lib/libc/gen/sigsetops.c',
        'https://github.com/freebsd/freebsd-src/blob/releng/9.0/sys/sys/signalvar.h',
        'https://github.com/OpenOrbis/musl/blob/master/src/signal/sigemptyset.c',
        'https://github.com/OpenOrbis/musl/blob/master/src/signal/sigfillset.c'],
    'scope':'Complete four-word POSIX mask interposition and bounded SIGUSR2 preflight; queries fault actions without generating faults',
    'limitations':['No full HotSpot VM or Java execution','No saved-context writes, FP-state or alternate-stack claims',
        'SDK imports native sigsetjmp but static siglongjmp uses musl longjmp without restoring masks; separately compiled owned pair is recorded in openjdk-zero-signals-jump-reference.json and still needs console checks before claiming Zero SafeFetch recovery']}
(root/'artifacts/openjdk-zero-signals-build.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'PASS: {len(checks)} native symbol/full-mask checks; target object compiled')
