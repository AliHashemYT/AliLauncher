"""Preserve physical1.81 baseline separately from untested2GiB claims."""
from pathlib import Path
import json,re
from common import ROOT,bind
def main():
 target=ROOT/'artifacts/minecraft-c1-1.81-outcome-v1.json';assert not target.exists();receipt=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.81/run-20261022T205709385443Z/receipt.json');r=json.loads(receipt.read_text());assert not r['errors']and not r['collectionErrors'];assert all(x['stable']for x in r['snapshots'])
 for row in r['files']:assert bind(row['path'])==row
 log=next(Path(x['path'])for x in r['files']if x['path'].endswith('minecraft.log')).read_text();stages=[];metrics=[];palettes=[]
 for line in log.splitlines():
  for marker,rows in [('CHUNK_PROFILE ',stages),('REAL_MINECRAFT_METRIC ',metrics),('PALETTE_CACHE_METRIC ',palettes)]:
   if marker+'{'in line:rows.append(json.loads(line.split(marker,1)[1]))
 start=next(x['elapsedMs']for x in r['phases']if x['phase']=='world-loading');world=next(x['elapsedMs']for x in r['phases']if x['phase']=='world');end=next(x['elapsedMs']for x in r['phases']if x['elapsedMs']>world and x['phase']=='title')
 before={x['stage']:x for x in stages if x['elapsedMs']<=world};after={x['stage']:x for x in stages if x['elapsedMs']<end};interval=[]
 for k,row in after.items():
  prev=before.get(k,{});cpu=row['threadCpuNs']-prev.get('threadCpuNs',0);completed=row['completed']-prev.get('completed',0)
  if completed:interval.append(dict(stage=k,completedMethodCalls=completed,threadCpuSeconds=cpu/1e9,inclusiveCallWallSeconds=(row['syncElapsedNs']-prev.get('syncElapsedNs',0))/1e9))
 timeline=r['telemetry'];last=timeline[-1];exitrow=r['records']['minecraft-exit.json'];assert r['normalExitEvidence']and r['actualGameC1MethodObserved']
 session=dict(runId=r['runId'],receipt=bind(receipt),files=r['files'],buildId=r['buildId'],packageSha256=r['packageSha256'],entries=[dict(loadingObservedMs=start,worldObservedMs=world,entrySeconds=(world-start)/1000)],titleSeconds=r['phases'][0]['elapsedMs']/1000,spawnPreparationMs=[int(x)for x in re.findall(r'Time elapsed: (\d+) ms',log)],normalExit=True,actualC1=True,paletteMetrics=palettes,javaHeapMetrics=metrics,largestDirectFreeMinimumBytes=min(x['memoryPools']['directLargestFreeBytes']for x in timeline),gpuBudget=last['gpuDriverBudget'],videoOutput=last['videoOutput'],renderExtents=last['renderExtents'],gameDirectHeap=exitrow['gameDirectHeap'],postEntryStageIntervalRanked=sorted(interval,key=lambda x:x['threadCpuSeconds'],reverse=True),postEntryIntervalScope='After first world/player observation until title; includes saved chunk loading, simulation and exploration, not exclusively newly generated chunks. Inclusive methods overlap.',nonzeroAudioPcm=r['nonzeroAudioPcmObserved'],audibilityConfirmed=False,lanPeerJoined='192.168.1.190'in log and'joined the game'in log)
 result=dict(schema=1,status='physical181_normal_exit_native1080_C1_palette_cache_and_memory_baseline_preserved',sessions=[session],kernelCapture=bind('D:/PS4-Java-Builds/minecraft-c1-console-1.81/klog-20261022T205729806036Z/receipt.json'),saveBackup=bind(ROOT/'artifacts/minecraft-c1-1.81-preserved-v1.json'),reportedHeapMaximumMiB=1536,actualJavaPhysicalBackingMiB=exitrow['gameDirectHeap']['heldBytes']//1048576,twoGiBHeapTestedOnPs4=False,graphicsFullPhysicalFootprintKnown=False,source=bind(__file__),scope='Largest free span is not total free RAM. Vulkan logical allocations are not complete graphics physical backing.1.82 is a separate experiment on a cloned save.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
 # Legacy PC reference GC log was reused by the first181 exact-class control before freezing.
 # Preserve an additive correction; never modify the old report or completed files.
 reference=json.loads((ROOT/'artifacts/game-performance-reference-1.81-v1.json').read_text());stale=[]
 for row in reference['runs']:
  for key in ['gcLog','gameLog','control']:
   old=row[key];actual=bind(old['path'])
   if old!=actual:stale.append(dict(field=key,recorded=old,currentFrozenBytes=actual))
 erratum=ROOT/'artifacts/pc-reference-log-isolation-correction-1.82-v1.json';assert not erratum.exists();erratum.write_text(json.dumps(dict(schema=1,priorReference=bind(ROOT/'artifacts/game-performance-reference-1.81-v1.json'),staleBindings=stale,physicalConsoleFilesAffected=False,worldSavesAffected=False,scope='The old181 exact-class host command failed to relocate its forward-slash GC log destination.182 host controls now relocate both path spellings into fresh outputs. Do not reuse stale historical GC hashes as a new measured comparison.'),indent=2)+'\n')
if __name__=='__main__':main()
