"""Original signed demo world with target desktop availability/native guards."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile,shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8'
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 rp=ROOT/'artifacts/minecraft-world-java-reference-v1.json';r=json.loads(rp.read_text());ip=ROOT/'artifacts/java-minecraft-world-image-v3.json';image=json.loads(ip.read_text())
 out=Path('D:/PS4-Java-Builds/minecraft-pregen-world-host-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);game=out/'game';game.mkdir()
 previous=json.loads((ROOT/'artifacts/minecraft-pregen-world-v3.json').read_text(encoding='utf-8'));assert previous['status']=='immutable_legitimate_saved_demo_world_control_ready';shutil.copytree(Path(previous['outputDirectory'])/'game/saves',game/'saves')
 (game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:2\nsimulationDistance:5\nmaxFps:30\ngraphicsMode:0\nfullscreen:false\n')
 cfg=Path(r['hostConfiguration']['path']).read_text();oldgame=next(l.split('=',1)[1] for l in cfg.splitlines() if l.startswith('gameDir='));cfg=cfg.replace(oldgame,str(game).replace('\\','/'));config=out/'launch.properties';config.write_text(cfg)
 available=set()
 for row in image['moduleArchives'].values():
  with zipfile.ZipFile(row['path']) as z:available.update(n[8:-6] for n in z.namelist() if n.startswith('classes/') and n.endswith('.class'))
 names=out/'target-classes.txt';names.write_text('\n'.join(sorted(available))+'\n')
 env=dict(os.environ)
 for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
 commands=[]
 def run(c,name,timeout=90):
  c=list(map(str,c));p=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=timeout);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));return p
 exports=['--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED']
 compiled=run([JDK/'bin/javac.exe',*exports,'-cp',r['bridgeJar']['path'],'-d',out,HERE/'WorldModuleAgent.java',HERE/'WorldHostDriver.java'],'compile-host-only-controller');assert not compiled.returncode
 manifest=out/'MANIFEST.MF';manifest.write_text('Manifest-Version: 1.0\nPremain-Class: WorldModuleAgent\n\n');agent=out/'world-reference-agent.jar'
 packaged=run([JDK/'bin/jar.exe','--create','--file',agent,'--manifest',manifest,'-C',out,'WorldModuleAgent.class','-C',out,'WorldModuleAgent$1.class','-C',out,'WorldModuleAgent$1$1.class'],'package-host-only-agent');assert not packaged.returncode
 c=list(r['commands'][-1]['command']);i=c.index('-cp');c[i+1]=str(out)+os.pathsep+r['bridgeJar']['path'];c[i+2:]=['WorldHostDriver',str(config),str(out/'minecraft.log'),str(out/'world-control.json')]
 c=[x.replace('-Dps4java.launch.mode=diagnostic','-Dps4java.launch.mode=interactive') for x in c];c=[('-Duser.dir='+str(game)) if x.startswith('-Duser.dir=') else x for x in c]
 i=c.index('--limit-modules');c[i+1]+=',java.instrument';i=c.index('--add-modules');c[i+1]+=',java.instrument'
 i=c.index('--patch-module');c[i+1]='java.desktop='+str(Path(image['outputDirectory'])/'classes')
 c[1:1]=[*exports,'-Dps4java.imageio.unavailable=true','-javaagent:'+str(agent)+'='+str(names)]
 print(str(out),flush=True);p=run(c,'actual-signed-world',570)
 text=(out/'minecraft.log').read_text() if (out/'minecraft.log').exists() else '';process=(out/'actual-signed-world.log').read_text();passed=p.returncode==0 and (out/'world-control.json').exists() and 'Saving chunks' in text and (game/'saves/Demo_World/level.dat').exists()
 report=dict(sourceFixture=bind(ROOT/'artifacts/minecraft-pregen-world-v3.json'),hostWorldControl=bind(out/'world-control.json') if (out/'world-control.json').exists() else None,schema=1,status='actual_signed_host_saved_world_reloaded_and_saved' if passed else 'actual_host_world_blocked',outputDirectory=str(out),reference=bind(rp),imageBuild=bind(ip),test=bind(__file__),agentSource=bind(HERE/'WorldModuleAgent.java'),driverSource=bind(HERE/'WorldHostDriver.java'),commands=commands,gameLog=bind(out/'minecraft.log'),worldAndSaveVerifiedOnHost=passed,targetDesktopAvailabilityEnforced=True,allDesktopNativesBlockedToPreventHostAwtLeak=True,consoleTested=False,nativeGameplayVerified=False)
 target=ROOT/'artifacts/minecraft-pregen-world-host-v1.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),status=report['status'],lastLogLines=text.splitlines()[-12:])),flush=True)
if __name__=='__main__':main()
