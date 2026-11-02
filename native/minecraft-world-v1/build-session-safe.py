"""Relink the final world-I/O candidate with guarded O3 and a fresh identity."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.63-safe.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-world-session-1.63-safe')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.63-worldio.json');vm=read('hotspot-world-o3-safe-v3.json');host=read('minecraft-world-final-host-v1.json');bind(__file__)
 assert vm['preservedTargetMembers']==508 and vm['runtimeImage']==old['runtimeImage'] and not vm['jitEnabled']
 assert host['worldAndSaveVerifiedOnHost']
 for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 previous=Path(old['outputDirectory']);build_id=str(uuid.uuid4());env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');replacements={};objects={};patches=[]
 def run(c,n):
  c=list(map(str,c));bind(c[0]);execution=c
  if '-pie' in c:
   rsp=out/(n+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n');assert shlex.split(rsp.read_text())==parts;bind(rsp);execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h','identity.h'):
  bind(previous/name);(out/name).write_text((previous/name).read_text().replace(old['buildId'],build_id));bind(out/name)
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  src=out/name;bind(previous/name);src.write_text((previous/name).read_text().replace(old['buildId'],build_id));bind(src)
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==name));c=[str(out) if s==str(previous) else s for s in c]
  c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];obj=out/(src.stem+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);bind(obj);replacements[oldobj]=str(obj);objects[name]=bind(obj);patches.append(dict(previous=bind(previous/name),current=bind(src)))
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-world-safe.elf';replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 for s in link:
  if Path(s).is_file():bind(s)
 run(link,'strict-guarded-interpreter-world-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual.update(strictLink=bind(elf),hotspotArchive=vm['hotspotArchive'],worldVmBuild=bind(ROOT/'artifacts/hotspot-world-o3-safe-v3.json'))
 if 'activeJvmArchive' in actual:actual['activeJvmArchive']=vm['hotspotArchive']
 ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')};result.update(buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),activeJvmArchive=vm['hotspotArchive'],heapVmBuild=bind(ROOT/'artifacts/hotspot-world-o3-safe-v3.json'),worldVmBuild=bind(ROOT/'artifacts/hotspot-world-o3-safe-v3.json'),classLoadLogPath=old['classLoadLogPath'].replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace(old['buildId'],build_id),worldFinalHostReference=bind(ROOT/'artifacts/minecraft-world-final-host-v1.json'),safePreviousDraft=bind(ROOT/'artifacts/gpu-java-window-build-1.63-worldio.json'),safeSourcePatches=patches,compilerSafetyFlags=vm['compilerSafetyFlags'],commands=commands,inputs=list(inputs.values()),scope=old['scope']+' Guarded O3 revision adds pinned OpenJDK compiler contracts to the unchanged interpreter source before first console delivery. Three identity-bearing sources rebuilt; all other final world-I/O objects preserved.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
