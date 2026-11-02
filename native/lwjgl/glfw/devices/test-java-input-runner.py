"""Real JNI worker plus hash/origin/exception and formatter failure checks."""
from datetime import datetime,timezone
import importlib.util,json,os,re,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
prior_spec=importlib.util.spec_from_file_location('t',ROOT/'native/lwjgl/glfw/test-runner.py');t=importlib.util.module_from_spec(prior_spec);prior_spec.loader.exec_module(t)
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected JNI reference anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/java-input-runner-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(ROOT/'.deps/mesa-25.0.7/x64')+os.pathsep+str(b.LLVM)+os.pathsep+env['PATH']
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting reference binding')
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError('JNI physical input reference failed '+str(log))
        return p.stdout
    bind(__file__);bind(t.__file__);here=Path(__file__).parent
    runner=read(ROOT/'artifacts/glfw-java-input-runner-build.json');desktop=read(ROOT/'artifacts/glfw-java-input-reference.json')
    java=read(ROOT/'artifacts/glfw-java-port-build.json');glfw=read(ROOT/'artifacts/glfw-java-runner-build.json')
    for report in (runner,desktop):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    text=t.FIXTURE.replace('"glfw_runner.h"','"java_input_runner.h"').replace('ps4jvm_java_glfw','ps4jvm_java_physical_input').replace('r.result==511','r.result==255').replace('x.result=510','x.result=254').replace('javaGlfwVerified','physicalJavaInputVerified').replace('GLFW_RUNNER_PASS','JAVA_INPUT_RUNNER_PASS')
    anchor='static int checks,markers;'
    text=once(text,anchor,anchor+'''
static jlong (JNICALL *metric_fn)(JNIEnv*,jclass,jint);
static bool supplied_formatter_hardware_flag=false;
extern "C" int64_t ps4java_java_input_metric(int item){
 if(item==0 && supplied_formatter_hardware_flag)return 1; // formatter unit case only
 return metric_fn?metric_fn(nullptr,nullptr,item):-ENODEV;
}
''')
    anchor=' if(!strcmp(scenario,"sha"))'
    setup='''
 char provider[4096];check(snprintf(provider,sizeof(provider),"%s/lwjgl_glfw.dll",argv[4])<(int)sizeof(provider),"provider path");
 HMODULE input=LoadLibraryA(provider);if(input)metric_fn=reinterpret_cast<jlong(JNICALL*)(JNIEnv*,jclass,jint)>(GetProcAddress(input,"Java_org_lwjgl_glfw_Ps4JavaPhysicalInput_metric"));
 if(strcmp(scenario,"missingnative")){
  check(input && metric_fn,"reference JNI metric export");
  auto api=env->FindClass("org/lwjgl/glfw/Ps4JavaPhysicalInput");check(api&&!env->ExceptionCheck(),"native lifecycle API initialized");
  auto driver=env->FindClass("PhysicalInputReference");check(driver&&!env->ExceptionCheck(),"supplied desktop source type");
  auto prepare=env->GetStaticMethodID(driver,"prepare","(I)I");check(prepare&&!env->ExceptionCheck(),"supplied desktop source method");
  check(env->CallStaticIntMethod(driver,prepare,0)==0,"supplied source configured");check(!env->ExceptionCheck(),"source configuration exception check");
 }
'''
    if text.count(anchor)!=1:raise ValueError('Unexpected setup insertion')
    text=text.replace(anchor,setup+anchor)
    anchor='  auto refuse=[&]'
    # Positive formatter cases supply only the hardware flag; actual source and
    # Java callbacks remain the explicit PC reference. Never console evidence.
    if text.count(anchor)!=1:raise ValueError('Unexpected formatter case insertion')
    text=text.replace(anchor,'  supplied_formatter_hardware_flag=true;\n'+anchor)
    fixture=out/'fixture.cpp';fixture.write_text(text);bind(fixture);exe=out/'fixture.exe'
    run([b.LLVM/'clang++.exe','-std=c++17','-O2','-I',here,'-I',ROOT/'native/lwjgl/glfw','-I',b.JDK/'include','-I',b.JDK/'include/win32',runner['source']['path'],runner['formatSource']['path'],fixture,'-o',exe],'compile-real-jni-fixture');bind(exe)
    wrong=out/'wrong-origin.jar';shutil.copyfile(runner['fixtureJar']['path'],wrong);bind(wrong)
    absent=out/'missing-native';absent.mkdir()
    for name in ('lwjgl.dll','lwjgl_opengl.dll'):
        old=Path(desktop['outputDirectory'])/name;bind(old);shutil.copyfile(old,absent/name);bind(absent/name)
    cases=['success','sha','length','relative','pending','wrongorigin','missingnative'];checks=0
    for case in cases:
        cp=os.pathsep.join((str(Path(desktop['outputDirectory'])/'reference-classes'),java['coreJar']['path'],java['glJar']['path'],glfw['fixtureJar']['path'],str(wrong) if case=='wrongorigin' else runner['fixtureJar']['path']))
        output=run([exe,b.JDK/'bin/server/jvm.dll',Path(runner['fixtureJar']['path']).as_posix(),cp,str(absent) if case=='missingnative' else desktop['outputDirectory'],'unused',case],'execute-'+case)
        match=re.search(r'JAVA_INPUT_RUNNER_PASS '+case+r' checks=(\d+) result=(\d+) create=0 destroy=0',output)
        if not match or (case=='success' and int(match[2])!=255):raise ValueError('Actual JNI input worker result missing')
        checks+=int(match[1])
    bind(b.JDK/'bin/server/jvm.dll')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'passed_desktop_jni_java_input_runner','buildReport':b.binding(ROOT/'artifacts/glfw-java-input-runner-build.json'),
        'inputs':list(inputs.values()),'commands':commands,'casesPassed':7,'checks':checks,'actualResult':255,'actualCreateCode':0,'actualDestroyCode':0,
        'realJniRunnerExecuted':True,'actualJavaCallbacksExecuted':True,'injectedSuccessJava':False,'suppliedInputSource':True,'formatterPositiveCaseUsesSuppliedHardwareFlag':True,
        'consoleTested':False,'physicalJavaInputVerified':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'reference-report.json').write_text(data);target=ROOT/'artifacts/glfw-java-input-runner-reference.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'cases':7,'checks':checks,'report':str(target)}))
if __name__=='__main__':main()
