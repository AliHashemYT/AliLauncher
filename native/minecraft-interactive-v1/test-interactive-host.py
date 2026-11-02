"""Real original demo stays at title until host-only window-close injection."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-interactive-host-v1.json';assert not target.exists()
 rp=ROOT/'artifacts/minecraft-interactive-java-reference-v2.json';r=json.loads(rp.read_text());out=Path('D:/PS4-Java-Builds/minecraft-interactive-host-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 game=out/'game';game.mkdir();(game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:30\nfullscreen:false\n')
 cfg=Path(r['hostConfiguration']['path']).read_text();oldgame=next(l.split('=',1)[1] for l in cfg.splitlines() if l.startswith('gameDir='));cfg=cfg.replace(oldgame,str(game).replace('\\','/'));config=out/'launch.properties';config.write_text(cfg,encoding='utf-8')
 jdk=ROOT/'.deps/jdk-17.0.16+8';env=dict(os.environ)
 for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
 compiled=subprocess.run([str(jdk/'bin/javac.exe'),'-cp',r['bridgeJar']['path'],'-d',str(out),str(HERE/'InteractiveHostDriver.java')],capture_output=True,text=True,timeout=60);(out/'compile.log').write_text(compiled.stdout+compiled.stderr);assert not compiled.returncode
 c=list(r['commands'][-1]['command']);i=c.index('-cp');c[i+1]=str(out)+os.pathsep+r['bridgeJar']['path'];c[i+2:] = ['InteractiveHostDriver',str(config),str(out/'minecraft.log'),str(out/'interactive-control.json')]
 c=[x.replace('-Dps4java.launch.mode=diagnostic','-Dps4java.launch.mode=interactive') for x in c];c=[('-Duser.dir='+str(game)) if x.startswith('-Duser.dir=') else x for x in c]
 with (out/'process.log').open('wb') as stream:p=subprocess.run(c,cwd=out,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=260)
 assert p.returncode==0,str(out/'process.log');control=json.loads((out/'interactive-control.json').read_text());assert control['interactiveIdleMs']>=15000 and not control['launcherStopRequested']
 text=(out/'minecraft.log').read_text();assert 'interactive_title_kept_open_until_original_game_quit' in text and 'diagnostic_normal_client_stop_requested' not in text and 'Stopping!' in text and 'REAL_MINECRAFT_METRIC' in text
 result=dict(schema=1,status='real_minecraft_interactive_title_waits_for_external_window_close_on_host',reference=binding(rp),source=binding(HERE/'InteractiveHostDriver.java'),test=binding(__file__),bridgeJar=r['bridgeJar'],configuration=binding(config),command=c,exitCode=p.returncode,gameLog=binding(out/'minecraft.log'),control=binding(out/'interactive-control.json'),interactiveIdleMs=control['interactiveIdleMs'],launcherAutomaticStopRequested=False,externalHostWindowCloseInjected=True,consoleTested=False,nativeGameplayVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
