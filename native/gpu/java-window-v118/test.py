"""Execute the actual JNI observer against typed supplied PC responses."""
from datetime import datetime,timezone
import json,os,subprocess
from pathlib import Path
from build import binding
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def main():
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';out=Path('D:/PS4-Java-Builds/gpu-java-window-reference-1.18')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    exe=out/'reference.exe';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');commands=[]
    includes=[ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include',ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include',ROOT/'.deps/mesa-source/mesa-25.0.7/include']
    cmd=[str(llvm/'clang++.exe'),'-std=c++17','-O1','-Wall','-Wextra','-Werror','-DKHRONOS_STATIC',*[arg for p in includes for arg in ('-I',str(p))],str(HERE/'reference.cpp'),'-static','-o',str(exe)]
    for name,argv in [('compile',cmd),('execute',[str(exe)])]:
        p=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=argv,exitCode=p.returncode,log=binding(log)))
        if p.returncode:raise ValueError(str(log))
        if name=='execute':result=json.loads(p.stdout)
    report=dict(schema=1,**result,inputs=[binding(p) for p in [__file__,HERE/'reference.cpp',HERE/'java_window.cpp',ROOT/'native/gpu/window-v117/video_trace.h']],commands=commands,scope='Actual native JNI observation code on PC with supplied typed responses; rejects phase reorder, timeouts, bad buffer sizes, corrupt canaries/pixels, missing context, incomplete flips and unsafe cleanup. No Java/GPU console execution claim.')
    target=ROOT/'artifacts/gpu-java-window-observer-reference-1.18.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=result['checks'],report=str(target))))
if __name__=='__main__':main()
