from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,re
from build import ROOT,HERE,LLVM,JDK,bind
def main():
 target=ROOT/'artifacts/fps-gl-reference-1.75-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/fps-reference-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 host=json.loads((ROOT/'artifacts/minecraft-interactive-java-reference-v2.json').read_text());prep=json.loads(Path(host['launchPreparation']['path']).read_text());cp=os.pathsep.join(r['file']['path'] for r in prep['desktopLibraries'] if 'lwjgl' in r['file']['path'].lower())
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
 for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
 def run(c,label):
  c=list(map(str,c));p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);return p.stdout
 dll=out/'fps-reference.dll';run([LLVM/'clang.exe','-std=c11','-O2','-shared','-I',JDK.parent/'include','-I',JDK.parent/'include/win32','-I',ROOT/'native/minecraft-world-v1',HERE/'fps.c',HERE/'fps_jni_reference.c','-o',dll],'compile-actual-overlay')
 run([JDK/'javac.exe','-cp',cp,'-d',out,HERE/'FpsGpuReference.java'],'compile-real-GL-fixture')
 options=[x for x in host['commands'][-1]['command'] if x.startswith(('-Dorg.lwjgl.librarypath=','-Djava.library.path='))]
 text=run([JDK/'java.exe',*options,'-cp',str(out)+os.pathsep+cp,'FpsGpuReference',dll],'actual-GL-pixels-and-state')
 match=re.search(r'FPS_GPU_REFERENCE_PASS checks=(\d+)',text);assert match
 report=dict(schema=1,status='actual_overlay_real_OpenGL_pixels_state_and_known_frame_statistics_passed',checks=int(match[1]),commands=commands,source=bind(HERE/'fps.c'),actualOpenGl=True,actualReadback=True,consoleTested=False,scope='Real desktop OpenGL validates overlay pixels/state and deterministic frame-time arithmetic, not PS4 overlay overhead or gameplay FPS.')
 target.write_text(json.dumps(report,indent=2)+'\n');print(text.strip());print(str(target))
if __name__=='__main__':main()
