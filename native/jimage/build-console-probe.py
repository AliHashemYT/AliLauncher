"""Build a labelled data-only desktop image fixture and real Orbis reader probe."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / 'build/jimage-ps4'
jdk = root / '.deps/jdk-17.0.16+8'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
sdk = root / '.deps/openorbis-0.5.4'
generated = out / 'generated'
commands = []
env = os.environ.copy()
for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS'): env.pop(key, None)

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def run(command, name):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True, env=env, timeout=90)
    (out / (name + '.log')).write_text(result.stdout + result.stderr)
    commands.append({'name': name, 'command': list(map(str, command)), 'exitCode': result.returncode})
    if result.returncode: raise RuntimeError(name + ' failed')

reader = json.loads((out / 'build-evidence.json').read_text())
if reader['status'] != 'compiled_and_strict_linked' or sha(Path(reader['archive'])) != reader['archiveSha256']:
    raise ValueError('Reader archive does not match build evidence')
fixture = out / ('fixture-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
run([jdk / 'bin/jlink.exe', '-J-Xmx512m', '--module-path', jdk / 'jmods', '--add-modules', 'java.base',
     '--strip-debug', '--compress=2', '--no-header-files', '--no-man-pages', '--output', fixture], 'fixture-jlink')
image = fixture / 'lib/modules'
extracted = fixture / 'extracted'
run([jdk / 'bin/jimage.exe', 'extract', '--include', 'glob:**/java/lang/Object.class',
     '--dir', extracted, image], 'fixture-extract')
object = (extracted / 'java.base/java/lang/Object.class').read_bytes()
header = generated / 'image_fixture.h'
header.write_text('// Genuine data-only class fixture; no Java execution or Orbis image compatibility implied.\n'
                  'static const int64_t ps4jvm_fixture_image_bytes = ' + str(image.stat().st_size) + ';\n'
                  'static const unsigned char ps4jvm_fixture_object[] = {' + ','.join(map(str, object)) + '};\n')
probe = out / 'console_probe.o'
flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g', '-fPIC', '-fno-exceptions',
         '-fno-rtti', '-fno-stack-protector', '-isysroot', sdk, '-isystem', sdk / 'include',
         '-I', generated, '-I', root / '.deps/openjdk17-bsd/src/java.base/share/native/libjimage',
         '-I', root / '.deps/openjdk17-bsd/src/java.base/share/native/include',
         '-I', root / '.deps/openjdk17-bsd/src/java.base/unix/native/include']
run([llvm / 'clang++.exe', *flags, '-c', root / 'native/jimage/console_probe.cpp', '-o', probe], 'console-probe')
memory = out / 'memory_probe.o'
run([llvm / 'clang++.exe', *flags, '-c', root / 'native/openjdk/orbis_memory.cpp', '-o', memory], 'console-memory')
notice = out / 'fixture-notices.txt'
text = ('OpenJDK 17.0.16+8 desktop java.base image: READ-ONLY DIAGNOSTIC FIXTURE, not an Orbis runtime.\n'
        'Source: https://github.com/adoptium/temurin17-binaries/releases/tag/jdk-17.0.16%2B8\n'
        'Corresponding source: https://github.com/openjdk/jdk17u/tree/jdk-17.0.16%2B8\n')
for license in sorted((fixture / 'legal/java.base').iterdir()):
    if license.is_file(): text += '\n\n' + license.name + '\n' + license.read_text(encoding='utf-8')
notice.write_text(text, encoding='utf-8')
inputs = ['native/jimage/console_probe.cpp', 'native/jimage/console_probe.h',
          'native/openjdk/orbis_file_stat.h', 'native/openjdk/orbis_memory.cpp', 'native/openjdk/orbis_memory.h']
report = {'schema': 1, 'status': 'compiled', 'scope': 'Target stat/image reader plus read-only class fixture; no Java execution',
          'consoleTested': False, 'nativePlay': False, 'readerArchiveSha256': reader['archiveSha256'],
          'fixture': {'path': str(image), 'sha256': sha(image), 'bytes': image.stat().st_size,
                      'orbisRuntimeCompatible': False, 'objectBytes': len(object),
                      'objectSha256': hashlib.sha256(object).hexdigest(), 'generatedHeaderSha256': sha(header)},
          'probe': {'path': str(probe), 'sha256': sha(probe)}, 'memory': {'path': str(memory), 'sha256': sha(memory)},
          'notice': {'path': str(notice), 'sha256': sha(notice)},
          'inputs': [{'path': name, 'sha256': sha(root / name)} for name in inputs], 'commands': commands}
data = json.dumps(report, indent=2) + '\n'
(out / 'console-probe-build.json').write_text(data)
(root / 'artifacts/jimage-console-probe-build.json').write_text(data)
print(json.dumps({k: v for k, v in report.items() if k not in ('commands', 'inputs')}, indent=2))
