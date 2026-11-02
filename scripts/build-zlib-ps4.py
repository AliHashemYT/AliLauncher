"""Build hash-pinned upstream zlib compression code for Orbis, without host libraries."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

root = Path(__file__).resolve().parents[1]
lock = json.loads((root / 'native/zlib/source.lock.json').read_text(encoding='utf-8'))
archive = root / '.deps/downloads' / ('zlib-' + lock['version'] + '.tar.gz')
archive.parent.mkdir(parents=True, exist_ok=True)
if not archive.exists():
    with urllib.request.urlopen(lock['url'], timeout=30) as response, archive.open('wb') as target:
        shutil.copyfileobj(response, target)
if hashlib.sha256(archive.read_bytes()).hexdigest() != lock['sha256']:
    raise ValueError('zlib source SHA256 mismatch')
source = root / '.deps' / ('zlib-' + lock['version'])
if not (source / 'zlib.h').exists():
    with tarfile.open(archive) as tar:
        prefix = source.name + '/'
        if any(not member.name.startswith(prefix) and member.name != source.name for member in tar.getmembers()):
            raise ValueError('Unexpected zlib archive root')
        tar.extractall(root / '.deps', filter='data')
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
build = root / 'build/zlib-ps4'
build.mkdir(parents=True, exist_ok=True)
include = build / 'include'
include.mkdir(exist_ok=True)
for name in ('zlib.h', 'zconf.h'):
    shutil.copyfile(source / name, include / name)
sources = ('adler32', 'compress', 'crc32', 'deflate', 'infback', 'inffast', 'inflate', 'inftrees',
           'trees', 'uncompr', 'zutil')
flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c11', '-O2', '-g', '-fPIC', '-fno-stack-protector',
         '-isysroot', str(sdk), '-isystem', str(sdk / 'include'), '-I', str(source), '-DHAVE_UNISTD_H=1']
objects = []
for name in sources:
    output = build / (name + '.o')
    subprocess.run([str(llvm / 'clang.exe'), *flags, '-c', str(source / (name + '.c')), '-o', str(output)], check=True)
    if output.read_bytes()[:4] != b'\x7fELF':
        raise ValueError('zlib object is not target ELF')
    objects.append(output)
library = build / 'libz.a'
subprocess.run([str(llvm / 'llvm-ar.exe'), 'rcs', str(library), *map(str, objects)], check=True)
probe = build / 'zlib_probe.o'
subprocess.run([str(llvm / 'clang.exe'), *flags, '-c', str(root / 'native/zlib/zlib_probe.c'), '-o', str(probe)], check=True)
symbols = subprocess.run([str(llvm / 'llvm-nm.exe'), '--defined-only', str(library)], check=True, capture_output=True, text=True).stdout
for name in ('inflate', 'deflate', 'crc32', 'compress2', 'uncompress', 'inflateInit2_', 'deflateInit2_'):
    if not any(line.endswith(' T ' + name) for line in symbols.splitlines()):
        raise ValueError('Missing required zlib symbol: ' + name)
report = {'schema': 1, 'target': 'ps4', 'version': lock['version'], 'sourceSha256': lock['sha256'],
          'status': 'compiled', 'sourceFiles': len(sources), 'library': str(library), 'probeObject': str(probe),
          'librarySha256': hashlib.sha256(library.read_bytes()).hexdigest(), 'consoleTested': False,
          'scope': 'Upstream core zlib only; no gzip file wrappers, JVM or Java ZIP natives'}
(build / 'build-evidence.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
(root / 'artifacts/zlib-native-build.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
