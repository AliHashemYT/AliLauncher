"""Generate a sorted table of actual statically compiled libjava JNI addresses."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

root=Path(__file__).resolve().parents[2]
build=json.loads((root/'artifacts/libjava-embedded-build.json').read_text())
sha=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
archive=Path(build['archive'])
if not build.get('staticNative') or sha(archive)!=build['archiveSha256'] or build['compiledUnits']!=build['selectedUnits']:
    raise ValueError('Require a complete, hash-matched upstream STATIC_BUILD library')
llvm=root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
sdk=root/'.deps/openorbis-0.5.4'
result=subprocess.run([str(llvm/'llvm-nm.exe'),'--defined-only','--just-symbol-name',str(archive)],
                      capture_output=True,text=True,check=True)
defined=set(result.stdout.splitlines())
symbols=sorted(name for name in defined if re.fullmatch(r'Java_[A-Za-z0-9_]+',name) or name=='JNI_OnLoad_java')
if 'JNI_OnLoad_java' not in symbols or set(build['jniExports'])!=set(symbols)-{'JNI_OnLoad_java'}:
    raise ValueError('Static table must include exactly the compiled JNI exports and real OnLoad')
out=root/'build/openjdk-embedded-ps4'; out.mkdir(parents=True,exist_ok=True)
source=out/'builtin-java-table.cpp'
text='#include "orbis_builtin_java.h"\n'
# Assembly aliases only take the addresses of existing compiled functions. No
# wrong-signature declaration is called, and no mock JNI function is generated.
for i,name in enumerate(symbols):
    text+=f'extern "C" void builtin_symbol_{i}(void) __asm__("{name}");\n'
text+='static const Ps4jvmBuiltinSymbol table[] = {\n'
text+=''.join(f'  {{"{name}", &builtin_symbol_{i}}},\n' for i,name in enumerate(symbols))
text+='};\nextern "C" int ps4jvm_register_compiled_java() {\n'
text+='  return ps4jvm_register_builtin_java(table, sizeof(table)/sizeof(table[0]));\n}\n'
source.write_text(text)
obj=out/'builtin-java-table.o'
command=[str(llvm/'clang++.exe'),'--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-fPIC',
         '-fno-stack-protector','-fno-exceptions','-fno-rtti','-isysroot',str(sdk),'-isystem',str(sdk/'include'),
         '-I',str(root/'native/openjdk'),'-c',str(source),'-o',str(obj)]
compiled=subprocess.run(command,capture_output=True,text=True)
(out/'builtin-table-compile.log').write_text(compiled.stdout+compiled.stderr)
compiled.check_returncode()
report={'schema':1,'status':'compiled','archive':str(archive),'archiveSha256':sha(archive),
        'source':str(source),'sourceSha256':sha(source),'object':str(obj),'objectSha256':sha(obj),
        'symbolCount':len(symbols),'symbols':symbols,'compileCommand':command,
        'jniExecuted':False,'javaExecuted':False,'consoleTested':False,
        'scope':'Addresses of actual target STATIC_BUILD libjava JNI functions; not mock implementations or execution proof'}
(root/'artifacts/openjdk-builtin-java-build.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'compiled','symbols':len(symbols),'jniExecuted':False}))
