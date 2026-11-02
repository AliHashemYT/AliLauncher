"""Execute actual coarse wrappers and native JNI/ABI failure behavior on PC."""
from pathlib import Path
from datetime import datetime,timezone
import os,json,subprocess,hashlib,zipfile,shutil,re
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8'
def main():
 target=ROOT/'artifacts/chunk-profile-reference-1.81-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/chunk-profile-reference-1.81')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
 def run(c,label,timeout=180,cwd=None):
  c=list(map(str,c));p=subprocess.run(c,env=env,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+' passed',flush=True);return p.stdout
 packet=ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/libnet/DatagramPacket.c'
 code=packet.read_text(encoding='utf-8');code=re.sub(r'^#include.*$','',code,flags=re.M);unit=out/'DatagramPacket.c';unit.write_text('#include <jni.h>\n#define CHECK_NULL(x) do {if((x)==NULL)return;}while(0)\n'+code,encoding='utf-8')
 exe=out/'native-reference.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-DPS4JAVA_THREAD_CLOCK_REFERENCE=1','-I',JDK/'include','-I',JDK/'include/win32',unit,HERE/'thread_clock.c',HERE/'native_extra_reference.c','-o',exe],'compile-actual-packet-and-clock')
 run([exe],'packet-all-fields-and-six-failures')
 for i in range(4):run([exe,str(i)],'clock-valid-error-canary-timeval-'+str(i))
 classes=out/'classes';exports=['--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED']
 run([JDK/'bin/javac.exe',*exports,'-d',classes,HERE/'ChunkTimings.java',HERE/'ChunkProfileLoader.java',HERE/'ChunkHostAgent.java'],'compile-production-profile-and-host-agent')
 manifest=out/'MANIFEST.MF';manifest.write_text('Manifest-Version: 1.0\nPremain-Class: org.ps4java.launch.ChunkHostAgent\n\n',encoding='utf-8')
 jar=out/'chunk-host-agent.jar';run([JDK/'bin/jar.exe','--create','--file',jar,'--manifest',manifest,'-C',classes,'.'],'package-host-profile')
 previous=json.loads((ROOT/'artifacts/minecraft-world-final-host-v1.json').read_text(encoding='utf-8'));priorout=Path(previous['outputDirectory']);cfg=(priorout/'launch.properties').read_text(encoding='utf-8');oldgame=next(l.split('=',1)[1]for l in cfg.splitlines()if l.startswith('gameDir='))
 backup=json.loads((ROOT/'artifacts/minecraft-c1-1.79-preserved-v1.json').read_text(encoding='utf-8'));saved=next(Path(x['local']['path']).parent.parent for x in backup['backupFiles']if x['remote'].endswith('saves/Demo_World/level.dat'))
 runs=[]
 # Sequential matched copies; cold here means first open of that snapshot, not purged OS cache.
 for xms,cpu,profile,kind in [(1024,4,True,'saved'),(1024,4,True,'repeat'),(1024,4,False,'fresh-control'),(1024,4,True,'fresh-profile')]:
  runout=out/kind;runout.mkdir();game=runout/'game';game.mkdir()
  if kind=='saved':shutil.copytree(saved,game/'saves')
  elif kind=='repeat':shutil.copytree(out/'saved/game/saves',game/'saves')
  (game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:60\ngraphicsMode:0\nfullscreen:false\nenableVsync:false\n',encoding='utf-8')
  config=runout/'launch.properties';config.write_text(cfg.replace(oldgame,str(game).replace('\\','/')),encoding='utf-8')
  c=list(previous['commands'][-1]['command']);c=[('-Xms'+str(xms)+'m')if v.startswith('-Xms')else '-Xmx1536m'if v.startswith('-Xmx')else '-Duser.dir='+str(game)if v.startswith('-Duser.dir=')else v for v in c];i=c.index('WorldHostDriver');c[i+1:]=[str(config),str(runout/'minecraft.log'),str(runout/'world-control.json')]
  c[1:1]=[*exports,'-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-XX:ActiveProcessorCount='+str(cpu),'-XX:CICompilerCount=1','-Xlog:gc=info:file='+str(runout/'gc.log').replace('\\','/')+':uptimemillis,level,tags:filecount=0']
  if profile:
   c[1:1]=['-Dps4java.chunk.profile=true','-javaagent:'+str(jar)]
   cp=c.index('-cp')+1;c[cp]=str(jar)+';'+c[cp]
  run(c,'game-'+runout.name,timeout=360,cwd=runout)
  gameLog=runout/'minecraft.log';text=gameLog.read_text(encoding='utf-8');assert (runout/'world-control.json').exists()and'All dimensions are saved'in text,str(gameLog)
  if profile:assert 'CHUNK_PROFILE 'in text and 'spawn.prepare'in text,str(gameLog)
  gc=(runout/'gc.log').read_text(encoding='utf-8');pauses=[float(x)for x in re.findall(r'Pause .* (\d+\.\d+)ms',gc)]
  runs.append(dict(kind=kind,gameDirectory=str(game),xmsMiB=xms,xmxMiB=1536,processors=cpu,profile=profile,spawnPreparationMs=[int(v)for v in re.findall(r'Time elapsed: (\d+) ms',text)],gcTotalPauseMs=sum(pauses),gcMaximumPauseMs=max(pauses,default=0),gameLog=bind(gameLog),gcLog=bind(runout/'gc.log'),worldControl=bind(runout/'world-control.json'),worldOpenedAndSaved=True))
 result=dict(schema=1,status='PC_final_work_batch_hooks_saved_repeat_fresh_worlds_and_native_failure_reference',outputDirectory=str(out),commands=commands,runs=runs,hostProfileJar=bind(jar),nativePacketOriginal=bind(packet),sources=[bind(HERE/n)for n in ['ChunkTimings.java','ChunkProfileLoader.java','ChunkHostAgent.java','native_extra_reference.c','thread_clock.c']],physicalPs4PerformanceMeasured=False,priorUnprofiledHeapCpuControls=bind(ROOT/'artifacts/chunk-profile-reference-1.81-v1.json'),scope='Windows C1/SerialGC, old host bridge/controller, original signed game, exact production timing wrappers via host-only instrumentation agent. Target JNI/GPU/audio clock and timing gains require physical verification. OS caches not purged; sequential controls are compatibility and profiling sanity checks, not rigorous speedup claims.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target),flush=True)
if __name__=='__main__':main()
