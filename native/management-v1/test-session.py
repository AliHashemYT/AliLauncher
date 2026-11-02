"""Run the actual management JNI session and its cleanup/exception paths on PC."""
from datetime import datetime,timezone
import json,os,subprocess
from pathlib import Path
from build import ROOT,HERE,JDK,LLVM,binding

def main():
    target=ROOT/'artifacts/gpu-management-session-reference-1.26.json';assert not target.exists()
    native=json.loads((ROOT/'artifacts/gpu-java-window-build-1.26.json').read_text())
    out=Path('D:/PS4-Java-Builds/management-session-reference-1.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value==row
        inputs[value['path']]=value;return value
    def run(cmd,name):
        cmd=list(map(str,cmd));bind(cmd[0]);env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
        for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
        r=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=30)
        log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)))
        assert r.returncode==0,str(log)
        return r.stdout
    bind(__file__);bind(HERE/'session.cpp',native['managementSessionSource']);bind(ROOT/'artifacts/gpu-java-window-build-1.26.json');bind(native['managementJar']['path'],native['managementJar'])
    wrapper=out/'session-driver.cpp'
    wrapper.write_text('''#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" int ps4java_gpu_java_management(JNIEnv*,void (*)(const char*));
extern "C" void ps4java_gpu_java_management_json(FILE*);
extern "C" JNIEXPORT jstring JNICALL Java_ManagementSessionReference_run(JNIEnv* env,jclass) {
    int code=ps4java_gpu_java_management(env,nullptr);
    FILE* file=tmpfile();if(!file)abort();
    fprintf(file,"{\\"nativeCode\\":%d",code);ps4java_gpu_java_management_json(file);fprintf(file,"}");
    fflush(file);long count=ftell(file);if(count<0||count>=1024)abort();rewind(file);
    char bytes[1024]={};if(fread(bytes,1,count,file)!=(size_t)count)abort();fclose(file);
    return env->NewStringUTF(bytes);
}
''');bind(wrapper)
    dll=out/'management-session-reference.dll'
    run([LLVM/'clang++.exe','-std=c++17','-O1','-g','-shared','-static-libstdc++','-I',JDK/'include','-I',JDK/'include/win32',HERE/'session.cpp',wrapper,'-o',dll],'compile-actual-session');bind(dll)
    source=out/'ManagementSessionReference.java';source.write_text('public class ManagementSessionReference { static native String run(); public static void main(String[] args) { System.load(args[0]); System.out.println(run()); } }\n');bind(source)
    run([JDK/'bin/javac.exe','-d',out/'runner',source],'compile-driver')
    cases=[]
    for name,body in [('success',None),('wrong-result','public class ManagementProbe { public static int run(){return 18;} }'),('exception','public class ManagementProbe { public static int run(){throw new IllegalStateException("must-not-appear-in-output-private-test-marker");} }'),('missing-class','public class OtherProbe {}')]:
        if body is None:classpath=str(out/'runner')+os.pathsep+native['managementJar']['path']
        else:
            directory=out/name;directory.mkdir();file=directory/('OtherProbe.java' if name=='missing-class' else 'ManagementProbe.java');file.write_text(body);bind(file)
            run([JDK/'bin/javac.exe','-d',directory,file],'compile-'+name);classpath=str(out/'runner')+os.pathsep+str(directory)
        stdout=run([JDK/'bin/java.exe','--limit-modules','java.base,jdk.unsupported,java.management','-cp',classpath,'ManagementSessionReference',dll],'case-'+name)
        require_no_secret='must-not-appear-in-output-private-test-marker';assert require_no_secret not in stdout
        value=json.loads(stdout);m=value['javaManagement'];assert m['localFramePushed'] is True and m['localFramePopped'] is True
        if name=='success':assert value['nativeCode']==m['code']==0 and m['result']==19 and m['invoked'] and m['returned'] and m['exceptionType']==''
        else:
            assert value['nativeCode']==m['code']!=0
            if name=='missing-class':assert not m['invoked'] and not m['returned'] and m['exceptionType']=='java.lang.NoClassDefFoundError'
            elif name=='exception':assert m['invoked'] and m['returned'] and m['exceptionType']=='java.lang.IllegalStateException'
            else:assert m['result']==18 and m['exceptionType']==''
        cases.append(dict(name=name,result=value))
    # Verify the compiled target calls management before window/STB/audio;
    # existing full CFG/table checks independently cover the retained sessions.
    elf=native['executable'];bind(elf['path'],elf)
    text=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=ps4jvm_zero_bootstrap_probe',elf['path']],'actual-target-bootstrap')
    calls=['<ps4java_gpu_java_management>','<ps4java_gpu_java_window>','<ps4java_gpu_java_stb>','<ps4java_gpu_java_audio>']
    assert all(text.count(s)==1 for s in calls) and [text.index(s) for s in calls]==sorted(text.index(s) for s in calls)
    report=dict(schema=1,status='passed_actual_management_jni_session_reference',sourceExecutable=elf,sessionBuild=binding(ROOT/'artifacts/gpu-java-window-build-1.26.json'),sessionSource=native['managementSessionSource'],cases=cases,targetManagementBeforeGpuSessions=True,exceptionMessageExcluded=True,
        inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,scope='Actual JNI session C++ body executed against real host JVM for success, bad result, Java exception and missing class; local frames closed and only sanitized exception class exported. Compiled target call order checked; no PS4 execution.')
    target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],cases=len(cases))))

if __name__=='__main__':main()
