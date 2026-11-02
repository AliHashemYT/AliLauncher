"""Exercise the actual JNI session and its malformed-output/exception cleanup."""
from datetime import datetime,timezone
import hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/nio-java-session-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-java-session-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        inputs[value['path']]=value;return value
    reference_path=ROOT/'artifacts/nio-java-probe-reference-v1.json';reference=json.loads(reference_path.read_text());bind(reference_path)
    bind(__file__);bind(HERE/'session.cpp');bind(reference['probeJar']['path'],reference['probeJar'])
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_nio_filesystem(JNIEnv*,const char*,const char*,void (*)(const char*));
extern "C" void ps4java_gpu_java_nio_filesystem_json(FILE*);
extern "C" JNIEXPORT jstring JNICALL Java_NioSessionReference_run(JNIEnv* env,jclass,jstring home,jstring path) {
 const char* a=env->GetStringUTFChars(home,nullptr);const char* b=env->GetStringUTFChars(path,nullptr);
 int code=ps4java_gpu_java_nio_filesystem(env,a,b,nullptr);int repeat=ps4java_gpu_java_nio_filesystem(env,a,b,nullptr);
 env->ReleaseStringUTFChars(home,a);env->ReleaseStringUTFChars(path,b);
 FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"nativeCode\":%d,\"repeatCode\":%d",code,repeat);
 ps4java_gpu_java_nio_filesystem_json(f);fputs("}",f);fflush(f);long length=ftell(f);if(length<0||length>=4096)abort();rewind(f);
 char data[4096]={};if(fread(data,1,length,f)!=static_cast<size_t>(length))abort();fclose(f);return env->NewStringUTF(data);
}''');bind(wrapper)
    dll=out/'nio-session.dll';run([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-actual-session');bind(dll)
    java=out/'NioSessionReference.java';java.write_text('public class NioSessionReference { static native String run(String h,String p); public static void main(String[] a) { System.load(a[0]);System.out.println("SESSION_RESULT "+run(a[1],a[2])); } }');bind(java)
    run([JDK/'bin/javac.exe','-d',out/'runner',java],'compile-driver')
    actual=reference['cases'][0];old_command=next(c['command'] for c in reference['commands'] if c['log']['path'].endswith('execute-complete.log'))
    options=old_command[1:old_command.index('-cp')]
    definitions='public static int run(String a,String b){return MASK;} public static int count(int i){return new int[]{7,20,8}[i];} public static String error(int i){return "";}'
    cases=[('actual',None),('wrong-mask',definitions.replace('MASK','3')),('wrong-count',definitions.replace('MASK','7').replace('{7,20,8}','{7,19,8}')),
           ('failure-type',definitions.replace('MASK','7').replace('return ""','return "java.io.IOException"')),
           ('malformed-type',definitions.replace('MASK','7').replace('return ""','return "secret marker must-not-appear"')),
           ('null-type',definitions.replace('MASK','7').replace('return ""','return null')),
           ('exception',definitions.replace('return MASK;','throw new IllegalStateException("secret marker must-not-appear");')),
           ('missing','MISSING')]
    results=[]
    for name,body in cases:
        if body is None:cp=os.pathsep.join([str(out/'runner'),reference['probeJar']['path']])
        else:
            directory=out/name;directory.mkdir();src=directory/('Other.java' if body=='MISSING' else 'NioFilesystemProbe.java')
            src.write_text('public class Other {}' if body=='MISSING' else 'public class NioFilesystemProbe {'+body+'}');bind(src)
            run([JDK/'bin/javac.exe','-d',directory,src],'compile-'+name);cp=os.pathsep.join([str(out/'runner'),str(directory)])
        output=out/(name+'-temporary.dat')
        text=run([JDK/'bin/java.exe',*options,'-cp',cp,'NioSessionReference',dll,actual['javaHome'],output],'execute-'+name)
        assert 'secret marker' not in text and 'must-not-appear' not in text
        result=json.loads(next(l.removeprefix('SESSION_RESULT ') for l in text.splitlines() if l.startswith('SESSION_RESULT ')))
        value=result['nioFilesystem'];assert result['repeatCode']!=0 and value['localFramePushed'] and value['localFramePopped']
        assert not output.exists()
        if body is None:
            assert result['nativeCode']==value['code']==0 and value['mask']==7 and (value['directoryChecks'],value['streamChecks'],value['cryptoChecks'])==(7,20,8)
            assert value['failureTypes']==['','',''] and value['exceptionType']=='' and value['invoked'] and value['returned']
        else:assert result['nativeCode']==value['code']!=0
        results.append(dict(name=name,result=result))
    for value in inputs.values():assert binding(value['path'])==value
    report=dict(schema=1,status='passed_actual_nio_java_session_with_desktop_jni',source=binding(HERE/'session.cpp'),javaReference=binding(reference_path),
                cases=results,expectedMask=7,expectedCounts=[7,20,8],inputs=list(inputs.values()),commands=commands,
                localFramesClosed=True,duplicateInvocationRejected=True,exceptionMessagesExcluded=True,consoleTested=False,nativePlayEnabled=False)
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'reference-report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],cases=len(results),report=str(target))))
if __name__=='__main__':main()
