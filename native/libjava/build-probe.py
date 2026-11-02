"""Link only real libjava descriptor helpers into a diagnostic, without JNI stubs."""
import hashlib
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
native=root/'native/libjava'
out=root/'build/libjava-io-probe'; out.mkdir(exist_ok=True)
sha=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
build=json.loads((root/'artifacts/libjava-native-build.json').read_text())
io=build['ioAdapter']
for key in ('source', 'header', 'object'):
    if sha(Path(io[key])) != io[key+'Sha256']: raise ValueError('I/O adapter hash mismatch: '+key)
overlay=io['overlays'][0]
if sha(Path(overlay['generated'])) != overlay['generatedSha256']: raise ValueError('I/O overlay changed')
unit=next(unit for unit in build['units'] if Path(unit['source']).name=='io_util_md.c')
if not unit['compiled'] or sha(Path(unit['object'])) != unit['objectSha256']: raise ValueError('Compile real descriptor helpers first')
if '-ffunction-sections' not in unit['command']['command']: raise ValueError('JNI methods must be separable; no fake JNI implementations')
objects=[{'path': unit['object'], 'sha256': unit['objectSha256']}, {'path': io['object'], 'sha256': io['objectSha256']}]
sdk=root/'.deps/openorbis-0.5.4'
compiler=root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
for source in (native/'console_probe.cpp', root/'native/openjdk/address_audit.cpp'):
    obj=out/(source.stem+'.o')
    command=list(map(str,[compiler,'--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC',
        '-D_GNU_SOURCE=1','-ffunction-sections','-fdata-sections','-fno-stack-protector','-fno-exceptions','-fno-rtti',
        '-isysroot',sdk,'-isystem',sdk/'include','-c',source,'-o',obj]))
    result=subprocess.run(command,capture_output=True,text=True)
    (out/(source.stem+'.log')).write_text(result.stdout+result.stderr)
    result.check_returncode()
    objects.append({'path':str(obj),'sha256':sha(obj),'source':str(source),'sourceSha256':sha(source),
        'header':str(source.with_suffix('.h')),'headerSha256':sha(source.with_suffix('.h')),'command':command})
report={'schema':1,'status':'compiled','objects':objects,'adapter':io,'upstreamUnit':unit,
    'notice':build['sourceNotices'],'consoleTested':False,'jniExecuted':False,
    'scope':'Seven native file-operation cases using actual OpenJDK descriptor helpers; BSD ioctl separately reported; read-only address audit'}
data=json.dumps(report,indent=2)+'\n'
(out/'build-evidence.json').write_text(data)
(root/'artifacts/libjava-io-probe-build.json').write_text(data)
print(json.dumps({'status':'compiled','objects':len(objects),'jniExecuted':False}))
