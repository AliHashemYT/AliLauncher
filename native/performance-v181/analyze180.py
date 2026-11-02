"""Hash-bind the two real PS4 sessions; do not merge their distinct shutdowns."""
from pathlib import Path
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-c1-1.80-outcome-v1.json';assert not target.exists();sessions=[]
 for p in sorted(Path('D:/PS4-Java-Builds/minecraft-c1-console-1.80').glob('run-20261022T2000*/receipt.json')):
  r=json.loads(p.read_text());assert not r['errors']and not r['collectionErrors'];assert all(x['stable']for x in r['snapshots'])
  for row in r['files']:assert bind(row['path'])==row
  files={Path(x['path']).name:x for x in r['files']};log=next(Path(x['path'])for x in r['files']if x['path'].endswith('minecraft.log')).read_text();vm=next(Path(x['path'])for x in r['files']if x['path'].endswith('vm-output.log')).read_text();latest={};meta=[]
  for line in log.splitlines():
   if 'CHUNK_PROFILE {'in line:
    row=json.loads(line.split('CHUNK_PROFILE ',1)[1]);latest[row['stage']]=row
   if 'CHUNK_PROFILE_META {'in line:meta.append(json.loads(line.split('CHUNK_PROFILE_META ',1)[1]))
  phases=r['phases'];pending=None;entries=[]
  for phase in phases:
   if phase['phase']=='world-loading':pending=phase['elapsedMs']
   if phase['phase']=='world'and pending is not None:entries.append(dict(loadingObservedMs=pending,worldObservedMs=phase['elapsedMs'],entrySeconds=(phase['elapsedMs']-pending)/1000));pending=None
  first_oom=next((x for x in r['telemetry']if x['gpuDriverBudget'].get('allocationFailures',0)),None)
  crash=r['records']['minecraft-exit.json']['requestedExitCode']!=0
  native=r['telemetry'];budgets=[x['gpuDriverBudget']for x in native];pools=[x['memoryPools']for x in native]
  sessions.append(dict(runId=r['runId'],buildId=r['buildId'],packageSha256=r['packageSha256'],receipt=bind(p),files=r['files'],titleSeconds=phases[0]['elapsedMs']/1000,entries=entries,spawnPreparationMs=[int(v)for v in re.findall(r'Time elapsed: (\d+) ms',log)],stages=latest,profileMeta=meta,actualC1=r['actualGameC1MethodObserved'],nativeFaultBytes=r['faultBytes'],normalExit=r['normalExitEvidence'],requestedExitCode=r['records']['minecraft-exit.json']['requestedExitCode'],firstGraphicsAllocationFailure=first_oom,rankedLoadingCpuStages=sorted([dict(stage=k,threadCpuSeconds=v['threadCpuNs']/1e9,inclusiveCallWallSeconds=v['syncElapsedNs']/1e9,calls=v['completed'])for k,v in latest.items()if k not in ['world.open','world.create','spawn.prepare']and not k.startswith('status.')],key=lambda x:x['threadCpuSeconds'],reverse=True),newTerrainThroughputMeasured=False,gameplayStageCountersWereDisabledIn180=True,lanPeerJoined='192.168.1.190' in log and 'joined the game'in log,openalPcm=r['nonzeroAudioPcmObserved'],savedDimensions='All dimensions are saved'in log,exitDiagnosis='Minecraft fatal transparency postchain allocation failure at Fabulous/native1080; world saved then JVM exit -1'if crash else'normal Minecraft shutdown and native exit0',crashEvidenceLines=[l for l in log.splitlines()if any(s in l for s in ['GL_OUT_OF_MEMORY','GL_FRAMEBUFFER_UNSUPPORTED','Failed to load shader','transparency.json','All dimensions are saved','Crash report saved','Stopping!'])],gcPauseLines=[l for l in vm.splitlines()if 'Pause 'in l]))
 assert len(sessions)==2 and sessions[0]['requestedExitCode']==-1 and sessions[1]['normalExit']
 result=dict(schema=1,status='two_distinct_physical180_sessions_preserved_graphics_OOM_exit_diagnosed',sessions=sessions,saveBackup=bind(ROOT/'artifacts/minecraft-c1-1.80-preserved-v1.json'),aggregate=bind('D:/PS4-Java-Builds/minecraft-c1-console-1.80/all-20261022T200046161853Z/receipt.json'),kernelCapture=bind('D:/PS4-Java-Builds/minecraft-c1-console-1.80/klog-20261022T200046156038Z/receipt.json'),kernelScope='Bounded available ring preserved; timestamps/title must match before attribution. Normal LoadExec exit cleanup is not proof of the earlier failure cause.',baseline179=bind(ROOT/'artifacts/minecraft-c1-1.79-outcome-v2.json'),console180ImprovementEstablished=False,physical181Tested=False,maximumHeapMiB=1536,initialHeapMiB=1024,twoGiBProvenSafe=False,analysisSource=bind(__file__),scope='Inclusive stages overlap; future latency is not thread CPU or measured wait. Existing-save stage totals are not fresh chunk throughput. Sampled phase observer has roughly2s granularity. FPS is frame pacing, not GPU utilization.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
