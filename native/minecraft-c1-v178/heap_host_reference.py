"""Matched saved-world PC control only; never extrapolate its timings to PS4."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,shutil,re
from common import ROOT,HERE,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def main():
 target=ROOT/'artifacts/minecraft-heap-host-1.78-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-heap-host-1.78')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 prior=json.loads((ROOT/'artifacts/minecraft-world-final-host-v1.json').read_text(encoding='utf-8'));source=Path(prior['outputDirectory']);cfg=(source/'launch.properties').read_text(encoding='utf-8');oldgame=next(l.split('=',1)[1]for l in cfg.splitlines()if l.startswith('gameDir='))
 backup=json.loads((ROOT/'artifacts/minecraft-c1-1.77-preserved-v1.json').read_text(encoding='utf-8'));saved=next(Path(x['local']['path']).parent.parent for x in backup['backupFiles']if x['remote'].endswith('saves/Demo_World/level.dat'))
 patch=json.loads((ROOT/'artifacts/process-compat-1.78-v1.json').read_text(encoding='utf-8'))['jar']
 env=dict(os.environ)
 for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
 rows=[]
 for initial in (128,768):
  runout=out/('xms'+str(initial));runout.mkdir();game=runout/'game';game.mkdir();shutil.copytree(saved,game/'saves')
  (game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:60\ngraphicsMode:0\nfullscreen:false\nenableVsync:false\n',encoding='utf-8')
  config=runout/'launch.properties';config.write_text(cfg.replace(oldgame,str(game).replace('\\','/')),encoding='utf-8')
  c=list(prior['commands'][-1]['command']);c=[('-Xms'+str(initial)+'m')if x.startswith('-Xms')else '-Xmx1536m'if x.startswith('-Xmx')else '-Duser.dir='+str(game)if x.startswith('-Duser.dir=')else x for x in c]
  i=c.index('WorldHostDriver');c[i+1:]=[str(config),str(runout/'minecraft.log'),str(runout/'world-control.json')]
  c[1:1]=['-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-XX:ActiveProcessorCount=4','-XX:CICompilerCount=1','--patch-module=java.base='+patch['path'],'-Xlog:gc=info:file='+str(runout/'gc.log').replace('\\','/')+':uptimemillis,level,tags:filecount=0']
  # The host controller/older bridge supplies a bounded real-game comparison;
  # it does not stand in for native target JNI, renderer or the current bridge.
  p=subprocess.run(c,env=env,cwd=runout,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
  output=runout/'process.log';output.write_text(p.stdout+p.stderr,encoding='utf-8');print('PC saved-world xms',initial,'exit',p.returncode,flush=True)
  log=(runout/'minecraft.log').read_text(encoding='utf-8')if(runout/'minecraft.log').exists()else''
  passed=p.returncode==0 and(runout/'world-control.json').exists()and'All dimensions are saved'in log
  rows.append(dict(initialHeapMiB=initial,maximumHeapMiB=1536,processExit=p.returncode,gameLog=bind(runout/'minecraft.log')if log else None,processLog=bind(output),gcLog=bind(runout/'gc.log')if(runout/'gc.log').exists()else None,worldOpenedAndSaved=passed,spawnPreparationMs=[int(x)for x in re.findall(r'Time elapsed: (\d+) ms',log)],command=c))
  assert passed,str(output)
 result=dict(schema=1,status='paired_saved_world_PC_compatibility_reference',outputDirectory=str(out),runs=rows,physicalBackup=bind(ROOT/'artifacts/minecraft-c1-1.77-preserved-v1.json'),test=bind(__file__),consolePerformanceMeasured=False,hostControllerBridge=prior['reference'],scope='Same copied real PS4 save and host settings; Windows C1/SerialGC. Includes host controller and prior host bridge. No target speedup or heap-safety claim.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target),flush=True)
if __name__=='__main__':main()
