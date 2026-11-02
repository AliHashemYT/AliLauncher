"""Add one real JNI binding and the SSLSocket regression; preserve157 runtime."""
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
 target=ROOT/'artifacts/gpu-java-window-build-1.58.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-socket-session-1.58')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);old=read('gpu-java-window-build-1.57.json');native=read('minecraft-socket-native-v1.json');nr=read('minecraft-socket-native-reference-v3.json');java=read('minecraft-socket-java-reference-v2.json');blocked=read('minecraft-console-1.57-blocked.json');registry=read('hotspot-nio-realpath-v1.json')
 assert nr['checks']==73 and java['expectedChecks']==35 and java['expectedMask']==31 and blocked['actualMainInvoked'] and blocked['directHeapAuditPassed']
 for row in old['inputs']:inputs[row['path']]=row
 for report in (native,java):
  for row in report['inputs']:bind(row['path'],row)
 for k in ('test','fixture','productionIoAdapter'):bind(nr[k]['path'],nr[k])
 bind(native['object']['path'],native['object']);bind(java['probeJar']['path'],java['probeJar']);bind(HERE/'session.cpp')
 oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for n in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h'):
  bind(oldout/n);(out/n).write_bytes((oldout/n).read_bytes());bind(out/n)
 identity=out/'identity.h';identity.write_text((oldout/'identity.h').read_text().replace(old['buildId'],build_id));bind(identity)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,n):
  c=list(map(str,c));bind(c[0]);execution=c;response=None
  if '-pie' in c:
   response=out/(n+'.rsp');values=[x.replace('\\','/') for x in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([x]) for x in values)+'\n');assert shlex.split(response.read_text())==values;bind(response);execution=[c[0],'@'+str(response)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 replacements={};objects={};sources=[]
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  previous=oldout/name;bind(previous);text=previous.read_text().replace('1.57','1.58').replace('v157','v158').replace(old['buildId'],build_id)
  if name=='main.c':
   text=edit(text,'extern void ps4java_gpu_java_tls_json(FILE*);','extern void ps4java_gpu_java_tls_json(FILE*);\nextern void ps4java_gpu_java_socket_json(FILE*);')
   assert text.count('ps4java_gpu_java_tls_json(out);')==2;text=text.replace('ps4java_gpu_java_tls_json(out);','ps4java_gpu_java_tls_json(out);ps4java_gpu_java_socket_json(out);')
  elif name=='zero_bootstrap_gpu.cpp':
   text='extern "C" int ps4java_gpu_java_socket(struct JNIEnv_*,void (*)(const char*));\n'+text
   text=edit(text,':/app0/runtime/ps4-real-minecraft-launch.jar"',':/app0/runtime/ps4-real-minecraft-launch.jar:/app0/runtime/ps4-socket-stream-probe.jar"')
   row=java['probeJar'];anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
   text=edit(text,anchor,'    if(check_file("/app0/runtime/ps4-socket-stream-probe.jar",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+anchor)
   anchor='    if(!r->code)r->code=ps4java_gpu_java_tls(env,stage);';text=edit(text,anchor,anchor+'\n    if(!r->code)r->code=ps4java_gpu_java_socket(env,stage);')
  src=out/name;src.write_text(text);bind(src);obj=out/(src.stem+'.o')
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);replacements[oldobj]=str(obj);objects[name]=bind(obj);sources.append(dict(previous=bind(previous),current=bind(src)))
 c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='zero_bootstrap_gpu.cpp'));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(HERE/'session.cpp');session_obj=out/'socket_session.o';c[c.index('-o')+1]=str(session_obj);run(c,'compile-socket-session');bind(session_obj)
 original=Path(registry['tableSource']['path']);bind(original,registry['tableSource']);table=original.read_text();start=table.index('static const Ps4jvmBuiltinSymbol table[] = {');end=table.index('\n};',start)
 rows={name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',table[start:end],re.M)};assert len(rows)==4424 and native['jniSymbol'] not in rows
 declaration='extern "C" void minecraft_socket_available(void) __asm__("'+native['jniSymbol']+'");\n'
 rows[native['jniSymbol']]='{"'+native['jniSymbol']+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&minecraft_socket_available)},'
 tablefile=out/'zero-builtin-table.cpp';tablefile.write_text(table[:start]+declaration+'static const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+table[end:]);bind(tablefile)
 tableobj=out/'zero-builtin-table.o';c=list(next(r['command'] for r in registry['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(original)));c[c.index('-c')+1]=str(tablefile);c[c.index('-o')+1]=str(tableobj);run(c,'compile-4425-entry-registry');bind(tableobj);replacements[registry['tableObject']['path']]=str(tableobj)
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(old['activeJvmArchive']['path']):link.index(old['activeJvmArchive']['path'])]=[native['object']['path'],str(session_obj)]
 for a in link:
  if Path(a).is_file():bind(a)
 run(link,'strict-minecraft-socket-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual.update(strictLink=bind(elf),tableSource=bind(tablefile),tableObject=bind(tableobj),registrySource=bind(tablefile),registryObject=bind(tableobj),staticBindings=4425,baselineBindingsPreserved=4424,addedSocketBindings=[native['jniSymbol']],socketNativeBuild=bind(ROOT/'artifacts/minecraft-socket-native-v1.json'))
 ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.58',probe='native-java-gpu-window-v158',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(identity),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(session_obj),native['object']],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),staticBindings=4425,classLoadLogPath=old['classLoadLogPath'].replace('v157','v158').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v157','v158').replace(old['buildId'],build_id),classLoadLogCollectionLimit=67108864,socketNativeBuild=bind(ROOT/'artifacts/minecraft-socket-native-v1.json'),socketNativeReference=bind(ROOT/'artifacts/minecraft-socket-native-reference-v3.json'),socketJavaReference=bind(ROOT/'artifacts/minecraft-socket-java-reference-v2.json'),socketSessionSource=bind(HERE/'session.cpp'),socketSessionObject=bind(session_obj),socketNativeObject=native['object'],socketPayloads={'runtime/ps4-socket-stream-probe.jar':java['probeJar']},socketExpectedChecks=35,socketExpectedMask=31,socketPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.57.json'),socketPreviousBlocked=bind(ROOT/'artifacts/minecraft-console-1.57-blocked.json'),socketSourcePatches=sources,socketTableSource=bind(tablefile),socketTableObject=bind(tableobj),previousRegistry=bind(ROOT/'artifacts/hotspot-nio-realpath-v1.json'),commands=commands,inputs=list(inputs.values()),scope='Original signed Minecraft1.20.1 demo Main with complete existing content. Adds missing Net.available through the unchanged guarded BSD ioctl adapter and one registry row; five real Socket/SSLSocket loopback scenarios35checks precede Main. All prior411+19management probes, exact510-member157 VM, module image, renderer/input/audio/DNS/crypto and original63 Java payloads preserved. No HTTPS validation or authentication bypass. Native title/performance not claimed.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
