"""Regression replay plus actual changed code, with host/console scope separated."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,re,subprocess
from build import ROOT,HERE,LLVM,JDK,bind,checked
def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.75-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.75-v2.json';b=json.loads(bp.read_text());parent=json.loads(checked(b['baseline']).read_text())
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');commands=[]
 for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(key,None)
 def run(c,label,expected=0,cwd=None):
  c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,cwd=str(cwd) if cwd else None,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);print(label+' passed',flush=True);return p.stdout
 # Unchanged runtime/audio/interpreter/C1 and shutdown fixtures are replayed.
 priorp=ROOT/'artifacts/minecraft-c1-reference-1.74-v1.json';prior=json.loads(priorp.read_text())
 for i,c in enumerate(prior['commands']):
  label=Path(c['log']['path']).stem
  if label.startswith('compile-'):continue
  checked(c['log']);cmd=[('-XX:LogFile='+str(out/'suite-c1.xml'))if x.startswith('-XX:LogFile=')else x for x in c['command']];cwd=c.get('cwd')
  if cwd:
   folder=out/('legacy-config-'+str(i));folder.mkdir();(folder/'runtime.ini').write_bytes((Path(cwd)/'runtime.ini').read_bytes());cwd=folder
  run(cmd,'retained-'+str(i)+'-'+label,c.get('expectedExitCode',0),cwd)
 # Actual candidate config supports only the three complete 16:9 pairs.
 exe=out/'config.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-DPS4JAVA_RUNTIME_REFERENCE=1','-I',HERE,HERE/'runtime_v2.c',ROOT/'native/minecraft-c1-v172/runtime_reference.c','-o',exe],'compile-new-config')
 cases=[('',0),('width=1280\nheight=720\nfpsOverlay=0\n',0),('width=1600\nheight=900\nfpsOverlay=1\n',0),('width=1920\nheight=1080\nfpsOverlay=2\n',0),('width=1920\nheight=720\n',1),('width=1600\nheight=1080\n',1),('heapMiB=4096\n',1),('processors=8\n',1),('fpsOverlay=3\n',1),('fpsOverlay=1\nfpsOverlay=0\n',1),('width=1920garbage\nheight=1080\n',1)]
 for i,(text,bad) in enumerate(cases):
  folder=out/('new-config-'+str(i));folder.mkdir();(folder/'runtime.ini').write_text(text);run([exe,bad],'new-config-'+str(i),cwd=folder)
 exe=out/'io.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static',HERE/'io_profile.c',HERE/'io_reference.c','-o',exe],'compile-actual-IO-wrappers');io=run([exe],'actual-IO-results-errno-phase-counters');assert 'IO_REFERENCE_PASS'in io
 generated=Path(b['outputDirectory']);before=Path(parent['outputDirectory']);actual=(generated/'main.c').read_text()
 def worker(t):return t[t.index('static void* worker('):t.index('\nint main(void)')]
 assert worker(actual)==worker((before/'main.c').read_text())
 (out/'actual_worker.inc').write_text(worker(actual));exe=out/'worker.exe';run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',out,ROOT/'native/minecraft-c1-v173/worker_reference.c','-o',exe],'compile-actual175-worker');assert 'checks=78 cases=26' in run([exe],'actual175-worker')
 assert b['activeJvmArchive']==parent['activeJvmArchive'] and b['audioOutArchive']==parent['audioOutArchive'];checked(b['activeJvmArchive']);checked(b['audioOutArchive'])
 unchanged={k:v for k,v in b['minecraftLaunchPayloads'].items()if k!='runtime/ps4-real-minecraft-launch.jar'};assert unchanged=={k:v for k,v in parent['minecraftLaunchPayloads'].items()if k!='runtime/ps4-real-minecraft-launch.jar'}
 deps=[]
 for name in ['lan-native-reference-1.75-v2.json','display-native-1.75-v2.json','fps-gl-reference-1.75-v1.json']:
  p=ROOT/'artifacts'/name;r=json.loads(p.read_text());deps.append(bind(p))
  for c in r['commands']:checked(c['log']);assert c['exitCode']==0
 for s in b['sources']:checked(s)
 result=dict(schema=1,status='bundled_candidate_PC_regressions_and_actual_changed_components_passed',build=bind(bp),priorReference=bind(priorp),componentReferences=deps,commands=commands,legacySuitesDefaultDisabled=True,actualWorkerCases=26,actualWorkerChecks=78,newConfigCases=len(cases),actualIoChecks=int(re.search(r'checks=(\d+)',io)[1]),all568JvmArchiveMembersUnchanged=True,workingAudioArchiveByteIdentical=True,originalSignedGameAndAssetsUnchanged=True,consoleTested=False,consoleLanVerified=False,consoleResolutionVerified=False,performanceImprovementMeasured=False,scope='Desktop references and strict target compilation/link only. Actual PS4 LAN, high resolution, native heap policy and faster/stable gameplay are pending manual installation.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
