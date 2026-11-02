"""Execute the exact cursor C against real desktop OpenGL, including readback."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-cursor-gl-reference-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-cursor-gl-reference-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 host=json.loads((ROOT/'artifacts/minecraft-interactive-java-reference-v2.json').read_text());prep=json.loads(Path(host['launchPreparation']['path']).read_text());jars=[r['file']['path'] for r in prep['desktopLibraries'] if 'lwjgl' in r['file']['path'].lower()];cp=os.pathsep.join(jars)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
 commands=[]
 def run(c,n):
  c=list(map(str,c));p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=90);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
 dll=out/'cursor-reference.dll';run([LLVM/'clang.exe','-std=c11','-O2','-shared','-I',JDK/'include','-I',JDK/'include/win32',HERE/'cursor.c',HERE/'cursor_reference_v2.c','-o',dll],'compile-exact-production-cursor')
 run([JDK/'bin/javac.exe','-cp',cp,'-d',out,HERE/'CursorGpuReferenceV2.java'],'compile-reference')
 options=[];c=host['commands'][-1]['command']
 for x in c:
  if x.startswith(('-Dorg.lwjgl.librarypath=','-Djava.library.path=')):options.append(x)
 text=run([JDK/'bin/java.exe',*options,'-cp',str(out)+os.pathsep+cp,'CursorGpuReferenceV2',dll],'real-core-gl-state-and-pixel-reference');m=re.search(r'CURSOR_GPU_REFERENCE checks=(\d+)',text);assert m
 result=dict(schema=1,status='exact_c_cursor_actual_opengl_state_and_pixel_checks_passed',source=bind(HERE/'cursor.c'),header=bind(HERE/'cursor.h'),fixture=bind(HERE/'CursorGpuReferenceV2.java'),jniFixture=bind(HERE/'cursor_reference_v2.c'),test=bind(__file__),checks=int(m[1]),actualGlfwAndOpenGl=True,actualPixelReadback=True,sourceReusedForTarget=True,targetVideoOutVerified=False,consoleTested=False,commands=commands)
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=result['checks'])),flush=True)
if __name__=='__main__':main()
