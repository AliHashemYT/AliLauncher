"""Scope native GLFW callbacks, preserve full158 workload and snapshot pregame."""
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
 target=ROOT/'artifacts/gpu-java-window-build-1.59.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-callback-session-1.59')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 bind(__file__);old=read('gpu-java-window-build-1.58.json');ref=read('minecraft-callback-reference-v2.json');crash=read('minecraft-console-1.58-crash.json');w=read('gpu-java-window-build-1.17.json');assert ref['nativeCases']==12 and ref['checks']==34 and crash['nativePreviousCallbackAddress']=='0x414b70'
 for row in old['inputs']:inputs[row['path']]=row
 for row in ref['inputs']:bind(row['path'],row)
 bind(ref['source']['path'],ref['source']);oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h'):
  bind(oldout/name);(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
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
 objects={};replacements={};patches=[]
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  previous=oldout/name;bind(previous);t=previous.read_text().replace('1.58','1.59').replace('v158','v159').replace(old['buildId'],build_id)
  if name=='main.c':
   t=edit(t,'extern void ps4java_gpu_java_socket_json(FILE*);','extern void ps4java_gpu_java_socket_json(FILE*);\nextern void ps4java_gpu_callback_scope_json(FILE*);')
   assert t.count('ps4java_gpu_java_socket_json(out);')==2;t=t.replace('ps4java_gpu_java_socket_json(out);','ps4java_gpu_java_socket_json(out);ps4java_gpu_callback_scope_json(out);')
   start=t.index('void ps4java_gpu_finish_from_vm(int exit_code){');end=t.index('static void* worker(',start);original=t[start:end];snapshot=original.replace('void ps4java_gpu_finish_from_vm(int exit_code){','int ps4java_gpu_pre_game_snapshot(void){').replace('-minecraft-exit.json','-pregame.json')
   a='        fprintf(out,",\\"status\\":\\"actual_jvm_exit_hook\\",\\"requestedExitCode\\":%d,\\"workerJoined\\":false,\\"destroyJavaVmReturned\\":false",exit_code);'
   snapshot=edit(snapshot,a,'        fputs(",\\"status\\":\\"prior_workload_before_actual_game\\",\\"workerJoined\\":false,\\"destroyJavaVmReturned\\":false",out);')
   snapshot=edit(snapshot,'    finish(6,exit_code);','    return out?0:EIO;');t=t[:end]+snapshot+t[end:]
  elif name=='zero_bootstrap_gpu.cpp':
   t='extern "C" int ps4java_gpu_pre_game_snapshot(void);\n'+t
   a='    if(!r->code)r->code=ps4java_gpu_java_socket(env,stage);';t=edit(t,a,a+'\n    if(!r->code){r->code=ps4java_gpu_pre_game_snapshot();if(!r->code)stage("Prior workload snapshot saved before Minecraft");}')
  src=out/name;src.write_text(t);bind(src);obj=out/(src.stem+'.o');c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);objects[name]=bind(obj);replacements[oldobj]=str(obj);patches.append(dict(previous=bind(previous),current=bind(src)))
 obj=out/'window_scope.o';c=list(next(r['command'] for r in w['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='window.c'));c[1:1]=['-I',str(ROOT/'native/gpu/window-v117')];c[c.index('-c')+1]=str(HERE/'window_scope.c');c[c.index('-o')+1]=str(obj);run(c,'compile-native-callback-scope');bind(obj)
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(old['activeJvmArchive']['path']):link.index(old['activeJvmArchive']['path'])]=[str(obj),'--wrap=ps4java_gpu_window_probe']
 for part in link:
  if Path(part).is_file():bind(part)
 run(link,'strict-minecraft-callback-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual['strictLink']=bind(elf);ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.59',probe='native-java-gpu-window-v159',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(identity),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+[bind(obj)],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),classLoadLogPath=old['classLoadLogPath'].replace('v158','v159').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v158','v159').replace(old['buildId'],build_id),callbackScopeSource=bind(HERE/'window_scope.c'),callbackScopeObject=bind(obj),callbackScopeReference=bind(ROOT/'artifacts/minecraft-callback-reference-v2.json'),callbackPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.58.json'),callbackPreviousCrash=bind(ROOT/'artifacts/minecraft-console-1.58-crash.json'),callbackObservationWrap='ps4java_gpu_window_probe',pregameSnapshotRequired=True,callbackSourcePatches=patches,commands=commands,inputs=list(inputs.values()),scope='Preserves complete158 VM,image,4425registry,64runtime payloads and all prior tests. Scopes the native window probe C error callback to its original owner on every return, before LWJGL interprets any prior callback. Persists prior-workload JSON before actual Minecraft Main. Original game and HTTPS policy unchanged; no native title claim.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
