from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
from wsi_build import ROOT,HERE,LLVM,bind
def main():
 target=ROOT/'artifacts/minecraft-components-1.76-v3.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/components-1.76')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
 def run(c,label,expected=0):
  c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);print(label+' passed',flush=True);return p.stdout
 def extract(text):
  first=text.index('struct wsi_orbis_scanout {');last=text.index('/* ',text.index('\n   return NULL;\n}',first)+20)
  start=text.index('void\nwsi_orbis_scanout_destroy(')
  return text[first:last]+text[start:]
 source=(HERE/'wsi_orbis.c').read_text(encoding='utf-8');(out/'actual_scanout.inc').write_text(extract(source),encoding='utf-8')
 exe=out/'scanout.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',HERE,'-I',out,'-idirafter',ROOT/'.deps/openorbis-0.5.4/include',HERE/'scanout_reference.c','-lwinpthread','-o',exe],'compile-production-scanout-lifecycle');scanout=run([exe],'exclusive-open-resize-late-destroy-and-failure-unwind')
 # Negative fixture: the old production implementation fails the same retained-owner test.
 old=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/src/vulkan/wsi/wsi_orbis.c')
 (out/'actual_scanout.inc').write_text(extract(old.read_text(encoding='utf-8')),encoding='utf-8');negative=out/'old-scanout.exe'
 run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',HERE,'-I',out,'-idirafter',ROOT/'.deps/openorbis-0.5.4/include',HERE/'scanout_reference.c','-lwinpthread','-o',negative],'compile-old-scanout');run([negative],'old-scanout-reproduces-exclusive-open-failure',1)
 (out/'actual_scanout.inc').write_text(extract(source),encoding='utf-8')
 exe=out/'allocation.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',HERE,HERE/'alloc_reference.c','-lwinpthread','-o',exe],'compile-production-libc-accounting');alloc=run([exe],'allocation-lifetime-error-and-concurrency')
 for iteration in range(20):run([exe],'allocation-race-regression-'+str(iteration))
 result=dict(schema=1,status='changed_components_host_verified',commands=commands,outputDirectory=str(out),source=bind(HERE/'wsi_orbis.c'),allocationSource=bind(HERE/'native_alloc.c'),scanout=scanout,allocations=alloc,consolePresentationVerified=False,scope='Actual extracted production scanout lifecycle with typed firmware boundary. Does not establish HDMI pixels, GPU timing or safe 2GiB heap.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
if __name__=='__main__':main()
