"""Compile the cached Orbis java_props replacement with pinned upstream ABI."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / 'build/libjava-properties'
out.mkdir(parents=True, exist_ok=True)
sdk = root / '.deps/openorbis-0.5.4'
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
upstream = root / '.deps/openjdk17-bsd'
lock = json.loads((root/'native/openjdk/source.lock.json').read_text())
actual_commit = subprocess.run(['git','-c','safe.directory='+str(upstream),'-C',str(upstream),
    'rev-parse','HEAD'],check=True,text=True,capture_output=True).stdout.strip()
if actual_commit != lock['commit']: raise SystemExit('Unexpected OpenJDK source commit')
source = root / 'native/libjava/orbis_properties.c'
header = source.with_suffix('.h')
includes = [upstream / p for p in ('src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava',
    'src/java.base/share/native/include', 'src/java.base/unix/native/include',
    'src/hotspot/share/include', 'src/hotspot/os/posix/include')]
target = out / 'orbis_properties.o'
archive = out / 'liborbis-properties.a'
command = [str(llvm/'clang.exe'), '--target=x86_64-pc-freebsd12-elf', '-std=c11', '-O2',
    '-g', '-fPIC', '-fno-stack-protector', '-D__ORBIS__=1', '-D_GNU_SOURCE=1',
    '-D_ALLBSD_SOURCE=1', '-isysroot', str(sdk), '-isystem', str(sdk/'include')]
for directory in includes: command += ['-I', str(directory)]
command += ['-c', str(source), '-o', str(target)]
result = subprocess.run(command,text=True,capture_output=True)
(out/'compile.log').write_text(result.stdout+result.stderr)
if result.returncode: raise SystemExit('Properties compilation failed: '+str(out/'compile.log'))
subprocess.run([str(llvm/'llvm-ar.exe'),'rcs',str(archive),str(target)],check=True,capture_output=True)
nm = subprocess.run([str(llvm/'llvm-nm.exe'),'-u',str(target)],check=True,text=True,capture_output=True)
imports = sorted(set(re.findall(r'\bU (\S+)', nm.stdout)))
expected = {'JNU_NewStringPlatform','JNU_ThrowByName','__error','__errno_location','getcwd','memcpy','memset',
            'ps4jvm_io_stat','strlen','sysctlbyname'}
if set(imports)-expected: raise SystemExit('Unexpected production import(s): '+str(set(imports)-expected))
defined = subprocess.run([str(llvm/'llvm-nm.exe'),'--defined-only',str(target)],check=True,text=True,capture_output=True)
exports = sorted(set(re.findall(r'\bT (\S+)',defined.stdout)))
expected_exports = {'GetJavaProperties','GetStringPlatform','ps4jvm_configure_properties','ps4jvm_get_properties_report'}
if set(exports) != expected_exports: raise SystemExit('Properties adapter exports differ: '+str(exports))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'schema':1,'status':'compiled_native_adapter','target':'ps4','sourceCommit':actual_commit,
    'source':str(source),'sourceSha256':sha(source),'header':str(header),'headerSha256':sha(header),
    'object':str(target),'objectSha256':sha(target),'archive':str(archive),'archiveSha256':sha(archive),
    'command':command,'imports':imports,'exports':exports,'consoleTested':False,'javaExecuted':False,
    'abiInputs':[{'path':str(p),'sha256':sha(p)} for p in (
        upstream/'src/java.base/share/native/libjava/java_props.h',
        upstream/'src/java.base/share/native/libjava/System.c',
        upstream/'src/java.base/unix/native/libjava/java_props_md.c',
        root/'native/libjava/orbis_io.h')],
    'scope':'Replacement GetJavaProperties/GetStringPlatform compiled against exact upstream java_props_t; integration/runtime execution pending'}
(out/'build-evidence.json').write_text(json.dumps(report,indent=2)+'\n')
(root/'artifacts/libjava-properties-build.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: Orbis platform-properties replacement compiled against pinned libjava ABI')
