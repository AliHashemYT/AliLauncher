"""Compile real VideoOut observers with supplied PC firmware responses."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent


def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':sha}


def main():
    inputs={};commands=[]
    def bind(path):row=binding(path);inputs[row['path']]=row;return row
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    out=Path('D:/PS4-Java-Builds/gpu-window-video-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    exe=out/'video-reference.exe';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    bind(__file__);bind(HERE/'video.c');bind(ROOT/'native/gpu/window-v116/video_trace.c');bind(ROOT/'native/gpu/window-v116/video_trace.h')
    compile=[str(llvm/'clang.exe'),'-std=gnu11','-O1','-H','-Wall','-Wextra','-Werror','-DPS4JAVA_GPU_VIDEO_REFERENCE=1',
             '-idirafter',str(ROOT/'.deps/openorbis-0.5.4/include'),str(HERE/'video.c'),str(ROOT/'native/gpu/window-v116/video_trace.c'),
             '-static','-lpthread','-o',str(exe)]
    for name,argv in [('compile-reference',compile),('run-reference',[str(exe)])]:
        bind(argv[0]);p=subprocess.run(argv,env=env,capture_output=True,text=True,errors='replace',timeout=60)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':argv,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError('Window observer reference failed: '+str(log))
        if name.startswith('compile'):
            for line in p.stderr.splitlines():
                match=re.fullmatch(r'\.+ (.+)',line)
                if match:bind(match.group(1))
        else:result=json.loads(p.stdout)
    for row in inputs.values():
        if binding(row['path'])!=row:raise ValueError('Observer reference input changed')
    report={'schema':1,**result,'inputs':list(inputs.values()),'commands':commands,'executable':binding(exe),
            'scope':'Actual native observation/forwarding source on PC, supplied typed firmware responses. Failure codes, counts, acknowledgment IDs, fallback, timeout and ownership tested; no real console presentation.'}
    target=ROOT/'artifacts/gpu-window-video-reference-1.16.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(target)}))


if __name__=='__main__':main()
