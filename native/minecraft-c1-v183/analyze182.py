from pathlib import Path
import json,os
from common import ROOT,bind

target=ROOT/'artifacts/minecraft-c1-1.82-outcome-v1.json'
assert not target.exists()
aggregate=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.82/all-20261022T215045094617Z/receipt.json')
kernel=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.82/klog-20261022T215100571680Z/receipt.json')
rows=[]; preserved=[aggregate,kernel]
for entry in json.loads(aggregate.read_text())['sessions']:
 p=Path(entry['report']);r=json.loads(p.read_text());assert not r['collectionErrors'] and all(x['stable']for x in r['snapshots'])
 files={Path(x['path']).name:Path(x['path']) for x in r['files']};prefix='v182-'+r['runId']
 trace=[json.loads(s)for s in files[prefix+'-trace.jsonl'].read_text().splitlines()]
 s=json.loads(files[prefix+'-summary.json'].read_text());m=s['minecraftStartup']
 stages=[x.get('javaStage')for x in trace if 'javaStage'in x]
 assert 'Developer C1 suites skipped; actual game metadata registered'in stages
 assert 'C1 DestroyJavaVM returned'in stages
 assert s['code']==m['code']==22 and m['preflightFiles']==0 and not m['invoked']
 assert trace[-1]['operation']=='shell-exit-request'and trace[-1]['code']==22
 assert files[prefix+'-fault.json'].stat().st_size==0 and not s['physicalMemoryCensus']['failureCount']
 rows.append(dict(runId=r['runId'],receipt=bind(p),files=r['files'],controlledExitCode=22,
  elapsedSeconds=(trace[-1]['monotonicUs']-trace[1]['monotonicUs'])/1e6,
  vmCreatedWithRequestedHeap=True,selectedHeapMiB=s['heapExperiment']['selectedMiB'],
  javaPhysicalBackingBytes=s['gameDirectHeap']['heldBytes'],
  memoryCensus=s['physicalMemoryCensus'],avoidedAddressHintZeroing=s['heapAddressHintOptimization'],
  gamePreflightFiles=0,minecraftInvoked=False,liveSetProbeInvoked=False,nativeFaultBytes=0,
  jvmDestroyReturned=True,jvmDestroyReturnCodeNotRecorded=True,threadCreationFailures=s['nativeThreadResources']['createFailures']))
 preserved += [p]+list(files.values())
preserved.append(Path(json.loads(kernel.read_text())['log']['path']))
build=json.loads((ROOT/'artifacts/minecraft-c1-build-1.82-v6.json').read_text());out=Path(build['outputDirectory'])
header=(out/'minecraft_inputs.h').read_text();boot=(out/'zero_bootstrap_gpu.cpp').read_text()
old='/data/ps4java/performance-worlds/pregen-20261021t173123966252z/launch.properties'
new='/data/ps4java/heap-experiments/heap2048-v182/launch.properties'
assert '#define MC_CONFIG_PATH "'+old+'"'in header and 'ps4java_mc_java(env,stage,"'+new+'",game_log)'in boot
result=dict(schema=1,status='both182_runs_controlled_EINVAL_before_Minecraft_due_to_profile_contract_mismatch',
 aggregate=bind(aggregate),kernelCapture=bind(kernel),sessions=rows,expectedPathCompiledIntoSession=old,
 actualPathPassedByBootstrap=new,cause='strcmp(config,MC_CONFIG_PATH) returns EINVAL before any input hash or Minecraft invocation',
 savesOpened=False,heap2GiBGameplaySafe=False,liveSetProbePassed=False,java2GiBVmInitializationOnlyVerified=True,
 builder=bind(__file__),sourceBuild=bind(ROOT/'artifacts/minecraft-c1-build-1.82-v6.json'))
target.write_text(json.dumps(result,indent=2)+'\n')
for p in preserved+[target]:
 if p.stat().st_mode&0o222:os.chmod(p,0o444)
print(json.dumps(dict(report=str(target),runs=len(rows),cause=result['cause'])))
