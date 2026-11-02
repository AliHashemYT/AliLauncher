from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
out=Path('G:/OrbisCraft-Builds/launcher-outgoing-2.12')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
build=json.loads((ROOT/'artifacts/native-launcher-build-2.12-v2.json').read_text());modules=json.loads((ROOT/'artifacts/launcher-modules-1.89-v3.json').read_text());jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
libraries=[p for p in Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/desktop-libraries').rglob('*.jar')if '-natives-'not in p.name]
client=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar';cp=os.pathsep.join(map(str,[out/'classes',client,*libraries]));env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=60);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True)
run([jdk/'javac.exe','-proc:none','-cp',cp,'-d',out/'classes',HERE/'services/OutgoingReference.java'],'compile-real-Netty-reference')
limits=['--limit-modules',','.join(modules['allModules']),'--add-modules',','.join(modules['allModules'])]
for name,path in modules['compiledClasses'].items():limits+=['--patch-module',name+'='+path]
run([jdk/'java.exe',*limits,'-Xverify:all','-Dlog4j2.configurationFile=D:/PS4-Java-Builds/minecraft-launch-content-delivery-v1/run-20261020T224255252551Z/game-log4j2.xml','-cp',cp,'org.ps4java.services.OutgoingReference'],'real-Minecraft-resolver-Netty-connect-read-refusal-DNS-deadline')
target=ROOT/'artifacts/launcher-outgoing-reference-2.12-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(ROOT/'artifacts/native-launcher-build-2.12-v2.json'),moduleImage=modules['runtimeImage'],commands=commands,physicalPs4Verified=False,publicServerJoined=False,pcHostedMinecraftJoined=False,fixtureOnly=True),indent=2)+'\n');print(target)
