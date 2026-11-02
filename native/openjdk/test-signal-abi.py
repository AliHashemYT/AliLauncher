"""Verify the signal boundary as compiled with the actual Orbis SDK sysroot."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
root = Path(__file__).resolve().parents[2]
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
out = root / 'build/openjdk-signal-abi'
out.mkdir(parents=True, exist_ok=True)
expected = {'SIGBUS':10, 'SIGSYS':12, 'SIGUSR1':30, 'SIGUSR2':31, 'SIGCHLD':20,
    'SIG_BLOCK':1, 'SIG_UNBLOCK':2, 'SIG_SETMASK':3, 'SA_SIGINFO':64, 'SA_ONSTACK':1,
    'SA_RESTART':2, 'SA_RESETHAND':4, 'SA_NODEFER':16, 'SA_NOCLDSTOP':8,
    'SA_NOCLDWAIT':32, 'NSIG':32, 'SI_USER':65537, 'SI_LWP':65543,
    'maskBytes':16, 'actionBytes':32, 'actionFlagsOffset':8, 'actionMaskOffset':12,
    'infoAddrOffset':24}
expressions = {key:key for key in expected}
expressions.update(maskBytes='sizeof(sigset_t)', actionBytes='sizeof(struct sigaction)',
    actionFlagsOffset='offsetof(struct sigaction, sa_flags)',
    actionMaskOffset='offsetof(struct sigaction, sa_mask)', infoAddrOffset='offsetof(siginfo_t, si_addr)')
source = out / 'values.cpp'
source.write_text('#include "orbis_declared_compat.h"\n' + '\n'.join(
    f'extern "C" const unsigned long ps4j_abi_{name} = {expr};' for name, expr in expressions.items()) + '\n')
ir = out / 'values.ll'
command = [str(llvm/'clang++.exe'), '--target=x86_64-pc-freebsd12-elf', '-std=c++14', '-D_GNU_SOURCE=1',
    '-isysroot', str(sdk), '-isystem', str(sdk/'include'), '-I', str(root/'native/openjdk/include'),
    '-S', '-emit-llvm', str(source), '-o', str(ir)]
subprocess.run(command, check=True, capture_output=True, text=True)
actual = {key:int(value) for key,value in re.findall(r'@ps4j_abi_(\w+) = .*?constant i64 (\d+)', ir.read_text())}
assert actual == expected, (actual, expected)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
report = {'schema':1, 'status':'passed', 'checks':len(expected), 'values':actual,
    'command':command, 'inputs':[{'path':str(p),'sha256':sha(p)} for p in (
        root/'native/openjdk/include/orbis_hotspot_signal_abi.h',
        root/'native/openjdk/include/orbis_declared_compat.h', sdk/'include/signal.h', sdk/'include/bits/alltypes.h')],
    'consoleTested':False, 'javaExecuted':False,
    'scope':'Target compiler constants/layout agreement; no full signal ABI or fault recovery proof'}
(root/'artifacts/openjdk-signal-abi-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'PASS: {len(expected)} compiled Orbis signal constants/layout checks')
