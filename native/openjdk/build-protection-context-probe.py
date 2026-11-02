"""Build a new 1.15 probe while preserving hardware-tested 1.12--1.14 inputs."""
import hashlib
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
native=root/'native/openjdk'
out=root/'build/openjdk-protection-context-probes'; out.mkdir(exist_ok=True)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
base=root/'build/openjdk-context-probes/context_probe.cpp'
receipt=json.loads((root/'artifacts/openjdk-context-probes-build.json').read_text())
if sha(base)!=receipt['overlay']['generatedSha256']: raise ValueError('Frozen 1.12 source changed')
extension=native/'protection_context.cpp.inc'
text=base.read_text().split('// Original read-only mapping validation, outside the signal handler.')[0]
text=text.replace('#include "context_probe.h"','#include "protection_context_probe.h"')+'\n'+extension.read_text()
generated=out/'protection_context_probe.cpp'; generated.write_text(text)
compiler=root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
sdk=root/'.deps/openorbis-0.5.4'
units=[]
for source,header in ((native/'orbis_pool_probe.cpp',native/'orbis_pool_probe.h'),(generated,native/'protection_context_probe.h')):
 obj=out/(source.stem+'.o')
 command=list(map(str,[compiler,'--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-D_GNU_SOURCE=1','-fPIC','-fno-stack-protector','-fno-exceptions','-fno-rtti','-isysroot',sdk,'-isystem',sdk/'include','-I',native,'-c',source,'-o',obj]))
 result=subprocess.run(command,capture_output=True,text=True); (out/(source.stem+'.log')).write_text(result.stdout+result.stderr); result.check_returncode()
 units.append({'path':str(obj),'sha256':sha(obj),'source':str(source),'sourceSha256':sha(source),'header':str(header),'headerSha256':sha(header),'command':command})
overlay={'source':str(base),'sourceSha256':sha(base),'extension':str(extension),'extensionSha256':sha(extension),'generated':str(generated),'generatedSha256':sha(generated),'candidateMcontextOffset':64,'baseAppVersion':'1.12'}
report={'schema':1,'status':'compiled','objects':units,'overlay':overlay,'consoleTested':False,'javaExecuted':False,'scope':'Independent controlled-signal/restoration, context prefix, guarded executable ranges, and exact module ABI rejection'}
data=json.dumps(report,indent=2)+'\n'
(out/'build-evidence.json').write_text(data); (root/'artifacts/openjdk-protection-context-build.json').write_text(data)
print(json.dumps({'status':'compiled','consoleTested':False,'objects':len(units)}))
