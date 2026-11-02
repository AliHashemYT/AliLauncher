"""Bundle file durability natives/probe before unchanged actual-game160 bridge."""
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
 target=ROOT/'artifacts/gpu-java-window-build-1.61.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-durability-session-1.61')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);old=read('gpu-java-window-build-1.60.json');native=read('minecraft-file-force-native-v1.json');nr=read('minecraft-file-force-native-reference-v1.json');java=read('minecraft-durability-java-reference-v1.json');jni=read('minecraft-durability-session-reference-v1.json');blocked=read('minecraft-console-1.60-blocked.json');registry=read('hotspot-nio-realpath-v1.json')
 assert blocked['explicitGlProviderInstalled'] and blocked['vanillaResourceReloadStarted']
 assert nr['build']==bind(ROOT/'artifacts/minecraft-file-force-native-v1.json') and nr['checks']==158 and nr['nativeBindings']==native['nativeBindings'] and nr['canaryFailuresRejected'] and nr['actualDesktopJniExecuted']
 for row in old['inputs']:inputs[row['path']]=row
 for data in (native,nr,java,jni):
  for row in data.get('inputs',[]):bind(row['path'],row)
 bind(java['probeJar']['path'],java['probeJar']);bind(HERE/'session.cpp',jni['source']);oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for n in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h'):
  bind(oldout/n);(out/n).write_bytes((oldout/n).read_bytes());bind(out/n)
 (out/'identity.h').write_text((oldout/'identity.h').read_text().replace(old['buildId'],build_id));bind(oldout/'identity.h');bind(out/'identity.h')
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,n):
  c=list(map(str,c));bind(c[0]);execution=c;response=None
  if '-pie' in c:
   response=out/(n+'.rsp');values=[x.replace('\\','/') for x in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in values)+'\n');assert shlex.split(response.read_text())==values;bind(response);execution=[c[0],'@'+str(response)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 replacements={};objects={};patches=[]
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  previous=oldout/name;bind(previous);text=previous.read_text().replace('1.60','1.61').replace('v160','v161').replace(old['buildId'],build_id)
  if name=='main.c':
   text=edit(text,'extern void ps4java_gpu_java_socket_json(FILE*);','extern void ps4java_gpu_java_socket_json(FILE*);\nextern void ps4java_gpu_java_durability_json(FILE*);')
   assert text.count('ps4java_gpu_java_socket_json(out);')==3;text=text.replace('ps4java_gpu_java_socket_json(out);','ps4java_gpu_java_socket_json(out);ps4java_gpu_java_durability_json(out);')
  elif name=='zero_bootstrap_gpu.cpp':
   text='extern "C" int ps4java_gpu_java_durability(struct JNIEnv_*,void (*)(const char*));\n'+text
   text=edit(text,':/app0/runtime/ps4-socket-stream-probe.jar"',':/app0/runtime/ps4-socket-stream-probe.jar:/app0/runtime/ps4-durability-probe.jar"')
   row=java['probeJar'];anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
   text=edit(text,anchor,'    if(check_file("/app0/runtime/ps4-durability-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+anchor)
   anchor='    if(!r->code)r->code=ps4java_gpu_java_socket(env,stage);';text=edit(text,anchor,anchor+'\n    if(!r->code)r->code=ps4java_gpu_java_durability(env,stage);')
  src=out/name;src.write_text(text);bind(src);obj=out/(src.stem+'.o')
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);replacements[oldobj]=str(obj);objects[name]=bind(obj);patches.append(dict(previous=bind(previous),current=bind(src)))
 c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='zero_bootstrap_gpu.cpp'));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(HERE/'session.cpp');session_obj=out/'durability_session.o';c[c.index('-o')+1]=str(session_obj);run(c,'compile-durability-session');bind(session_obj)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());original=Path(actual['tableSource']['path']);bind(original,actual['tableSource']);table=original.read_text();start=table.index('static const Ps4jvmBuiltinSymbol table[] = {');end=table.index('\n};',start)
 rows={name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',table[start:end],re.M)};assert len(rows)==4425
 symbols=native['nativeBindings'];assert len(symbols)==6 and not set(symbols)&set(rows)
 declarations=''
 for i,symbol in enumerate(symbols):
  name='minecraft_durability_'+str(i);declarations+='extern "C" void '+name+'(void) __asm__("'+symbol+'");\n';rows[symbol]='{"'+symbol+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+name+')},'
 tablefile=out/'zero-builtin-table.cpp';tablefile.write_text(table[:start]+declarations+'static const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+table[end:]);bind(tablefile)
 tableobj=out/'zero-builtin-table.o';c=list(next(r['command'] for r in registry['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==registry['tableSource']['path']));c[c.index('-c')+1]=str(tablefile);c[c.index('-o')+1]=str(tableobj);run(c,'compile-4431-entry-registry');bind(tableobj);replacements[actual['tableObject']['path']]=str(tableobj)
 nativeobjects=[u['object'] for u in native['units']]
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(old['activeJvmArchive']['path']):link.index(old['activeJvmArchive']['path'])]=[r['path'] for r in nativeobjects]+[str(session_obj)]
 for part in link:
  if Path(part).is_file():bind(part)
 run(link,'strict-minecraft-durability-link');bind(elf)
 actual.update(strictLink=bind(elf),tableSource=bind(tablefile),tableObject=bind(tableobj),registrySource=bind(tablefile),registryObject=bind(tableobj),staticBindings=4431,baselineBindingsPreserved=4425,addedDurabilityBindings=symbols,durabilityNativeBuild=bind(ROOT/'artifacts/minecraft-file-force-native-v1.json'))
 ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.61',probe='native-java-gpu-window-v161',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+nativeobjects+[bind(session_obj)],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),staticBindings=4431,classLoadLogPath=old['classLoadLogPath'].replace('v160','v161').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v160','v161').replace(old['buildId'],build_id),durabilityNativeBuild=bind(ROOT/'artifacts/minecraft-file-force-native-v1.json'),durabilityNativeReference=bind(ROOT/'artifacts/minecraft-file-force-native-reference-v1.json'),durabilityJavaReference=bind(ROOT/'artifacts/minecraft-durability-java-reference-v1.json'),durabilitySessionReference=bind(ROOT/'artifacts/minecraft-durability-session-reference-v1.json'),durabilitySessionSource=bind(HERE/'session.cpp'),durabilitySessionObject=bind(session_obj),durabilityNativeObjects=nativeobjects,durabilityPayloads={'runtime/ps4-durability-probe.jar':java['probeJar']},durabilityExpectedChecks=java['expectedChecks'],durabilityPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.60.json'),durabilityPreviousBlocked=bind(ROOT/'artifacts/minecraft-console-1.60-blocked.json'),durabilitySourcePatches=patches,durabilityTableSource=bind(tablefile),durabilityTableObject=bind(tableobj),commands=commands,inputs=list(inputs.values()),scope='Adds real file force and locking JNI methods with independent native error tests and pre-Main real-file Java probe. Original signed demo bridge and all64 old runtime payloads, exact510-member VM/image/GPU/native socket/callback repairs preserved. New65th payload and4431-entryregistry; no title/performance/authentication/TLS-validation claim.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
