"""Stable physical-console sessions only. Cumulative timings are never summed as exclusive."""
from pathlib import Path
import json,re,statistics,hashlib,struct
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
def main():
 target=ROOT/'artifacts/minecraft-c1-1.77-outcome-v1.json';assert not target.exists()
 sessions=[]
 for p in sorted(Path('D:/PS4-Java-Builds/minecraft-c1-console-1.77').glob('run-20261022T1512*/receipt.json')):
  r=json.loads(p.read_text(encoding='utf-8'));assert not r['collectionErrors'] and not r['errors'] and all(x['stable']for x in r['snapshots'])
  for f in r['files']:assert bind(f['path'])==f
  log=next(p.parent.glob('*-minecraft.log')).read_text(encoding='utf-8');m=[]
  for line in log.splitlines():
   line=re.sub(r'^\[\d\d:\d\d:\d\d\] \[PS4 Java title observer/INFO\]: \[STDOUT\]: ','',line)
   if line.startswith('REAL_MINECRAFT_METRIC '):m.append(json.loads(line.split(' ',1)[1]))
  # Use the actual label emitted by this retained bridge, not guessed JSON fragments.
  if not m:
   for line in log.splitlines():
    line=re.sub(r'^\[\d\d:\d\d:\d\d\] \[PS4 Java title observer/INFO\]: \[STDOUT\]: ','',line)
    if line.startswith('REAL_MINECRAFT_METRICS '):m.append(json.loads(line.split(' ',1)[1]))
  assert m,'missing structured Java metrics'
  telemetry=r['telemetry'];entries=[]
  for i,phase in enumerate(r['phases']):
   if phase['phase']!='world-loading':continue
   stop=next((x['elapsedMs']for x in r['phases'][i+1:]if x['phase']=='world'),None)
   if stop is None:continue
   a=phase['elapsedMs'];b=stop;sm=[x for x in m if a<=x['elapsedMs']<=b];tm=[x for x in telemetry if a<=x['elapsedMs']<=b]
   entries.append(dict(startMs=a,worldAndPlayerMs=b,loadingToWorldSeconds=(b-a)/1000,javaSamples=sm,processCoreEquivalents=[round(x['nativePerformance']['processCpuPercentCoreEquivalent']/100,3)for x in tm if x['nativePerformance'].get('processDeltaValid')],sampledGcDeltaMs=sm[-1]['gcCollectionTimeMs']-sm[0]['gcCollectionTimeMs']if len(sm)>1 else None,sampledGcWindowMs=sm[-1]['elapsedMs']-sm[0]['elapsedMs']if len(sm)>1 else None))
  world_intervals=[]
  for i in range(1,len(telemetry)):
   a,b=telemetry[i-1],telemetry[i];phase=lambda t:next((x['phase']for x in reversed(r['phases'])if x['elapsedMs']<=t),'startup')
   if phase(a['elapsedMs'])!='world' or phase(b['elapsedMs'])!='world':continue
   if (a['display']['width'],a['display']['height'])!=(b['display']['width'],b['display']['height']):continue
   frames=b['frames']-a['frames'];dt=b['elapsedMs']-a['elapsedMs'];assert dt>0
   delta=lambda key:(b['profileCpuWallCalls'][key]['microseconds']-a['profileCpuWallCalls'][key]['microseconds'])/max(1,frames)/1000
   world_intervals.append(dict(startMs=a['elapsedMs'],endMs=b['elapsedMs'],width=b['display']['width'],height=b['display']['height'],fps=frames*1000/dt,processCoreEquivalent=b['nativePerformance'].get('processCpuPercentCoreEquivalent',0)/100,swapMsPerFrame=delta('swap'),pollCallbacksMsPerFrame=delta('pollIncludingJavaCallbacks'),uploadMsPerFrame=delta('uploadApi'),drawApiMsPerFrame=delta('drawApi'),wsiCompletionWaitMsPerFrame=(b['wsiPresentation']['gpuCompletionWaitNs']-a['wsiPresentation']['gpuCompletionWaitNs'])/max(1,frames)/1e6))
  extents=[]
  for t in telemetry:
   v=t['videoOutput'];key=(v['scanoutWidth'],v['scanoutHeight'])
   if key not in [(x['scanoutWidth'],x['scanoutHeight'])for x in extents] and v.get('acknowledgedFlips',0)>1:extents.append(dict(elapsedMs=t['elapsedMs'],**v))
  pools=[x['memoryPools']for x in telemetry if x['memoryPools']['canaries']];gpu=telemetry[-1]['gpuDriverBudget']
  sessions.append(dict(runId=r['runId'],buildId=r['buildId'],receipt=bind(p),titleSeconds=next(x['elapsedMs']/1000 for x in r['phases']if x['phase']=='title'),entries=entries,spawnPreparationMs=[int(x)for x in re.findall(r'Time elapsed: (\d+) ms',log)],normalExit=r['normalExitEvidence'],f2ScreenshotSaved='Saved screenshot as 2026-10-22_15.03.06.png'in log,f2UnsupportedProcessError='Caused by: java.lang.Error: Orbis is not a supported OS platform.'in log,saveAllDimensions='All dimensions are saved'in log,actualC1=r['actualGameC1MethodObserved'],nativeFaultBytes=r['faultBytes'],allowedCores=max(x['observedAllowedCores']for x in pools),processorCap=4,heapMiB=1536,minLargestDirectFreeBytes=min(x['directLargestFreeBytes']for x in pools),minFlexibleFreeBytes=min(x['flexibleAvailableBytes']for x in pools),directCapacityBytes=pools[0]['directCapacityBytes'],vkPeakBytes=gpu['vkAllocationPeakBytes'],vkAllocationFailures=gpu['allocationFailures'],extentsWithRealFlipAcknowledgments=extents,worldIntervals=world_intervals,matchedSceneBenchmark=False))
 preserved=ROOT/'artifacts/minecraft-c1-1.77-preserved-v1.json';saved=json.loads(preserved.read_text(encoding='utf-8'));pngs=[]
 for row in saved['backupFiles']:
  if '/screenshots/'in row['remote']:
   p=Path(row['local']['path']);assert bind(p)==row['local'];data=p.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n';pngs.append(dict(remote=row['remote'],file=row['local'],width=struct.unpack('>I',data[16:20])[0],height=struct.unpack('>I',data[20:24])[0]))
 result=dict(schema=1,status='physical_177_sessions_separately_preserved_and_analyzed',sessions=sessions,screenshots=pngs,preservation=bind(preserved),analyzer=bind(__file__),heap2GiBSafe=False,nativeAllocatorResidentMeasurementAvailable=False,scope='Real PS4 observations; Java world/player polling has two-second resolution. GC deltas cover sampled windows, not full loads. CPU call timings overlap. No matched-resolution speedup or future-build improvement claimed.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 for s in sessions:print(json.dumps({k:s[k]for k in ['runId','titleSeconds','spawnPreparationMs','normalExit','minLargestDirectFreeBytes','vkPeakBytes','vkAllocationFailures']}));print('entries',[(x['loadingToWorldSeconds'],x['sampledGcDeltaMs'],x['sampledGcWindowMs'])for x in s['entries']])
if __name__=='__main__':main()
