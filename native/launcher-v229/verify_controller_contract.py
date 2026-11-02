from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
out=Path('G:/OrbisCraft-Builds/controller-contract-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
sources=[ROOT/'native/legacy-runtime-v227/reference/ControllerContractReference.java',*sorted((ROOT/'native/legacy-controller-v227/test/org').rglob('*.java'))]
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=os.environ.copy();commands=[]
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',errors='replace',env=env,timeout=30);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
for mode,version in [('old','2.24'),('fixed','2.27')]:
 p=load(ROOT/('artifacts/launcher-legacy-controller-'+version+'-v1.json'));cp=os.pathsep.join([r['path']for r in p['payloads'].values()]);h=load('G:/OrbisCraft-Builds/legacy189-host-world/run-20261031T170807718760Z/receipt.json');cp+=os.pathsep+os.pathsep.join(r['path']for r in h['classpath']+h['childFacades']if r['path'].endswith('.jar'))
 run([jdk/'javac.exe','-encoding','UTF-8','-cp',cp,'-d',out/mode,*sources],mode+'-compile')
 run([jdk/'java.exe','-Xverify:all','-cp',str(out/mode)+os.pathsep+cp,'ControllerContractReference',mode],mode)
target=ROOT/'artifacts/launcher-controller-contract-2.27-v8.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(ROOT/'artifacts/native-launcher-build-2.27-v8.json'),priorPhysicalOutcome=bind(ROOT/'artifacts/native-launcher-2.24-outcome-v2.json'),oldIdleAttackAndCalibrationFailureReproduced=True,newZeroRestIndependentTriggersAndDisconnectPass=True,finiteDeadzoneRangeCompatibleWithGenuineUi=True,upstreamReference='https://github.com/LWJGL/lwjgl/blob/master/src/java/org/lwjgl/input/JInputController.java',commands=commands,sources=[bind(p)for p in sources],physicalPS4Verified=False,outputDirectory=str(out)),indent=2)+'\n',encoding='utf8');print(target)
