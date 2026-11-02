"""Exercise actual JNI local-frame/error wrapper with injected Java outcomes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-durability-session-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-durability-session-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];inputs=[binding(__file__),binding(HERE/'session.cpp')]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
 def run(c,n):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=60);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=binding(log)));assert r.returncode==0,str(log);return r.stdout
 wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_durability(JNIEnv*,void(*)(const char*));
extern "C" void ps4java_gpu_java_durability_json(FILE*);
static int stages;static void stage(const char*){++stages;}
extern "C" JNIEXPORT jstring JNICALL Java_DurabilitySessionReference_run(JNIEnv* e,jclass){
 int code=ps4java_gpu_java_durability(e,stage),repeat=ps4java_gpu_java_durability(e,stage);FILE* f=tmpfile();if(!f)abort();
 fprintf(f,"{\"code\":%d,\"repeat\":%d,\"stages\":%d",code,repeat,stages);ps4java_gpu_java_durability_json(f);fputs("}",f);fflush(f);long n=ftell(f);if(n<0||n>=1024)abort();rewind(f);char b[1024]={};if(fread(b,1,n,f)!=(size_t)n)abort();fclose(f);return e->NewStringUTF(b);
}''');inputs.append(binding(wrapper));dll=out/'durability-session.dll';run([LLVM/'clang++.exe','-std=c++17','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-production-session')
 driver=out/'DurabilitySessionReference.java';driver.write_text('public class DurabilitySessionReference {static native String run();public static void main(String[] a){System.load(a[0]);System.out.println("SESSION_RESULT "+run());}}');run([JDK/'bin/javac.exe','-d',out/'driver',driver],'compile-driver');inputs.append(binding(driver));cases=[]
 defs=[('success','return 31;','return 39;'),('wrong-mask','return 30;','return 39;'),('wrong-count','return 31;','return 38;'),('run-exception','throw new IllegalStateException("secret-must-not-appear");','return 39;'),('count-exception','return 31;','throw new IllegalStateException("secret-must-not-appear");'),('missing-class',None,None),('missing-run','MISSING','return 39;'),('missing-count','return 31;','MISSING')]
 for name,body,count in defs:
  folder=out/name;folder.mkdir();src=folder/('Other.java' if body is None else 'DurabilityProbe.java')
  src.write_text('public class Other {}' if body is None else 'public class DurabilityProbe {'+('' if body=='MISSING' else 'public static int run(String root){'+body+'}')+('' if count=='MISSING' else 'public static int checks(){'+count+'}')+'}');inputs.append(binding(src));run([JDK/'bin/javac.exe','-d',folder,src],'compile-'+name)
  text=run([JDK/'bin/java.exe','-cp',str(out/'driver')+os.pathsep+str(folder),'DurabilitySessionReference',dll],'execute-'+name);assert 'secret-must-not-appear' not in text
  value=json.loads(next(l[len('SESSION_RESULT '):] for l in text.splitlines() if l.startswith('SESSION_RESULT ')));v=value['javaDurability'];assert value['repeat']!=0 and v['localFramePushed'] and v['localFramePopped']
  if name=='success':assert value['code']==v['code']==0 and v['result']==39 and v['exceptionType']==''
  else:assert value['code']==v['code']!=0
  cases.append(dict(name=name,result=value))
 result=dict(schema=1,status='actual_jni_socket_wrapper_failure_paths_passed',source=binding(HERE/'session.cpp'),test=binding(__file__),cases=cases,caseCount=len(cases),localFramesClosed=True,duplicateInvocationRejected=True,exceptionMessagesExcluded=True,javaResultsInjected=True,consoleTested=False,nativePlay=False,inputs=inputs,commands=commands)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
