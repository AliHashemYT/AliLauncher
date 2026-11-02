from pathlib import Path
import json,re,os
from common import ROOT,bind
target=ROOT/'artifacts/minecraft-c1-1.83-outcome-v1.json';assert not target.exists()
p=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.83/run-20261022T222022662791Z/receipt.json');r=json.loads(p.read_text());assert not r['errors']and not r['collectionErrors']and all(x['stable']for x in r['snapshots'])
assert r['actual2GiBHotspotFlagObserved']and r['over1536MiBLiveSetVerified']and r['normalExitEvidence']and r['actualGameC1MethodObserved']
files=[Path(x['path'])for x in r['files']]
for row in r['files']:assert bind(row['path'])==row
log=next(x for x in files if x.name.endswith('minecraft.log')).read_text();t=r['telemetry']
def parsed(marker):return [json.loads(line.split(marker,1)[1])for line in log.splitlines()if marker+'{'in line]
stages=parsed('CHUNK_PROFILE ');java=parsed('REAL_MINECRAFT_METRIC ');meta=parsed('CHUNK_PROFILE_META ')
world=next(x['elapsedMs']for x in r['phases']if x['phase']=='world');loading=next(x['elapsedMs']for x in r['phases']if x['phase']=='world-loading');end=next(x['elapsedMs']for x in r['phases']if x['phase']=='title'and x['elapsedMs']>world)
a={x['stage']:x for x in stages if x['elapsedMs']<=world};z={x['stage']:x for x in stages if x['elapsedMs']<=end};rank=[]
for k,v in z.items():
 before=a.get(k,{});n=v['completed']-before.get('completed',0)
 if n:rank.append(dict(stage=k,methodCalls=n,threadCpuSeconds=(v['threadCpuNs']-before.get('threadCpuNs',0))/1e9,inclusiveCallWallSeconds=(v['syncElapsedNs']-before.get('syncElapsedNs',0))/1e9))
wt=[x for x in t if world<=x['elapsedMs']<end];first,last=wt[0],wt[-1];cpu0=first['nativePerformance'];cpu1=last['nativePerformance'];wall=(last['elapsedMs']-first['elapsedMs'])/1000
cpu=(cpu1['processUserCpuUs']+cpu1['processSystemCpuUs']-cpu0['processUserCpuUs']-cpu0['processSystemCpuUs'])/1e6
jm=[x for x in java if world<=x['elapsedMs']<end]
fpsFrames=sum(x['intervalFrames']for x in wt);fpsMs=sum(x['intervalMs']for x in wt)
session=dict(runId=r['runId'],receipt=bind(p),files=r['files'],heapExperimentRecords=r['heapExperimentRecords'],actualHotspot2GiBFlag=True,live1664MiBVerified=True,titleSeconds=r['phases'][0]['elapsedMs']/1000,worldEntriesObserved=1,entrySeconds=(world-loading)/1000,spawnPreparationMs=[int(n)for n in re.findall(r'Time elapsed: (\d+) ms',log)],observedWorldSeconds=(end-world)/1000,
 normalSavedExit=r['normalExitEvidence']and'All dimensions are saved'in log,saveReopenUserReport='reopen the saved world',secondEntryObserved=False,pcLanPeerJoinObserved=False,nonzeroAudioPcm=r['nonzeroAudioPcmObserved'],audibilityIndependentlyVerified=False,
 minimumDirectFreeAcrossSpansBytes=min(x['physicalMemoryCensus']['directFreeBytesAcrossSpans']for x in t),minimumLargestDirectSpanBytes=min(x['physicalMemoryCensus']['directLargestObservedBytes']for x in t),peakTrackedPhysicalDirectBytes=max(x['physicalMemoryCensus']['trackedDirectPeakBytes']for x in t),
 allPoolScansComplete=all(x['physicalMemoryCensus']['complete']and x['physicalMemoryCensus']['canaries']for x in t),allocationFailures=max(x['physicalMemoryCensus']['failureCount']for x in t),gpuAllocationFailures=max(x['gpuDriverBudget']['allocationFailures']for x in t),native1080=t[-1]['renderExtents'],lastRollingOverlay=t[-1]['frameOverlay'],
 weightedReportedIntervalFps=fpsFrames*1000/fpsMs,weightedFpsScope='World-tagged10s windows may straddle entry; not a pure fixed-route benchmark',processCpuCoreEquivalents=cpu/wall,
 worldGcObservedDeltaMs=jm[-1]['gcCollectionTimeMs']-jm[0]['gcCollectionTimeMs'],maximumJavaUsedBytes=max(x['heapUsedBytes']for x in java),chunkStageIntervalRanked=sorted(rank,key=lambda x:x['threadCpuSeconds'],reverse=True),
 cumulativeChunkObserverOverheadNs=meta[-1]['hookOverheadNs'],nativeDriverLast=last['gpuDriverBudget'])
result=dict(schema=1,status='physical183_actual2GiB_live_set_and_one_saved_gameplay_run_preserved_not_unbounded_safety_certification',sessions=[session],saveBackup=bind(ROOT/'artifacts/minecraft-c1-1.83-preserved-v1.json'),kernelCapture=bind('D:/PS4-Java-Builds/minecraft-c1-console-1.83/klog-20261022T222035094624Z/receipt.json'),source=bind(__file__),heap2560MiBApproved=False,scope='About4minutes world/player observed, normal save and exit; user confirms reopening but this collected session contains one entry. LAN join and repeat-run memory stability not established. Physical mapped/scanout arena bytes are subsets, not additive per-resource GPU residency.')
target.write_text(json.dumps(result,indent=2)+'\n')
for x in files+[p,target]:
 if x.stat().st_mode&0o222:os.chmod(x,0o444)
print(json.dumps(dict(report=str(target),entrySeconds=session['entrySeconds'],worldSeconds=session['observedWorldSeconds'],minimumDirectFreeMiB=session['minimumDirectFreeAcrossSpansBytes']/1048576,weightedFps=session['weightedReportedIntervalFps'],cpuCores=session['processCpuCoreEquivalents'])))
