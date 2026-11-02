"""Audit the actual163→164 binary delta, without applying old gates to new inputs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-linked-session-1.64.json';assert not target.exists();inputs={}
 def bind(row):
  assert binding(row['path'])==row,row['path'];p=str(Path(row['path']).resolve());assert p not in inputs or inputs[p]==row;inputs[p]=row;return row
 def read(n):p=ROOT/'artifacts'/n;bind(binding(p));return json.loads(p.read_text())
 old=read('gpu-java-window-build-1.63-safe.json');new=read('gpu-java-window-build-1.64.json');vm=read('hotspot-zero-fast-bits-v2.json');baseline=read('hotspot-world-o3-safe-v3.json')
 assert new['appVersion']=='1.64' and new['activeJvmArchive']==vm['hotspotArchive'] and new['runtimeImage']==old['runtimeImage']==baseline['runtimeImage']
 parserfile=ROOT/'native/openjdk/build-zero-runtime.py';bind(binding(parserfile));spec=importlib.util.spec_from_file_location('performance_archive_members',parserfile);parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
 for row in(old['activeJvmArchive'],new['activeJvmArchive'],new['executable'],new['bootstrapSource']):bind(row)
 a=parser.archive_member_hashes(old['activeJvmArchive']['path']);b=parser.archive_member_hashes(new['activeJvmArchive']['path']);changed=sorted(n for n in a if a[n]!=b.get(n));assert set(a)==set(b)and len(a)==510 and b==vm['archiveMemberHashes'] and changed==sorted(vm['changedMembers']) and len(changed)==3
 assert a['share-interpreter-zero-bytecodeInterpreter.o']==b['share-interpreter-zero-bytecodeInterpreter.o'] and a['zero-hotspot-primitives.o']==b['zero-hotspot-primitives.o']
 boot=Path(new['bootstrapSource']['path']).read_text();main=(Path(new['outputDirectory'])/'main.c').read_text()
 for t in ('"-Xmx1024m"','"-XX:MaxRAM=2048m"','"-XX:CompressedClassSpaceSize=16m"','"-XX:MaxMetaspaceSize=128m"','"-Xss8m"','"exit"'):
  assert t in boot,t
 assert '-XX:ActiveProcessorCount=1'not in boot and 'ps4java_performance_processor_count()'in boot and '-Dps4java.launch.mode=world-diagnostic'in boot and '-Dps4java.world.diagnostic.seconds=180'in boot
 assert boot.index('ps4java_zero_fastbits_set_enabled(0)')<boot.index('JNI_CreateJavaVM(&vm')
 assert boot.index('ps4java_gpu_java_tls(env,stage)')<boot.index('ps4java_gpu_java_socket(env,stage)')<boot.index('ps4java_gpu_java_durability(env,stage)')<boot.index('ps4java_gpu_java_world_io(env,stage)')<boot.index('ps4java_performance_benchmarks(env,stage)')<boot.index('ps4java_mc_java(env,stage,')
 assert main.index('worker_code=ps4java_gpu_fault_restore()')<main.index('worker_code=ps4java_jit_execution_run(')<main.index('worker_code=ps4java_gpu_java_probe()')
 assert main.count('ps4java_jit_execution_json(out);')==main.count('ps4java_performance_benchmarks_json(out);')==3
 assert 'deliberate_isolated_world_diagnostic_recovery'in main and 'recovery_exit=124'in main and 'code=recovery_exit?recovery_exit:ETIMEDOUT'in main
 for key in ('driverArchive','eglArchives','eglArchiveSetSha256','runtimeImage','worldIoObject','worldIoTableObject','minecraftLaunchSource','gameDirectBackendObjects','glfwArchive','javaGlfwJar','javaAudioJar','javaStbJar'):
  assert new[key]==old[key],key
 actual=json.loads(Path(bind(new['actualAudioRuntimeBuild'])['path']).read_text());prior=json.loads(Path(bind(old['actualAudioRuntimeBuild'])['path']).read_text());assert actual['tableSource']==prior['tableSource']and actual['tableObject']==prior['tableObject']and actual['staticBindings']==4433
 def getlink(s):return next(c['command']for c in s['commands']if '-pie'in c['command'])
 link=getlink(new);priorlink=getlink(old);removed=[p for p in priorlink if p not in link];added=[p for p in link if p not in priorlink]
 assert '--no-undefined'in link and '--allow-multiple-definition'not in link and '--no-inhibit-exec'not in link
 assert sorted(Path(p).name for p in removed)==sorted(['main.o','zero_bootstrap_gpu.o','fault.o','minecraft_session.o','telemetry.o',Path(old['activeJvmArchive']['path']).name,Path(old['executable']['path']).name])
 assert sorted(Path(p).name for p in added)==sorted(['main.o','zero_bootstrap_gpu.o','fault.o','minecraft_session.o','telemetry.o','benchmarks.o','recovery.o','native_performance.o','proof.o','orbis.o',Path(new['activeJvmArchive']['path']).name,Path(new['executable']['path']).name])
 for part in priorlink:
  if part not in removed:assert link.count(part)==priorlink.count(part),part
 for part in link:
  if Path(part).is_file():bind(binding(part))
 files=new['minecraftPreflightFiles'];assert len(files)==48 and len({r['path']for r in files})==48
 delta=[]
 for before,after in zip(old['minecraftPreflightFiles'],files):
  if before!=after:delta.append((before,after))
  bind(after['local'])
 assert len(delta)==2 and {x[0]['path']for x in delta}=={'/data/ps4java/minecraft-1.20.1/launch.properties','/app0/runtime/ps4-real-minecraft-launch.jar'}
 assert sum(x['path']==new['worldDiagnosticRemoteConfig']for x in files)==1 and '/performance-worlds/pregen-'in new['worldDiagnosticRemoteConfig']
 assert len(new['minecraftLaunchPayloads'])==len(old['minecraftLaunchPayloads'])+3 and new['worldDiagnosticIsolatedProfile']and not new['gameplayDeadlineEnabled']and not new['automaticMenuExit']
 for name,key,value in [('minecraft-world-observer-reference-v2.json','checks',59),('zero-fast-bits-reference-v2.json','checks',33549),('native-performance-reference-v164-v1.json','checks',399),('jit-execution-proof-reference-v2.json','caseCount',8),('jit-arithmetic-java-reference-v1.json','goldenChecks',96),('minecraft-pregen-world-reference-v1.json','checks',18)]:
  r=read(name);assert r[key]==value,(name,key,r[key]);
  for row in r.values():
   if isinstance(row,dict)and {'path','bytes','sha256'}<=set(row):bind(row)
 # Verify actual final routes, never infer inclusion solely from a source filename.
 out=Path('D:/PS4-Java-Builds/minecraft-linked-session-1.64')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe';bind(binding(tool));symbols=['ps4java_jit_execution_run','ps4java_performance_benchmarks','ps4java_world_diagnostic_recovery','ps4java_native_performance_json','ps4java_performance_processor_count','ps4java_zero_fastbits_set_enabled','ps4java_zero_fastbits_get_enabled','__wrap_glfwSwapBuffers','__wrap_glfwPollEvents','__wrap_glfwGetProcAddress','__wrap_fsync','Java_sun_nio_ch_FileDispatcherImpl_pwrite0','Java_sun_nio_ch_FileDispatcherImpl_readv0','ps4java_mc_jvm_exit','ps4java_gpu_java_world_io'];c=[str(tool),'--disassemble-symbols='+','.join(symbols),new['executable']['path']];p=subprocess.run(c,capture_output=True,text=True,timeout=90);assert not p.returncode;log=out/'actual-final-routes.txt';log.write_text(p.stdout+p.stderr)
 for symbol in symbols:assert p.stdout.count('<'+symbol+'>:')==1,symbol
 result=dict(schema=1,status='actual_final_performance_and_isolated_world_delta_verified',session=binding(ROOT/'artifacts/gpu-java-window-build-1.64.json'),sourceExecutable=new['executable'],baseline=binding(ROOT/'artifacts/gpu-java-window-build-1.63-safe.json'),staticBindings=4433,vmMembers=510,vmPreservedMembers=507,vmChangedMembers=changed,registryByteIdentical=True,gpuBackendByteIdentical=True,javaImageByteIdentical=True,preflightRows=48,changedPreflightRows=delta,originalGameContentUnchanged=True,addedProbePayloads=3,existingInteractivePolicyUnchanged=True,isolatedBoundedWorldDiagnostic=True,diagnosticHardExitCode=124,linkRemoved=removed,linkAdded=added,targetDisassembly=bind(binding(log)),command=c,consoleTested=False,nativeGameplayVerified=False,hotspotJitEnabled=False,performanceImprovementMeasured=False,inputs=list(inputs.values()))
 bind(binding(__file__));result['inputs']=list(inputs.values());target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),status=result['status'])),flush=True)
if __name__=='__main__':main()
