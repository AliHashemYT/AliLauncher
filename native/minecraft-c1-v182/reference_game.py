"""PC signed-game correctness, saved-palette benchmark and matched world entry controls."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,shutil,importlib.util,statistics,zipfile
from common import ROOT,HERE,bind
JDK=ROOT/'.deps/jdk-17.0.16+8'
def main():
 target=ROOT/'artifacts/game-performance-reference-1.82-v1.json';assert not target.exists()
 b=json.loads((ROOT/'artifacts/minecraft-c1-build-1.82-v3.json').read_text());out=Path('D:/PS4-Java-Builds/game-performance-reference-1.82')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 commands=[]
 def run(c,label,timeout=180,cwd=None):
  c=list(map(str,c));p=subprocess.run(c,env=env,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+' passed',flush=True);return p.stdout+p.stderr
 previous=json.loads((ROOT/'artifacts/minecraft-world-final-host-v1.json').read_text());cfg=(Path(previous['outputDirectory'])/'launch.properties').read_text();properties=dict(l.split('=',1)for l in cfg.splitlines()if '='in l);n=int(properties['library.count']);libs=[properties['library.'+str(i)]for i in range(n)]
 exports=['--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED']
 classes=out/'classes';sources=[HERE/x for x in ['ChunkTimings.java','ChunkProfileLoader.java','GameplayPatches.java','TransitionHooks.java','ChunkHostAgent.java','CacheLoaderReference.java']]
 run([JDK/'bin/javac.exe',*exports,'-d',classes,*sources],'compile-production-and-host-agent')
 manifest=out/'MANIFEST.MF';manifest.write_text('Manifest-Version: 1.0\nPremain-Class: org.ps4java.launch.ChunkHostAgent\n\n');agent=out/'agent.jar';run([JDK/'bin/jar.exe','--create','--file',agent,'--manifest',manifest,'-C',classes,'.'],'package-agent')
 helper=Path(b['paletteCacheJar']['path']);refclasses=out/'game-reference-classes';run([JDK/'bin/javac.exe','-cp',';'.join(libs+[str(helper)]),'-d',refclasses,HERE/'CacheReference.java'],'compile-real-codec-reference')
 refjar=out/'game-reference.jar';run([JDK/'bin/jar.exe','--create','--file',refjar,'-C',refclasses,'.'],'package-codec-reference')
 backup=json.loads((ROOT/'artifacts/minecraft-c1-1.80-preserved-v1.json').read_text());saved=next(Path(x['local']['path']).parent.parent for x in backup['backupFiles']if x['remote'].endswith('saves/Demo_World/level.dat'))
 spec=importlib.util.spec_from_file_location('bounded_world',ROOT/'native/pregen-world-v1/world_check_v2.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 palettes=[]
 for path in sorted((saved/'Demo_World/region').glob('*.mca')):
  data=path.read_bytes()
  for i in range(1024):
   loc=int.from_bytes(data[i*4:i*4+4],'big');start=(loc>>8)*4096
   if not loc:continue
   length=int.from_bytes(data[start:start+4],'big');kind=data[start+4];raw=data[start+5:start+4+length];raw=v.inflated(raw,31 if kind==1 else 15)if kind in [1,2]else raw
   chunk=v.Nbt(raw).root()[1]
   for section in chunk.get('sections',[]):palettes.extend(section.get('block_states',{}).get('palette',[]))
   if len(palettes)>=4096:break
  if len(palettes)>=4096:break
 palette=out/'saved-palettes.json';palette.write_text(json.dumps(palettes[:4096]),encoding='utf-8')
 execution=run([JDK/'bin/java.exe','-Xverify:all','-Xms512m','-Xmx1536m','-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-XX:ActiveProcessorCount=4','-XX:CICompilerCount=1',*exports,'-Dps4java.chunk.profile=true','-cp',agent,'org.ps4java.launch.CacheLoaderReference',Path(previous['outputDirectory'])/'launch.properties',helper,refjar,palette],'actual-signed-loader-policy-codec-benchmark',300)
 assert 'CACHE_REFERENCE_PASS'in execution and 'GAME_PATCH_LOADER_PASS'in execution
 # Original controller/bridge uses the desktop OpenAL providers. New production patches are applied by the PC-only agent.
 runs=[]
 for index,enabled in enumerate([False,True,True,False]):
  folder=out/('saved-'+str(index)+'-'+str(enabled).lower());folder.mkdir();game=folder/'game';game.mkdir();shutil.copytree(saved,game/'saves')
  (game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:60\ngraphicsMode:1\nfullscreen:false\nenableVsync:false\n')
  config=folder/'launch.properties';config.write_text(cfg.replace(properties['gameDir'],str(game).replace('\\','/')).replace('library.count='+str(n),'library.count='+str(n+1))+'\nlibrary.'+str(n)+'='+str(helper).replace('\\','/')+'\n')
  c=list(previous['commands'][-1]['command']);c=[('-Xms1024m'if x.startswith('-Xms')else '-Xmx1536m'if x.startswith('-Xmx')else '-Duser.dir='+str(game)if x.startswith('-Duser.dir=')else x)for x in c];i=c.index('WorldHostDriver');c[i+1:]=[str(config),str(folder/'minecraft.log'),str(folder/'world-control.json')]
  c[1:1]=[*exports,'-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-XX:ActiveProcessorCount=4','-XX:CICompilerCount=1','-Dps4java.chunk.profile=true','-Dps4java.palette.cache='+str(enabled).lower(),'-javaagent:'+str(agent),'-Xlog:gc=info:file='+str(folder/'gc.log').replace('\\','/')+':uptimemillis,level,tags:filecount=0'];cp=c.index('-cp')+1;c[cp]=str(agent)+';'+c[cp]
  run(c,'world-'+str(index)+'-'+str(enabled).lower(),360,folder);text=(folder/'minecraft.log').read_text(encoding='utf-8');assert 'All dimensions are saved'in text and(folder/'world-control.json').exists()
  import re
  rows=[json.loads(l.split('CHUNK_PROFILE ',1)[1])for l in text.splitlines()if 'CHUNK_PROFILE {'in l];runs.append(dict(cache=enabled,spawnPreparationMs=[int(x)for x in re.findall(r'Time elapsed: (\d+) ms',text)],profiles=rows,gameLog=bind(folder/'minecraft.log'),gcLog=bind(folder/'gc.log'),control=bind(folder/'world-control.json')))
 result=dict(schema=1,status='PC_signed_codec_policy_and_matched_saved_worlds_verified',outputDirectory=str(out),commands=commands,runs=runs,agent=bind(agent),paletteInput=bind(palette),paletteEntries=min(len(palettes),4096),cacheReferenceOutput=execution,sourceBuild=bind(ROOT/'artifacts/minecraft-c1-build-1.82-v3.json'),sources=[bind(p)for p in sources+[HERE/'CacheReference.java',Path(__file__)]],physicalPs4SpeedupMeasured=False,scope='Windows C1/SerialGC correctness and sequential matched snapshots; OS disk caches not purged; no GPU/physical PS4 timing claim.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(target,flush=True)
if __name__=='__main__':main()
