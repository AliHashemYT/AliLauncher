"""Reuse exact delivered runtime payloads and rebuild only the Forge loader repair."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,zipfile
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
out=Path('G:/OrbisCraft-Builds/forge-naming-2.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
oldPath=ROOT/'artifacts/launcher-legacy-payloads-2.23-v2.json';p=load(oldPath)
for r in p['payloads'].values():assert bind(r['path'])==r
controllerPath=ROOT/'artifacts/launcher-legacy-controller-2.23-v1.json';controller=load(controllerPath)
for r in controller['sources']:assert bind(r['path'])==r
controller['reusedExactPolicy']=bind(controllerPath)
(ROOT/'artifacts/launcher-legacy-controller-2.24-v1.json').write_text(json.dumps(controller,indent=2)+'\n',encoding='utf8')
sources=[ROOT/'native/legacy-runtime-v224'/n for n in ['NativeTweaker.java','NativeTransformer.java','NativeFinalTransformer.java']]
launch=Path('G:/OrbisCraft-Builds/legacy189/run-20261025T063320116103Z/content/shared/libraries/net/minecraft/launchwrapper/1.12/launchwrapper-1.12.jar')
previous=load(ROOT/'artifacts/native-launcher-build-2.23-v2.json');classes=out/'tweaker-classes'
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=os.environ.copy()
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
cmd=list(map(str,[jdk/'javac.exe','--release','8','-encoding','UTF-8','-cp',str(launch)+os.pathsep+str(Path(previous['outputDirectory'])/'classes'),'-d',classes,*sources]))
r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',env=env,timeout=60);log=out/'compile.log';log.write_text(r.stdout+r.stderr,encoding='utf8');assert r.returncode==0,str(log)
jar=out/'forge-native-tweaker.jar'
with zipfile.ZipFile(jar,'w',compression=zipfile.ZIP_DEFLATED)as z:
 for f in sorted(classes.rglob('*.class')):z.writestr(zipfile.ZipInfo(f.relative_to(classes).as_posix(),(2026,10,31,0,0,0)),f.read_bytes())
p['payloads']['runtime/legacy189/forge-native-tweaker.jar']=bind(jar);p['controllerPolicy']=bind(ROOT/'artifacts/launcher-legacy-controller-2.24-v1.json');p['reusedExactPolicy']=bind(oldPath);p['sources']=[bind(s)for s in sources]+[bind(__file__)];p['commands']=[dict(command=cmd,exitCode=r.returncode,log=bind(log))]
(ROOT/'artifacts/launcher-legacy-payloads-2.24-v2.json').write_text(json.dumps(p,indent=2)+'\n',encoding='utf8')
for stem,rev in [('launcher-pipeline-plan','v2'),('launcher-headless-geometry','v1')]:
 old=ROOT/('artifacts/'+stem+'-2.23-'+rev+'.json');data=load(old);data['reusedExactPolicy']=bind(old)
 # Instrumentation source bindings move to identical new source, payloads stay exact.
 def relocate(x):
  if isinstance(x,dict):
   if set(x)=={'path','bytes','sha256'} and 'launcher-v223' in x['path']:
    q=Path(x['path'].replace('launcher-v223','launcher-v224'));assert q.read_bytes()==Path(x['path']).read_bytes();return bind(q)
   return {k:relocate(v)for k,v in x.items()}
  return [relocate(v)for v in x]if isinstance(x,list)else x
 data=relocate(data)
 (ROOT/('artifacts/'+stem+'-2.24-'+rev+'.json')).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
print(out)
