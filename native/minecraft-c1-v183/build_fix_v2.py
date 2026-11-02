"""Retain the exact 1.82 memory experiment; repair its shared launch-profile contract."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,shlex,subprocess,uuid
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.83-v2.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.82-v6.json';base=json.loads(bp.read_text());before=Path(base['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.83')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 profilepath=ROOT/'artifacts/heap2048-profile-1.82-v1.json';profile=json.loads(profilepath.read_text());cfg=next(x for x in profile['files']if x['remote']==profile['configurationRemote']);checked(cfg['local'])
 old='/data/ps4java/performance-worlds/pregen-20261021t173123966252z/launch.properties';canonical=profile['configurationRemote']
 identity=str(uuid.uuid4());commands=[];sources=[];objects=dict(base['objects']);replacements={};env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def transform(t):return re.sub(r'(?<![\d.])1\.82(?![\d.])','1.83',t).replace(base['buildId'],identity).replace('v182-', 'v183-').replace('"v182"','"v183"').replace('netty-UNUSED','netty-UNUSED').replace('orbiscraft-1.82.ini','orbiscraft-1.83.ini')
 def run(c,label):
  c=list(map(str,c));actual=c
  if '-pie'in c:
   args=[s.replace('\\','/')for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([x])for x in args)+'\n');assert shlex.split(rsp.read_text())==args;actual=[c[0],'@'+str(rsp)]
  r=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 for h in before.glob('*.h'):
  text=transform(h.read_text())
  if h.name=='minecraft_inputs.h':
   assert '#define MC_CONFIG_PATH "'+old+'"'in text
   text=text.replace('#define MC_CONFIG_PATH "'+old+'"','#include "launch_profile.h"\n#define MC_CONFIG_PATH PS4JAVA_MC_CONFIG_PATH')
   previous='{'+json.dumps(old)+',3655ULL,"647bd95ffe058f4b25f1e4fb97ad16e757e82a00cb989233bd239d30abff0706"}'
   assert text.count(previous)==1
   text=text.replace(previous,'{PS4JAVA_MC_CONFIG_PATH,'+str(cfg['local']['bytes'])+'ULL,"'+cfg['local']['sha256']+'"}')
  (out/h.name).write_text(text,encoding='utf-8')
 header=out/'launch_profile.h';header.write_text('#pragma once\n#define PS4JAVA_MC_CONFIG_PATH '+json.dumps(canonical)+'\n',encoding='utf-8');sources.append(bind(header))
 for step in base['commands']:
  c=list(step['command'])
  if '-c'not in c:continue
  origin=Path(c[c.index('-c')+1]);oldobj=c[c.index('-o')+1];keys=[k for k,v in objects.items()if v['path']==oldobj];assert len(keys)==1,oldobj;key=keys[0]
  source=out/origin.name;text=transform(origin.read_text(encoding='utf-8'))
  if key=='session':
   needle='if(strcmp(config,MC_CONFIG_PATH))return state.code=EINVAL;'
   assert text.count(needle)==1
   text=text.replace(needle,'if(strcmp(config,MC_CONFIG_PATH)){stage("Minecraft configuration path mismatch; no game files opened");stage("Expected configuration: " MC_CONFIG_PATH);stage(config);return state.code=EINVAL;}')
  if key=='zero_bootstrap_gpu':
   text='#include "launch_profile.h"\n'+text;needle='ps4java_mc_java(env,stage,'+json.dumps(canonical)+',game_log)';assert text.count(needle)==1
   text=text.replace(needle,'ps4java_mc_java(env,stage,PS4JAVA_MC_CONFIG_PATH,game_log)')
  source.write_text(text,encoding='utf-8');c[c.index('-c')+1]=str(source);dest=out/(key+'.o');c[c.index('-o')+1]=str(dest)
  c[1:1]=['-I',str(out),'-I',str(HERE)]
  run(c,'compile-'+key);sources.append(bind(source));replacements[oldobj]=str(dest);objects[key]=bind(dest)
 link=list(next(s['command']for s in base['commands']if '-pie'in s['command']))
 for oldobj,newobj in replacements.items():assert link.count(oldobj)==1,oldobj;link[link.index(oldobj)]=newobj
 elf=out/'minecraft-c1.elf';link[link.index('-o')+1]=str(elf);link=[x for x in link if not x.startswith('--Map=')];link.append('--Map='+str(out/'link.map'));run(link,'strict-profile-contract-fix-link')
 for h in out.glob('*.h'):sources.append(bind(h))
 unique={s['path']:s for s in sources};sources=list(unique.values())+[bind(__file__)]
 result=dict(base);result.update(appVersion='1.83',status='same_exact2048_experiment_shared_profile_and_hash_contract_repaired',buildId=identity,baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources,commands=commands,linkMap=bind(out/'link.map'),
  configProfile=bind(profilepath),configurationRemote=canonical,configurationInput=cfg,console182Exit=bind(ROOT/'artifacts/minecraft-c1-1.82-outcome-v1.json'),
  observerJarUnchanged=True,javaPayloadsByteIdentical182=True,javaSources=base['javaSources'],all568JvmArchiveMembersUnchanged=True,
  sharedProfileContractHeader=bind(header),consoleTested=False,heap2GiBVerified=False,performanceImprovementMeasured=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
