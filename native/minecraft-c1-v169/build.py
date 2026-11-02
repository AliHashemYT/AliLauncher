"""Integrate the tested x86/C1 VM into the preserved real Minecraft runtime.

All outputs are additive. The original Zero VM, signed game, assets, saves and
completed sources remain untouched. Console measurements are still required.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, re, shlex, shutil, subprocess, uuid
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'; JDK=ROOT/'.deps/jdk-17.0.16+8'

def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):
 assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)

def main():
 target=ROOT/'artifacts/minecraft-c1-build-1.69-v1.json';assert not target.exists()
 inputs={};commands=[]
 def checked(row):
  actual=bind(row['path']);assert actual==row,row['path'];inputs[actual['path']]=actual;return Path(row['path'])
 def read(name):
  p=ROOT/'artifacts'/name;inputs[str(p.resolve())]=bind(p);return json.loads(p.read_text(encoding='utf-8'))
 old=read('gpu-java-window-build-1.64.json');tested=read('c1-standalone-build-1.68-v1.json')
 c1=read('hotspot-c1-orbis-fpe-v9.json');core=read('hotspot-c1-orbis-core-v5.json');validation=read('hotspot-c1-validation-v8.json')
 success=read('c1-console-1.68-success-v1.json');assert success['expandedSuiteVerified'] is True
 observer=read('minecraft-world-observer-reference-v2.json')
 out=Path('D:/PS4-Java-Builds/minecraft-c1-1.69')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 build=str(uuid.uuid4());previous=Path(old['outputDirectory'])
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(c,label,timeout=300):
  c=list(map(str,c));execution=c
  if '-pie' in c:
   parts=[s.replace('\\','/') for s in c[1:]];rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([s])for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text())==parts;execution=[c[0],'@'+str(rsp)]
  p=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout,env=env)
  log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,executionCommand=execution,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 def template(name,report=old):
  return list(next(r['command']for r in report['commands'] if '-c'in r['command']and Path(r['command'][r['command'].index('-c')+1]).name==name))
 def compile(source,name,command):
  inputs[str(Path(source).resolve())]=bind(source);c=list(command);c[1:1]=['-I',str(out),'-I',str(ROOT/'native/native-performance-v164')]
  c[c.index('-c')+1]=str(source);obj=out/(name+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+name);return bind(obj)

 # Restore exactly the previously working 1GiB game heap policy, compiled
 # against C1 layouts. Only this member changes from the verified 1.68 VM.
 unit=next(u for u in core['units']if u['member']=='zero-hotspot-primitives.o')
 primitive=out/'c1-game-primitives.cpp';primitive.write_bytes(checked(unit['source']).read_bytes())
 text=primitive.read_text();assert 'const uint64_t probe_heap_bytes = 1024ULL * 1024ULL * 1024ULL;'in text and 'ps4java_game_heap_audit(probe_heap_bytes)'in text
 primitive_object=compile(primitive,'zero-hotspot-primitives',unit['command'])
 archive=out/'libhotspot-orbis-c1-game1g.a';shutil.copyfile(checked(c1['archive']),archive)
 def members(p):return subprocess.check_output([str(LLVM/'llvm-ar.exe'),'t',str(p)],text=True).splitlines()
 before=members(archive);assert len(before)==571 and before.count('zero-hotspot-primitives.o')==1
 # Compare every other member's bytes, including both native FPE corrections.
 hashes_before={m:hashlib.sha256(subprocess.check_output([str(LLVM/'llvm-ar.exe'),'p',str(archive),m])).hexdigest()for m in before}
 run([LLVM/'llvm-ar.exe','r',archive,primitive_object['path']],'replace-game-heap-policy')
 assert members(archive)==before
 changed=[]
 for m in before:
  if hashlib.sha256(subprocess.check_output([str(LLVM/'llvm-ar.exe'),'p',str(archive),m])).hexdigest()!=hashes_before[m]:changed.append(m)
 assert changed==['zero-hotspot-primitives.o'],changed

 # The observer is separate from signed Minecraft code. Its ten-second
 # samples inspect the actual loaded game class without modifying the game.
 java=[]
 for key in ('bridgeSource','source','policySource'):
  p=checked(observer[key]);dest=out/p.name;t=p.read_text(encoding='utf-8')
  if key=='source':t=edit(t,'            threadSamples(now);out.flush();','            try { out.println("REAL_MINECRAFT_C1 "+C1GameTelemetry.sample(client.getClass())); }\n            catch(Throwable failure){out.println("REAL_MINECRAFT_C1_ERROR "+failure.getClass().getName());}\n            threadSamples(now);out.flush();')
  dest.write_text(t,encoding='utf-8');java.append(dest)
 java.append(HERE/'C1GameTelemetry.java')
 image=read('java-minecraft-world-image-v3.json');classes=out/'bridge-classes';jar=out/'ps4-real-minecraft-launch.jar'
 run([JDK/'bin/javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','-XDstringConcat=inline','-d',classes,*java],'compile-game-observer')
 run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-game-observer')
 bridge=bind(jar);oldjar=old['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','identity.h','minecraft_inputs.h'):
  p=previous/name;inputs[str(p)]=bind(p);t=p.read_text(encoding='utf-8').replace(old['buildId'],build)
  if name=='minecraft_inputs.h':t=edit(t,str(oldjar['bytes'])+'ULL',str(bridge['bytes'])+'ULL');t=edit(t,oldjar['sha256'],bridge['sha256'])
  (out/name).write_text(t,encoding='utf-8')

 objects={};replacements={}
 for name in ('main.c','fault.c','zero_bootstrap_gpu.cpp'):
  p=previous/name;inputs[str(p)]=bind(p);t=p.read_text(encoding='utf-8').replace('v164','v169').replace('1.64','1.69').replace(old['buildId'],build)
  if name=='main.c':
   t=t.replace('extern void ps4java_performance_benchmarks_json(FILE*);','extern void ps4java_c1_game_json(FILE*);\nextern int ps4java_c1_codecache_preflight(void);')
   t=t.replace('extern int ps4java_world_diagnostic_recovery(uint64_t);\n','').replace('ps4java_performance_benchmarks_json(out);','ps4java_c1_game_json(out);')
   t=edit(t,'        if(!worker_code)worker_code=ps4java_gpu_java_probe();','        if(!worker_code)worker_code=ps4java_c1_codecache_preflight();\n        if(!worker_code)worker_code=ps4java_gpu_java_probe();')
   start=t.index('            int diagnostic_reason=ps4java_world_diagnostic_recovery(now);');end=t.index('            if((!ps4java_mc_invoked()',start);t=t[:start]+t[end:]
   t=t.replace('int recovery_exit=0;uint64_t deadline=','uint64_t deadline=').replace('code=recovery_exit?recovery_exit:ETIMEDOUT;','code=ETIMEDOUT;')
   # The outer deadline is only a pre-game prerequisite guard. The existing
   # progress-aware startup watchdog disarms after the actual render loop.
   assert 'world_diagnostic_recovery'not in t and 'recovery_exit'not in t
  elif name=='zero_bootstrap_gpu.cpp':
   t=edit(t,'extern "C" int ps4java_performance_benchmarks(struct JNIEnv_*,void(*)(const char*));','extern "C" int ps4java_c1_game_preflight(struct JNIEnv_*,void(*)(const char*));')
   t=t.replace('extern "C" int ps4java_zero_fastbits_set_enabled(int);\n','').replace('    ps4java_zero_fastbits_set_enabled(0);\n','')
   t='#include <stdio.h>\n#include <stdarg.h>\nextern "C" int ps4java_c1_vfprintf(FILE*,const char*,va_list);\nextern "C" int ps4java_c1_output_open(const char*);\nextern "C" int ps4java_c1_output_close(void);\n'+t
   t=edit(t,'{const_cast<char*>("-Dps4java.launch.mode=world-diagnostic"),nullptr},\n        {const_cast<char*>("-Dps4java.world.diagnostic.seconds=180"),nullptr},','{const_cast<char*>("-Dps4java.launch.mode=interactive"),nullptr},')
   additions=[('vfprintf','reinterpret_cast<void*>(&ps4java_c1_vfprintf)'),('-Xbatch','nullptr'),('-XX:CompileThreshold=1000','nullptr'),('-XX:CompileCommand=exclude,org/ps4java/perf/C1Validation.interpreted*','nullptr'),('-XX:ReservedCodeCacheSize=64m','nullptr'),('-XX:InitialCodeCacheSize=4m','nullptr'),('-XX:-SegmentedCodeCache','nullptr'),('-XX:UseAVX=0','nullptr'),('-XX:-UseFMA','nullptr')]
   t=edit(t,'    JavaVMOption options[]={','    JavaVMOption options[]={\n'+''.join('        {const_cast<char*>("'+option+'"),'+extra+'},\n'for option,extra in additions))
   assert 'compileonly'not in t
   # Obsolete Zero A/B jars remain preserved in the source package, but are
   # neither executed nor claimed as a C1 check.
   for oldpayload in old['worldDiagnosticPayloads']:t=t.replace(':/app0/'+oldpayload,'')
   t=edit(t,':/app0/runtime/ps4-world-storage-probe.jar"',':/app0/runtime/ps4-world-storage-probe.jar:/app0/runtime/ps4-c1-validation.jar"')
   start=t.index('    if(check_file("/app0/runtime/ps4-jit-arithmetic-probe.jar"');end=t.index('    if(ps4java_gpu_input_configure_orbis())',start)
   t=t[:start]+'    if(check_file("/app0/runtime/ps4-c1-validation.jar",'+str(validation['probeJar']['bytes'])+',"'+validation['probeJar']['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n'+t[end:]
   # Run the exact seven-phase suite while the game VM is still fresh, before
   # large pre-game allocations alter its adaptive young-generation sizing.
   anchor='    if(r->create_code!=JNI_OK||!vm||!env)return r->code=r->create_code?r->create_code:EPROTO;'
   t=edit(t,anchor,anchor+'\n    r->code=ps4java_c1_game_preflight(env,stage);\n    if(r->code){r->destroy_attempted=1;r->destroy_code=vm->DestroyJavaVM();r->destroy_returned=1;return r->code;}')
   t=t.replace('    if(!r->code)r->code=ps4java_performance_benchmarks(env,stage);\n','')
   t=t.replace('mark("Zero ','mark("C1 ').replace('"Zero runtime gate','"C1 runtime gate').replace('"Zero VM phase','"C1 VM phase')
   anchor='r->attempted=1;mark("C1 JNI_CreateJavaVM begin");'
   t=edit(t,anchor,'char vm_output_path[288];snprintf(vm_output_path,sizeof(vm_output_path),"/data/ps4java/gpu-probe/v169-%llu-vm-output.log",ps4java_gpu_nio_run_id());\n    r->code=ps4java_c1_output_open(vm_output_path);if(r->code)return r->code;\n    '+anchor)
   t=edit(t,'    if(!r->code&&r->destroy_code!=JNI_OK)r->code=r->destroy_code;','    int output_code=ps4java_c1_output_close();if(!r->code&&output_code)r->code=output_code;\n    if(!r->code&&r->destroy_code!=JNI_OK)r->code=r->destroy_code;')
  dest=out/name;dest.write_text(t,encoding='utf-8');row=compile(dest,dest.stem,template(name));objects[name]=row
  cmd=template(name);replacements[cmd[cmd.index('-o')+1]]=row['path']

 # Adapter must consume the new bridge hash from the new header.
 init=read('gpu-java-window-build-1.63.json')
 row=compile(checked(old['minecraftLaunchSource']),'minecraft_session',template('session.cpp',init));replacements[old['minecraftLaunchObject']['path']]=row['path'];objects['minecraft_session']=row
 telemetry=out/'telemetry.c';text=(previous/'telemetry.c').read_text().replace('v164','v169').replace('1.64','1.69').replace(old['buildId'],build)
 text=text.replace('\\"mode\\":\\"world-diagnostic\\",\\"isolatedDiagnosticDeadlineEnabled\\":true','\\"mode\\":\\"interactive\\",\\"isolatedDiagnosticDeadlineEnabled\\":false')
 telemetry.write_text(text,encoding='utf-8');row=compile(telemetry,'telemetry',template('main.c'));replacements[next(r['path']for r in old['sessionObjects']if Path(r['path']).name=='telemetry.o')]=row['path'];objects['telemetry']=row
 c1out=Path(tested['outputDirectory']);codecache=out/'codecache.cpp';text=(c1out/'codecache.cpp').read_text().replace('v168','v169').replace('1.68','1.69').replace('16*1024*1024','64*1024*1024');assert '64*1024*1024'in text
 codecache.write_text(text,encoding='utf-8');objects['codecache']=compile(codecache,'codecache',template('codecache.cpp',tested))
 statuscmd=next(c['command']for c in validation['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name=='status.cpp')
 objects['game_status']=compile(HERE/'game_status.cpp','game_status',statuscmd)
 hook=read('c1-standalone-build-1.66-v1.json')['objects']['vm_output.cpp']
 assert next(c['command']for c in tested['commands']if '-pie'in c['command']).count(hook['path'])==1
 added=[objects['codecache'],objects['game_status'],*validation['targetObjects'],hook]
 for row in added:checked(row)
 link=list(next(c['command']for c in old['commands']if '-pie'in c['command']));removed=[]
 for row in old['worldDiagnosticNewObjects']:
  if Path(row['path']).name in ('benchmarks.o','recovery.o'):
   assert link.count(row['path'])==1;link.remove(row['path']);removed.append(row)
 elf=out/'minecraft-c1.elf';replacements[old['activeJvmArchive']['path']]=str(archive);replacements[old['executable']['path']]=str(elf)
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(str(archive)):link.index(str(archive))]=[r['path']for r in added]
 for p in link:
  if Path(p).is_file():inputs[str(Path(p).resolve())]=bind(p)
 run(link,'strict-minecraft-c1-link',600)
 launch=dict(old['minecraftLaunchPayloads']);launch['runtime/ps4-real-minecraft-launch.jar']=bridge;launch['runtime/ps4-c1-validation.jar']=validation['probeJar']
 result=dict(schema=1,status='actual_minecraft_c1_integration_strictly_linked_console_pending',appVersion='1.69',buildId=build,outputDirectory=str(out),executable=bind(elf),objects=objects,activeJvmArchive=bind(archive),primitivesSource=bind(primitive),primitivesBaseline=unit['source'],changedArchiveMembers=changed,archiveMemberCount=len(before),baseline=bind(ROOT/'artifacts/gpu-java-window-build-1.64.json'),testedC1Archive=c1['archive'],testedC1Outcome=bind(ROOT/'artifacts/c1-console-1.68-success-v1.json'),probeJar=validation['probeJar'],minecraftLaunchPayloads=launch,observerJar=bridge,javaSources=[bind(p)for p in java],addedObjects=added,removedObjects=removed,sources=[bind(p)for p in out.iterdir()if p.suffix in('.c','.cpp','.h')]+[bind(HERE/'game_status.cpp'),bind(__file__)],inputs=list(inputs.values()),commands=commands,interactiveMode='interactive',javaHeapMiB=1024,codeCacheMiB=64,compilerThreshold=1000,compileOnlyFilter=False,backgroundCompilation=False,processorCapUnchanged=3,systemDnsChanged=False,httpsValidationBypassed=False,automaticMenuExit=False,gameplayDeadlineEnabled=False,originalSignedGameChanged=False,originalSavesOverwritten=False,consoleTested=False,minecraftJitExecutionVerified=False,minecraftPerformanceImprovementMeasured=False,scope='Real official demo Minecraft1.20.1 with C1, original native GPU/input/audio/network/storage and game profile; exact expanded suite gates startup in this VM; ten-second actual-game-method/codecache and existing CPU/frame/heap/world telemetry. Interactive until manual Quit. All previous Zero artifacts retained.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),elf=str(elf),buildId=build)),flush=True)
if __name__=='__main__':main()
