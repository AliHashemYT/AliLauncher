from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,re
from build import ROOT,HERE,LLVM,JDK,bind,checked
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.77-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.77-v1.json';b=json.loads(bp.read_text(encoding='utf-8'));base=json.loads(checked(b['baseline']).read_text(encoding='utf-8'));generated=Path(b['outputDirectory'])
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.76')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label,expected=0,cwd=None):
  c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,cwd=str(cwd)if cwd else None,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);print(label+' passed',flush=True);return p.stdout
 # This fixture compiles the consumed session body, including its real RegisterNatives table.
 exe=out/'session.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I',HERE,'-I',generated,'-I',ROOT/'native/minecraft-interactive-v1','-I',ROOT/'native/minecraft-entry-probe-v2','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',HERE/'session_reference.cpp','-o',exe],'compile-actual-JNI-session')
 run([exe],'all-bridge-natives-and-cooperative-signal');run([exe,'fail'],'registration-failure-stops-before-game')
 def worker(t):return t[t.index('static void* worker('):t.index('\nint main(void)')]
 text=(generated/'main.c').read_text(encoding='utf-8');old=(Path(base['outputDirectory'])/'main.c').read_text(encoding='utf-8').replace('v175','v177').replace('1.75','1.77');assert worker(text)==worker(old)
 (out/'actual_worker.inc').write_text(worker(text),encoding='utf-8');exe=out/'worker.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',out,ROOT/'native/minecraft-c1-v173/worker_reference.c','-o',exe],'compile-retained-worker');assert 'checks=78 cases=26'in run([exe],'actual-worker-lifecycle')
 exe=out/'config.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-DPS4JAVA_RUNTIME_REFERENCE=1','-I',HERE,HERE/'runtime_v2.c',ROOT/'native/minecraft-c1-v172/runtime_reference.c','-o',exe],'compile-runtime-settings')
 cases=[('',0),('width=1600\nheight=900\n',0),('width=1920\nheight=1080\n',0),('heapMiB=2048\n',0),('heapMiB=4096\n',1),('processors=8\n',1),('width=1920\nheight=720\n',1),('mode=gameplay\nfpsOverlay=1\n',0)]
 for i,(text,expected)in enumerate(cases):
  folder=out/('config-'+str(i));folder.mkdir();(folder/'runtime.ini').write_text(text,encoding='utf-8');run([exe,str(expected)],'config-'+str(i),cwd=folder)
 run([os.sys.executable,HERE/'test_evidence.py'],'malformed-wrong-identity-failure-and-timestamp-evidence')
 symbols=run([LLVM/'llvm-readelf.exe','--dyn-syms',checked(b['executable'])],'verify-native-heap-exports');assert 'sceLibcHeapSize'in symbols and'sceLibcHeapExtendedAlloc'in symbols
 for k in ['activeJvmArchive','audioOutArchive','observerJar']:assert b[k]==base[k];checked(b[k])
 assert b['minecraftLaunchPayloads']==base['minecraftLaunchPayloads']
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
 result=dict(schema=1,status='focused_candidate_PC_verified',build=bind(bp),priorReference=bind(ROOT/'artifacts/minecraft-c1-reference-1.75-v3.json'),componentReferences=components,commands=commands,legacySuitesDefaultDisabled=True,actualWorkerChecks=78,all568JvmArchiveMembersUnchanged=True,workingAudioArchiveByteIdentical=True,originalSignedGameAndAssetsUnchanged=True,consoleTested=False,physical1080Verified=False,heap2GiBVerified=False,performanceImprovementMeasured=False,oldTrackerReentrantDeadlockReproduced=True,deadlockReproduction=bind(deadlock_log),linkedAllocatorCallGraphMatchesWorking175=True,globalAllocatorHooksEnabled=False,allocatorCallGraph=new_graph)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(str(target))
if __name__=='__main__':main()
