"""Exercise the derived production registry on PC with injected function addresses."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
def main():
    report_path=ROOT/'artifacts/openjdk-zero-nio-candidate.json'
    report=json.loads(report_path.read_text()); inputs=[]
    def bind(path,sha=None):
        path=Path(path).resolve(); value=hashlib.sha256(path.read_bytes()).hexdigest()
        if sha is not None and sha!=value:raise ValueError('Candidate input changed: '+str(path))
        row={'path':str(path),'sha256':value};inputs.append(row);return row
    bind(__file__);bound_report=bind(report_path)
    for key in ('registrySource','registryObject','tableSource','tableObject','candidate','hotspotArchive'):
        bind(report[key]['path'],report[key]['sha256'])
    if report['staticBindings']!=251 or report['baselineBindingsPreserved']!=246 or report['preservedVmMembers']!=503:
        raise ValueError('Candidate preservation/table count mismatch')
    source=Path(report['tableSource']['path']).read_text()
    import re
    symbols=re.findall(r'\{"([^"\n]+)", [^\n]+\},',source)
    if symbols!=sorted(set(symbols)) or len(symbols)!=251 or not set(report['addedBindings'])<=set(symbols):
        raise ValueError('Candidate native table malformed')
    out=Path('D:/PS4-Java-Builds/zero-nio-registry-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True);fixture=out/'fixture.cpp';exe=out/'fixture.exe'
    fixture.write_text('''#include "orbis_builtin_java.h"
#include "jni_util.h"
#include <stdio.h>
#include <string.h>
extern "C" JNIEXPORT jstring JNICALL JNU_NewStringPlatform(JNIEnv*, const char*) {return nullptr;}
extern "C" const char* GetStringPlatformChars(JNIEnv*, jstring, jboolean*) {return nullptr;}
void fixture_function() {}
static Ps4jvmBuiltinSymbol table[] = {
'''+''.join('{"'+name+'",&fixture_function},\n' for name in symbols)+'''};
int main() {
 int checks=0; void* address=(void*)1;
 #define CHECK(x) do { if(!(x)) {fprintf(stderr,"registry assertion %d\\n",__LINE__);return 1;} ++checks;} while(0)
 CHECK(ps4jvm_builtin_java_handle()==nullptr);
 CHECK(ps4jvm_builtin_java_lookup(nullptr,"JNI_OnLoad_nio",&address)!=0 && !address);
 CHECK(ps4jvm_register_builtin_java(nullptr,251)!=0);
 CHECK(ps4jvm_register_builtin_java(table,0)!=0);
 Ps4jvmBuiltinSymbol bad[]={ {"JNI_OnLoad_fake",&fixture_function} };
 CHECK(ps4jvm_register_builtin_java(bad,1)!=0);
 const char* original=table[0].name;table[0].name=table[1].name;
 CHECK(ps4jvm_register_builtin_java(table,251)!=0);table[0].name=original;
 CHECK(ps4jvm_register_builtin_java(table,251)==0);
 void* handle=ps4jvm_builtin_java_handle();CHECK(handle);
 for(const auto& entry:table) {
   CHECK(ps4jvm_builtin_java_lookup(handle,entry.name,&address)==0 && address==(void*)&fixture_function);
 }
 CHECK(ps4jvm_register_builtin_java(table,251)==0);
 CHECK(ps4jvm_register_builtin_java(table,250)!=0);
 CHECK(ps4jvm_builtin_java_lookup((void*)1,"JNI_OnLoad_nio",&address)!=0 && !address);
 CHECK(ps4jvm_builtin_java_lookup(handle,"JNI_OnLoad_unknown",&address)!=0 && !address);
 CHECK(ps4jvm_builtin_java_lookup(handle,"JNU_NewStringPlatform",&address)==0 && address==(void*)&JNU_NewStringPlatform);
 CHECK(ps4jvm_builtin_java_lookup(handle,"GetStringPlatformChars",&address)==0 && address==(void*)&GetStringPlatformChars);
 printf("NIO_REGISTRY_PASS %d\\n",checks);return 0;
}
''')
    compiler=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe';bind(compiler)
    jdk=ROOT/'.deps/jdk-17.0.16+8';pinned=ROOT/'.deps/openjdk17-bsd'
    includes=[ROOT/'native/openjdk',jdk/'include',jdk/'include/win32',
              pinned/'src/java.base/share/native/libjava',pinned/'src/java.base/windows/native/libjava',
              pinned/'src/hotspot/share/include',pinned/'src/hotspot/os/windows/include']
    for header in (ROOT/'native/openjdk/orbis_builtin_java.h',jdk/'include/jni.h',jdk/'include/win32/jni_md.h',
                   pinned/'src/java.base/share/native/libjava/jni_util.h'):bind(header)
    command=[str(compiler),'-std=c++17','-O2',*[item for path in includes for item in ('-I',str(path))],
             report['registrySource']['path'],str(fixture),'-o',str(exe)]
    built=subprocess.run(command,capture_output=True,text=True,timeout=60)
    (out/'compile.log').write_text(built.stdout+built.stderr)
    if built.returncode:raise ValueError('Registry fixture compilation failed: '+str(out/'compile.log'))
    executed=subprocess.run([str(exe)],capture_output=True,text=True,timeout=15)
    (out/'execute.log').write_text(executed.stdout+executed.stderr)
    if executed.returncode or executed.stdout.strip()!='NIO_REGISTRY_PASS 265':
        raise ValueError('Registry fixture failed: '+str(out/'execute.log'))
    bind(fixture);bind(exe)
    for row in inputs:
        if hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Test input changed')
    result={'schema':1,'status':'passed_pc_registry_only','candidateBuildReport':bound_report,
        'inputs':inputs,'compileCommand':command,'checks':265,'baselineBindingsPreserved':246,
        'staticBindingsVerified':251,'productionRegistryExecuted':True,'functionAddressesInjected':True,
        'actualTargetJniExecuted':False,'consoleTested':False,'javaNioMetadataVerified':False,
        'scope':'Actual derived registry publication and 251 lookups with injected function addresses; strict target table/candidate source bindings. No target JVM or Java NIO provider execution.'}
    (ROOT/'artifacts/openjdk-zero-nio-registry-reference.json').write_text(json.dumps(result,indent=2)+'\n')
    print(executed.stdout.strip())
if __name__=='__main__':main()
