"""Add only requested compatibility-profile support to the preserved GLFW archive."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,hashlib,shutil,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def bind(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 target=HERE/'platform-build.json';assert not target.exists()
 original=ROOT/'artifacts/display-native-1.76-v3.json';baseline=json.loads(original.read_text());old=Path(baseline['source']['path']);assert bind(old)==baseline['source']
 current=json.loads((ROOT/'artifacts/native-launcher-build-2.15-v1.json').read_text());link=next(c['command'] for c in current['commands'] if '-pie' in c['command']);archive0=next(Path(x) for x in link if x.endswith('libglfw_orbis_gpu_input.a'))
 assert bind(archive0)==baseline['archive'], 'Actual linked GLFW archive differs from preserved platform source baseline'
 out=Path('G:/OrbisCraft-Builds/legacy-lwjgl2')/datetime.now(timezone.utc).strftime('platform-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 text=old.read_text();a='cc->source==GLFW_OSMESA_CONTEXT_API || cc->profile==GLFW_OPENGL_COMPAT_PROFILE';assert text.count(a)==1;text=text.replace(a,'cc->source==GLFW_OSMESA_CONTEXT_API')
 a='target.profile=GLFW_OPENGL_CORE_PROFILE;owner=window;';assert text.count(a)==1;text=text.replace(a,'/* Only an explicitly requested legacy profile changes behavior. Modern core requests retain the proven path. */\n    target.profile=cc->profile==GLFW_OPENGL_COMPAT_PROFILE?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE;owner=window;')
 text=text.replace('#include "../gpu/window-v117/video_trace.h"','#include "video_trace.h"').replace('OpenGL core window','OpenGL window')
 source=HERE/'native/platform_legacy.c';source.write_text(text);commands=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(cmd,label,cwd=out):
  cmd=list(map(str,cmd));
  if Path(cmd[0]).name=="display-reference.exe":(out/"display.pending").unlink(missing_ok=True)
  r=subprocess.run(cmd,capture_output=True,text=True,env=env,cwd=cwd,timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);print(label+' passed',flush=True);return r.stdout
 templates=[x['command'] for x in baseline['commands'] if '-c'in x['command'] and str(old) in x['command']]
 objects=[]
 for host in [False,True]:
  c=list(next(c for c in templates if ('--target=x86_64-pc-freebsd12-elf' in c)!=host));dest=out/('host-platform.o'if host else baseline['changedArchiveMembers'][0]);c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);c[1:1]=['-I',str(ROOT/'native/gpu/window-v117')];run(c,'compile-'+('host'if host else'target'));objects.append(dest)
 archive=out/'libglfw_orbis_gpu_input_legacy.a';shutil.copyfile(archive0,archive);archive.chmod(0o666);run([LLVM/'llvm-ar.exe','r',archive,objects[0]],'replace-one-platform-member')
 before=run([LLVM/'llvm-ar.exe','t',archive0],'before-members').splitlines();after=run([LLVM/'llvm-ar.exe','t',archive],'after-members').splitlines();assert before==after
 changed=[]
 for name in before:
  a=subprocess.run([LLVM/'llvm-ar.exe','p',archive0,name],capture_output=True,check=True).stdout;b=subprocess.run([LLVM/'llvm-ar.exe','p',archive,name],capture_output=True,check=True).stdout
  if a!=b:changed.append(name)
 assert changed==baseline['changedArchiveMembers']
 ref0=Path(baseline['outputDirectory'])/'display_reference.c';ref=out/'display_reference.c';t=ref0.read_text()
 t=t.replace('static EGLContext current;','static int compat;\nstatic EGLContext current;').replace('profile==EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR','profile==(compat?EGL_CONTEXT_OPENGL_COMPATIBILITY_PROFILE_BIT_KHR:EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR)').replace('name==0x9126?1:0','name==0x9126?(compat?2:1):0')
 t=t.replace('int main(int argc,char** argv){','int main(int argc,char** argv){\n    compat=argc==2&&!strcmp(argv[1],"--compat");')
 t=t.replace('glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE)','glfwWindowHint(GLFW_OPENGL_PROFILE,compat?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE)');ref.write_text(t)
 rc=list(next(x['command'] for x in baseline['commands'] if '-c'in x['command'] and str(ref0)in x['command']));ro=out/'display_reference.o';rc[rc.index('-c')+1]=str(ref);rc[rc.index('-o')+1]=str(ro);run(rc,'compile-real-GLFW-reference')
 lc=list(next(x['command'] for x in baseline['commands'] if '-static'in x['command']and'-c'not in x['command']));lc=[str(objects[1])if x==str(Path(baseline['outputDirectory'])/'host-platform.o')else str(ro)if x==str(Path(baseline['outputDirectory'])/'display_reference.o')else x for x in lc];exe=out/'display-reference.exe';lc[lc.index('-o')+1]=str(exe);run(lc,'link-real-GLFW-reference')
 results={n:run([exe,*args],'execute-'+n)for n,args in [('preserved-core',[]),('compatibility-profile',['--compat']),('cleanup-failure',['--close-failure'])]}
 receipt=dict(schema=1,status='compiled_native_and_actual_GLFW_host_profile_routing_passed',source=bind(source),sourceBaseline=baseline['source'],linkedBuild=bind(ROOT/'artifacts/native-launcher-build-2.15-v1.json'),baselineArchive=bind(archive0),archive=bind(archive),changedArchiveMembers=changed,commands=commands,results=results,consoleTested=False,realGPUReadbackVerified=False,notes='EGL endpoints in C reference are supplied. Java fixed-function proof must execute on actual console before claiming native support.')
 target.write_text(json.dumps(receipt,indent=2)+'\n');print(target)
if __name__=='__main__':main()
