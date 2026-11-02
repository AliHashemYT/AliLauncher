from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
out=Path('G:/OrbisCraft-Builds/legacy-display-2.19')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
prior=ROOT/'native/legacy-lwjgl2/java-build-v4.json';base=json.loads(prior.read_text());old=Path(base['childFacade']['path']);jdk=ROOT/'.deps/jdk-17.0.16+8/bin';classes=out/'classes';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
cmd=list(map(str,[jdk/'javac.exe','-encoding','UTF-8','-cp',os.pathsep.join([str(old),str(ROOT/'native/legacy-lwjgl2/upstream/lwjgl-2.9.4-nightly-20150209.jar'),base['parentBackend']['path']]),'-d',classes,HERE/'Display.java']));r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=60);log=out/'compile.log';log.write_text(r.stdout+r.stderr);assert not r.returncode,str(log)
jar=out/'platform-facade.jar';changed=[]
with zipfile.ZipFile(old)as a,zipfile.ZipFile(jar,'w')as b:
 for entry in a.infolist():
  new=classes/entry.filename;data=new.read_bytes()if new.is_file()else a.read(entry.filename)
  if data!=a.read(entry.filename):changed.append(entry.filename)
  b.writestr(entry,data)
assert changed==['org/lwjgl/opengl/Display.class'],changed
target=ROOT/'artifacts/launcher-legacy-display-2.19-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,prior=bind(prior),priorFacade=base['childFacade'],facade=bind(jar),changedClasses=changed,onlyInitialDisplayDimensionsChanged=True,commands=[dict(command=cmd,exitCode=r.returncode,log=bind(log))],source=bind(HERE/'Display.java'),script=bind(__file__),physicalPs4Verified=False),indent=2)+'\n')
policy=json.loads((ROOT/'artifacts/launcher-legacy-payloads-2.16-v1.json').read_text());policy['payloads']['runtime/legacy189/platform-facade.jar']=bind(jar);policy['displayDefaultPolicy']=bind(target);policy['status']='legacy_1080_default_OptiFine_candidate_physical_pending';policy['sources']+=[bind(HERE/'Display.java'),bind(__file__)];target=ROOT/'artifacts/launcher-legacy-payloads-2.19-v2.json';assert not target.exists();target.write_text(json.dumps(policy,indent=2)+'\n');print(target)
