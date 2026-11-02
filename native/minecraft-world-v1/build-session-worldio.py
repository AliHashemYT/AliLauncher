"""Final163 candidate: add the audited I/O pair/probe to the completed draft."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.63-worldio.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-world-session-1.63-worldio')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.63.json');native=read('minecraft-world-io-native-v1.json');reference=read('minecraft-world-io-native-reference-v2.json');java=read('minecraft-world-storage-java-v2.json');registry=read('hotspot-nio-realpath-v1.json');bind(__file__);bind(HERE/'world_io_session.cpp');assert reference['checks']==45 and java['expectedChecks']==57
 for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 for row in native['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');replacements={};objects={};patches=[]
 def run(c,n):
  c=list(map(str,c));bind(c[0]);execution=c
  if '-pie' in c:
   rsp=out/(n+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n');assert shlex.split(rsp.read_text())==parts;bind(rsp);execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 for n in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h','identity.h'):
  bind(oldout/n);(out/n).write_text((oldout/n).read_text().replace(old['buildId'],build_id));bind(out/n)
 for n in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  src=out/n;bind(oldout/n);t=(oldout/n).read_text().replace(old['buildId'],build_id)
  if n=='main.c':
   t=edit(t,'extern void ps4java_permission_probe(void);','extern void ps4java_permission_probe(void);\nextern void ps4java_gpu_java_world_io_json(FILE*);')
   assert t.count('ps4java_gpu_java_durability_json(out);')==3;t=t.replace('ps4java_gpu_java_durability_json(out);','ps4java_gpu_java_durability_json(out);ps4java_gpu_java_world_io_json(out);')
  elif n=='zero_bootstrap_gpu.cpp':
   t='extern "C" int ps4java_gpu_java_world_io(struct JNIEnv_*,void(*)(const char*));\n'+t
   t=edit(t,':/app0/runtime/ps4-durability-probe.jar"',':/app0/runtime/ps4-durability-probe.jar:/app0/runtime/ps4-world-storage-probe.jar"')
   row=java['probeJar'];anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;';t=edit(t,anchor,'    if(check_file("/app0/runtime/ps4-world-storage-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+anchor)
   anchor='    if(!r->code)r->code=ps4java_gpu_java_durability(env,stage);';t=edit(t,anchor,anchor+'\n    if(!r->code)r->code=ps4java_gpu_java_world_io(env,stage);')
  src.write_text(t);bind(src);obj=out/(src.stem+'.o');c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==n));c=[str(out) if s==str(oldout) else s for s in c];c[c.index('-c')+1]=str(src);previous=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);replacements[previous]=str(obj);objects[n]=bind(obj);patches.append(dict(previous=bind(oldout/n),current=bind(src)))
 c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='zero_bootstrap_gpu.cpp'));c=[str(out) if s==str(oldout) else s for s in c];c[c.index('-c')+1]=str(HERE/'world_io_session.cpp');sessionobj=out/'world_io_session.o';c[c.index('-o')+1]=str(sessionobj);run(c,'compile-world-storage-jni-adapter');bind(sessionobj)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());source=Path(actual['tableSource']['path']);bind(source,actual['tableSource']);table=source.read_text();start=table.index('static const Ps4jvmBuiltinSymbol table[] = {');end=table.index('\n};',start);rows={name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',table[start:end],re.M)};assert len(rows)==4431;baseline=dict(rows);declarations=''
 for i,symbol in enumerate(native['nativeBindings']):
  assert symbol not in rows;name='world_storage_native_'+str(i);declarations+='extern "C" void '+name+'(void) __asm__("'+symbol+'");\n';rows[symbol]='{"'+symbol+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+name+')},'
 tablefile=out/'zero-builtin-table.cpp';tablefile.write_text(table[:start]+declarations+'static const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+table[end:]);bind(tablefile)
 c=list(next(r['command'] for r in registry['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==registry['tableSource']['path']));tableobj=out/'zero-builtin-table.o';c[c.index('-c')+1]=str(tablefile);c[c.index('-o')+1]=str(tableobj);run(c,'compile-4433-sorted-static-natives');bind(tableobj);replacements[actual['tableObject']['path']]=str(tableobj)
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-world-final.elf';replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(old['activeJvmArchive']['path']):link.index(old['activeJvmArchive']['path'])]=[native['object']['path'],str(sessionobj)]
 for s in link:
  if Path(s).is_file():bind(s)
 run(link,'strict-world-io-and-performance-link');bind(elf)
 actual.update(strictLink=bind(elf),tableSource=bind(tablefile),tableObject=bind(tableobj),registrySource=bind(tablefile),registryObject=bind(tableobj),staticBindings=4433,baselineBindingsPreserved=4431,addedWorldIoBindings=native['nativeBindings'],worldIoNativeBuild=bind(ROOT/'artifacts/minecraft-world-io-native-v1.json'))
 ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')};result.update(buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[native['object'],bind(sessionobj)],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),staticBindings=4433,classLoadLogPath=old['classLoadLogPath'].replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace(old['buildId'],build_id),worldIoNativeBuild=bind(ROOT/'artifacts/minecraft-world-io-native-v1.json'),worldIoNativeReference=bind(ROOT/'artifacts/minecraft-world-io-native-reference-v2.json'),worldIoJavaReference=bind(ROOT/'artifacts/minecraft-world-storage-java-v2.json'),worldIoSessionSource=bind(HERE/'world_io_session.cpp'),worldIoSessionObject=bind(sessionobj),worldIoObject=native['object'],worldIoTableSource=bind(tablefile),worldIoTableObject=bind(tableobj),worldIoPayloads={'runtime/ps4-world-storage-probe.jar':java['probeJar']},worldIoExpectedChecks=57,worldIoPreviousDraft=bind(ROOT/'artifacts/gpu-java-window-build-1.63.json'),worldIoSourcePatches=patches,priorRegistryRowsPreserved=4431,addedRegistryRows=2,addedRuntimePayloads=1,commands=commands,inputs=list(inputs.values()),scope=old['scope']+' Final derivative adds two exact BSD FileDispatcher functions and a57-check pregame positioned/scatter/sector/compression/atomic-rename probe. Prior4431 rows byte-identical, total4433; all65 earlier runtime payload identities remain except planned image/bridge changes, plus payload66. Preliminary163 artifact is preserved, never packaged/uploaded.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
