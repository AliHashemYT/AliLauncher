"""Original-game reference with explicit provider and interpreter-only host VM."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-gl-provider-interpreter-v1.json';assert not target.exists()
 rp=ROOT/'artifacts/minecraft-real-launch-reference-v5.json';r=json.loads(rp.read_text());out=Path('D:/PS4-Java-Builds/minecraft-gl-provider-interpreter-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 game=out/'game';game.mkdir();(game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:30\nfullscreen:false\n')
 cfg=Path(r['hostConfiguration']['path']).read_text();oldgame=next(l.split('=',1)[1] for l in cfg.splitlines() if l.startswith('gameDir='));cfg=cfg.replace(oldgame,str(game).replace('\\','/')).replace('deadline.seconds=90','deadline.seconds=480');config=out/'launch.properties';config.write_text(cfg,encoding='utf-8')
 c=list(r['commands'][-1]['command']);c[1:1]=['-Xint','-XX:+UseSerialGC','-XX:ActiveProcessorCount=1'];c[-2:]=[str(config),str(out/'minecraft.log')];c=[('-Duser.dir='+str(game)) if x.startswith('-Duser.dir=') else x for x in c]
 env=dict(os.environ)
 for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
 log=out/'process.log'
 with log.open('wb') as stream:p=subprocess.run(c,cwd=out,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=540)
 assert p.returncode==0,str(log)
 game_log=out/'minecraft.log';t=game_log.read_text();assert all(s in t for s in ('REAL_MINECRAFT real_glfw_opengl_provider_installed','REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay','REAL_MINECRAFT normal_client_stop_requested','Stopping!'))
 result=dict(schema=1,status='real_signed_demo_title_with_explicit_provider_and_interpreter_on_host',source=binding(__file__),reference=binding(rp),bridge=r['bridgeJar'],command=c,exitCode=p.returncode,log=binding(log),gameLog=binding(game_log),configuration=binding(config),interpreterOnly=True,activeProcessorCount=1,certificateValidationBypassed=False,consoleTested=False,nativeTitleVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
