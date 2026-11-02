"""Generate a recorded context experiment, preserving the console-tested 1.11 probe."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-context-probes'; out.mkdir(exist_ok=True)
sdk = root / '.deps/openorbis-0.5.4'
compiler = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


original = native / 'orbis_signal_probe.cpp'
base = json.loads((root / 'artifacts/openjdk-os-probes-console.json').read_text())
record = next(obj for obj in base['objects'] if Path(obj['source']) == original)
if sha(original) != record['sourceSha256']:
    raise ValueError('Preserve the original console-tested source before this experiment')
text = original.read_text(encoding='utf-8')
replacements = [
    ('#include "orbis_signal_probe.h"', '#include "context_probe.h"'),
    ('ps4jvm_signal_probe(', 'ps4jvm_candidate_signal_probe('),
    ('volatile uint64_t saved_pc', 'volatile uint64_t saved_cs = 0, saved_ss = 0;\nvolatile uint64_t saved_pc'),
    ('saved_pc = words[22]; // 16-byte uc_sigmask + mc_rip offset 160',
     'saved_pc = words[28]; // Candidate mcontext offset 64 + mc_rip offset 160'),
    ('saved_sp = words[25]; // 16-byte uc_sigmask + mc_rsp offset 184',
     'saved_sp = words[31]; // Candidate mcontext offset 64 + mc_rsp offset 184'),
    ('context_length = words[27]; // 16-byte uc_sigmask + mc_len offset 200',
     'context_length = words[33]; // Candidate mcontext offset 64 + mc_len offset 200\n'
     '        saved_cs = words[29]; saved_ss = words[32];'),
    ('saved_pc = saved_sp = context_length = 0;', 'saved_pc = saved_sp = context_length = saved_cs = saved_ss = 0;'),
    ('context_length == 800 && saved_pc &&',
     'context_length >= 208 && context_length <= 4096 && context_length % 16 == 0 &&\n'
     '        saved_cs == 0x43 && saved_ss == 0x3b && saved_pc &&'),
]
for before, after in replacements:
    if text.count(before) != 1:
        raise ValueError('Context overlay anchor is not unique: ' + before)
    text = text.replace(before, after)
extension = native / 'context_mapping.cpp.inc'
text += '\n' + extension.read_text(encoding='utf-8')
generated = out / 'context_probe.cpp'
generated.write_text(text, encoding='utf-8')
overlay = {'source': str(original), 'sourceSha256': sha(original),
    'hardwareBaseRunId': base['runId'], 'generated': str(generated), 'generatedSha256': sha(generated),
    'extension': str(extension), 'extensionSha256': sha(extension),
    'replacements': [{'before': before, 'after': after} for before, after in replacements],
    'candidateMcontextOffset': 64,
    'primaryComparison': 'https://github.com/orbis-ports/orbis-compat/blob/master/src/orbis_boot.cpp',
    'consoleContextVerified': False}
(out / 'overlay.json').write_text(json.dumps(overlay, indent=2) + '\n')
units = []
for source, header, name in ((native / 'orbis_pool_probe.cpp', native / 'orbis_pool_probe.h', 'orbis_pool_probe'),
                              (generated, native / 'context_probe.h', 'context_probe')):
    target = out / (name + '.o')
    command = list(map(str, [compiler, '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g',
        '-D_GNU_SOURCE=1', '-fPIC', '-fno-stack-protector', '-fno-exceptions', '-fno-rtti',
        '-isysroot', sdk, '-isystem', sdk / 'include', '-I', native, '-c', source, '-o', target]))
    result = subprocess.run(command, capture_output=True, text=True)
    (out / (name + '.log')).write_text(result.stdout + result.stderr)
    result.check_returncode()
    units.append({'path': str(target), 'sha256': sha(target), 'source': str(source), 'sourceSha256': sha(source),
        'header': str(header), 'headerSha256': sha(header), 'command': command})
report = {'schema': 1, 'status': 'compiled', 'objects': units, 'overlay': overlay,
    'consoleTested': False, 'javaExecuted': False,
    'scope': 'Controlled self-signal register-prefix, native stack and executable mapping validation; no context writes/faults'}
data = json.dumps(report, indent=2) + '\n'
(out / 'build-evidence.json').write_text(data)
(root / 'artifacts/openjdk-context-probes-build.json').write_text(data)
print(json.dumps({'status': 'compiled', 'contextOffsetBytes': 64, 'consoleTested': False}))
