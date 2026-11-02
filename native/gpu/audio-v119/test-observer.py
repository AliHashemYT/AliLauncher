"""Actual AudioOut observation wrappers with supplied typed sink responses."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,subprocess
from build import binding
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def main():
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';out=Path('D:/PS4-Java-Builds/audio-observer-reference-1.19')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');exe=out/'reference.exe';commands=[]
    cases=['success','silent','open-failure','write-failure','close-failure','changed-copy','wrong-owner','missing-drain']
    cmd=[llvm/'clang.exe','-std=gnu11','-O1','-Wall','-Wextra','-Werror','-static',HERE/'observer_reference.c',HERE/'audio_observer.c','-lpthread','-o',exe]
    results=[]
    for name,args in [('compile',cmd)]+[(case,[exe,case]) for case in cases]:
        args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True,text=True,timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=args,exitCode=p.returncode,log=binding(log)))
        if p.returncode:raise ValueError(str(log))
        if name!='compile':results.append(json.loads(p.stdout))
    report=dict(schema=1,status='passed_actual_audio_observer_reference',cases=results,inputs=[binding(p) for p in [__file__,HERE/'observer_reference.c',HERE/'audio_observer.c',HERE/'audio_observer.h',ROOT/'native/audio/v141/orbis_pcm.h']],commands=commands,consoleTested=False,hardwarePositiveAccepted=False,scope='Actual native observation wrappers preserve typed call results and reject silent-only mixing, failed open/write/close, altered PCM copy, foreign owner and undrained output. Supplied sink responses on PC; no native PCM or audibility claim.')
    target=ROOT/'artifacts/gpu-audio-observer-reference-1.19.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],cases=len(results),report=str(target))))
if __name__=='__main__':main()
