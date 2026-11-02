"""Exercise real probe cleanup/error paths with injected desktop imports."""
import hashlib
import json
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[2]
out = root / 'build/openjdk-os-probes/reference'; out.mkdir(exist_ok=True)
native = root / 'native/openjdk'
exe = out / 'signal-reference.exe'
command = [str(root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'), '-std=c++17',
    '-O2', '-static', '-DPS4JVM_SIGNAL_REFERENCE=1', str(native / 'orbis_signal_probe.cpp'),
    str(native / 'signal_reference.cpp'), '-o', str(exe)]
compiled = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compiled.stdout + compiled.stderr)
compiled.check_returncode()
result = subprocess.run([str(exe)], capture_output=True)
report = {'schema': 1, 'status': 'passed' if result.returncode == 0 else 'failed',
    'evidence': 'desktop-injected-boundary-tests', 'consoleTested': False, 'nativeSignalDelivered': False,
    'cases': ['successful model delivery and restore', 'action stub rejected', 'canary corruption rejected',
        'owned action preserved', 'mask stub rejected', 'installation failure restores mask',
        'read-back mismatch prevents send', 'timeout retains callback', 'send failure retains callback',
        'context mismatch rejected and restored', 'null output rejected'],
    'probeSourceSha256': hashlib.sha256((native / 'orbis_signal_probe.cpp').read_bytes()).hexdigest(),
    'fixtureSha256': hashlib.sha256((native / 'signal_reference.cpp').read_bytes()).hexdigest(),
    'compileCommand': command, 'exitCode': result.returncode}
(root / 'artifacts/openjdk-signal-reference.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'consoleTested': False, 'nativeSignalDelivered': False}))
result.check_returncode()
