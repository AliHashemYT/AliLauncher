from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
bp=ROOT/'artifacts/native-launcher-build-2.25-v4.json';b=json.loads(bp.read_text(encoding='utf8'));out=Path('G:/OrbisCraft-Builds/forge-stop-2.25')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
sources=sorted((ROOT/'native/legacy-runtime-v225/reference/forge-stop').rglob('*.java'));cp=Path(b['outputDirectory'])/'classes';jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=os.environ.copy();commands=[]
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
for label,cmd in [('compile',[jdk/'javac.exe','-encoding','UTF-8','-cp',cp,'-d',out/'classes',*sources]),('run',[jdk/'java.exe','-Xverify:all','-cp',str(out/'classes')+os.pathsep+str(cp),'ForgeStopReference'])]:
 cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',env=env,timeout=20);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
target=ROOT/'artifacts/launcher-forge-stop-reference-2.25-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(bp),commands=commands,sources=[bind(p)for p in sources],serverWorkNeverRunWhileOwnerLive=True,originalTaskCompletedExactlyOnce=True,interruptPreserved=True,originalFailurePropagated=True,threadDumpOfPriorReproducedRace=bind('G:/OrbisCraft-Builds/joypad189-private/225-save-thread-dump.txt'),physicalPS4Verified=False,outputDirectory=str(out)),indent=2)+'\n',encoding='utf8');print(target)
