"""Compile and execute the actual query adapter with clearly labelled fixtures."""
import hashlib
import json
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-ps4/memory-reference'
out.mkdir(exist_ok=True)
exe = out / 'reference.exe'
command = [str(root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'),
           '-std=c++17', '-O2', '-static', str(native / 'orbis_memory.cpp'),
           str(native / 'memory_reference.cpp'), '-o', str(exe)]
compile = subprocess.run(command, capture_output=True, text=True)
(out / 'compile.log').write_text(compile.stdout + compile.stderr)
compile.check_returncode()
result = subprocess.run([str(exe)], capture_output=True)
report = {'schema': 1, 'evidence': 'desktop-fixture-boundary-tests',
          'status': 'passed' if result.returncode == 0 else 'failed',
          'exitCode': result.returncode, 'consoleTested': False, 'javaExecuted': False,
          'cases': ['valid 64-bit values', 'unsupported queries never estimate RAM', '32-bit legacy node fallback',
                    'malformed widths', 'canary corruption', 'required counter denial',
                    'optional absent counters', 'counter overflow', 'zero physical RAM', 'null outputs'],
          'adapterSha256': hashlib.sha256((native / 'orbis_memory.cpp').read_bytes()).hexdigest(),
          'fixtureSha256': hashlib.sha256((native / 'memory_reference.cpp').read_bytes()).hexdigest(),
          'compileCommand': command}
(root / 'artifacts/openjdk-memory-reference.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'consoleTested': False, 'javaExecuted': False}))
result.check_returncode()
