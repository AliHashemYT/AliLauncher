"""Link160: keep159 native repairs; update only game bridge and its preflight."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.60.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-gl-provider-session-1.60')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.59.json');host=read('minecraft-real-launch-reference-v5.json');blocked=read('minecraft-console-1.59-blocked.json');origin=read('gpu-java-window-build-1.55.json');bind(__file__)
 assert host['actualTitleObservedOnHost'] and not host['certificateValidationBypassed'] and blocked['nativeCallbackScopeVerified']
 for row in old['inputs']:inputs[row['path']]=row
 bind(host['source']['path'],host['source']);bind(host['bridgeJar']['path'],host['bridgeJar']);oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
  bind(oldout/name);(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
 oldjar=old['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar'];newjar=host['bridgeJar']
 header=(oldout/'minecraft_inputs.h').read_text();assert header.count(oldjar['sha256'])==1 and header.count(str(oldjar['bytes'])+'ULL')==1
 header=header.replace(oldjar['sha256'],newjar['sha256']).replace(str(oldjar['bytes'])+'ULL',str(newjar['bytes'])+'ULL');(out/'minecraft_inputs.h').write_text(header);bind(oldout/'minecraft_inputs.h');bind(out/'minecraft_inputs.h')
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
  previous=oldout/name;bind(previous);src=out/name;src.write_text(previous.read_text().replace('1.59','1.60').replace('v159','v160').replace(old['buildId'],build_id));bind(src);obj=out/(src.stem+'.o')
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)));c=[str(out) if x==str(oldout) else x for x in c];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);objects[name]=bind(obj);replacements[oldobj]=str(obj);patches.append(dict(previous=bind(previous),current=bind(src)))
 c=list(next(r['command'] for r in origin['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==old['minecraftLaunchSource']['path']));c=[str(out) if x==origin['outputDirectory'] else x for x in c];obj=out/'minecraft_session.o';c[c.index('-o')+1]=str(obj);bind(old['minecraftLaunchSource']['path'],old['minecraftLaunchSource']);run(c,'compile-minecraft-preflight');newobject=bind(obj);replacements[old['minecraftLaunchObject']['path']]=str(obj)
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 for part in link:
  if Path(part).is_file():bind(part)
 run(link,'strict-minecraft-gl-provider-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual['strictLink']=bind(elf);ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 payloads=dict(old['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=newjar
 preflight=[dict(row,local=newjar) if row['path']=='/app0/runtime/ps4-real-minecraft-launch.jar' else row for row in old['minecraftPreflightFiles']]
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.60',probe='native-java-gpu-window-v160',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']],actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),classLoadLogPath=old['classLoadLogPath'].replace('v159','v160').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v159','v160').replace(old['buildId'],build_id),minecraftLaunchObject=newobject,minecraftLaunchPayloads=payloads,minecraftPreflightFiles=preflight,glProviderHostReference=bind(ROOT/'artifacts/minecraft-real-launch-reference-v5.json'),glProviderPreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.59.json'),glProviderPreviousBlocked=bind(ROOT/'artifacts/minecraft-console-1.59-blocked.json'),glProviderSource=host['source'],glProviderSourcePatches=patches,commands=commands,inputs=list(inputs.values()),scope='Preserves159 VM,image,4425 registry,64 prior runtime payloads,callback and socket fixes. Replaces only game bridge JAR and its hash preflight; real GLFW resolver installed before original Main, existing providers preserved. No target title claim.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
