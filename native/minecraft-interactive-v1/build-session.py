"""162 interactive game: preserve161 native closure; no responsive-game timer."""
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
 target=ROOT/'artifacts/gpu-java-window-build-1.62.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-interactive-session-1.62')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.61.json');host=read('minecraft-interactive-java-reference-v2.json');interactive=read('minecraft-interactive-host-v1.json');native=read('minecraft-interactive-native-reference-v1.json');policy=read('minecraft-interactive-policy-v2.json');milestone=read('minecraft-title-milestone-1.61.json');origin=read('gpu-java-window-build-1.55.json');bind(__file__)
 assert interactive['interactiveIdleMs']>=15000 and not interactive['launcherAutomaticStopRequested'] and native['exactProductionJniAdapterExecuted'] and policy['renderLoopPermanentlyDisarmsForcedTimeout'] and milestone['consoleTitleVisuallyConfirmed']
 for row in old['inputs']:inputs[row['path']]=row
 for r in (host,interactive,native,policy):
  for row in r.get('inputs',[]):bind(row['path'],row)
 for row in (host['source'],host['bridgeJar'],native['source'],policy['source'],policy['header']):bind(row['path'],row)
 oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4())
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
  bind(oldout/name);(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
 oldjar=old['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar'];newjar=host['bridgeJar'];header=(oldout/'minecraft_inputs.h').read_text();assert header.count(oldjar['sha256'])==1 and header.count(str(oldjar['bytes'])+'ULL')==1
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
  previous=oldout/name;bind(previous);t=previous.read_text().replace('1.61','1.62').replace('v161','v162').replace(old['buildId'],build_id)
  if name=='main.c':
   t='#include "session_policy.h"\nextern int ps4java_mc_invoked(void);\nextern void ps4java_session_json(FILE*);\nextern void ps4java_session_telemetry(FILE*,uint64_t);\n'+t
   # Include declarations after stdio/stdint, which precede the original main.
   t='#include <stdio.h>\n#include <stdint.h>\n'+t
   t=edit(t,'static _Atomic int worker_done;','static _Atomic int worker_done;\nunsigned long long ps4java_mc_now_us(void){return sceKernelGetProcessTime();}')
   assert t.count('ps4java_mc_json(out);')==3;t=t.replace('ps4java_mc_json(out);','ps4java_mc_json(out);ps4java_session_json(out);')
   a='''    if(created){uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(900000000);while(!atomic_load_explicit(&worker_done,memory_order_acquire)&&sceKernelGetProcessTime()<deadline)sceKernelUsleep(10000);'''
   b='''    snprintf(path,sizeof(path),"%s-telemetry.jsonl",prefix);FILE* telemetry=fopen(path,"wb");
    if(created){uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(900000000);
        while(!atomic_load_explicit(&worker_done,memory_order_acquire)){
            uint64_t now=sceKernelGetProcessTime();ps4java_session_telemetry(telemetry,now);
            if((!ps4java_mc_invoked()&&now>=deadline)||ps4java_session_startup_timeout(now)){
                ps4java_gpu_trace("startup-unresponsive-recovery",0,ETIMEDOUT);break;
            }
            sceKernelUsleep(100000);
        }'''
   t=edit(t,a,b)
   t=edit(t,'    else worker_code=code;','    else worker_code=code;\n    if(telemetry){fflush(telemetry);fclose(telemetry);}')
  elif name=='zero_bootstrap_gpu.cpp':
   t=edit(t,'    JavaVMOption options[]={','    JavaVMOption options[]={\n        {const_cast<char*>("-Dps4java.launch.mode=interactive"),nullptr},')
   t=t.replace('-Xlog:class+load=info,class+init=info,exceptions=info:file=','-Xlog:class+load=info:file=')
  src=out/name;src.write_text(t);bind(src);obj=out/(src.stem+'.o');c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==str(previous)));c=[str(out) if x==str(oldout) else x for x in c];c[1:1]=['-I',str(HERE)];c[c.index('-c')+1]=str(src);oldobj=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);objects[name]=bind(obj);replacements[oldobj]=str(obj);patches.append(dict(previous=bind(previous),current=bind(src)))
 c=list(next(r['command'] for r in origin['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-c')+1]==old['minecraftLaunchSource']['path']));c=[str(out) if x==origin['outputDirectory'] else x for x in c];c[1:1]=['-I',str(HERE)];c[c.index('-c')+1]=str(HERE/'session.cpp');obj=out/'minecraft_session.o';c[c.index('-o')+1]=str(obj);run(c,'compile-interactive-minecraft-session');newobject=bind(obj);replacements[old['minecraftLaunchObject']['path']]=str(obj)
 newobjs=[]
 for name in ('session_policy_v2.c','frame_hooks.c','telemetry.c'):
  c=list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='main.c'));c=[str(out) if x==str(oldout) else x for x in c];c[1:1]=['-I',str(HERE)];c[c.index('-c')+1]=str(HERE/name);obj=out/(Path(name).stem+'.o');c[c.index('-o')+1]=str(obj);bind(HERE/name);run(c,'compile-'+obj.stem);newobjs.append(bind(obj))
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-startup.elf';replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(old['activeJvmArchive']['path']):link.index(old['activeJvmArchive']['path'])]=[r['path'] for r in newobjs]+['--wrap=glfwSwapBuffers','--wrap=glfwPollEvents']
 for part in link:
  if Path(part).is_file():bind(part)
 run(link,'strict-minecraft-interactive-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual['strictLink']=bind(elf);ap=out/'actual-game-runtime.json';ap.write_text(json.dumps(actual,indent=2)+'\n');bind(ap)
 payloads=dict(old['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=newjar;preflight=[dict(row,local=newjar) if row['path']=='/app0/runtime/ps4-real-minecraft-launch.jar' else row for row in old['minecraftPreflightFiles']]
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.62',probe='native-java-gpu-window-v162',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+newobjs,actualAudioRuntimeBuild=bind(ap),actualGlfwRuntimeBuild=bind(ap),classLoadLogPath=old['classLoadLogPath'].replace('v161','v162').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v161','v162').replace(old['buildId'],build_id).replace('class+load=info,class+init=info,exceptions=info','class+load=info'),minecraftLaunchObject=newobject,minecraftLaunchSource=bind(HERE/'session.cpp'),minecraftLaunchReference=bind(ROOT/'artifacts/minecraft-interactive-native-reference-v1.json'),minecraftLaunchPayloads=payloads,minecraftPreflightFiles=preflight,interactiveJavaReference=bind(ROOT/'artifacts/minecraft-interactive-java-reference-v2.json'),interactiveHostReference=bind(ROOT/'artifacts/minecraft-interactive-host-v1.json'),interactivePolicyReference=bind(ROOT/'artifacts/minecraft-interactive-policy-v2.json'),interactiveMilestone=bind(ROOT/'artifacts/minecraft-title-milestone-1.61.json'),interactivePreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.61.json'),interactiveNewObjects=newobjs,interactiveMode='interactive',automaticMenuExit=False,gameplayDeadlineEnabled=False,startupRecoverySeconds=900,startupStaleSeconds=120,gameplayHangRecovery='report_stall_and_allow_manual_system_close',telemetryIntervalSeconds=10,telemetryMaxRecords=8640,performanceRewrite=False,interactiveSourcePatches=patches,commands=commands,inputs=list(inputs.values()),scope='Interactive original signed Minecraft demo. Preserves all161 native fixes/4431 registry/VM/image and64 of65 runtime payloads; only game bridge changes. Automatic title stop exists only in explicitdiagnostic Java mode. Responsive render loop permanently disarms forceddeadline. Native frames/input and Java memory metrics sampled10s, no claims of world/save/performance before console evidence.')
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
