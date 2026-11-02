"""Exercise the production STB C++ runner with a real JVM and failure paths."""
from datetime import datetime,timezone
import importlib.util,json,os,re,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
t_spec=importlib.util.spec_from_file_location('t',ROOT/'native/lwjgl/glfw/test-runner.py');t=importlib.util.module_from_spec(t_spec);t_spec.loader.exec_module(t)

def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected STB JNI fixture anchor '+old)
    return text.replace(old,new)

def main():
    out=Path('D:/PS4-Java-Builds/stb-jni-runner-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(b.LLVM)+os.pathsep+env['PATH']
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting STB JNI binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('STB JNI runner reference failed '+str(log))
        return p.stdout
    bind(__file__);bind(t.__file__);here=Path(__file__).parent
    runner=read(ROOT/'artifacts/stb-java-runner-build.json');desktop=read(ROOT/'artifacts/stb-java-reference.json')
    for report in (runner,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    text=t.FIXTURE.replace('"glfw_runner.h"','"stb_runner.h"').replace('ps4jvm_java_glfw','ps4jvm_java_stb').replace('r.result==511','r.result==255').replace('x.result=510','x.result=254').replace('javaGlfwVerified','javaStbVerified').replace('GLFW_RUNNER_PASS','STB_RUNNER_PASS')
    text=once(text,'{const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr}};',
        '{const_cast<char*>("-Dorg.lwjgl.opengl.explicitInit=true"),nullptr},{const_cast<char*>(!strcmp(scenario,"corrupt")?"-Dps4java.stb.corruptFixture=true":"-Dps4java.stb.corruptFixture=false"),nullptr}};')
    text=once(text,'args.nOptions=8','args.nOptions=9')
    extra='''
  const int invalidFlags[]={2,-1};
  for(int value:invalidFlags){auto v=r;v.input_verified=value;refuse(v);v=r;v.frame_pushed=value;refuse(v);v=r;v.frame_popped=value;refuse(v);v=r;v.call_attempted=value;refuse(v);v=r;v.call_returned=value;refuse(v);v=r;v.exception_cleared=value;refuse(v);}
  check(!ps4jvm_java_stb_format(&r,2,out,sizeof(out))&&strstr(out,"\\\"javaStbVerified\\\":false"),"invalid destroyed flag rejected");
  x=r;memset(x.exception_type,'A',sizeof(x.exception_type));check(ps4jvm_java_stb_format(&x,1,out,sizeof(out))==EINVAL,"unterminated exception rejected");
  x=r;x.jar_sha256[64]='x';check(ps4jvm_java_stb_format(&x,1,out,sizeof(out))==EINVAL,"unterminated digest rejected");
  x=r;x.jar_sha256[3]='G';check(ps4jvm_java_stb_format(&x,1,out,sizeof(out))==EINVAL,"malformed digest rejected");
  x=r;x.jar_bytes=0;check(ps4jvm_java_stb_format(&x,1,out,sizeof(out))==EINVAL,"empty jar rejected");
  x=r;x.jar_bytes=1048577;check(ps4jvm_java_stb_format(&x,1,out,sizeof(out))==EINVAL,"oversized jar rejected");
  check(ps4jvm_java_stb_format(nullptr,1,out,sizeof(out))==EINVAL&&!out[0],"null report cleared");
  check(ps4jvm_java_stb_format(&r,1,nullptr,16)==EINVAL,"null output rejected");
  auto session=env->FindClass("org/lwjgl/stb/Ps4JavaSTBSession");check(session&&!env->ExceptionCheck(),"actual Java STB session type");
  auto checked=env->GetStaticMethodID(session,"checks","()I");check(checked&&!env->ExceptionCheck(),"actual Java STB check counter");
  check(env->CallStaticIntMethod(session,checked)>=300,"actual image correctness checks executed");check(!env->ExceptionCheck(),"check counter exception status");
'''
    text=once(text,'  check(ps4jvm_java_stb_format(&r,1,out,8)',extra+'  check(ps4jvm_java_stb_format(&r,1,out,8)')
    fixture=out/'fixture.cpp';fixture.write_text(text);bind(fixture);exe=out/'fixture.exe'
    run([b.LLVM/'clang++.exe','-std=c++17','-O2','-I',here,'-I',ROOT/'native/lwjgl/glfw','-I',b.JDK/'include','-I',b.JDK/'include/win32',runner['source']['path'],runner['formatSource']['path'],fixture,'-o',exe],'compile-real-jni-fixture');bind(exe)
    wrong=out/'wrong-origin.jar';shutil.copyfile(runner['fixtureJar']['path'],wrong);bind(wrong)
    wrongcore=out/'wrong-core.jar';shutil.copyfile(desktop['coreJar']['path'],wrongcore);bind(wrongcore)
    wrongmodule=out/'wrong-stb.jar';shutil.copyfile(desktop['stbJar']['path'],wrongmodule);bind(wrongmodule)
    absent=out/'missing-native';absent.mkdir();shutil.copyfile(Path(desktop['outputDirectory'])/'lwjgl.dll',absent/'lwjgl.dll');bind(absent/'lwjgl.dll')
    cases=['success','sha','length','relative','pending','wrongorigin','missingnative','wrongcore','wrongmodule','corrupt'];checks=0;results={}
    for case in cases:
        cp=os.pathsep.join((str(wrongcore) if case=='wrongcore' else desktop['coreJar']['path'],str(wrongmodule) if case=='wrongmodule' else desktop['stbJar']['path'],str(wrong) if case=='wrongorigin' else runner['fixtureJar']['path']))
        output=run([exe,b.JDK/'bin/server/jvm.dll',Path(runner['fixtureJar']['path']).as_posix(),cp,str(absent) if case=='missingnative' else desktop['outputDirectory'],'unused',case],'execute-'+case)
        match=re.search(r'STB_RUNNER_PASS '+case+r' checks=(\d+) result=(-?\d+) create=0 destroy=0',output)
        if not match or (case=='success' and int(match[2])!=255):raise ValueError('Actual STB JNI result missing')
        checks+=int(match[1]);results[case]={'checks':int(match[1]),'actualResult':int(match[2])}
    bind(b.JDK/'bin/server/jvm.dll')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_jni_stb_runner','buildReport':b.binding(ROOT/'artifacts/stb-java-runner-build.json'),'inputs':list(inputs.values()),'commands':commands,
        'casesPassed':len(cases),'checks':checks,'cases':results,'actualResult':255,'actualCreateCode':0,'actualDestroyCode':0,
        'realJniRunnerExecuted':True,'productionJavaStbWorkerExecuted':True,'actualJavaImageCallsExecuted':True,'injectedSuccessJava':False,
        'consoleTested':False,'javaStbVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/stb-java-runner-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'cases':len(cases),'checks':checks,'report':str(target)}))
if __name__=='__main__':main()
