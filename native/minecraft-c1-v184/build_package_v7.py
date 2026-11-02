"""1.83 object graph with guarded mesh caching and bounded chunk-streaming observations."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,shlex,subprocess,uuid
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.84-v7.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.83-v2.json';base=json.loads(bp.read_text());before=Path(base['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 profilepath=ROOT/'artifacts/chunk-stream-profile-1.84-v1.json';profile=json.loads(profilepath.read_text());cfg=next(x for x in profile['files']if x['remote']==profile['configurationRemote']);checked(cfg['local'])
 identity=str(uuid.uuid4());commands=[];sources=[];objects=dict(base['objects']);replacements={};env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 def transform(t):return re.sub(r'(?<![\d.])1\.83(?![\d.])','1.84',t).replace(base['buildId'],identity).replace('v183-','v184-').replace('"v183"','"v184"')
 def run(c,label,timeout=600):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n');assert shlex.split(rsp.read_text())==args;actual=[c[0],'@'+str(rsp)]
  r=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());classes=out/'bridge-classes'
 java=[p for p in (HERE/'r2').glob('*.java')if p.name not in ['PaletteCodecCache.java']and not p.name.endswith('Reference.java')]
 snapshot=out/'java-source';snapshot.mkdir();copied=[]
 for source in java:
  dest=snapshot/source.name;dest.write_bytes(source.read_bytes());copied.append(dest)
 java=copied
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-XDstringConcat=inline','-d',classes,*java],'compile-sparse-mesh-streaming-observer')
 jar=out/'ps4-real-minecraft-launch.jar';run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-observer');bridge=bind(jar)
 for h in before.glob('*.h'):
  text=transform(h.read_text())
  if h.name=='launch_profile.h':text=text.replace(base['configurationRemote'],profile['configurationRemote'])
  if h.name=='minecraft_inputs.h':
   previous='{PS4JAVA_MC_CONFIG_PATH,'+str(base['configurationInput']['local']['bytes'])+'ULL,"'+base['configurationInput']['local']['sha256']+'"}';assert text.count(previous)==1
   text=text.replace(previous,'{PS4JAVA_MC_CONFIG_PATH,'+str(cfg['local']['bytes'])+'ULL,"'+cfg['local']['sha256']+'"}')
   text=text.replace(str(base['observerJar']['bytes'])+'ULL,"'+base['observerJar']['sha256']+'"',str(bridge['bytes'])+'ULL,"'+bridge['sha256']+'"')
  (out/h.name).write_text(text,encoding='utf-8')
 for step in base['commands']:
  c=list(step['command'])
  if '-c'not in c:continue
  origin=Path(c[c.index('-c')+1]);oldobj=c[c.index('-o')+1];keys=[k for k,v in objects.items()if v['path']==oldobj];assert len(keys)==1;key=keys[0];source=out/origin.name;text=transform(origin.read_text())
  if key=='zero_bootstrap_gpu':
   needle='    JavaVMOption options[]={';assert text.count(needle)==1
   text=text.replace(needle,needle+'\n        {const_cast<char*>("-Dps4java.mesh.mode.file=/data/ps4java/orbiscraft-1.84-mesh.ini"),nullptr},')
  source.write_text(text,encoding='utf-8');c[c.index('-c')+1]=str(source);dest=out/(key+'.o');c[c.index('-o')+1]=str(dest);c[1:1]=['-I',str(out),'-I',str(HERE)]
  run(c,'compile-'+key);sources.append(bind(source));replacements[oldobj]=str(dest);objects[key]=bind(dest)
 link=list(next(s['command']for s in base['commands']if '-pie'in s['command']))
 for oldobj,newobj in replacements.items():assert link.count(oldobj)==1;link[link.index(oldobj)]=newobj
 elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-streaming-link')
 sources+=[bind(h)for h in out.glob('*.h')]+[bind(__file__)]
 payloads=dict(base['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
 result=dict(base);result.update(appVersion='1.84',status='bounded_mesh_light_L1_and_sampled_chunk_delivery_latency_candidate_console_pending',buildId=identity,baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources,commands=commands,linkMap=bind(out/'link.map'),observerJar=bridge,javaSources=[bind(p)for p in java],minecraftLaunchPayloads=payloads,
  controlProfile=bind(ROOT/"artifacts/chunk-stream-control-profile-1.84-v1.json"),configProfile=bind(profilepath),heapExperimentProfile=bind(profilepath),configurationRemote=profile['configurationRemote'],configurationInput=cfg,sharedProfileContractHeader=bind(out/'launch_profile.h'),console183Evidence=bind(ROOT/'artifacts/minecraft-c1-1.83-outcome-v1.json'),
  observerJarUnchanged=False,javaPayloadsByteIdentical182=False,all568JvmArchiveMembersUnchanged=True,javaHeapMiB=2048,initialHeapMiB=1024,renderDistanceChanged=False,terrainAlgorithmsChanged=False,chunkSchedulingPolicyChanged=False,physicalPerformanceGainMeasured=False,firstDrawIsPixelVisibility=False,consoleTested=False,heap2GiBVerifiedIn183TestedScope=True,heap2GiBVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
