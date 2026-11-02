from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';GLFW=ROOT/'.deps/glfw-3.4/include';MESA=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include')
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/minecraft-game-profiler-reference-v1.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-game-profiler-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
for c,n in [([LLVM/'clang.exe','-std=c11','-O2','-I',GLFW,'-I',MESA,HERE/'profiler.c',HERE/'logging_policy.c',HERE/'profiler_reference.c','-o',out/'reference.exe'],'compile'),([out/'reference.exe'],'execute')]:
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,timeout=60);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log)
observed=json.loads(p.stdout);data=observed['profileCpuWallCalls']
assert data['drawApi']==dict(calls=6,microseconds=600) and data['uploadApi']==dict(calls=4,microseconds=400) and data['syncApi']==dict(calls=2,microseconds=200)
assert data['fsyncAllIncludingGameFiles']==dict(calls=1,microseconds=100) and data['cursorFramesDrawn']==data['cursorFramesSkipped']==data['cursorFailures']==1
result=dict(schema=1,status='actual_c_typed_wrappers_preserve_arguments_errno_and_target_semantics',source=bind(HERE/'profiler.c'),header=bind(HERE/'profiler.h'),loggingPolicy=bind(HERE/'logging_policy.c'),fixture=bind(HERE/'profiler_reference.c'),test=bind(__file__),wrappedGlFunctions=12,argumentWidthPreserved64=True,actualCWrappersExecuted=True,negativeAndPassThroughCases=True,fsyncActuallyCalled=True,injectedClock=True,observed=observed,commands=commands,consoleTested=False,performanceImprovementClaimed=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
