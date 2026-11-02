from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os
from common import ROOT,HERE,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
target=ROOT/'artifacts/chunk-stream-verifier-1.84-v5.json';assert not target.exists();bp=ROOT/'artifacts/minecraft-c1-build-1.84-v7.json';b=json.loads(bp.read_text());out=Path('D:/PS4-Java-Builds/chunk-stream-verifier-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
env=dict(os.environ)
for name in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(name,None)
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(r.stdout or label+' passed',flush=True);return r.stdout
exports=['--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','--add-exports','java.base/jdk.internal.org.objectweb.asm.util=ALL-UNNAMED']
jar=Path(b['observerJar']['path']);run([JDK/'javac.exe',*exports,'-cp',jar,'-d',out,HERE/'CandidateVerifyReference.java'],'compile-target-class-verification')
prior=json.loads((ROOT/'artifacts/game-performance-reference-1.81-v1.json').read_text());config=Path(prior['outputDirectory'])/'saved-2-true/launch.properties'
text=run([JDK/'java.exe','-Xverify:all',*exports,'-Dps4java.chunk.profile=true','-cp',str(out)+';'+str(jar),'org.ps4java.launch.CandidateVerifyReference',config,Path(b['paletteCacheJar']['path'])],'all-actual-transformed-class-verification')
assert'CANDIDATE_VERIFY_PASS'in text
result=dict(schema=1,status='actual18_transformed_game_classes_JVM_verified_original_light_AO_bodies_preserved_PC',build=bind(bp),outputDirectory=str(out),commands=commands,source=bind(HERE/'CandidateVerifyReference.java'),physicalGpuExecution=False)
target.write_text(json.dumps(result,indent=2)+'\n')
