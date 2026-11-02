from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
from build import ROOT,HERE,LLVM,bind
def main():
 target=ROOT/'artifacts/video-generation-reference-1.75-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/video-generation-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label,expected=0):
  c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=60);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);return p.stdout
 exe=out/'video-generation.exe';run([LLVM/'clang.exe','-std=gnu11','-O2','-static','-DPS4JAVA_GPU_VIDEO_REFERENCE=1','-idirafter',ROOT/'.deps/openorbis-0.5.4/include',HERE/'video_trace_v3.c',HERE/'video_generation_reference.c','-lwinpthread','-o',exe],'compile-actual-video-observer');text=run([exe],'four-scanout-generations-and-failed-open')
 old=out/'old-video.exe';run([LLVM/'clang.exe','-std=gnu11','-O2','-static','-DPS4JAVA_GPU_VIDEO_REFERENCE=1','-idirafter',ROOT/'.deps/openorbis-0.5.4/include',ROOT/'native/gpu/window-v117/video_trace.c',HERE/'video_generation_reference.c','-lwinpthread','-o',old],'compile-old-observer')
 failed=run([old],'old-observer-reproduces-false-generation-state',1)
 target.write_text(json.dumps(dict(schema=1,status='actual_VideoOut_observer_generation_reuse_passed',outputDirectory=str(out),source=bind(HERE/'video_trace_v3.c'),originalSource=bind(ROOT/'native/gpu/window-v117/video_trace.c'),fixture=bind(HERE/'video_generation_reference.c'),commands=commands,execution=text.strip(),consoleTested=False,scope='Actual transparent forwarding observer with typed supplied firmware endpoints. New scanout and reused handles do not fabricate errors when flip sequence restarts; cumulative totals preserved.'),indent=2)+'\n');print(text.strip());print(str(target))
if __name__=='__main__':main()
