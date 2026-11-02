"""Compile and strictly link the independent Orbis memory audit adapter."""
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / 'build/openjdk-memory-audit'
out.mkdir(parents=True, exist_ok=True)
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
source = root / 'native/openjdk/orbis_memory_audit.cpp'
header = source.with_suffix('.h')
target = out / 'orbis_memory_audit.o'
library = out / 'libmemory-audit-link-check.so'
archive = out / 'libmemory-audit.a'

def execute(command, log):
    result = subprocess.run([str(v) for v in command], text=True, capture_output=True,
                            encoding='utf-8', errors='replace')
    log.write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise SystemExit(f'Native memory audit failed; see {log}')
    return [str(v) for v in command]

compile_command = execute([llvm/'clang++.exe', '--target=x86_64-pc-freebsd12-elf',
    '-std=c++17', '-O2', '-g', '-fPIC', '-fno-exceptions', '-fno-rtti', '-nostdinc++',
    '-isysroot', sdk, '-isystem', sdk/'include', '-c', source, '-o', target], out/'compile.log')
archive_command = execute([llvm/'llvm-ar.exe', 'rcs', archive, target], out/'archive.log')
link_command = execute([llvm/'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined',
    target, '-L'+str(sdk/'lib'), '-lc', '-lkernel', '-o', library], out/'strict-link.log')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'schema':1, 'status':'compiled_and_strict_linked', 'source':str(source),
    'sourceSha256':sha(source), 'header':str(header), 'headerSha256':sha(header),
    'object':str(target), 'objectSha256':sha(target), 'archive':str(archive),
    'archiveSha256':sha(archive), 'linkCheck':str(library), 'linkCheckSha256':sha(library),
    'compileCommand':compile_command, 'archiveCommand':archive_command, 'linkCommand':link_command,
    'consoleTested':False, 'javaExecuted':False,
    'scope':'Read-only numeric sysctl candidate queries and two bounded, owned 32-MiB mapping contracts',
    'sources':[
        'https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/sys/sysctl.h',
        'https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/kern/kern_mib.c',
        'https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/sys/mman.h',
        'https://raw.githubusercontent.com/OpenOrbis/musl/master/src/mman/mmap.c']}
(out/'build-evidence.json').write_text(json.dumps(report,indent=2)+'\n')
(root/'artifacts/openjdk-memory-audit-build.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: independent Orbis memory audit compiled and linked with no undefined imports')
