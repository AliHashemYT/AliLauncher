"""Execute production JNI callback/count/cleanup paths, including real unavailable target RNG."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/tls-jni-session-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/tls-jni-session-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert row==value,str(p)
        assert value['path'] not in inputs or inputs[value['path']]==value;inputs[value['path']]=value;return value
    for p in (__file__,HERE/'session.cpp'):bind(p)
    refp=ROOT/'artifacts/java-tls-loopback-reference-v1.json';bind(refp);ref=json.loads(refp.read_text());assert ref['expectedMask']==127 and ref['expectedChecks']==53 and len(ref['scenarios'])==7
    bind(ref['probeJar']['path'],ref['probeJar']);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,name):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout+p.stderr
    wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_tls(JNIEnv*,void(*)(const char*));
extern "C" void ps4java_gpu_java_tls_json(FILE*);
static int stages=0;static void stage(const char* text){++stages;printf("TLS_STAGE %s\n",text);}
extern "C" JNIEXPORT jstring JNICALL Java_TlsSessionReference_run(JNIEnv* env,jclass){
 int nullcode=ps4java_gpu_java_tls(nullptr,stage);int code=ps4java_gpu_java_tls(env,stage),repeat=ps4java_gpu_java_tls(env,stage);
 FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"code\":%d,\"nullCode\":%d,\"repeat\":%d,\"stages\":%d",code,nullcode,repeat,stages);ps4java_gpu_java_tls_json(f);fputs("}",f);fflush(f);long n=ftell(f);if(n<0||n>=2048)abort();rewind(f);char b[2048]={};if(fread(b,1,n,f)!=static_cast<size_t>(n))abort();fclose(f);return env->NewStringUTF(b);
}''');bind(wrapper)
    dll=out/'tls-session.dll';run([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-production-jni');bind(dll)
    driver=out/'TlsSessionReference.java';driver.write_text('public class TlsSessionReference {static native String run();public static void main(String[] a){System.load(a[0]);System.out.println("TLS_SESSION_RESULT "+run());}}');bind(driver);run([JDK/'bin/javac.exe','-d',out/'driver',driver],'compile-driver')
    declaration='private static native void checkpoint(int n);'
    callbacks='for(int i=1;i<=15;i++)checkpoint(i);'
    rows=[('actual-target-rng-unavailable',None,None),('controlled-success',declaration,'public static int run(){'+callbacks+'return 127;}public static int checks(){return 53;}'),('wrong-mask',declaration,'public static int run(){'+callbacks+'return 126;}public static int checks(){return 53;}'),('wrong-count',declaration,'public static int run(){'+callbacks+'return 127;}public static int checks(){return 52;}'),('missing-callback',declaration,'public static int run(){return 127;}public static int checks(){return 53;}'),('short-callbacks',declaration,'public static int run(){for(int i=1;i<=14;i++)checkpoint(i);return 127;}public static int checks(){return 53;}'),('duplicate-callback',declaration,'public static int run(){checkpoint(1);'+callbacks+'return 127;}public static int checks(){return 53;}'),('throws',declaration,'public static int run(){throw new IllegalStateException("secret-must-not-appear");}public static int checks(){return 53;}'),('missing-native','', 'public static int run(){return 127;}public static int checks(){return 53;}'),('missing-run',declaration,'public static int checks(){return 53;}'),('missing-count',declaration,'public static int run(){return 127;}'),('missing-class',None,'MISSING')]
    cases=[]
    for name,decl,body in rows:
        if body is None:cp=Path(ref['probeJar']['path'])
        else:
            cp=out/name;cp.mkdir();src=cp/('Other.java' if body=='MISSING' else 'TlsLoopbackProbe.java');src.write_text('public class Other {}' if body=='MISSING' else 'public class TlsLoopbackProbe {'+decl+body+'}');bind(src);run([JDK/'bin/javac.exe','-d',cp,src],'compile-'+name)
        text=run([JDK/'bin/java.exe','-Xms8m','-Xmx128m','--limit-modules','java.base,jdk.crypto.ec','--add-modules','jdk.crypto.ec','-cp',str(out/'driver')+os.pathsep+str(cp),'TlsSessionReference',dll],'execute-'+name);assert 'secret-must-not-appear' not in text
        value=json.loads(next(line.removeprefix('TLS_SESSION_RESULT ') for line in text.splitlines() if line.startswith('TLS_SESSION_RESULT ')));v=value['javaTls'];assert value['nullCode']!=0 and value['repeat']!=0 and v['localFramePushed'] and v['localFramePopped']
        if name=='controlled-success':assert value['code']==v['code']==0 and v['result']==127 and v['checks']==53 and v['checkpoints']==15 and v['checkpointRegistered'] and v['checkpointUnregistered'] and not v['checkpointError'] and v['exceptionType']==''
        else:assert value['code']==v['code']!=0
        if name=='actual-target-rng-unavailable':assert v['exceptionType']=='java.security.NoSuchAlgorithmException'
        if name=='duplicate-callback':assert v['checkpointError']
        if v['checkpointRegistered']:assert v['checkpointUnregistered']
        if name in ('missing-native','missing-run','missing-count','missing-class'):assert not v['invoked']
        events=[line.removeprefix('TLS_STAGE ') for line in text.splitlines() if line.startswith('TLS_STAGE ')];cases.append(dict(name=name,result=value,stages=events))
    result=dict(schema=1,status='passed_production_tls_jni_callback_and_failure_cases',outputDirectory=str(out),source=bind(HERE/'session.cpp'),probeBuild=bind(refp),probeJar=ref['probeJar'],expectedMask=127,expectedChecks=53,expectedCheckpoints=15,cases=cases,caseCount=len(cases),scopedNativeCallbackCount=1,globalStaticJniBindingsAdded=0,callbacksUnregisteredOnAllRegisteredPaths=True,localFramesClosed=True,duplicateInvocationRejected=True,exceptionMessagesExcluded=True,hostOnly=True,controlledJavaMethodsInjected=True,actualTargetRngUnavailableRetained=True,completeHardwareReceiptConstructed=False,consoleTested=False,tlsVerifiedOnPs4=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Actual production JNI wrapper runs12 host cases covering ordered checkpoints, counts/masks, cleanup and failed lookups/exceptions; the real target RNG remains unavailable on Windows. Controlled components are not console or TLS exchange evidence.')
    for row in list(inputs.values()):assert binding(row['path'])==row
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],cases=len(cases),report=str(target))))
if __name__=='__main__':main()
