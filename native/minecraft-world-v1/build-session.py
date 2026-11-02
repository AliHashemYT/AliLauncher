"""163 bundles world types, visible pointer, reduced diagnostic I/O and profiling."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
MESA=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include')
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def function(t,name):
 start=t.index(name);left=t.index('{',start);depth=1;i=left+1
 while depth:
  if t[i]=='{':depth+=1
  if t[i]=='}':depth-=1
  i+=1
 return t[start:i]
def main():
 target=ROOT/'artifacts/gpu-java-window-build-1.63.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/minecraft-world-session-1.63')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.62.json');vm=read('hotspot-world-o3-v2.json');image=read('java-minecraft-world-image-v3.json');java=read('minecraft-world-java-reference-v1.json');world=read('minecraft-world-host-v1.json');reload=read('minecraft-world-reload-v2.json');cursor=read('minecraft-cursor-gl-reference-v2.json');profile=read('minecraft-game-profiler-reference-v1.json');permission=read('minecraft-execution-permission-reference-v2.json');blocked=read('minecraft-world-1.62-blocked.json');bind(__file__)
 assert world['worldAndSaveVerifiedOnHost'] and reload['worldAndSaveVerifiedOnHost'] and cursor['checks']==32 and profile['wrappedGlFunctions']==12 and permission['caseCount']==4
 assert vm['preservedTargetMembers']==508 and vm['runtimeImage']==image['runtimeImage'] and java['targetImageBuild']==bind(ROOT/'artifacts/java-minecraft-world-image-v3.json')
 for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 for d in (vm,image):
  for row in d['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());newjar=java['bridgeJar'];oldjar=old['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h','identity.h'):
  p=oldout/name;bind(p);t=p.read_text().replace(old['buildId'],build_id)
  if name=='zero_probe_inputs.h':t=edit(t,str(old['runtimeImage']['bytes'])+'ULL',str(image['runtimeImage']['bytes'])+'ULL');t=edit(t,old['runtimeImage']['sha256'],image['runtimeImage']['sha256'])
  if name=='minecraft_inputs.h':t=edit(t,str(oldjar['bytes'])+'ULL',str(newjar['bytes'])+'ULL');t=edit(t,oldjar['sha256'],newjar['sha256'])
  (out/name).write_text(t);bind(out/name)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,n):
  c=list(map(str,c));bind(c[0]);execution=c
  if '-pie' in c:
   rsp=out/(n+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n');assert shlex.split(rsp.read_text())==parts;bind(rsp);execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
 def template(name):return list(next(r['command'] for r in old['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==name))
 replacements={};objects={};patches=[]
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  p=oldout/name;bind(p);t=p.read_text().replace('1.62','1.63').replace('v162','v163').replace(old['buildId'],build_id)
  if name=='main.c':
   t='#include "profiler.h"\n#include "logging_policy.h"\nextern void ps4java_permission_probe(void);\nextern void ps4java_permission_json(FILE*);\n'+t
   t='#include <stdio.h>\n'+t
   original=function(t,'void ps4java_gpu_trace(')
   replacement='''void ps4java_gpu_trace(const char* op,int stage,int code){
    int active=ps4java_mc_invoked(),saved=errno;uint64_t start=active?ps4java_profile_clock():0;
    int classified=ps4java_game_trace_classification(op,code);
    if(ps4java_mc_trace_keep(op,classified)){
        while(atomic_flag_test_and_set_explicit(&trace_lock,memory_order_acquire))sceKernelUsleep(100);
        if(trace_file){fprintf(trace_file,"{\\"operation\\":\\"%s\\",\\"stage\\":%d,\\"code\\":%d}\\n",op,stage,code);fflush(trace_file);if(ps4java_game_trace_sync(op,classified,active))fsync(fileno(trace_file));}
        atomic_flag_clear_explicit(&trace_lock,memory_order_release);
    }
    if(active)ps4java_profile_add(PS4J_TRACE,ps4java_profile_clock()-start);errno=saved;
}'''
   t=edit(t,original,replacement)
   a='    char line[4096];int count=vsnprintf(line,sizeof(line),format,args);if(count<0)return;';t=edit(t,a,'    if(ps4java_mc_invoked()&&level>1)return;\n'+a)
   a='fflush(driver_file);fsync(fileno(driver_file));}';assert t.count(a)==1;t=t.replace(a,'fflush(driver_file);if(!ps4java_mc_invoked())fsync(fileno(driver_file));}')
   assert t.count('ps4java_mc_json(out);ps4java_session_json(out);')==3;t=t.replace('ps4java_mc_json(out);ps4java_session_json(out);','ps4java_mc_json(out);ps4java_session_json(out);ps4java_permission_json(out);ps4java_profile_json(out);')
   t=edit(t,'if(!worker_code){worker_code=ps4java_gpu_fault_restore();','if(!worker_code)ps4java_permission_probe();\n        if(!worker_code){worker_code=ps4java_gpu_fault_restore();')
   t=t.replace('setenv("MESA_LOG_LEVEL","debug",1)','setenv("MESA_LOG_LEVEL","warn",1)').replace('setenv("ORBIS_DRM_TRACE","1",1)','setenv("ORBIS_DRM_TRACE","0",1)')
  elif name=='zero_bootstrap_gpu.cpp':
   t=edit(t,'{const_cast<char*>("-Dps4java.launch.mode=interactive"),nullptr},','{const_cast<char*>("-Dps4java.launch.mode=interactive"),nullptr},\n        {const_cast<char*>("-Djava.awt.headless=true"),nullptr},\n        {const_cast<char*>("-Dps4java.imageio.unavailable=true"),nullptr},')
   assert 'class+load=info' in t;t=t.replace('class+load=info','class+load=warning')
  src=out/name;src.write_text(t);bind(src);obj=out/(src.stem+'.o');c=template(name);c=[str(out) if x==str(oldout) else x for x in c];c[1:1]=['-I',str(HERE)];c[c.index('-c')+1]=str(src);previous_object=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-'+src.stem);objects[name]=bind(obj);replacements[previous_object]=str(obj);patches.append(dict(previous=bind(p),current=bind(src)))
 # Recompile the unchanged JNI adapter solely for its new bridge-JAR preflight.
 c=template('session.cpp');c=[str(out) if x==str(oldout) else x for x in c];obj=out/'minecraft_session.o';previous=c[c.index('-o')+1];c[c.index('-o')+1]=str(obj);run(c,'compile-same-game-adapter-new-preflight');replacements[previous]=str(obj);mcobj=bind(obj)
 # Preserve162 policy; replace its frame wrapper and telemetry, append4 helpers.
 telemetry=out/'telemetry.c';t=(ROOT/'native/minecraft-interactive-v1/telemetry.c').read_text();t='#include "profiler.h"\n'+t
 assert t.count('%s}\\n"')==1;t=t.replace('%s}\\n"','%s"')
 t=edit(t,' fflush(file);++records;',' ps4java_profile_json(file);fputs("}\\n",file);\n fflush(file);++records;');telemetry.write_text(t);bind(telemetry)
 added=[]
 for name in ('frame_hooks.c','telemetry.c','cursor.c','profiler.c','logging_policy.c','permission_probe.c'):
  source=telemetry if name=='telemetry.c' else HERE/name;bind(source);c=template('main.c');c=[str(out) if x==str(oldout) else x for x in c];c[1:1]=['-I',str(HERE),'-I',str(ROOT/'native/minecraft-interactive-v1'),'-I',str(ROOT/'.deps/glfw-3.4/include'),'-I',str(MESA)];c[c.index('-c')+1]=str(source);obj=out/(source.stem+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+source.stem);row=bind(obj)
  if name in ('frame_hooks.c','telemetry.c'):
   oldobj=next(r for r in old['sessionObjects'] if Path(r['path']).name==obj.name);replacements[oldobj['path']]=str(obj)
  else:added.append(row)
 link=list(next(r['command'] for r in old['commands'] if '-pie' in r['command']));elf=out/'minecraft-world.elf';replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(vm['hotspotArchive']['path']):link.index(vm['hotspotArchive']['path'])]=[r['path'] for r in added]+['--wrap=glfwGetProcAddress','--wrap=fsync']
 for part in link:
  if Path(part).is_file():bind(part)
 run(link,'strict-world-cursor-profile-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual.update(strictLink=bind(elf),runtimeImage=image['runtimeImage'],runtimeImageBuild=bind(ROOT/'artifacts/java-minecraft-world-image-v3.json'),worldVmBuild=bind(ROOT/'artifacts/hotspot-world-o3-v2.json'))
 for key in ('hotspotArchive','activeJvmArchive'):
  if key in actual:actual[key]=vm['hotspotArchive']
 actualpath=out/'actual-game-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
 payloads=dict(old['minecraftLaunchPayloads']);payloads['runtime/ps4-real-minecraft-launch.jar']=newjar;preflight=[dict(row,local=newjar) if row['path']=='/app0/runtime/ps4-real-minecraft-launch.jar' else row for row in old['minecraftPreflightFiles']]
 result={k:v for k,v in old.items() if k not in ('inputs','commands')}
 result.update(appVersion='1.63',probe='native-java-gpu-window-v163',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']]+added,actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),runtimeImage=image['runtimeImage'],runtimeImageBuild=bind(ROOT/'artifacts/java-minecraft-world-image-v3.json'),imageGateBytes=image['runtimeImage']['bytes'],heapVmBuild=bind(ROOT/'artifacts/hotspot-world-o3-v2.json'),activeJvmArchive=vm['hotspotArchive'],all510VmMembersUnchangedFrom156=False,classLoadLogPath=old['classLoadLogPath'].replace('v162','v163').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v162','v163').replace(old['buildId'],build_id).replace('class+load=info','class+load=warning'),minecraftLaunchObject=mcobj,minecraftLaunchPayloads=payloads,minecraftPreflightFiles=preflight,interactiveJavaReference=bind(ROOT/'artifacts/minecraft-world-java-reference-v1.json'),interactivePreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.62.json'),interactiveNewObjects=[old['interactiveNewObjects'][0],bind(out/'frame_hooks.o'),bind(out/'telemetry.o')],worldImageBuild=bind(ROOT/'artifacts/java-minecraft-world-image-v3.json'),worldVmBuild=bind(ROOT/'artifacts/hotspot-world-o3-v2.json'),worldJavaReference=bind(ROOT/'artifacts/minecraft-world-java-reference-v1.json'),worldHostReference=bind(ROOT/'artifacts/minecraft-world-host-v1.json'),worldReloadReference=bind(ROOT/'artifacts/minecraft-world-reload-v2.json'),worldBlockedEvidence=bind(ROOT/'artifacts/minecraft-world-1.62-blocked.json'),cursorReference=bind(ROOT/'artifacts/minecraft-cursor-gl-reference-v2.json'),profilerReference=bind(ROOT/'artifacts/minecraft-game-profiler-reference-v1.json'),permissionReference=bind(ROOT/'artifacts/minecraft-execution-permission-reference-v2.json'),worldAddedObjects=added,worldSourcePatches=patches,cursorVisibleCandidate=True,profileCpuWallCalls=True,threadCpuTimeSupported=False,executionPermissionCandidateOnly=True,generatedCodeExecuted=False,jitEnabled=False,performanceImprovementMeasured=False,vmPreservedMembers=508,vmChangedMembers=2,priorRegistryRowsPreserved=4431,previousRuntimePayloadsPreserved=63,changedRuntimePayloads=2,scope='Interactive official demo: source image/type batch and checked-unavailable optional server-icon codec; real C application pointer; typed native call timing, sampled GC/stack, less logging; O3 on unchanged Zero interpreter source and image-size gate only. All4431 JNI rows and508/510 VM members preserved. World and save/reload host-only. No target world/FPS improvement/JIT execution claimed.',commands=commands,inputs=list(inputs.values()))
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
