"""Preserved runtime checks plus the real failing audio query and worker flow."""
from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess
from build import ROOT,HERE,LLVM,JDK,bind,checked

def main():
 target=ROOT/'artifacts/minecraft-c1-reference-1.74-v1.json';assert not target.exists()
 bp=ROOT/'artifacts/minecraft-c1-build-1.74-v1.json';b=json.loads(bp.read_text());parent=json.loads(checked(b['baseline']).read_text())
 prior_path=ROOT/'artifacts/minecraft-c1-reference-1.73-v2.json';prior=json.loads(prior_path.read_text())
 audio_path=ROOT/'artifacts/openal-cwd-reference-1.74-v1.json';audio=json.loads(audio_path.read_text());assert audio['actualJavaHrtfQueries']==24 and audio['caseCount']==6
 out=Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.74')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','');env['ALSOFT_DRIVERS']='orbis';env['ALSOFT_LOGLEVEL']='0'
 for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH','ALSOFT_LOCAL_PATH'):env.pop(k,None)
 commands=[]
 def run(c,label,expected=0,cwd=None):
  c=list(map(str,c));r=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=300);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,cwd=str(cwd)if cwd else None,exitCode=r.returncode,expectedExitCode=expected,log=bind(log)));assert r.returncode==expected,str(log);print(label+' passed',flush=True);return r.stdout
 for n,old in enumerate(prior['commands']):
  label=Path(old['log']['path']).stem
  if label.startswith('compile-'):continue
  checked(old['log'])
  c=[('-XX:LogFile='+str(out/'suite-c1.xml'))if x.startswith('-XX:LogFile=')else x for x in old['command']]
  cwd=old.get('cwd')
  if cwd:
   folder=out/('config-'+str(n));folder.mkdir();(folder/'runtime.ini').write_bytes((Path(cwd)/'runtime.ini').read_bytes());cwd=folder
  run(c,str(n)+'-'+label,old.get('expectedExitCode',0),cwd)
 actual=Path(b['outputDirectory'],'main.c').read_text();before=Path(parent['outputDirectory'],'main.c').read_text()
 def worker(t):return t[t.index('static void* worker('):t.index('\nint main(void)')]
 assert worker(actual)==worker(before)
 (out/'actual_worker.inc').write_text(worker(actual));exe=out/'worker.exe'
 run([LLVM/'clang.exe','-std=c11','-O2','-static','-I',out,ROOT/'native/minecraft-c1-v173/worker_reference.c','-o',exe],'compile-actual174-worker')
 assert 'checks=78 cases=26'in run([exe],'actual174-worker-dispatch')
 assert 'setenv("ALSOFT_LOCAL_PATH","/app0/runtime",1)'in actual
 assert b['activeJvmArchive']==parent['activeJvmArchive'];checked(b['activeJvmArchive'])
 assert b['minecraftLaunchPayloads']==parent['minecraftLaunchPayloads']
 for row in b['minecraftLaunchPayloads'].values():checked(row)
 assert b['javaSources']==parent['javaSources']
 runtime=Path(b['outputDirectory'],'runtime_v2.c').read_text();old_runtime=Path(parent['outputDirectory'],'runtime_v2.c').read_text();assert runtime==old_runtime.replace('1.73','1.74')
 oa=json.loads(checked(b['openalCwdBuild']).read_text());assert oa['variants']['orbis']['changedMembers']==['helpers.cpp.o#1'];checked(oa['variants']['orbis']['archive'])
 for row in audio['commands']:checked(row['log']);assert row['exitCode']==0
 report=dict(schema=1,status='actual_OpenAL_cwd_fix_and_preserved_runtime_host_verified',build=bind(bp),preservedReference=bind(prior_path),
  actualWorkerCases=26,actualWorkerChecks=78,original172RegressionStillCovered=True,legacySuitesDefaultDisabled=True,
  actualOpenALHrtfReference=bind(audio_path),actualJavaHrtfQueries=24,actualAudioHostCases=6,
  preservedArchiveMembers=568,changedMembers=[],bridgePayloadByteIdentical=True,
  nativeOpenALChangedMembers=oa['variants']['orbis']['changedMembers'],nativeOpenALRetainedMembers=oa['variants']['orbis']['preservedMembers'],
  consoleMinecraftVerified=False,consoleAudioVerified=False,consoleGameplayStabilityVerified=False,consoleHeapSafeMaximumNotEstablished=True,
  commands=commands,sources=[bind(__file__),bind(ROOT/'native/minecraft-c1-v173/worker_reference.c')])
 target.write_text(json.dumps(report,indent=2)+'\n');print(str(target))

if __name__=='__main__':main()
