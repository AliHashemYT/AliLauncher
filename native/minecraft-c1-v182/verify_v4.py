from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,re
from build import ROOT,HERE,LLVM,JDK,bind,checked
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.82-v4.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.82-v6.json';b=json.loads(bp.read_text(encoding='utf-8'));base=json.loads(checked(b['baseline']).read_text(encoding='utf-8'));generated=Path(b['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.82')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ);[env.pop(k,None)for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']];env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label,expected=0,cwd=None):
  c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,cwd=str(cwd)if cwd else None,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);print(label+' passed',flush=True);return p.stdout
 # This fixture compiles the consumed session body, including its real RegisterNatives table.
 exe=out/'session.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I',HERE,'-I',generated,'-I',ROOT/'native/minecraft-interactive-v1','-I',ROOT/'native/minecraft-entry-probe-v2','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'session_reference.cpp','-o',exe],'compile-actual-JNI-session')
 run([exe],'all-bridge-natives-and-cooperative-signal');run([exe,'fail'],'registration-failure-stops-before-game')
 def worker(t):return t[t.index('static void* worker('):t.index('\nint main(void)')]
 text=(generated/'main.c').read_text(encoding='utf-8');old=(Path(base['outputDirectory'])/'main.c').read_text(encoding='utf-8').replace('v175','v182').replace('1.75','1.82');assert worker(text)==worker(old)
 (out/'actual_worker.inc').write_text(worker(text),encoding='utf-8');exe=out/'worker.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',out,ROOT/'native/minecraft-c1-v173/worker_reference.c','-o',exe],'compile-retained-worker');assert 'checks=78 cases=26'in run([exe],'actual-worker-lifecycle')
 exe=out/'config.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-DPS4JAVA_RUNTIME_REFERENCE=1','-I',HERE,HERE/'runtime_v2.c',ROOT/'native/minecraft-c1-v172/runtime_reference.c','-o',exe],'compile-runtime-settings')
 cases=[('',0),('width=1600\nheight=900\n',0),('width=1920\nheight=1080\n',0),('heapMiB=2048\n',0),('initialHeapMiB=1024\n',0),('initialHeapMiB=128\n',0),('initialHeapMiB=129\n',1),('initialHeapMiB=2048\n',1),('initialHeapMiB=1024\ninitialHeapMiB=128\n',1),('heapMiB=4096\n',1),('heapMiB=2560\n',1),('heapMiB=1536\n',0),('processors=8\n',1),('width=1920\nheight=720\n',1),('mode=gameplay\nfpsOverlay=1\n',0)]
 for i,(text,expected)in enumerate(cases):
  folder=out/('config-'+str(i));folder.mkdir();(folder/'runtime.ini').write_text(text,encoding='utf-8');run([exe,str(expected)],'config-'+str(i),cwd=folder)
 run([os.sys.executable,HERE/'test_evidence.py'],'malformed-wrong-identity-failure-and-timestamp-evidence')
 symbols=run([LLVM/'llvm-readelf.exe','--dyn-syms',checked(b['executable'])],'verify-native-heap-exports');assert 'sceLibcHeapSize'in symbols and'sceLibcHeapExtendedAlloc'in symbols
 for k in ['activeJvmArchive','audioOutArchive']:assert b[k]==base[k];checked(b[k])
 assert all(row==base['minecraftLaunchPayloads'][k] for k,row in b['minecraftLaunchPayloads'].items() if k not in ['runtime/ps4-real-minecraft-launch.jar','runtime/ps4-gameplay-compat.jar'] and not k.startswith('runtime/ps4-process-compat-classes/'))
 for row in b['sources']+b['javaSources']:checked(row)
 components=[]
 for name in ['display-native-1.76-v3.json','lan-native-reference-1.75-v2.json','fps-gl-reference-1.75-v1.json','video-generation-reference-1.75-v2.json']:
  p=ROOT/'artifacts'/name;r=json.loads(p.read_text(encoding='utf-8'));components.append(bind(p))
  for c in r.get('commands',[]):checked(c['log']);assert c['exitCode']==c.get('expectedExitCode',0)
 # Reproduce the missed static-libc composition using the actual old tracker.
 exe=out/'old-reentrant-tracker.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static',HERE/'reentrant_allocator_reference.c','-o',exe],'compile-static-libc-reentry-fixture')
 proc=subprocess.Popen([str(exe)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
 try:
  stdout,stderr=proc.communicate(timeout=2);raise AssertionError('Old tracker unexpectedly returned: '+str(proc.returncode))
 except subprocess.TimeoutExpired:
  proc.kill();stdout,stderr=proc.communicate()
 assert b'TARGET_LIBC_REALLOC_ENTERED_REENTRANT_MALLOC' in stdout
 deadlock_log=out/'old-tracker-reentry.log';deadlock_log.write_bytes(stdout+stderr+b'EXPECTED_DEADLOCK_TIMEOUT_TERMINATED_ON_PC\n')
 # Compare actual linked target libc call graphs to the physically working baseline.
 names=['setenv','__putenv','malloc','calloc','realloc','free','memalign']
 def graph(elf,label):
  text=run([LLVM/'llvm-objdump.exe','-d','--no-show-raw-insn','--disassemble-symbols='+','.join(names),elf],label);result={};current=None
  for line in text.splitlines():
   m=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
   if m:current=m[1];result[current]=[]
   m=re.search(r'\b(callq?|jmpq?)\s+[^<]*<([^>]+)>',line)
   if m and current:result[current].append((m[1],m[2].split('+')[0]))
  return result
 old_graph=graph(checked(base['executable']),'working175-linked-libc-allocator')
 new_graph=graph(checked(b['executable']),'candidate177-linked-libc-allocator')
 assert old_graph==new_graph,(old_graph,new_graph)
 link=next(x['command']for x in b['commands']if '-pie'in x['command'])
 assert not any('--wrap='+name in link for name in ['malloc','calloc','realloc','free','memalign'])
 assert 'native_alloc'not in b['objects'] and 'alloc_status'in b['objects']
 all_symbols=run([LLVM/'llvm-nm.exe','--defined-only',checked(b['executable'])],'no-global-allocation-interposition-symbols')
 for name in ['malloc','calloc','realloc','free','memalign']:assert not re.search(r'\b__wrap_'+name+r'$',all_symbols,re.M),name
 # Compile and execute the real render sample and FPS reset bodies at a fake GL/EGL boundary.
 exe=out/'render-reference.exe'
 mesa=ROOT/'.deps/glfw-3.4/include'
 source=Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/include')
 run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',HERE,'-I',ROOT/'native/minecraft-world-v1','-I',mesa,'-I',source,HERE/'render_sample.c',HERE/'fps.c',HERE/'render_reference.c','-o',exe],'compile-render-and-resolution-reference')
 assert 'RENDER_REFERENCE_PASS'in run([exe],'real-sample-guard-and-FPS-mode-reset')
 rt=(generated/'runtime_v2.c').read_text(encoding='utf-8');assert '/data/ps4java/orbiscraft-1.82.ini'in rt and 'orbiscraft-1.75.ini'not in rt
 boot=(generated/'zero_bootstrap_gpu.cpp').read_text(encoding='utf-8');assert '--patch-module=java.base=/app0/runtime/ps4-process-compat-classes'in boot;assert 'ps4-process-compat.jar'not in boot
 assert boot.index('S_ISDIR(patch_directory.st_mode)')<boot.index('ps4java_entry_file_hash(')<boot.index('JavaVMOption options[]')
 assert '{initial_option,nullptr}'in boot and '-Xms128m'not in boot and 'gc=info:file='in boot
 assert b['initialHeapMiB']==1024 and b['javaHeapMiB']==2048
 # Bind raw checked-failure and the actual signed Minecraft platform opener execution.
 process=json.loads((ROOT/'artifacts/process-compat-1.79-v1.json').read_text(encoding='utf-8'));processout=Path(process['outputDirectory'])
 for command in process['commands']:checked(command['log']);assert command['exitCode']==0
 for name in ['checked-Orbis.log','desktop-preserved.log','original-open-reference.log']:
  t=(processout/name).read_text(encoding='utf-8');assert ('PROCESS_COMPAT_PASS'in t or 'ORIGINAL_MINECRAFT_OPEN_FILE_PASS platformHandlers=5'in t)
 
 directory_ref=json.loads((ROOT/'artifacts/bootstrap-directory-reference-1.79-v1.json').read_text(encoding='utf-8'))
 for c in directory_ref['commands']:checked(c['log']);assert c['exitCode']==0
 assert 'classes=12'in directory_ref['result']and 'zip_calls=0'in directory_ref['result']
 patch_payloads={k:v for k,v in b['minecraftLaunchPayloads'].items()if k.startswith('runtime/ps4-process-compat-classes/')}
 assert len(patch_payloads)==12 and all(not k.endswith('.jar')for k in patch_payloads)
 for k,row in patch_payloads.items():checked(row)
 result=dict(schema=1,status='focused_candidate_PC_verified',build=bind(bp),priorReference=bind(ROOT/'artifacts/minecraft-c1-reference-1.75-v3.json'),componentReferences=components,commands=commands,legacySuitesDefaultDisabled=True,actualWorkerChecks=78,all568JvmArchiveMembersUnchanged=True,workingAudioArchiveByteIdentical=True,originalSignedGameAndAssetsUnchanged=True,consoleTested=False,physical1080Verified=False,heap2GiBVerified=False,performanceImprovementMeasured=False,screenshotOpeningPcVerified=True,bootstrapDirectoryReference=bind(ROOT/'artifacts/bootstrap-directory-reference-1.79-v1.json'),all12ClassHashesGuardedBeforeVm=True,requiresNativeBootstrapZip=False,initialHeapMiB=1024,oldTrackerReentrantDeadlockReproduced=True,deadlockReproduction=bind(deadlock_log),linkedAllocatorCallGraphMatchesWorking175=True,globalAllocatorHooksEnabled=False,allocatorCallGraph=new_graph)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
if __name__=='__main__':main()
