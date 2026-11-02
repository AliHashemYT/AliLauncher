"""Execute the production JNI entry/hash path with the actual isolated client.

Source target modules compile the fixture. Windows execution is host evidence
only. The client remains external; no FTP, console control or game credentials.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess,time
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/minecraft-entry-probe-reference-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-entry-probe-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        r=binding(p)
        if row:assert r==row,str(p)
        if r['path'] in inputs:assert r==inputs[r['path']]
        inputs[r['path']]=r;return r
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    old=read('minecraft-entry-probe-reference-v1.json');image=read('java-zipfs-image-v2.json')
    for p in [__file__,HERE/'MinecraftEntryProbe.java',HERE/'session.cpp',HERE/'file_hash.hpp',HERE/'EntryRejectionReference.java',ROOT/'native/openjdk/probe_sha256.h']:bind(p)
    client=Path(old['officialClient']['path']);bind(client,old['officialClient'])
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
    def run(c,n,code=0):
        c=list(map(str,c));bind(c[0]);start=time.monotonic();p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedExitCode=code,elapsedSeconds=time.monotonic()-start,log=bind(log)));assert p.returncode==code,str(log);return p.stdout
    original=old['commands'][3]['command'];options=original[1:original.index('-cp')];cp=original[original.index('-cp')+1].split(os.pathsep)[1:]
    for p in cp:bind(p)
    jmods=Path(image['outputDirectory'])/'jmods'
    for p in jmods.glob('*.jmod'):bind(p)
    classes=out/'classes'
    compile=[JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--add-modules','jdk.zipfs','-source','17','-target','17','-encoding','UTF-8','-XDstringConcat=inline','-cp',os.pathsep.join(cp),'-d',classes]
    run([*compile,HERE/'MinecraftEntryProbe.java',HERE/'EntryRejectionReference.java'],'compile-target-fixture')
    fixture=out/'ps4-minecraft-entry-probe.jar';run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',fixture,'-C',classes,'MinecraftEntryProbe.class'],'package-fixture');bind(fixture)
    wrapper=out/'wrapper.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_minecraft_entry(JNIEnv*,void(*)(const char*),const char*);
extern "C" void ps4java_gpu_java_minecraft_entry_json(FILE*);
static int stages=0;static void stage(const char* s){++stages;printf("ENTRY_STAGE %s\n",s);}
extern "C" JNIEXPORT jstring JNICALL Java_EntrySessionReference_run(JNIEnv* env,jclass,jstring path){
 const char* s=env->GetStringUTFChars(path,nullptr);if(!s)abort();
 int code=ps4java_gpu_java_minecraft_entry(env,stage,s),repeat=ps4java_gpu_java_minecraft_entry(env,stage,s);
 env->ReleaseStringUTFChars(path,s);
 FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"code\":%d,\"repeat\":%d,\"stages\":%d",code,repeat,stages);ps4java_gpu_java_minecraft_entry_json(f);fputs("}",f);fflush(f);
 long n=ftell(f);if(n<0||n>=1024)abort();rewind(f);char b[1024]={};if(fread(b,1,n,f)!=static_cast<size_t>(n))abort();fclose(f);return env->NewStringUTF(b);
}''');bind(wrapper)
    dll=out/'entry-session.dll';run([LLVM/'clang++.exe','-std=c++17','-O2','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32','-I',ROOT/'native/openjdk',HERE/'session.cpp',wrapper,'-o',dll],'compile-production-session');bind(dll)
    driver=out/'EntrySessionReference.java';driver.write_text('public class EntrySessionReference {static native String run(String p);public static void main(String[] a){System.load(a[0]);System.out.println("SESSION_RESULT "+run(a[1]));}}');bind(driver);run([JDK/'bin/javac.exe','-d',out/'driver',driver],'compile-driver')
    actualcp=os.pathsep.join([str(out/'driver'),str(classes),*cp])
    result=run([JDK/'bin/java.exe',*options,'-cp',actualcp,'EntryRejectionReference'],'required-options-reference');assert 'ENTRY_REJECTION_RESULT 6' in result
    expected=['Minecraft entry path begin','Minecraft entry hash begin','Minecraft entry hash complete','Minecraft entry loader begin','Minecraft entry class resolved','Minecraft entry Main invoke','Minecraft entry required options verified','Minecraft entry loader closed']
    def execute(name,classpath,path,extra=(),success=False):
        text=run([JDK/'bin/java.exe',*options,*extra,'-cp',classpath,'EntrySessionReference',dll,path],name)
        assert 'secret-must-not-appear' not in text
        value=json.loads(next(l.removeprefix('SESSION_RESULT ') for l in text.splitlines() if l.startswith('SESSION_RESULT ')));v=value['javaMinecraftEntry']
        assert value['repeat']!=0 and v['localFramePushed'] and v['localFramePopped']
        if success:
            assert value['code']==v['code']==0 and v['result']==8 and v['exceptionType']=='' and value['stages']==12
            phases=[l.removeprefix('ENTRY_STAGE ') for l in text.splitlines() if l.startswith('ENTRY_STAGE Minecraft entry ')]
            assert phases==expected,phases
        else:assert value['code']==v['code']!=0
        return dict(name=name,result=value)
    cases=[execute('actual-native-hash-entry',actualcp,client,success=True),execute('interpreted-native-hash-entry',actualcp,client,['-Xint','-XX:-UseSHA'],True)]
    absent=out/'absent.jar';wrong=out/'wrong.jar';wrong.write_bytes(b'not a client')
    cases.extend([execute('absent',actualcp,absent),execute('wrong-length',actualcp,wrong),execute('parent-shadow',os.pathsep.join([str(client),actualcp]),client)])
    corrupt=out/'corrupt-client.jar';data=bytearray(client.read_bytes());data[12345]^=1;corrupt.write_bytes(data);bind(corrupt)
    cases.append(execute('wrong-full-hash',actualcp,corrupt))
    # Compile actual source variants; keep native declarations so each test can
    # reach its intended post-registration or checkpoint failure.
    source=(HERE/'MinecraftEntryProbe.java').read_text()
    variants={
        'wrong-count':source.replace('return checks;','return 7;'),
        'throws':source.replace('        Path client =','        if (filename != null) throw new IllegalStateException("secret-must-not-appear");\n        Path client ='),
        'phase-skip':source.replace('checkpoint(3);','checkpoint(4);'),
        'duplicate-hash':source.replace('        checkpoint(3);','        check(verifyClient(client.toString()));\n        checkpoint(3);'),
        'different-native-path':source.replace('verifyClient(client.toString())','verifyClient(client.toString()+".other")')}
    for name,body in variants.items():
        assert body!=source;folder=out/name;folder.mkdir();p=folder/'MinecraftEntryProbe.java';p.write_text(body);bind(p)
        c=list(compile);c[c.index('-d')+1]=folder;run([*c,p],'compile-'+name)
        cases.append(execute(name,os.pathsep.join([str(out/'driver'),str(folder),*cp]),client))
    assert len(cases)==11
    for row in list(inputs.values()):assert binding(row['path'])==row,row['path']
    result=dict(schema=1,status='target_compiled_fixture_and_host_native_hash_entry_verified',recordedAtUtc=datetime.now(timezone.utc).isoformat(),outputDirectory=str(out),fixtureJar=binding(fixture),officialClient=old['officialClient'],officialClientSha1=old['officialClientSha1'],sourceImage=binding(ROOT/'artifacts/java-zipfs-image-v2.json'),source=binding(HERE/'MinecraftEntryProbe.java'),sessionSource=binding(HERE/'session.cpp'),hashSource=binding(HERE/'file_hash.hpp'),expectedChecks=8,requiredOptionsReferenceChecks=6,cases=cases,checkpointNames=expected,nativeHashAlgorithm='SHA-256',nativeHashBytes=23028853,nativeHashRecomputedDuringJavaInvocation=True,expectedException=old['expectedException'],expectedMissingOptions=old['expectedMissingOptions'],targetModulesUsedForCompilation=True,clientSeparateFromFixture=True,clientIncludedInParentClasspath=False,clientPackaged=False,credentialsUsed=False,authenticationTested=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Host production JNI full-file hash with actual isolated official entry, interpreted comparison and failure cases; no console or game/world result. Native hash replaces redundant interpreted hashing, with the same pinned length/SHA required twice at startup and invocation.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),cases=len(cases))))
if __name__=='__main__':main()
