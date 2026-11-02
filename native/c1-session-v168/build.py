"""Repackage the exact expanded suite with corrected native signal codes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent

def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
 target=ROOT/'artifacts/c1-standalone-build-1.68-v1.json';assert not target.exists()
 oldPath=ROOT/'artifacts/c1-standalone-build-1.67-v2.json';old=json.loads(oldPath.read_text(encoding='utf-8'))
 fixPath=ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json';fix=json.loads(fixPath.read_text(encoding='utf-8'))
 validationPath=ROOT/'artifacts/hotspot-c1-validation-v8.json';validation=json.loads(validationPath.read_text(encoding='utf-8'))
 for row in [old['executable'],old['archive'],fix['archive'],validation['probeJar']]+validation['targetObjects']:assert bind(row['path'])==row
 assert old['probeJar']==validation['probeJar']
 previous=Path(old['outputDirectory']);out=Path('D:/PS4-Java-Builds/c1-session-1.68')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 build=str(uuid.uuid4());commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 for name in ['zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','main.c','zero_bootstrap_gpu.cpp','codecache.cpp']:
  source=previous/name
  expected=next(r for r in old['sources'] if r['path']==str(source))
  assert bind(source)==expected
  text=source.read_text(encoding='utf-8').replace(old['buildId'],build).replace('v167','v168').replace('1.67','1.68')
  (out/name).write_text(text,encoding='utf-8')
 objects={}
 for name in ['main.c','zero_bootstrap_gpu.cpp','codecache.cpp']:
  template='main.c' if name=='main.c' else 'zero_bootstrap_gpu.cpp'
  cmd=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==template))
  cmd=[x.replace(str(previous),str(out)) for x in cmd];cmd[cmd.index('-c')+1]=str(out/name);obj=out/(Path(name).stem+'.o');cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+name);objects[name]=bind(obj)
 link=list(old['commands'][-1]['command'])
 for name,obj in objects.items():
  prior=old['objects'][name]['path'];assert link.count(prior)==1;link[link.index(prior)]=obj['path']
 assert link.count(old['archive']['path'])==1;link[link.index(old['archive']['path'])]=fix['archive']['path']
 for obj in validation['targetObjects']:assert link.count(obj['path'])==1
 elf=out/'c1-standalone.elf';link[link.index('-o')+1]=str(elf);run(link,'strict-link-native-FPE-correction')
 result=dict(schema=1,status='expanded_C1_suite_with_native_FPE_code_correction_strictly_linked',appVersion='1.68',buildId=build,outputDirectory=str(out),executable=bind(elf),baseline=bind(oldPath),nativeSignalFix=bind(fixPath),validation=bind(validationPath),probeJar=validation['probeJar'],objects=objects,archive=fix['archive'],commands=commands,sources=[bind(p) for p in out.iterdir() if p.suffix in ['.c','.cpp','.h']]+[bind(__file__)],deadlineSeconds=180,javaHeapMiB=64,codeCacheMiB=16,expandedValidationHarnessChanged=False,gameplayAttempted=False,targetExpandedSuiteVerified=False,workingGameVmChanged=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),buildId=build,elf=str(elf))))
if __name__=='__main__':main()
