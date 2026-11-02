"""Host regressions and strict actual candidate inspection; no console claims."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,shutil,subprocess,xml.etree.ElementTree as ET
from build import ROOT,HERE,LLVM,JDK,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.72-v1.json';assert not target.exists()
 b=json.loads((ROOT/'artifacts/minecraft-c1-build-1.72-v3.json').read_text());generated=Path(b['outputDirectory']);out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.72')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
 def run(cmd,label,timeout=180):
  cmd=list(map(str,cmd));p=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=cmd,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
 # Exact original seven-phase semantics with the new conservative stack and
 # larger host heap. Native target enumeration/inspection is never substituted.
 validation=json.loads((ROOT/'artifacts/hotspot-c1-validation-v8.json').read_text());xml=out/'suite-c1.xml'
 text=run([JDK/'java.exe','-Xms128m','-Xmx1536m','-Xss2m','-XX:+UseSerialGC','-XX:ActiveProcessorCount=4','-XX:CICompilerCount=1','-XX:TieredStopAtLevel=1','-Xbatch','-XX:CompileThreshold=1000','-XX:CompileCommand=exclude,org/ps4java/perf/C1Validation.interpreted*','-XX:+UnlockDiagnosticVMOptions','-XX:+LogCompilation','-XX:LogFile='+str(xml),'-Dps4java.c1.hostReference=true','-cp',validation['probeJar']['path'],'org.ps4java.perf.C1Validation'],'expanded-C1-stack2m-heap1536m')
 suite=json.loads(next(l.split(' ',1)[1]for l in text.splitlines()if l.startswith('C1_EXPANDED_HOST ')));assert suite['stages']==7 and suite['checksum']==531600759969
 methods=[x.attrib for x in ET.parse(xml).iter('nmethod')]
 for m in validation['methods']:
  rows=[r for r in methods if r.get('method')=='org.ps4java.perf.C1Validation '+m['name']+' '+m['descriptor']]
  if m['id']==15:assert not rows
  else:assert rows and all(r.get('compiler')=='c1'for r in rows),m['name']
 # The same actual worker/GC suite under background compilation for semantic
 # stress, without claiming its host inspection substitutes for target results.
 run([JDK/'java.exe','-Xms128m','-Xmx1536m','-Xss2m','-XX:+UseSerialGC','-XX:ActiveProcessorCount=4','-XX:CICompilerCount=1','-XX:TieredStopAtLevel=1','-XX:CompileThreshold=1000','-XX:CompileCommand=exclude,org/ps4java/perf/C1Validation.interpreted*','-Dps4java.c1.hostReference=true','-cp',validation['probeJar']['path'],'org.ps4java.perf.C1Validation'],'expanded-C1-background-compilation')
 # New direct heap implementation: real host pages and retained failure cases.
 reference=(ROOT/'native/minecraft-memory-reuse-v1/reference.cpp').read_text().replace('1280ULL*1024*1024+page','2052ULL*1024*1024+page')
 ref=out/'heap-reference.cpp';ref.write_text(reference);exe=out/'heap-reference.exe'
 run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',ROOT/'native/minecraft-memory-reuse-v1',generated/'direct_heap.cpp',ref,'-o',exe],'compile-direct-heap-reference')
 cases=[]
 for name in ['happy','allocate-failure','map-failure','protect-failure','bad-offset','overflow-offset','misaligned-map','overlap','map-and-free-failure','protect-and-unmap-failure','unmap-failure','free-failure','reset-failure']:
  t=run([exe,name],'direct-heap-'+name);cases.append(dict(name=name,checks=int(re.search(r'checks=(\d+)',t)[1])))
 # Full 1.5GiB and 2GiB host mapped-page write/read/reset and partial release.
 for mib in [1536,2048]:
  ref=out/('heap-'+str(mib)+'.cpp');t=reference.replace('const size_t bytes=1024ULL*1024*1024+page;','const size_t bytes='+str(mib)+'ULL*1024*1024+page;');ref.write_text(t);exe=out/('heap-'+str(mib)+'.exe')
  run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',ROOT/'native/minecraft-memory-reuse-v1',generated/'direct_heap.cpp',ref,'-o',exe],'compile-heap-'+str(mib));run([exe,'happy'],'actual-host-pages-'+str(mib),300)
 # Native wrapper success/failure/raw-SCE-code/errno behavior.
 obj=out/'thread_budget.o';run([LLVM/'clang.exe','-O2','-c',HERE/'thread_budget.c','-o',obj],'compile-thread-wrapper-host')
 exe=out/'resources.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-include','initializer_list',HERE/'resource_reference.cpp',obj,'-lwinpthread','-o',exe],'compile-thread-raw-code-reference');text=run([exe],'thread-raw-code-and-errno-reference');assert 'checks=35'in text
 # Strict release/developer/CPU/heap/resolution admission settings.
 configExe=out/'config-reference.exe';run([LLVM/'clang.exe','-std=c11','-DPS4JAVA_RUNTIME_REFERENCE=1','-O2','-static',HERE/'runtime_v2.c',HERE/'runtime_reference.c','-o',configExe],'compile-runtime-config-reference')
 configCases=[('',False),('mode=gameplay\nheapMiB=1536\nprocessors=4\nwidth=1280\nheight=720\n',False),('mode=developer\nheapMiB=2048\nprocessors=6\nwidth=960\nheight=540\n',False),('heapMiB=4096\n',True),('heapMiB=3072\n',True),('processors=8\n',True),('mode=gameplay\nmode=developer\n',True),('height=540\n',True),('heapMiB=1536garbage\n',True),('mode=unknown\n',True)]
 for i,(content,bad)in enumerate(configCases):
  directory=out/('config-'+str(i));directory.mkdir();(directory/'runtime.ini').write_text(content)
  proc=subprocess.run([str(configExe),str(int(bad))],cwd=directory,env=env,capture_output=True,text=True,timeout=15);log=directory/'result.log';log.write_text(proc.stdout+proc.stderr);assert not proc.returncode,str(log);commands.append(dict(command=[str(configExe),str(int(bad))],cwd=str(directory),exitCode=proc.returncode,log=bind(log)))
 # Reproduce destroyed ALC state, invoke the actual new bridge's lifetime fix,
 # then execute unchanged LWJGL generic JNI into the real OpenAL Soft mixer.
 audio=json.loads((ROOT/'artifacts/openal-lwjgl-java-reference.json').read_text());audioDir=Path(audio['outputDirectory'])
 for name in ['lwjgl.dll','lwjgl_openal.dll']:shutil.copyfile(audioDir/name,out/name)
 built=json.loads((ROOT/'artifacts/openal-lwjgl-java-build.json').read_text());cp=os.pathsep.join([str(generated/'ps4-real-minecraft-launch.jar'),built['coreJar']['path'],built['jar']['path'],str(out/'audio-classes')])
 run([JDK/'javac.exe','--release','17','-cp',cp,'-d',out/'audio-classes',HERE/'AudioLifecycleReference.java'],'compile-real-OpenAL-lifetime-reference')
 env['ALSOFT_DRIVERS']='orbis';env['ALSOFT_LOGLEVEL']='0'
 text=run([JDK/'java.exe','-Xmx128m','-Xcheck:jni','-Dos.name=Orbis','-Dos.arch=amd64','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.openal.explicitInit=true','-Djava.library.path='+str(out),'-cp',cp,'OpenALReferenceDriver'],'actual-bridge-OpenAL-provider-lifetime-and-mixer')
 assert 'AUDIO_LIFETIME_REAL_MIXER_HOST_PASS'in text
 audioDriver=json.loads(next(l[7:]for l in text.splitlines()if l.startswith('DRIVER ')));assert audioDriver['writes']>0 and audioDriver['energy']>0 and audioDriver['opens']==audioDriver['closes']==1 and not audioDriver['portRetained']
 # Actual emitted CRT parameter offset, not only a variable with no loader link.
 obj=Path(b['crtObject']['path']);rel=run([LLVM/'llvm-objdump.exe','-r',obj],'CRT-parameter-relocations');assert re.search(r'0000000000000058\s+R_X86_64_64\s+\.rodata',rel),rel
 asm=run([LLVM/'llvm-objdump.exe','-d',obj],'CRT-entry-disassembly');entry=asm[asm.index('<_start_ps4_c>:'):];assert not any(x in entry for x in ['pushq','subq\t$','addq\t$']),entry
 # Preserve immutable C1 instructions and all other runtime/native repairs.
 assert b['archiveMemberCount']==568 and sorted(b['changedArchiveMembers'])==['generated-orbis_threads.o','zero-hotspot-primitives.o']and len(b['retainedMembersByteIdentical'])==566
 boot=(generated/'zero_bootstrap_gpu.cpp').read_text();main=(generated/'main.c').read_text();bridge=(generated/'RealMinecraftStart.java').read_text()
 assert 'if(ps4java_developer_mode()){'in main and 'if(ps4java_developer_mode()){'in boot and 'legacy_Java_JNI_crypto_GPU_compatibility_suites_skipped'in bridge
 assert 'AutoCloseable audioProvider = openAudioProvider(loader)'in bridge and 'persistent_original_OpenAL_provider_installed'in bridge and 'terminationSignal()==15'in bridge
 assert 'setenv("ORBIS_TRACE_SUBMITS",ps4java_developer_mode()?"1":"0",1)'in main and '-Xss2m'in boot
 # Existing wait/recovery policies remain untimed once responsive rendering starts.
 policy=json.loads((ROOT/'artifacts/minecraft-interactive-policy-v1.json').read_text())
 for i,c in enumerate(policy['commands'][1:]):run(c['command'],'preserved-interactive-recovery-'+str(i))
 report=dict(schema=1,status='gameplay_release_mode_resource_heap_C1_regressions_host_verified',build=bind(ROOT/'artifacts/minecraft-c1-build-1.72-v3.json'),hostC1Suite=suite,hostC1Methods=methods,heapCases=cases,hostRealPageSizesMiB=[1024,1536,2048],nativeResourceChecks=35,runtimeConfigCases=len(configCases),hostRealOpenALDriver=audioDriver,hostAudioFirmwareResponsesInjected=True,CRTInternalPoolPointerOffset=88,CRTInternalPoolRequestBytes=4194304,actualConsoleInternalPoolNotMeasured=True,preservedArchiveMembers=566,changedMembers=b['changedArchiveMembers'],legacySuitesDefaultDisabled=True,persistentOpenALProviderImplemented=True,consoleAudioVerified=False,consoleGameplayStabilityVerified=False,consoleHeapSafeMaximumNotEstablished=True,forcedOsTerminationCleanupGuaranteed=False,commands=commands,sources=[bind(HERE/n)for n in ['verify.py','resource_reference.cpp','runtime_reference.c','AudioLifecycleReference.java']])
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),checks='C1, real pages, native return codes, CRT, release mode, recovery')))
if __name__=='__main__':main()
