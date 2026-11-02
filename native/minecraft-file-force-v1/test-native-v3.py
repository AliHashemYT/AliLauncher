"""Actual target-generated JNI bodies; injected system errors/layout corruption."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-file-force-native-reference-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-file-force-native-v1.json';build=json.loads(bp.read_text());out=Path('D:/PS4-Java-Builds/minecraft-file-force-native-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,expected=None):
  v=binding(p);assert expected is None or v==expected;assert v['path'] not in inputs or inputs[v['path']]==v;inputs[v['path']]=v;return v
 bind(__file__);bind(bp)
 for row in build['inputs']:bind(row['path'],row)
 helper=ROOT/'native/openjdk/prepare-source.py';spec=importlib.util.spec_from_file_location('file_force_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
 env=dict(os.environ);env['PATH']=str(JDK/'bin')+os.pathsep+str(LLVM)+os.pathsep+env.get('PATH','')
 for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
 def run(c,name):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,capture_output=True,text=True,env=env,timeout=120);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);return r.stdout
 header=Path(build['generatedHeader']['path']).parent;newheaders=Path(build['generatedKeyHeader']['path']).parent
 prefix='''#include <errno.h>
#include <stdint.h>
#include "jni.h"
#include "jni_util.h"
#include "nio.h"
jint fdval(JNIEnv*,jobject);
#include "sun_nio_ch_FileDispatcherImpl.h"
#include "java_lang_Long.h"
#include "native_lock.h"
#undef EAGAIN
#define EAGAIN 35
#define SEEK_SET 0
#define F_SETLK64 12
#define F_SETLKW64 13
#define F_RDLCK 1
#define F_WRLCK 3
#define F_UNLCK 2
#define off64_t int64_t
int ref_ftruncate(int,int64_t);
#define ftruncate64 ref_ftruncate
'''
 original=Path(build['source']['path']).read_text();text=original.split('*/',1)[0]+'*/\n'+prefix+extract.extract_function(original,'static jlong\nhandle(')+'\n'
 for row in build['jniMethods']:
  if 'FileDispatcherImpl' in row['symbol']:text+='JNIEXPORT '+('void' if row['symbol'].endswith('release0') else 'jint')+' JNICALL\n'+extract.extract_function(original,row['symbol']+'(')+'\n'
 force=out/'file_force_lock_reference.c';force.write_text(text);bind(force)
 key_original=Path(build['fileKeySource']['path']);bind(key_original,build['fileKeySource']);key=out/'file_key_reference.c';key.write_text(key_original.read_text().replace('#include "nio_util.h"','jint fdval(JNIEnv*,jobject);'));bind(key)
 flags=[]
 for p in (HERE,JDK/'include',JDK/'include/win32',header,newheaders,ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/libjava',ROOT/'.deps/openjdk17-bsd/src/java.base/windows/native/libjava',ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/libnio/ch',ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/libnio/ch',ROOT/'.deps/openjdk17-bsd/src/hotspot/share/include',ROOT/'.deps/openjdk17-bsd/src/hotspot/os/windows/include'):flags+=['-I',p]
 run([JDK/'bin/javac.exe','-d',out/'fixture-classes',HERE/'FileKeyFields.java'],'compile-fixture-fields');bind(HERE/'FileKeyFields.java')
 sources=[force,key,HERE/'native_lock.cpp',HERE/'file_identity.cpp',HERE/'reference_fixture-v3.cpp'];objects=[]
 for source in sources:
  bind(source);obj=out/(source.stem+'.o');cpp=source.suffix=='.cpp';run([LLVM/('clang++.exe' if cpp else 'clang.exe'),'-std='+('c++17' if cpp else 'c11'),'-O2','-g',*flags,'-c',source,'-o',obj],'compile-'+source.stem);bind(obj);objects.append(obj)
 exe=out/'reference.exe';run([LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe);bind(JDK/'bin/server/jvm.dll');text=run([exe,JDK/'bin/server/jvm.dll',out/'fixture-classes'],'execute');m=re.search(r'FILE_FORCE_NATIVE_REFERENCE_PASS checks=(\d+) create=0 destroy=0',text);assert m
 for row in list(inputs.values()):assert binding(row['path'])==row
 result=dict(schema=1,status='pinned_force_truncate_lock_filekey_bodies_passed_real_desktop_jni',build=bind(bp),checks=int(m[1]),nativeBindings=build['nativeBindings'],source=bind(HERE/'reference_fixture-v3.cpp'),test=bind(__file__),fileKeyFieldFixture=bind(HERE/'FileKeyFields.java'),fileKeyTargetClassExecuted=False,commands=commands,inputs=list(inputs.values()),outputDirectory=str(out),actualDesktopJniExecuted=True,platformCallsInjected=True,exceptionMessageHelperInjected=True,bsdEagainTestValue=35,nativeFlockLayoutAndFlagsChecked=True,forceBothModesCallFsync=True,lockInterruptedMarker=2,forceInterruptedMarker=-3,fileKeyUnsignedIdentityChecked=True,canaryFailuresRejected=True,metadataFailuresBeforePublish=True,consoleTested=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(str(target))
if __name__=='__main__':main()
