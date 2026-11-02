"""Actual Java LWJGL dispatch into source-built OpenAL/AudioOut with PC responses."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=ROOT/'native/lwjgl/openal'
FIXTURE='''import org.lwjgl.openal.Ps4JavaOpenALProbe;
public final class OpenALReferenceDriver {
    private static native String snapshot();
    public static void main(String[] args)throws Exception {
        String result=null;Throwable failure=null;
        try {result=Ps4JavaOpenALProbe.run(args[0],args[1]);}catch(Throwable e){failure=e;}
        if(args[2].equals("open-failure")) {
            if(failure==null || !failure.toString().contains("context created and current"))throw new AssertionError("expected exact failed native open",failure);
            boolean providerReleased=false;try{org.lwjgl.openal.ALC.getFunctionProvider();}catch(IllegalStateException expected){providerReleased=true;}
            boolean capsReleased=false;try{org.lwjgl.openal.AL.getCapabilities();}catch(IllegalStateException expected){capsReleased=true;}
            if(!providerReleased || !capsReleased)throw new AssertionError("failed-open Java state cleanup");
            System.out.println("PROBE {\\"status\\":\\"expected_native_open_failure\\",\\"cleanupReached\\":true,\\"providerReleased\\":true,\\"capabilitiesReleased\\":true,\\"consoleTested\\":false}");
        } else {if(failure!=null)throw new AssertionError(failure);System.out.println("PROBE "+result);}
        System.out.println("DRIVER "+snapshot());
    }
}'''
def bind(p,sha=None):
    p=Path(p).resolve();s=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha is not None and s!=sha:raise ValueError('Changed Java reference input '+str(p))
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-openal-java-reference-1.19')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs=[];commands=[]
    def add(p,sha=None):row=bind(p,sha);inputs.append(row);return row
    def read(p):add(p);return json.loads(Path(p).read_text(encoding='utf-8-sig'))
    add(__file__);java=read(ROOT/'artifacts/openal-lwjgl-java-build.json');backend=read(ROOT/'artifacts/openal-audioout-reference.json');lock=read(ROOT/'native/audio/openal-loopback/sources.lock.json');host=read(ROOT/'artifacts/glfw-java-desktop-reference.json')
    assert backend['status']=='passed_source_built_openal_audioout_reference'
    gpu=read(ROOT/'artifacts/gpu-java-window-build-1.18.json');java=dict(java,coreJar=gpu['coreJar'])
    for row in backend['inputs']:add(row['path'],row['sha256'])
    add(backend['archive']['path'],backend['archive']['sha256']);add(HERE/'provider.c');add(HERE/'reference_driver.cpp');add(java['jar']['path'],java['jar']['sha256']);add(java['coreJar']['path'],java['coreJar']['sha256'])
    official=Path(host['outputDirectory'])/'lwjgl.dll';original=next(row for row in host['inputs'] if row['path']==str(official));add(official,original['sha256']);shutil.copyfile(official,out/'lwjgl.dll');add(out/'lwjgl.dll')
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8';sdk=ROOT/'.deps/openorbis-0.5.4';env=dict(os.environ)
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
    env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');env['ALSOFT_DRIVERS']='orbis';env['ALSOFT_LOGLEVEL']='0';env.pop('PS4JAVA_OPENAL_REFERENCE_OPEN_FAILURE',None)
    def run(command,name,caseEnv=None):
        command=list(map(str,command));add(command[0]);p=subprocess.run(command,env=caseEnv or env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode or 'WARNING in native method' in p.stdout+p.stderr:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    flags=['-O2','-g','-fPIC','-I',Path(lock['source'])/'include','-I',jdk/'include','-I',jdk/'include/win32']
    provider=out/'provider.o';driver=out/'reference_driver.o'
    run([llvm/'clang.exe','-std=gnu11',*flags,'-c',HERE/'provider.c','-o',provider],'compile-host-provider');add(provider)
    run([llvm/'clang++.exe','-std=c++17',*flags,'-idirafter',sdk/'include','-c',HERE/'reference_driver.cpp','-o',driver],'compile-typed-audioout-responses');add(driver)
    dll=out/'lwjgl_openal.dll';run([llvm/'clang++.exe','-shared','-static',provider,driver,backend['archive']['path'],'-lwinpthread','-lole32','-luuid','-lshell32','-o',dll],'link-real-backend-jni');add(dll)
    fixture=out/'OpenALReferenceDriver.java';fixture.write_text(FIXTURE);add(fixture);classes=out/'classes';classes.mkdir();cp=os.pathsep.join((java['coreJar']['path'],java['jar']['path']))
    run([jdk/'bin/javac.exe','--release','17','-cp',cp,'-d',classes,fixture],'compile-reference-driver')
    cases=[]
    for name,explicit,failure in [('explicit',True,False),('automatic',False,False),('native-open-failure',True,True)]:
        caseEnv=dict(env)
        if failure:caseEnv['PS4JAVA_OPENAL_REFERENCE_OPEN_FAILURE']='1'
        output=run([jdk/'bin/java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.openal.explicitInit='+str(explicit).lower(),'-Djava.library.path='+str(out),'-cp',str(classes)+os.pathsep+cp,'OpenALReferenceDriver',java['coreJar']['path'],java['jar']['path'],'open-failure' if failure else 'success'],'execute-'+name,caseEnv)
        probe=json.loads(next(line[6:] for line in output.splitlines() if line.startswith('PROBE ')));driver=json.loads(next(line[7:] for line in output.splitlines() if line.startswith('DRIVER ')))
        assert driver['typedFirmwareResponsesSupplied'] is True and not driver['portRetained'] and not driver['pendingBuffer'] and driver['consoleTested'] is False
        if failure:assert probe['status']=='expected_native_open_failure' and driver['opens']==1 and driver['writes']==driver['closes']==0
        else:assert probe['status']=='passed_actual_lwjgl_openal_calls' and probe['sourceReleased'] and probe['bufferReleased'] and probe['contextReleased'] and probe['deviceReleased'] and driver['opens']==driver['closes']==1 and driver['writes']>0 and driver['energy']>0 and 0<driver['peak']<=32768
        cases.append({'case':name,'probe':probe,'actualDriver':driver})
    for row in inputs:assert bind(row['path'])==row
    report={'schema':1,'status':'passed_real_java_lwjgl_openal_audioout_reference','outputDirectory':str(out),'inputs':inputs,'commands':commands,'cases':cases,'sourceBuiltOpenALBackendExecuted':True,'actualLwjglJavaCallsExecuted':True,'officialDesktopCoreJniUsed':True,'typedFirmwareResponsesSupplied':True,'consoleTested':False,'javaOpenALVerified':False,'audioOutPcmSubmitted':False,'audibleToneConfirmed':False,'nativePlay':False,'scope':'Actual Java17/LWJGL3.3.1 generic JNI dispatch into real source-built OpenAL Soft/AudioOut adapter on PC. Supplied firmware responses verify mixer output and ownership, not PS4 audio or audibility.'}
    p=ROOT/'artifacts/openal-lwjgl-java-reference-1.19.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'cases':len(cases),'report':str(p)}))
if __name__=='__main__':main()
