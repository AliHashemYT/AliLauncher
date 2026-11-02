"""Compile the target EC fixture; execute source EC on host and controlled JNI failures."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/ec-java-session-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/ec-java-session-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row,str(p)
        assert value['path'] not in inputs or inputs[value['path']]==value
        inputs[value['path']]=value;return value
    bind(__file__);bind(HERE/'EcRuntimeProbe.java');bind(HERE/'session.cpp')
    imagep=ROOT/'artifacts/java-ec-image-v1.json';bind(imagep);image=json.loads(imagep.read_text())
    sourcep=ROOT/'artifacts/java-ec-source-v1.json';bind(sourcep);provider=json.loads(sourcep.read_text())
    for row in image['moduleArchives'].values():bind(row['path'],row)
    for row in provider['classFiles']:bind(row['path'],row)
    jmods=Path(image['outputDirectory'])/'final-jmods';providerclasses=Path(provider['outputDirectory'])/'classes'
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    def run(c,name,expected=0):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);return p.stdout+p.stderr
    classes=out/'classes'
    run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','java.base,jdk.crypto.ec','-source','17','-target','17','-XDstringConcat=inline','-encoding','UTF-8','-d',classes,HERE/'EcRuntimeProbe.java'],'compile-target-fixture')
    jar=out/'ps4-ec-runtime-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-target-fixture');bind(jar)
    assert sorted(p.name for p in classes.rglob('*.class'))==['EcRuntimeProbe.class']
    wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_ec(JNIEnv*,void(*)(const char*));
extern "C" void ps4java_gpu_java_ec_json(FILE*);
static int stages=0;static void stage(const char*){++stages;}
extern "C" JNIEXPORT jstring JNICALL Java_EcSessionReference_run(JNIEnv* env,jclass){
 int nullcode=ps4java_gpu_java_ec(nullptr,stage);
 int code=ps4java_gpu_java_ec(env,stage),repeat=ps4java_gpu_java_ec(env,stage);
 FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"code\":%d,\"nullCode\":%d,\"repeat\":%d,\"stages\":%d",code,nullcode,repeat,stages);
 ps4java_gpu_java_ec_json(f);fputs("}",f);fflush(f);long n=ftell(f);if(n<0||n>=1024)abort();rewind(f);char b[1024]={};
 if(fread(b,1,n,f)!=static_cast<size_t>(n))abort();fclose(f);return env->NewStringUTF(b);
}''');bind(wrapper)
    dll=out/'ec-session.dll';run([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-production-session');bind(dll)
    driver=out/'EcSessionReference.java';driver.write_text('public class EcSessionReference {static native String run();public static void main(String[] a){System.load(a[0]);System.out.println("EC_SESSION_RESULT "+run());}}');bind(driver)
    reference=out/'EcSourceHostReference.java';reference.write_text('import java.security.SecureRandom;public class EcSourceHostReference {public static void main(String[] a)throws Exception {int n=EcRuntimeProbe.exercise(SecureRandom.getInstance("DRBG","SUN"),"DRBG");if(n!=26)throw new AssertionError(n);System.out.println("SOURCE_EC_CHECKS "+n);}}');bind(reference)
    run([JDK/'bin/javac.exe','-cp',jar,'-d',out/'driver',driver,reference],'compile-drivers')
    options=['-Xms8m','-Xmx128m','--limit-modules','java.base,jdk.crypto.ec','--add-modules','jdk.crypto.ec','--patch-module','jdk.crypto.ec='+str(providerclasses)]
    text=run([JDK/'bin/java.exe',*options,'-Xint','-Xlog:class+load=info:file=ec-source-classes.log','-cp',str(out/'driver')+os.pathsep+str(jar),'EcSourceHostReference'],'actual-source-provider-interpreted-host')
    assert 'SOURCE_EC_CHECKS 26' in text
    classlog=out/'ec-source-classes.log';bind(classlog)
    for name in ('SunEC','ECDHKeyAgreement','ECDSASignature','XDHKeyAgreement','ed.EdDSASignature'):
        assert any('sun.security.ec.'+name+' source: ' in s and '/classes/' in s for s in classlog.read_text().splitlines()),name
    cases=[]
    for name,body in [('target-rng-unavailable',None),('controlled-success','public static int run(){return 26;}'),('wrong-count','public static int run(){return 25;}'),('throws','public static int run(){throw new IllegalStateException("secret-must-not-appear");}'),('missing-method','public static void other(){}'),('wrong-signature','public static void run(){}'),('missing-class','MISSING')]:
        if body is None:cp=jar
        else:
            cp=out/name;cp.mkdir();source=cp/('Other.java' if body=='MISSING' else 'EcRuntimeProbe.java');source.write_text('public class Other {}' if body=='MISSING' else 'public class EcRuntimeProbe {'+body+'}');bind(source)
            run([JDK/'bin/javac.exe','-d',cp,source],'compile-'+name)
        text=run([JDK/'bin/java.exe',*options,'-cp',str(out/'driver')+os.pathsep+str(cp),'EcSessionReference',dll],'execute-'+name)
        assert 'secret-must-not-appear' not in text
        value=json.loads(next(s.removeprefix('EC_SESSION_RESULT ') for s in text.splitlines() if s.startswith('EC_SESSION_RESULT ')));v=value['javaEc']
        assert value['nullCode']!=0 and value['repeat']!=0 and v['localFramePushed'] and v['localFramePopped']
        if name=='controlled-success':assert value['code']==v['code']==0 and v['result']==26 and v['exceptionType']=='' and v['invoked'] and v['returned']
        else:assert value['code']==v['code']!=0
        if name=='target-rng-unavailable':assert v['exceptionType']=='java.security.NoSuchAlgorithmException'
        if name in ('missing-method','wrong-signature','missing-class'):assert not v['invoked'] and not v['returned']
        cases.append(dict(name=name,result=value))
    result=dict(schema=1,status='passed_source_ec_host_and_production_jni_failures',outputDirectory=str(out),source=bind(HERE/'EcRuntimeProbe.java'),sessionSource=bind(HERE/'session.cpp'),probeJar=bind(jar),sourceProvider=bind(sourcep),imageBuild=bind(imagep),expectedChecks=26,actualSourceHostProviderExecuted=True,hostInterpreterOnly=True,hostRandomAlgorithm='DRBG',hostRandomProvider='SUN',targetRandomAlgorithm='NativePRNGNonBlocking',targetRandomProvider='SUN',targetRngUnavailableOnHost=True,randomFallbackAllowed=False,hostProviderClassLog=bind(classlog),controlledJniMethodsInjected=True,cases=cases,caseCount=len(cases),localFramesClosed=True,duplicateInvocationRejected=True,exceptionMessagesExcluded=True,newNativeBindings=0,consoleTested=False,tlsTested=False,cryptographicCertificationEstablished=False,secureEntropyVerified=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Source-target26-check EC fixture; actual pinned provider P-256/X25519/Ed25519 executed by interpreted Windows host with explicit host DRBG, not target RNG. Production JNI runs controlled count/exception/missing-method failures and actual unavailable target RNG. No PS4 EC/TLS/entropy-strength or game result.')
    for row in list(inputs.values()):assert binding(row['path'])==row
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),checks=26,cases=len(cases))))
if __name__=='__main__':main()
