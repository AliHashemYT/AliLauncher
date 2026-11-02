"""Execute the production entry JNI wrapper with real and failing host fixtures."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, os, subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/minecraft-entry-session-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-entry-session-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        r=binding(p)
        if row:assert row==r,str(p)
        inputs[r['path']]=r;return r
    rp=ROOT/'artifacts/minecraft-entry-probe-reference-v1.json';ref=json.loads(rp.read_text());bind(rp);bind(__file__);bind(HERE/'session.cpp')
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_minecraft_entry(JNIEnv*,void(*)(const char*),const char*);
extern "C" void ps4java_gpu_java_minecraft_entry_json(FILE*);
static int stages=0;static void stage(const char*){++stages;}
extern "C" JNIEXPORT jstring JNICALL Java_EntrySessionReference_run(JNIEnv* env,jclass,jstring path){
 const char* s=env->GetStringUTFChars(path,nullptr);if(!s)abort();
 int code=ps4java_gpu_java_minecraft_entry(env,stage,s),repeat=ps4java_gpu_java_minecraft_entry(env,stage,s);
 env->ReleaseStringUTFChars(path,s);
 FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"code\":%d,\"repeat\":%d,\"stages\":%d",code,repeat,stages);ps4java_gpu_java_minecraft_entry_json(f);fputs("}",f);fflush(f);
 long n=ftell(f);if(n<0||n>=1024)abort();rewind(f);char b[1024]={};if(fread(b,1,n,f)!=static_cast<size_t>(n))abort();fclose(f);return env->NewStringUTF(b);
}''');bind(wrapper)
    dll=out/'entry-session.dll';run([LLVM/'clang++.exe','-std=c++17','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-production-session');bind(dll)
    driver=out/'EntrySessionReference.java';driver.write_text('public class EntrySessionReference {static native String run(String p);public static void main(String[] a){System.load(a[0]);System.out.println("SESSION_RESULT "+run(a[1]));}}');bind(driver);run([JDK/'bin/javac.exe','-d',out/'driver',driver],'compile-driver')
    command=ref['commands'][3]['command']
    assert command[-2:] == ['MinecraftEntryProbe',ref['officialClient']['path']]
    options=command[1:command.index('-cp')];actualcp=command[command.index('-cp')+1];cases=[]
    for name,body in [('actual',None),('wrong-count','return 7;'),('throws','throw new IllegalStateException("secret-must-not-appear");'),('missing','MISSING')]:
        if body is None:cp=str(out/'driver')+os.pathsep+actualcp
        else:
            folder=out/name;folder.mkdir();src=folder/('Other.java' if body=='MISSING' else 'MinecraftEntryProbe.java');src.write_text('public class Other {}' if body=='MISSING' else 'public class MinecraftEntryProbe {public static int run(String p){'+body+'}}');bind(src);run([JDK/'bin/javac.exe','-d',folder,src],'compile-'+name);cp=str(out/'driver')+os.pathsep+str(folder)
        text=run([JDK/'bin/java.exe',*options,'-cp',cp,'EntrySessionReference',dll,ref['officialClient']['path']],'execute-'+name);assert 'secret-must-not-appear' not in text
        value=json.loads(next(l.removeprefix('SESSION_RESULT ') for l in text.splitlines() if l.startswith('SESSION_RESULT ')));v=value['javaMinecraftEntry']
        assert value['repeat']!=0 and v['localFramePushed'] and v['localFramePopped'] and value['stages']==(2 if name=='missing' else 4)
        if name=='actual':assert value['code']==v['code']==0 and v['result']==8 and v['exceptionType']==''
        else:assert value['code']==v['code']!=0
        cases.append(dict(name=name,result=value))
    result=dict(schema=1,status='passed_actual_minecraft_entry_jni_session_host_reference',source=bind(HERE/'session.cpp'),probeBuild=bind(rp),cases=cases,expectedChecks=8,localFramesClosed=True,duplicateInvocationRejected=True,exceptionMessagesExcluded=True,hostOnly=True,consoleTested=False,inputs=list(inputs.values()),commands=commands)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target))))
if __name__=='__main__':main()
