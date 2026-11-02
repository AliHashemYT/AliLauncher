"""Bundle live-page ownership repair and narrow memory failure evidence into157."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.57.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-start-session-1.57')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   value=binding(p);assert key not in inputs or inputs[key]==value,key;inputs[key]=value;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):
  p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);old=read('gpu-java-window-build-1.56.json');core=read('minecraft-live-direct-heap-reference-v1.json');glue=read('minecraft-live-direct-glue-reference-v1.json');reuse=read('minecraft-cardtable-reuse-reference-v1.json');observer=read('minecraft-memory-observer-reference-v1.json');crash=read('minecraft-console-1.56-crash.json')
 assert core['checks']==103 and sum(c['checks'] for c in glue['cases'])==29 and reuse['oldGuardCommitCode']==22 and reuse['newGuardCommitCode']==0 and observer['checks']==26
 assert crash['runId']=='2115413' and not crash['minecraftMainReached'] and crash['failedAllocationBytes']==16384
 for source in (old,):
  for row in source['inputs']:
   key=str(Path(row['path']).resolve());assert key not in inputs or inputs[key]==row,key;inputs[key]=row
 for report in (core,glue,reuse,observer):
  for k in ('source','coreSource','header','wrapper','test','newExactSource','newGlueSource'):
   if isinstance(report.get(k),dict):bind(report[k]['path'],report[k])
 oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h'):
  src=oldout/name;bind(src);(out/name).write_bytes(src.read_bytes());bind(out/name)
 identity=out/'identity.h';identity.write_text((oldout/'identity.h').read_text().replace(old['buildId'],build_id));bind(identity)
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
  previous=oldout/name;bind(previous);text=previous.read_text().replace('1.56','1.57').replace('v156','v157').replace(old['buildId'],build_id)
  if name=='main.c':
   anchor='void ps4java_game_heap_stage(const char* stage){ps4java_gpu_java_stage(stage); }';assert text.count(anchor)==1
   hook=r"""static int memory_log_lock;
void ps4java_game_memory_event(const char* operation,void* address,size_t bytes,int flags,int code){
    int saved=errno;while(__atomic_exchange_n(&memory_log_lock,1,__ATOMIC_ACQUIRE))__builtin_ia32_pause();
    char path[288];snprintf(path,sizeof(path),"/data/ps4java/gpu-probe/v157-%llu-memory.jsonl",native_run);
    FILE* out=fopen(path,"ab");if(out){fprintf(out,"{\"operation\":\"%s\",\"address\":\"%p\",\"bytes\":%llu,\"protection\":%d,\"resultCode\":%d",operation,address,(unsigned long long)bytes,flags,code);
        ps4java_game_heap_json(out);fputs("}\n",out);fflush(out);fsync(fileno(out));fclose(out);}
    __atomic_store_n(&memory_log_lock,0,__ATOMIC_RELEASE);errno=saved;
}
void ps4java_game_heap_stage(const char* stage){ps4java_gpu_java_stage(stage);ps4java_game_memory_event(stage,0,0,0,0);}
"""
   text=text.replace(anchor,hook)
  src=out/name;src.write_text(text);bind(src);obj=out/(src.stem+'.o')
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)))
  c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);replacements[oldobj]=str(obj);objects[name]=bind(obj);patches.append(dict(previous=bind(previous),current=bind(src)))
 backend=[]
 template=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='zero_bootstrap_gpu.cpp'))
 for name in ('direct_heap.cpp','orbis_heap.cpp'):
  src=HERE/name;obj=out/(src.stem+'.o');c=[str(out) if x==str(oldout) else x for x in template];c[1:1]=['-I',str(HERE),'-I',str(ROOT/'native/ps4')];c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(obj);bind(src);run(c,'compile-'+src.stem);backend.append(dict(source=bind(src),object=bind(obj),command=c))
 observer_src=ROOT/'native/minecraft-memory-observer-v1/observer.c';observer_obj=out/'memory_observer.o';c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='main.c'));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(observer_src);c[c.index('-o')+1]=str(observer_obj);bind(observer_src,observer['source']);run(c,'compile-memory-observer');bind(observer_obj)
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf)
 for previous,current in zip(old['gameDirectBackendObjects'],backend):replacements[previous['object']['path']]=current['object']['path']
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 wraps=['ps4java_game_'+n for n in ('reserve','attempt_reserve_at','protect','release','uncommit')]
 link[link.index(old['activeJvmArchive']['path']):link.index(old['activeJvmArchive']['path'])]=[str(observer_obj)]+['--wrap='+n for n in wraps]
 for value in link:
  if Path(value).is_file():bind(value)
 run(link,'strict-game-live-memory-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual['strictLink']=bind(elf);ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 patch=out/'memory-reuse-session-patch.json';patch.write_text(json.dumps(dict(sources=patches,replacedBackendObjects=backend,addedMemoryObserver=bind(observer_obj),wrapperSymbols=wraps),indent=2)+'\n');bind(patch)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.57',probe='native-java-gpu-window-v157',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(identity),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(observer_obj)],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),classLoadLogPath=old['classLoadLogPath'].replace('v156','v157').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v156','v157').replace(old['buildId'],build_id),gameDirectBackendObjects=backend,gameDirectCoreReference=bind(ROOT/'artifacts/minecraft-live-direct-heap-reference-v1.json'),gameDirectGlueReference=bind(ROOT/'artifacts/minecraft-live-direct-glue-reference-v1.json'),gameDirectPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.56.json'),gameDirectSessionPatch=bind(patch),memoryReuseReference=bind(ROOT/'artifacts/minecraft-cardtable-reuse-reference-v1.json'),memoryObserverReference=bind(ROOT/'artifacts/minecraft-memory-observer-reference-v1.json'),memoryObserverSource=bind(observer_src),memoryObserverObject=bind(observer_obj),memoryObservationWrappers=wraps,previousCrash=bind(ROOT/'artifacts/minecraft-console-1.56-crash.json'),all510VmMembersUnchangedFrom156=True,heapTrimmedPagesNoLongerClaimed=True,gameDirectHeapSnapshotBeforeAndAfterAudit=True,commands=commands,inputs=list(inputs.values()),scope='Full original Minecraft1.20.1 demo startup with complete prepared content. Fixes direct ownership lookup to use live mapped pages so trimmed alignment space may be reused for GC/card tables or other mappings. Mixed live-owner spans remain rejected. Exact510-member156 VM and all Java/graphics/input/audio/network payloads preserved; no auth/TLS bypass or gameplay success claim. Narrow five-function observer logs real errors and preserves errno; no global mmap/malloc interposition.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
