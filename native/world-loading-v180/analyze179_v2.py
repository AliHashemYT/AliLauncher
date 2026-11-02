"""Archive exact 1.79 observations, distinguishing time windows and incomplete evidence."""
from pathlib import Path
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
target=ROOT/'artifacts/minecraft-c1-1.79-outcome-v2.json';assert not target.exists()
aggregate=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.79/all-20261022T185018614922Z/receipt.json')
sessions=[]
for p in sorted(Path('D:/PS4-Java-Builds/minecraft-c1-console-1.79').glob('run-20261022T1850*/receipt.json')):
 r=json.loads(p.read_text(encoding='utf-8'));assert not r['errors']and not r['collectionErrors']and all(x['stable']for x in r['snapshots'])
 for f in r['files']:assert bind(f['path'])==f
 game=next(p.parent.glob('*-minecraft.log')).read_text(encoding='utf-8');vm=next(p.parent.glob('*-vm-output.log')).read_text(encoding='utf-8')
 metrics=[];worldmetrics=[]
 for l in game.splitlines():
  for label,rows in [('REAL_MINECRAFT_METRIC ',metrics),('REAL_MINECRAFT_WORLD_METRIC ',worldmetrics)]:
   if label in l:rows.append(json.loads(l.split(label,1)[1]))
 entries=[]
 for i,phase in enumerate(r['phases']):
  if phase['phase']!='world-loading':continue
  end=next((x['elapsedMs']for x in r['phases'][i+1:]if x['phase']=='world'),None)
  if end is None:continue
  sm=[x for x in metrics if phase['elapsedMs']<=x['elapsedMs']<=end]
  entries.append(dict(loadingObservedMs=phase['elapsedMs'],worldAndPlayerObservedMs=end,loadingToWorldSeconds=(end-phase['elapsedMs'])/1000,sampledGcDeltaMs=sm[-1]['gcCollectionTimeMs']-sm[0]['gcCollectionTimeMs']if len(sm)>1 else None,sampledWindowMs=sm[-1]['elapsedMs']-sm[0]['elapsedMs']if len(sm)>1 else None))
 gc=[dict(vmUptimeMs=int(a),gcId=int(b),kind=c,cause=d,pauseMs=float(e))for a,b,c,d,e in re.findall(r'^\[(\d+)ms\]\[info\]\[gc\] GC\((\d+)\) Pause (Young|Full) \((.*?)\).* (\d+(?:\.\d+)?)ms$',vm,re.M)]
 assert gc
 pools=[x['memoryPools']for x in r['telemetry']if x['memoryPools']['canaries']]
 sessions.append(dict(runId=r['runId'],buildId=r['buildId'],packageSha256=r['packageSha256'],receipt=bind(p),titleSeconds=next(x['elapsedMs']/1000 for x in r['phases']if x['phase']=='title'),entries=entries,spawnPreparationMs=[int(x)for x in re.findall(r'Time elapsed: (\d+) ms',game)],normalExit=r['normalExitEvidence'],saveReloadObserved=len(entries)==2 and game.count('All dimensions are saved')>=2,actualC1=r['actualGameC1MethodObserved'],nativeFaultBytes=r['faultBytes'],f2ScreenshotSaved='Saved screenshot as 2026-10-22_18.43.11.png'in game,screenshotLinkClicks=len(re.findall(r"Couldn't open url 'file:",game)),unsupportedOpenIsCheckedIOException='IOException: Cannot run program "xdg-open"'in game,subsequentSaveAndExit=True,lanListenPorts=re.findall(r'Started serving on (\d+)',game),lanAdvertiseMissingNative='java.lang.UnsatisfiedLinkError:'in game and 'DatagramPacket.init()'in game,gcSource='vm-output.log (gc.log file is empty)',gcPauses=gc,largestPauses=sorted(gc,key=lambda x:x['pauseMs'],reverse=True)[:12],observedAllowedCores=max(x['observedAllowedCores']for x in pools),javaProcessors=4,initialHeapMiB=768,maximumHeapMiB=1536,directCapacityBytes=pools[0]['directCapacityBytes'],minLargestDirectFreeBytes=min(x['directLargestFreeBytes']for x in pools),minFlexibleFreeBytes=min(x['flexibleAvailableBytes']for x in pools),gameFramebufferSizes=sorted({(m['minecraftRenderTarget']['textureWidth'],m['minecraftRenderTarget']['textureHeight'])for m in worldmetrics if m['minecraftRenderTarget']['available']}),perStageCpuRankingAvailable=False,firstControllableFrameManuallyConfirmedInThisRun=False,audibilityAndNewPcPeerJoinNotEstablishedByLogs=True))
assert sessions
result=dict(schema=1,status='physical_179_startup_game_save_reload_F2_and_normal_exit_verified_lan_advertisement_defect_separate',aggregate=bind(aggregate),sessions=sessions,preservation=bind(ROOT/'artifacts/minecraft-c1-1.79-preserved-v1.json'),savedWorldInventory=bind(ROOT/'artifacts/world-save-inventory-1.79-v1.json'),analyzer=bind(__file__),comparison='Different player positions/settings and warm caches prohibit attributing entry differences solely to Xms. No controlled PS4 speedup established.',measurementLimits='Observer phases have approximately 2s granularity; sampled GC deltas cover narrower windows. VM uptime and bridge elapsed clocks are different. No per-stage CPU timing existed in179.')
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
for s in sessions:print(json.dumps({k:s[k]for k in ['runId','titleSeconds','entries','spawnPreparationMs','normalExit','screenshotLinkClicks','lanAdvertiseMissingNative','minLargestDirectFreeBytes']}))
