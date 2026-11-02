"""Build full Minecraft156 session with the separately validated owned-direct JVM heap."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):
 assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.56.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-start-session-1.56')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   r=binding(p);assert key not in inputs or inputs[key]==r,key;inputs[key]=r;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):
  p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);old=read('gpu-java-window-build-1.55.json');vm=read('hotspot-game-direct-v1.json');gates=read('minecraft-direct-vm-policy-reference-v1.json');assert gates['checks']==82 and gates['build']==bind(ROOT/'artifacts/hotspot-game-direct-v1.json')
 assert vm['preservedTargetMembers']==509 and vm['changedTargetMembers']==1 and vm['directAuditMiB']==1024 and vm['anonymousAuditMiB']==128
 for source in (old,vm,gates):
  for row in source['inputs']:
   key=str(Path(row['path']).resolve());assert key not in inputs or inputs[key]==row,key;inputs[key]=row
 assert vm['runtimeImage']==old['runtimeImage'];oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h'):
  source=oldout/name;bind(source);(out/name).write_bytes(source.read_bytes());bind(out/name)
 identity=out/'identity.h';text=(oldout/'identity.h').read_text().replace(old['buildId'],build_id);identity.write_text(text);bind(identity)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,name):
  c=list(map(str,c));bind(c[0]);execution=c;response=None
  if '-pie' in c:
   response=out/(name+'.rsp');values=[v.replace('\\','/') for v in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([v]) for v in values)+'\n');assert shlex.split(response.read_text())==values;bind(response);execution=[c[0],'@'+str(response)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 replacements={};objects={};patches=[]
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  previous=oldout/name;bind(previous);text=previous.read_text().replace('1.55','1.56').replace('v155','v156').replace(old['buildId'],build_id)
  if name=='main.c':
   text=edit(text,'extern void ps4java_mc_json(FILE*);','extern void ps4java_mc_json(FILE*);\nextern void ps4java_game_heap_json(FILE*);')
   assert text.count('ps4java_mc_json(out);')==2;text=text.replace('ps4java_mc_json(out);','ps4java_mc_json(out);ps4java_game_heap_json(out);')
   # Strong override replaces the VM default no-op for durable begin/return traces.
   text+='\nvoid ps4java_game_heap_stage(const char* stage){ps4java_gpu_java_stage(stage); }\n'
  src=out/name;src.write_text(text);bind(src);obj=out/(src.stem+'.o')
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)))
  c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);replacements[oldobj]=str(obj);objects[name]=bind(obj);patches.append(dict(previous=bind(previous),current=bind(src)))
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 for row in vm['directBackendObjects']:link.insert(link.index(vm['hotspotArchive']['path']),row['object']['path'])
 for x in link:
  if Path(x).is_file():bind(x)
 run(link,'strict-actual-game-direct-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual.update(strictLink=bind(elf),hotspotArchive=vm['hotspotArchive']);actualpath=out/'actual-game-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
 patch=out/'game-direct-session-patches.json';patch.write_text(json.dumps(dict(sources=patches),indent=2)+'\n');bind(patch)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.56',probe='native-java-gpu-window-v156',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(identity),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(r['object']['path']) for r in vm['directBackendObjects']],activeJvmArchive=vm['hotspotArchive'],preservedJvmArchive=vm['hotspotArchive'],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),classLoadLogPath=old['classLoadLogPath'].replace('v155','v156').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v155','v156').replace(old['buildId'],build_id),heapVmBuild=bind(ROOT/'artifacts/hotspot-game-direct-v1.json'),heapPolicyReference=bind(ROOT/'artifacts/minecraft-direct-vm-policy-reference-v1.json'),gameDirectBackendObjects=vm['directBackendObjects'],gameDirectCoreReference=vm['directCoreReference'],gameDirectGlueReference=vm['directGlueReference'],gameDirectPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.55.json'),gameDirectSessionPatch=bind(patch),gameDirectAuditMiB=1024,gameAnonymousAuditMiB=128,gameDirectRoutingThresholdMiB=256,gameDirectExecutableHeap=False,gameDirectTraceOverrideStrong=True,commands=commands,inputs=list(inputs.values()),scope='Full original Minecraft1.20.1 Main and all preserved GPU154 probes. Scoped JVM reservations >=256MiB use separately owned direct CPU memory; small anonymous behavior preserved. Independent128MiB anonymous and1024MiB direct audits. No global mmap/malloc override, executable heap, JIT, native title/world/performance claim. GameSystem.exit records direct statistics without pretending DestroyJavaVM ran.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
