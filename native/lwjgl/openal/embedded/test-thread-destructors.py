"""Test the exact private native destructor source with real PC worker teardown."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent
def bind(p,expected=None):
    p=Path(p).resolve();s=hashlib.sha256(p.read_bytes()).hexdigest()
    if expected is not None and s!=expected:raise ValueError('Changed destructor source '+str(p))
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    buildPath=ROOT/'artifacts/openal-embedded-runtime-build.json';build=json.loads(buildPath.read_text());assert build['status']=='compiled_and_strict_linked_full_jvm_real_audioout';source=build['compatResolution']['threadDestructor']['privateSource']
    inputs=[bind(__file__),bind(HERE/'thread_destructor_reference.cpp'),bind(buildPath),bind(source['path'],source['sha256'])];commands=[];llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    out=Path('D:/PS4-Java-Builds/openal-thread-destructor-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    def run(command,name):
        command=list(map(str,command));inputs.append(bind(command[0]));p=subprocess.run(command,env=env,capture_output=True,text=True,timeout=90);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    obj=out/'destructors.o';rename={'__cxa_thread_atexit_impl':'reference_thread_atexit','pthread_key_create':'reference_key_create','pthread_getspecific':'reference_getspecific','pthread_setspecific':'reference_setspecific','malloc':'reference_malloc','free':'reference_free'}
    run([llvm/'clang.exe','-std=gnu11','-O2',*['-D'+a+'='+b for a,b in rename.items()],'-c',source['path'],'-o',obj],'compile-exact-production-source-with-response-wrappers');inputs.append(bind(obj))
    exe=out/'destructor-reference.exe';run([llvm/'clang++.exe','-std=c++17','-O2','-static',HERE/'thread_destructor_reference.cpp',obj,'-lwinpthread','-o',exe],'link-real-pthread-reference');inputs.append(bind(exe));cases=[]
    for case in ['normal','key-failure','allocation-failure','set-failure']:
        output=run([exe,case],case);match=re.fullmatch(r'THREAD_DTOR_REFERENCE_PASS case=([^ ]+) checks=(\d+) callbacks=(\d+) live=(\d+)\n?',output);assert match and match[1]==case and int(match[4])==0
        cases.append({'case':case,'checks':int(match[2]),'callbacksExecuted':int(match[3]),'retainedEntries':int(match[4])})
    for row in inputs:assert bind(row['path'])==row
    report={'schema':1,'status':'passed_real_thread_destructor_reference','outputDirectory':str(out),'inputs':inputs,'commands':commands,'cases':cases,'checks':sum(x['checks'] for x in cases),'samePrivateProductionSourceExecuted':True,'nativeCallbacksOnRealPcWorkers':True,'failureResponsesSupplied':True,'nativeTargetThreadTeardownVerified':False,'mainThreadProcessExitHookVerified':False,'consoleTested':False,'audibleToneConfirmed':False,'nativePlay':False,'scope':'Actual production destructor-list implementation on real pthread workers: owner thread, reverse-order callbacks, allocation release and failed key/allocation/arming cleanup. PC responses only; no PS4 TLS teardown or audio proof.'}
    p=ROOT/'artifacts/openal-embedded-thread-destructor-reference.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(p)}))
if __name__=='__main__':main()
