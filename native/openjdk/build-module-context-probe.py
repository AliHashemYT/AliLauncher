"""Build a distinct module-address experiment without replacing the 1.12 artifacts."""
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
native = root / 'native/openjdk'
out = root / 'build/openjdk-module-context-probes'; out.mkdir(exist_ok=True)
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
base = json.loads((root / 'artifacts/openjdk-context-probes-console.json').read_text())
manifest = json.loads((root / 'build/openjdk-context-probes/build-evidence.json').read_text())
if base['objects'] != manifest['objects'] or base['contextOverlay'] != manifest['overlay']:
    raise ValueError('1.12 hardware receipt must match its frozen build')
overlay = manifest['overlay']
for key in ('source', 'generated', 'extension'):
    if sha(Path(overlay[key])) != overlay[key + 'Sha256']:
        raise ValueError('Frozen 1.12 overlay differs: ' + key)
old_extension = Path(overlay['extension']).read_text()
text = Path(overlay['generated']).read_text()
if not text.endswith(old_extension) or text.count('#include "context_probe.h"') != 1:
    raise ValueError('Frozen overlay anchors differ')
extension = native / 'module_context.cpp.inc'
generated = out / 'module_context_probe.cpp'
generated.write_text(text[:-len(old_extension)].replace('#include "context_probe.h"',
    '#include "module_context_probe.h"') + extension.read_text())
new_overlay = {'source': overlay['source'], 'sourceSha256': overlay['sourceSha256'],
    'generated': str(generated), 'generatedSha256': sha(generated),
    'extension': str(extension), 'extensionSha256': sha(extension),
    'hardwareBaseRunId': base['runId'], 'hardwareBaseVersion': '1.12',
    'baseGeneratedSha256': overlay['generatedSha256'], 'candidateMcontextOffset': 64,
    'primaryComparison': 'https://github.com/flatz/ps4_remote_pkg_installer/blob/master/module.c',
    'consoleContextVerified': False}
units = []
sdk = root / '.deps/openorbis-0.5.4'
compiler = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
for source, header, name in ((native / 'orbis_pool_probe.cpp', native / 'orbis_pool_probe.h', 'orbis_pool_probe'),
                            (generated, native / 'module_context_probe.h', 'module_context_probe')):
    obj = out / (name + '.o')
    command = list(map(str, [compiler, '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g',
        '-D_GNU_SOURCE=1', '-fPIC', '-fno-stack-protector', '-fno-exceptions', '-fno-rtti',
        '-isysroot', sdk, '-isystem', sdk / 'include', '-I', native, '-c', source, '-o', obj]))
    result = subprocess.run(command, capture_output=True, text=True)
    (out / (name + '.log')).write_text(result.stdout + result.stderr)
    result.check_returncode()
    units.append({'path': str(obj), 'sha256': sha(obj), 'source': str(source), 'sourceSha256': sha(source),
        'header': str(header), 'headerSha256': sha(header), 'command': command})
report = {'schema': 1, 'status': 'compiled', 'objects': units, 'overlay': new_overlay,
    'consoleTested': False, 'javaExecuted': False,
    'scope': 'Read-only saved PC and control address membership in native executable module segments; no fault recovery'}
data = json.dumps(report, indent=2) + '\n'
(out / 'build-evidence.json').write_text(data)
(root / 'artifacts/openjdk-module-context-build.json').write_text(data)
print(json.dumps({'status': 'compiled', 'consoleTested': False}))
