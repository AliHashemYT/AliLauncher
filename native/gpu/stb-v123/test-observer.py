"""Execute the actual C++ STB observer against bounded supplied JNI/EGL/video values."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)
def main():
    out=Path('D:/PS4-Java-Builds/gpu-stb-observer-reference-1.23')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def bind(path):
        row=binding(path);inputs[row['path']]=row;return row
    def run(command,name):
        command=list(map(str,command));bind(command[0]);p=subprocess.run(command,capture_output=True,text=True,env=env,timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=command,exitCode=p.returncode,log=binding(log)))
        if p.returncode:raise ValueError('Observer reference failed '+str(log))
        return p.stdout
    for path in [Path(__file__),HERE/'observer_reference.cpp',HERE/'stb_session.cpp',HERE/'stb_session.h',HERE/'reference/EGL/egl.h',ROOT/'native/gpu/window-v117/video_trace.h',jdk/'include/jni.h',jdk/'include/win32/jni_md.h']:bind(path)
    exe=out/'observer-reference.exe'
    run([llvm/'clang++.exe','-std=c++17','-O1','-Wall','-Wextra','-Werror','-I',HERE/'reference','-I',jdk/'include','-I',jdk/'include/win32',HERE/'observer_reference.cpp','-o',exe],'compile-actual-observer');bind(exe)
    fragment=out/'supplied-observer-summary.json';output=run([exe,fragment],'run-actual-observer');bind(fragment);match=re.search(r'STB_OBSERVER_REFERENCE_PASS cases=(\d+) checks=(\d+) suppliedJni=true actualJava=false actualGpu=false',output);assert match
    data=json.loads(fragment.read_text());assert data['referenceOnly'] is True and set(data)=={'referenceOnly','javaStb','javaStbException'}
    assert data['javaStbException']==dict(type='',hint=0,cleared=False)
    row=data['javaStb'];assert row['code']==0 and row['phase']==4 and row['result']==511 and row['frames']==2 and row['submitted']==row['acknowledged']==3 and row['guards'] is True and row['nativeRendererChecked'] is True
    assert row['pixels']==[[255,0,0,255,0,255,0,255,0,0,255,255,255,255,255,255],[10,22,36,255,80,255,190,255,80,255,190,255,255,0,0,255]]
    for old in inputs.values():assert binding(old['path'])==old
    report=dict(schema=1,status='passed_actual_stb_observer_supplied_boundary_reference',outputDirectory=str(out),inputs=list(inputs.values()),commands=commands,productionObserver=binding(HERE/'stb_session.cpp'),cases=int(match[1]),checks=int(match[2]),actualProductionCppExecuted=True,actualJniVmExecuted=False,actualJavaExecuted=False,actualGpuExecuted=False,consoleTested=False,syntheticFullConsoleReceiptConstructed=False,suppliedObserverFragment=binding(fragment),nativePlay=False,scope='Actual production observer compiled on Windows using real JDK JNI interface definitions and supplied JNI/EGL/video behavior. Tests exercise pointer capacities, canaries, phases, renderer checks, flip/lifecycle bounds, exact JNI registration/arguments, local-frame cleanup, resource counters, and digest shape. The accepted low-level fragment is explicitly referenceOnly, never a console receipt.')
    target=ROOT/'artifacts/gpu-stb-observer-reference-1.23.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'reference-report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=report['status'],cases=report['cases'],checks=report['checks'],report=str(target))))
if __name__=='__main__':main()
