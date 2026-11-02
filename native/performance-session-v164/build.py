"""New164 performance derivative. Preserve163 and all completed inputs in place."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';JDK=ROOT/'.deps/jdk-17.0.16+8'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--vm-report',required=True);ap.add_argument('--bits-report',required=True);args=ap.parse_args()
 target=ROOT/'artifacts/gpu-java-window-build-1.64.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/minecraft-performance-session-1.64')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};verified=set();commands=[]
 def bind(p,row=None):
  key=str(Path(p).resolve())
  if key not in verified:
   v=binding(p);assert key not in inputs or inputs[key]==v,key;inputs[key]=v;verified.add(key)
  if row:assert inputs[key]==row,key
  return inputs[key]
 def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.63-safe.json');vm=read(args.vm_report);bits=read(args.bits_report)
 observer=read('minecraft-world-observer-reference-v2.json');proof=read('jit-execution-proof-reference-v2.json');arithmetic=read('jit-arithmetic-java-reference-v1.json')
 cpu=read('native-performance-build-v164-v1.json');pregen=read('minecraft-pregen-world-v3.json');delivery=read('minecraft-pregen-world-delivery-v1.json')
 assert delivery['allFullReadbacksVerified'] and not delivery['originalWorldsTouched']
 for row in old['inputs']:inputs.setdefault(str(Path(row['path']).resolve()),row)
 for row in vm.get('inputs',[]):inputs.setdefault(str(Path(row['path']).resolve()),row)
 # The compact VM delta binds all replacements plus its immutable ancestor;
 # include every explicit replacement/header/compiler receipt in this closure.
 for row in (vm['hotspotArchive'],vm['ancestorBuild'],vm['header'],vm['exactLeafReference'],vm['test']):bind(row['path'],row)
 for unit in vm['units']:
  for field in ('source','object'):bind(unit[field]['path'],unit[field])
 for command in vm['commands']:bind(command['log']['path'],command['log'])
 for evidence in (observer,proof,arithmetic,cpu,pregen,delivery):
  for row in evidence.values():
   if isinstance(row,dict)and {'path','bytes','sha256'}<=set(row):bind(row['path'],row)
  for row in evidence.get('inputs',[]):bind(row['path'],row)
 for p in HERE.rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts:bind(p)
 previous=Path(old['outputDirectory']);build_id=str(uuid.uuid4());env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
 def run(c,n,timeout=300):
  c=list(map(str,c));bind(c[0]);execution=c
  if '-pie' in c:
   rsp=out/(n+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n');assert shlex.split(rsp.read_text())==parts;bind(rsp);execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=timeout);log=out/(n+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log)
  for line in r.stderr.splitlines():
   m=re.fullmatch(r'\.+ (.+)',line)
   if m and Path(m[1]).is_file():bind(m[1])
  print(n+' passed',flush=True)
 def java_jar(name,sources,classpath=None,management=False):
  classes=out/(name+'-classes');c=[JDK/'bin/javac.exe','--system','none','--module-path',Path(read('java-minecraft-world-image-v3.json')['outputDirectory'])/'jmods','-XDstringConcat=inline']
  if management:c+=['--add-modules','java.management']
  if classpath:c+=['-cp',classpath]
  for source in sources:bind(source)
  c+=['-d',classes,*sources];run(c,'compile-'+name);jar=out/(name+'.jar');run([JDK/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-'+name);return bind(jar)
 bridge=java_jar('ps4-real-minecraft-launch',[observer['bridgeSource']['path'],observer['source']['path'],observer['policySource']['path']],management=True)
 capture=java_jar('ps4-performance-capture',[HERE/'PerformanceBenchmarkCapture.java'],arithmetic['probeJar']['path'])
 bitsjar=bits['probeJar'];bind(bitsjar['path'],bitsjar)
 payloads={'runtime/ps4-jit-arithmetic-probe.jar':arithmetic['probeJar'],'runtime/ps4-performance-capture.jar':capture,'runtime/ps4-float-bits-probe.jar':bitsjar}
 for row in payloads.values():bind(row['path'],row)
 oldjar=old['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar'];oldconfig=next(r for r in old['minecraftPreflightFiles'] if r['path'].endswith('/launch.properties'))
 remoteconfig=delivery['remoteConfig'];config=pregen['launchConfig'];bind(config['path'],config)
 for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h','minecraft_inputs.h','identity.h'):
  p=previous/name;bind(p);t=p.read_text().replace(old['buildId'],build_id)
  if name=='minecraft_inputs.h':
   t=edit(t,str(oldjar['bytes'])+'ULL',str(bridge['bytes'])+'ULL');t=edit(t,oldjar['sha256'],bridge['sha256'])
   assert t.count(oldconfig['path'])==2;t=t.replace(oldconfig['path'],remoteconfig)
   t=edit(t,str(oldconfig['local']['bytes'])+'ULL',str(config['bytes'])+'ULL');t=edit(t,oldconfig['local']['sha256'],config['sha256'])
  (out/name).write_text(t);bind(out/name)
 replacements={};objects={};patches=[]
 def template(name,report=old):return list(next(r['command'] for r in report['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name==name))
 def compile(source,name,kind='main.c',command=None):
  bind(source);c=command or template(kind);c=list(c);c[1:1]=['-I',str(out),'-I',str(HERE),'-I',str(ROOT/'native/native-performance-v164')]
  c[c.index('-c')+1]=str(source);obj=out/(name+'.o');c[c.index('-o')+1]=str(obj);run(c,'compile-'+name);return bind(obj)
 for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
  p=previous/name;bind(p);t=p.read_text().replace('1.63','1.64').replace('v163','v164').replace(old['buildId'],build_id)
  if name=='main.c':
   t='#include "performance.h"\n#include "../jit-performance-v1/proof.h"\nextern void ps4java_performance_benchmarks_json(FILE*);\nextern int ps4java_world_diagnostic_recovery(uint64_t);\n'+t
   assert t.count('ps4java_permission_json(out);ps4java_profile_json(out);')==3
   t=t.replace('ps4java_permission_json(out);ps4java_profile_json(out);','ps4java_permission_json(out);ps4java_profile_json(out);ps4java_jit_execution_json(out);ps4java_performance_benchmarks_json(out);ps4java_native_performance_json(out);')
   t=edit(t,'        if(!worker_code)worker_code=ps4java_gpu_java_probe();','        if(!worker_code)worker_code=ps4java_jit_execution_run(ps4java_gpu_java_stage);\n        if(!worker_code)worker_code=ps4java_gpu_java_probe();')
   t=edit(t,'if(created){uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(900000000);','if(created){int recovery_exit=0;uint64_t deadline=sceKernelGetProcessTime()+UINT64_C(900000000);')
   t=edit(t,'            if((!ps4java_mc_invoked()&&now>=deadline)||ps4java_session_startup_timeout(now)){','''            int diagnostic_reason=ps4java_world_diagnostic_recovery(now);
            if(diagnostic_reason){
                char recovery_path[288];snprintf(recovery_path,sizeof(recovery_path),"/data/ps4java/gpu-probe/v164-%llu-diagnostic-recovery.json",native_run);
                FILE* recovery=fopen(recovery_path,"wb");if(recovery){identity(recovery,native_run,0);fprintf(recovery,",\\"status\\":\\"deliberate_isolated_world_diagnostic_recovery\\",\\"exitCode\\":124,\\"reason\\":%d",diagnostic_reason);ps4java_session_json(recovery);ps4java_native_performance_json(recovery);fputs("}\\n",recovery);fflush(recovery);fsync(fileno(recovery));fclose(recovery);}
                recovery_exit=124;ps4java_gpu_trace("world-diagnostic-native-recovery-isolated-profile",diagnostic_reason,124);break;
            }
            if((!ps4java_mc_invoked()&&now>=deadline)||ps4java_session_startup_timeout(now)){''')
   t=edit(t,'}else code=ETIMEDOUT;}','}else code=recovery_exit?recovery_exit:ETIMEDOUT;}')
   t+='\nunsigned long long ps4java_mc_run_id(void){return native_run;}\n'
  elif name=='zero_bootstrap_gpu.cpp':
   t='extern "C" int ps4java_performance_benchmarks(struct JNIEnv_*,void(*)(const char*));\nextern "C" int ps4java_zero_fastbits_set_enabled(int);\n#include "performance.h"\n'+t
   t=edit(t,'    JavaVMOption options[]={','    ps4java_zero_fastbits_set_enabled(0);\n    char processor_option[64];snprintf(processor_option,sizeof(processor_option),"-XX:ActiveProcessorCount=%d",ps4java_performance_processor_count());\n    ps4java_native_performance_enable_thread_detail(1);\n    JavaVMOption options[]={')
   t=edit(t,'{const_cast<char*>("-XX:ActiveProcessorCount=1"),nullptr}','{processor_option,nullptr}')
   t=edit(t,'{const_cast<char*>("-Dps4java.launch.mode=interactive"),nullptr},','{const_cast<char*>("-Dps4java.launch.mode=world-diagnostic"),nullptr},\n        {const_cast<char*>("-Dps4java.world.diagnostic.seconds=180"),nullptr},')
   t=edit(t,':/app0/runtime/ps4-world-storage-probe.jar"',':/app0/runtime/ps4-world-storage-probe.jar'+''.join(':/app0/'+p for p in payloads)+'"')
   anchor='    if(ps4java_gpu_input_configure_orbis())return r->code=EIO;'
   preflight=''.join('    if(check_file("/app0/'+p+'",'+str(row['bytes'])+',"'+row['sha256']+'",&window_bytes,window_sha))return r->code=EIO;\n' for p,row in payloads.items());t=edit(t,anchor,preflight+anchor)
   t=edit(t,'    if(!r->code)r->code=ps4java_gpu_java_world_io(env,stage);','    if(!r->code)r->code=ps4java_gpu_java_world_io(env,stage);\n    if(!r->code)r->code=ps4java_performance_benchmarks(env,stage);')
   t=edit(t,oldconfig['path'],remoteconfig)
  source=out/name;source.write_text(t);row=compile(source,source.stem,kind=name);objects[name]=row
  oldobject=template(name)[template(name).index('-o')+1];replacements[oldobject]=row['path'];patches.append(dict(previous=bind(p),current=bind(source)))
 # Adapter reads the new config/JAR preflights from the new generated header.
 initial=read('gpu-java-window-build-1.63.json');c=template('session.cpp',initial);row=compile(Path(old['minecraftLaunchSource']['path']),'minecraft_session',command=c);replacements[old['minecraftLaunchObject']['path']]=row['path'];mcobj=row
 telemetry_source=next(r['command'][r['command'].index('-c')+1] for r in initial['commands'] if '-c'in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='telemetry.c')
 bind(telemetry_source);t=Path(telemetry_source).read_text();t='#include "performance.h"\n'+t
 t=edit(t,'ps4java_profile_json(file);','ps4java_profile_json(file);ps4java_native_performance_json(file);')
 t=t.replace('\\"mode\\":\\"interactive\\"','\\"mode\\":\\"world-diagnostic\\",\\"isolatedDiagnosticDeadlineEnabled\\":true')
 telemetry=out/'telemetry.c';telemetry.write_text(t);row=compile(telemetry,'telemetry');replacements[next(r['path']for r in old['sessionObjects']if Path(r['path']).name=='telemetry.o')]=row['path']
 added=[compile(HERE/'benchmarks.cpp','benchmarks',kind='zero_bootstrap_gpu.cpp'),compile(HERE/'recovery.c','recovery'),cpu['object'],*proof['targetObjects'].values()]
 link=list(next(r['command']for r in old['commands']if '-pie'in r['command']));elf=out/'minecraft-performance.elf';replacements[old['executable']['path']]=str(elf);replacements[old['activeJvmArchive']['path']]=vm['hotspotArchive']['path']
 for a,b in replacements.items():assert link.count(a)==1,a;link[link.index(a)]=b
 link[link.index(vm['hotspotArchive']['path']):link.index(vm['hotspotArchive']['path'])]=[r['path']for r in added]
 for s in link:
  if Path(s).is_file():bind(s)
 run(link,'strict-performance-world-link');bind(elf)
 actual=json.loads(Path(old['actualAudioRuntimeBuild']['path']).read_text());actual.update(strictLink=bind(elf),hotspotArchive=vm['hotspotArchive'],worldVmBuild=bind(ROOT/'artifacts'/args.vm_report))
 if 'activeJvmArchive'in actual:actual['activeJvmArchive']=vm['hotspotArchive']
 actualfile=out/'actual-game-runtime.json';actualfile.write_text(json.dumps(actual,indent=2)+'\n');bind(actualfile)
 launchpayloads=dict(old['minecraftLaunchPayloads']);launchpayloads['runtime/ps4-real-minecraft-launch.jar']=bridge;launchpayloads.update(payloads)
 preflights=[dict(r,path=remoteconfig,local=config)if r['path']==oldconfig['path']else dict(r,local=bridge)if r['path']=='/app0/runtime/ps4-real-minecraft-launch.jar'else r for r in old['minecraftPreflightFiles']]
 result={k:v for k,v in old.items()if k not in ('inputs','commands')};result.update(appVersion='1.64',probe='native-java-gpu-window-v164',buildId=build_id,outputDirectory=str(out),executable=bind(elf),identityHeader=bind(out/'identity.h'),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(r['path'],r['path']))for r in old['sessionObjects']]+added,actualAudioRuntimeBuild=bind(actualfile),actualGlfwRuntimeBuild=bind(actualfile),activeJvmArchive=vm['hotspotArchive'],heapVmBuild=bind(ROOT/'artifacts'/args.vm_report),worldVmBuild=bind(ROOT/'artifacts'/args.vm_report),classLoadLogPath=old['classLoadLogPath'].replace('v163','v164').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v163','v164').replace(old['buildId'],build_id),minecraftLaunchObject=mcobj,minecraftLaunchPayloads=launchpayloads,minecraftPreflightFiles=preflights,interactiveMode='world-diagnostic',automaticMenuExit=False,gameplayDeadlineEnabled=False,worldDiagnosticLoadingSeconds=180,worldDiagnosticLoadedSampleSeconds=20,worldDiagnosticNativeTitleLimitSeconds=360,worldDiagnosticNativeWorldLimitSeconds=90,worldDiagnosticIsolatedProfile=True,worldDiagnosticRemoteConfig=remoteconfig,worldDiagnosticGameDir=delivery['remoteGameDir'],worldDiagnosticPregenDelivery=bind(ROOT/'artifacts/minecraft-pregen-world-delivery-v1.json'),worldDiagnosticObserverReference=bind(ROOT/'artifacts/minecraft-world-observer-reference-v2.json'),worldDiagnosticProcessorCap=3,worldDiagnosticNativeCpuBuild=bind(ROOT/'artifacts/native-performance-build-v164-v1.json'),worldDiagnosticJitProof=bind(ROOT/'artifacts/jit-execution-proof-reference-v2.json'),worldDiagnosticBitsReference=bind(ROOT/'artifacts'/args.bits_report),worldDiagnosticArithmeticReference=bind(ROOT/'artifacts/jit-arithmetic-java-reference-v1.json'),worldDiagnosticSourcePatches=patches,worldDiagnosticNewObjects=added,worldDiagnosticPayloads=payloads,worldDiagnosticBridge=bridge,generatedCodeExecuted=False,jitEnabled=False,performanceImprovementMeasured=False,scope='Bounded isolated saved-demo performance experiment. Original signed client/game arguments, native GPU/input/audio/filesystem/network fixes,4433JNI rows and existing runtime payloads retained; source Zero bitcast leaves with correctness/sameVMbaseline, guardedprocessor cap3, realCPU/IO/thread samples,232-byte nativeRXexecution precursor. Not HotSpotJIT or verified consoleworld/gameplay/speedup. Interactivepolicy remainsuntimed, thisexplicitworlddiagnostic requestsnormalstop and hasdurableisolatedhardrecovery.',commands=commands,inputs=list(inputs.values()))
 for key in verified:assert binding(key)==inputs[key],key
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),buildId=build_id)),flush=True)
if __name__=='__main__':main()
