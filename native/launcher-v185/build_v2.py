"""Add a native frontend to the physical1.83 engine, retaining its frozen runtime."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,subprocess,shlex,uuid,zipfile
from common import ROOT,HERE,LLVM,bind
def main():
 target=ROOT/'artifacts/native-launcher-build-1.85-v2.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.83-v2.json';base=json.loads(bp.read_text());before=Path(base['outputDirectory'])
 out=Path('H:/PS4-Java-Builds/native-launcher-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 identity=str(uuid.uuid4());commands=[];objects=dict(base['objects']);sources=[];replacements={};env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n');assert shlex.split(rsp.read_text())==args;actual=[c[0],'@'+str(rsp)]
  r=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 def transform(t):return re.sub(r'(?<![\d.])1\.83(?![\d.])','1.85',t).replace(base['buildId'],identity).replace('v183-','v185-').replace('"v183"','"v185"')
 js=out/'java-source';js.mkdir()
 for row in base['javaSources']:
  p=Path(row['path']);assert bind(p)==row;t=p.read_text()
  if p.name=='RealMinecraftStart.java':
   t=t.replace('Path.of(required(p, "gameDir")).toRealPath()','InstanceSelection.game(Path.of(required(p, "gameDir")).toRealPath())')
   t=t.replace('new FileOutputStream(log)','InstanceSelection.output(log,game)')
   t=t.replace('            HeapExperiment.run();','            if(Boolean.getBoolean("ps4java.developer"))HeapExperiment.run();')
  (js/p.name).write_text(t)
 (js/'InstanceSelection.java').write_bytes((HERE/'r2/InstanceSelection.java').read_bytes())
 JDK=ROOT/'.deps/jdk-17.0.16+8/bin';image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());classes=out/'classes'
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-XDstringConcat=inline','-d',classes,*[p for p in js.glob('*.java')if p.name!='PaletteCodecCache.java']],'compile-native-instance-game-bridge')
 assert bind(base['observerJar']['path'])==base['observerJar']
 with zipfile.ZipFile(base['observerJar']['path'])as original:
  for n in original.namelist():
   if n.startswith('org/ps4java/launch/PaletteCodecCache')and n.endswith('.class'):(classes/n).write_bytes(original.read(n))
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-instance-bridge');bridge=bind(jar)
 for h in before.glob('*.h'):
  t=transform(h.read_text())
  if h.name=='minecraft_inputs.h':t=t.replace(str(base['observerJar']['bytes'])+'ULL,"'+base['observerJar']['sha256']+'"',str(bridge['bytes'])+'ULL,"'+bridge['sha256']+'"')
  (out/h.name).write_text(t)
 maincommand=None
 for step in base['commands']:
  c=list(step['command'])
  if '-c'not in c:continue
  origin=Path(c[c.index('-c')+1]);oldobj=c[c.index('-o')+1];key=next(k for k,v in objects.items()if v['path']==oldobj);source=out/origin.name;t=transform(origin.read_text())
  if key=='main':
   t='#include "platform.h"\n'+t
   needle='int main(void){';assert t.count(needle)==1
   t=t.replace(needle,needle+'\n    module_code=(int32_t)sceSysmoduleLoadModuleInternal(ORBIS_SYSMODULE_INTERNAL_SYSTEM_SERVICE);\n    if(module_code)finish(0,module_code);\n    if(!orbiscraft_boot_game()){int front=orbiscraft_frontend();if(front==1){int e=orbiscraft_exec_game();finish(0,e);}finish(0,front);}\n')
   needle='int configuration_code=ps4java_runtime_load();';assert t.count(needle)==1
   t=t.replace(needle,needle+'ps4java_runtime_instance_heap(orbiscraft_selected_heap());')
   needle='    finish(6,exit_code);';assert t.count(needle)==1
   t=t.replace(needle,'    if(!exit_code){int c=orbiscraft_return_launcher(exit_code);ps4java_gpu_trace("launcher-restart-returned",0,c);}\n'+needle)
   maincommand=list(c)
  if key=='runtime_v2':
   t+='\nvoid ps4java_runtime_instance_heap(int mib){if(mib==1536||mib==2048){heap=mib;initial_heap=mib==1536?768:1024;}}\n'
  if key=='zero_bootstrap_gpu':
   needle='    JavaVMOption options[]={';assert t.count(needle)==1
   t=t.replace(needle,needle+'\n        {const_cast<char*>("-Dps4java.launcher.root=/data/ps4java/launcher/v1"),nullptr},')
  source.write_text(t);c[c.index('-c')+1]=str(source);dest=out/(key+'.o');c[c.index('-o')+1]=str(dest);c[1:1]=['-I',str(out),'-I',str(HERE/'r2')]
  if key=='main':c[1:1]=['-include',str(HERE/'runtime_extension.h')]
  run(c,'compile-'+key);sources.append(bind(source));replacements[oldobj]=str(dest);objects[key]=bind(dest)
 assert maincommand
 # Reuse target/sysroot/include flags from the actual working engine compilation.
 for name in ['store','ui','platform']:
  source=HERE/'r2'/(name+'.cpp');dest=out/(name+'.o');c=list(maincommand);c[0]=str(LLVM/'clang++.exe');c=[x.replace('-std=gnu11','-std=c++17')for x in c];c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(dest);c[1:1]=['-I',str(HERE/'r2'),'-isystem',str(ROOT/'.deps/openorbis-0.5.4/include/c++/v1')]
  run(c,'compile-launcher-'+name);objects['launcher_'+name]=bind(dest);sources.append(bind(source))
 link=list(next(s['command']for s in base['commands']if '-pie'in s['command']))
 for old,new in replacements.items():assert link.count(old)==1;link[link.index(old)]=new
 # Place frontend objects before archive resolution.
 pos=next(i for i,x in enumerate(link)if x.endswith('.a'));link[pos:pos]=[objects['launcher_'+n]['path']for n in ['store','ui','platform']]
 elf=out/'orbiscraft-launcher.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-launcher-engine-link')
 sources+=[bind(p)for p in out.glob('*.h')]+[bind(p)for p in (HERE/'r2').glob('*.h')]+[bind(__file__)]
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 result=dict(base);result.update(appVersion='1.85',title='OrbisCraft Launcher',titleId='PSJV00004',status='native_controller_instance_frontend_and_fresh_process_handoff_candidate',buildId=identity,baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources,commands=commands,linkMap=bind(out/'link.map'),observerJar=bridge,javaSources=[bind(p)for p in js.glob('*.java')],minecraftLaunchPayloads=payloads,configurationRemote=base['configurationRemote'],heavyHeapPreflightDefaultDisabled=True,oneJvmPerProcess=True,gameplayEngineBaseline='physical1.83',speculative184MeshOptimizationEnabled=False,fabricVerified=False,consoleTested=False,publicRedistributionReady=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
