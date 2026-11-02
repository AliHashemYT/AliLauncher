"""Run the actual Minecraft-library JNI session and failure cleanup on host Java."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/minecraft-libraries-session-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/minecraft-libraries-session-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row
        inputs[value['path']]=value;return value
    def read(n):
        p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    libs=read('minecraft-libraries-reference-v1.json');image=read('java-logging-image-v1.json')
    bind(__file__);bind(HERE/'session.cpp')
    for row in [libs['probeJar'],*libs['classes'],*[x['file'] for x in libs['libraries']],*image['loaderMapClasses'],*image['loggingClassFiles']]:bind(row['path'],row)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(cmd,name):
        cmd=list(map(str,cmd));bind(cmd[0]);p=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log)
        return p.stdout
    wrapper=out/'driver.cpp';wrapper.write_text(r'''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_minecraft_libraries(JNIEnv*,void (*)(const char*));
extern "C" void ps4java_gpu_java_minecraft_libraries_json(FILE*);
extern "C" JNIEXPORT jstring JNICALL Java_MinecraftLibrarySessionReference_run(JNIEnv* env,jclass) {
    int first=ps4java_gpu_java_minecraft_libraries(env,nullptr);
    int second=ps4java_gpu_java_minecraft_libraries(env,nullptr);
    FILE* f=tmpfile();if(!f)abort();fprintf(f,"{\"nativeCode\":%d,\"repeatCode\":%d",first,second);
    ps4java_gpu_java_minecraft_libraries_json(f);fputs("}",f);fflush(f);
    long n=ftell(f);if(n<0||n>=4096)abort();rewind(f);char b[4096]={};if(fread(b,1,n,f)!=(size_t)n)abort();fclose(f);return env->NewStringUTF(b);
}
''',encoding='utf-8');bind(wrapper)
    dll=out/'minecraft-library-session.dll'
    run([LLVM/'clang++.exe','-std=c++17','-O1','-g','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-actual-session');bind(dll)
    driver=out/'MinecraftLibrarySessionReference.java';driver.write_text('public class MinecraftLibrarySessionReference { static native String run(); public static void main(String[] a) { System.load(a[0]);System.out.println("SESSION_RESULT "+run()); } }\n');bind(driver)
    run([JDK/'bin/javac.exe','-d',out/'runner',driver],'compile-driver')
    definitions='public static int checks=41,passedMask=255;public static String[] failureTypes={"","","","","","","",""};'
    cases=[('actual-libraries',None),('wrong-mask',definitions+'public static int run(){passedMask=254;checks=35;failureTypes[0]="java.lang.NoClassDefFoundError";return 254;}'),('wrong-count',definitions+'public static int run(){checks=40;return 255;}'),('stored-mask-mismatch',definitions+'public static int run(){passedMask=127;return 255;}'),('short-array',definitions+'public static int run(){failureTypes=new String[7];return 255;}'),('null-array',definitions+'public static int run(){failureTypes=null;return 255;}'),('null-entry',definitions+'public static int run(){failureTypes[0]=null;return 255;}'),('malformed-failure-name',definitions+'public static int run(){failureTypes[0]="private-test-marker must-not-appear";return 255;}'),('exception',definitions+'public static int run(){throw new IllegalStateException("private-test-marker must-not-appear");}'),('missing-class','MISSING')]
    results=[];base=[JDK/'bin/java.exe','--limit-modules','java.base,java.logging,java.management,jdk.unsupported','--add-modules','java.base,java.logging,java.management,jdk.unsupported','-Xmx32m','--patch-module','java.base='+str(Path(image['outputDirectory'])/'classes/loader'),'--patch-module','java.logging='+str(Path(image['outputDirectory'])/'classes/java.logging')]
    for name,body in cases:
        if body is None:cp=os.pathsep.join([str(out/'runner'),libs['probeJar']['path'],*[x['file']['path'] for x in libs['libraries']]])
        else:
            directory=out/name;directory.mkdir();source=directory/('OtherProbe.java' if body=='MISSING' else 'MinecraftLibrariesProbe.java')
            source.write_text('public class OtherProbe {}' if body=='MISSING' else 'public class MinecraftLibrariesProbe {'+body+'}');bind(source)
            run([JDK/'bin/javac.exe','-d',directory,source],'compile-'+name);cp=os.pathsep.join([str(out/'runner'),str(directory)])
        stdout=run([*base,'-cp',cp,'MinecraftLibrarySessionReference',dll],'case-'+name)
        assert 'private-test-marker' not in stdout and 'must-not-appear' not in stdout
        lines=[x.removeprefix('SESSION_RESULT ') for x in stdout.splitlines() if x.startswith('SESSION_RESULT ')];assert len(lines)==1
        result=json.loads(lines[0]);v=result['minecraftLibraries'];assert result['repeatCode']!=0 and v['localFramePushed'] and v['localFramePopped']
        if body is None:assert result['nativeCode']==v['code']==0 and v['result']==255 and v['checks']==41 and v['failureTypes']==['']*8 and v['exceptionType']=='' and v['invoked'] and v['returned']
        else:
            assert result['nativeCode']==v['code']!=0
            if name=='wrong-mask':assert v['result']==254 and v['checks']==35 and v['failureTypes'][0]=='java.lang.NoClassDefFoundError'
            if name=='exception':assert v['exceptionType']=='java.lang.IllegalStateException'
            if name=='missing-class':assert v['exceptionType']=='java.lang.NoClassDefFoundError' and not v['invoked'] and not v['returned']
        results.append(dict(name=name,result=result))
    report=dict(schema=1,status='passed_actual_minecraft_library_jni_session_reference',sessionSource=bind(HERE/'session.cpp'),libraryReference=bind(ROOT/'artifacts/minecraft-libraries-reference-v1.json'),imageBuild=bind(ROOT/'artifacts/java-logging-image-v1.json'),cases=results,expectedMask=255,expectedChecks=41,localFramesClosed=True,repeatedInvocationRejected=True,exceptionMessageExcluded=True,actualTargetCodeExecuted=False,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,scope='Actual JNI C++ session with real official libraries and source logging on host Java; negative class/mask/count/array/exception cases. No console result or full synthetic hardware receipt.')
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],cases=len(results),report=str(target))))

if __name__=='__main__':main()
