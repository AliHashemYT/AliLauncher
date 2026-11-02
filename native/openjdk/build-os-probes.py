"""Compile native pool and controlled self-signal probes, without enabling Java."""
import hashlib
import json
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[2]
out = root / 'build/openjdk-os-probes'; out.mkdir(exist_ok=True)
sdk = root / '.deps/openorbis-0.5.4'
compiler = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
units = []
for name in ('orbis_pool_probe', 'orbis_signal_probe'):
    source = root / ('native/openjdk/' + name + '.cpp')
    target = out / (name + '.o')
    command = [str(x) for x in [compiler, '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g',
        '-D_GNU_SOURCE=1', '-fPIC', '-fno-stack-protector', '-fno-exceptions', '-fno-rtti',
        '-isysroot', sdk, '-isystem', sdk / 'include', '-c', source, '-o', target]]
    result = subprocess.run(command, capture_output=True, text=True)
    (out / (name + '.log')).write_text(result.stdout + result.stderr)
    result.check_returncode()
    units.append({'path': str(target), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'source': str(source), 'sourceSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'header': str(source.with_suffix('.h')), 'headerSha256': hashlib.sha256(source.with_suffix('.h').read_bytes()).hexdigest(),
        'command': command})
report = {'schema': 1, 'status': 'compiled', 'objects': units, 'consoleTested': False, 'javaExecuted': False,
    'scope': 'Read-only native memory pool queries and controlled SIGUSR1 self-delivery; no deliberate faults or context writes'}
data = json.dumps(report, indent=2) + '\n'
(out / 'build-evidence.json').write_text(data)
(root / 'artifacts/openjdk-os-probes-build.json').write_text(data)
print(json.dumps({'status': 'compiled', 'objects': len(units), 'consoleTested': False}))
