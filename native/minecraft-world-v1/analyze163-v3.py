"""Summarize a hash-verified163 receipt without inventing exclusive CPU/GPU shares."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,re,statistics
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def summarize(samples,field):
 values=[s[field] for s in samples if type(s.get(field)) in (int,float) and s[field]>=0]
 return dict(samples=len(values),minimum=min(values),mean=statistics.mean(values),maximum=max(values)) if values else None
def main():
 ap=argparse.ArgumentParser();ap.add_argument('receipt');ap.add_argument('--run');args=ap.parse_args();path=Path(args.receipt).resolve();r=json.loads(path.read_text())
 assert binding(r['delivery']['path'])==r['delivery'];delivery=json.loads(Path(r['delivery']['path']).read_text());assert delivery['appVersion']=='1.63' and delivery['buildId']==r['buildId'] and delivery['package']['sha256']==r['packageSha256']
 runs={str(row['runId']) for row in r['runs']};assert runs and (args.run in runs if args.run else len(runs)==1),'Select --run explicitly for multiple captured runs';run=args.run or next(iter(runs))
 files={}
 for row in r['files']:
  assert binding(row['path'])==row,'Changed captured console evidence';files[Path(row['path']).name]=Path(row['path'])
 prefix='v163-'+run+'-'
 game=files[prefix+'minecraft.log'];telemetry=files[prefix+'telemetry.jsonl'];trace=files[prefix+'trace.jsonl'];exitfile=files.get(prefix+'minecraft-exit.json');fault=files.get(prefix+'fault.json')
 text=game.read_text(errors='replace');native=[json.loads(s) for s in telemetry.read_text().splitlines() if s.strip()];traces=[json.loads(s) for s in trace.read_text().splitlines() if s.strip()]
 metrics=[json.loads(m[1]) for line in text.splitlines() if (m:=re.search(r'REAL_MINECRAFT_METRIC (\{.*\})',line))]
 title=[s for s in metrics if s.get('titleObserved') is True and s.get('worldAndPlayerPresent') is False];world=[s for s in metrics if s.get('worldAndPlayerPresent') is True]
 intervals=[]
 for a,b in zip(native,native[1:]):
  delta=b.get('elapsedMs',0)-a.get('elapsedMs',0);frames=b.get('frames',0)-a.get('frames',0);x=a.get('profileCpuWallCalls');y=b.get('profileCpuWallCalls')
  if delta<=0 or frames<0 or not isinstance(x,dict) or not isinstance(y,dict):continue
  row=dict(startElapsedMs=a['elapsedMs'],endElapsedMs=b['elapsedMs'],completedFrames=frames,completedFramesPerSecond=frames*1000/delta,worldEverSeenByIntervalEnd=b.get('worldAndPlayerObserved') is True,callWallTime={},scope='Overlapping cumulative call durations including waits; not exclusive CPU shares or GPU busy time.')
  for key,value in y.items():
   prev=x.get(key)
   if isinstance(value,dict) and isinstance(prev,dict) and all(type(value.get(k)) is int and type(prev.get(k)) is int and value[k]>=prev[k] for k in ('calls','microseconds')):
    calls=value['calls']-prev['calls'];us=value['microseconds']-prev['microseconds'];row['callWallTime'][key]=dict(calls=calls,microseconds=us,millisecondsPerCompletedFrame=us/1000/frames if frames else None)
  intervals.append(row)
 exitdata=json.loads(exitfile.read_text()) if exitfile and exitfile.stat().st_size else None
 exceptions=re.findall(r'(?:Caused by: )?(?:java\.[\w.$]+(?:Exception|Error))(?::[^\r\n]*)?',text)
 status=dict(schema=1,status='hash_verified_console_measurements_not_a_gameplay_certification',appVersion='1.63',buildId=r['buildId'],runId=run,receipt=binding(path),analyzer=binding(__file__),javaSamples=len(metrics),javaTitleFps=summarize(title,'minecraftFps'),javaTitleFrameTimeNs=summarize(title,'minecraftFrameTimeNs'),javaWorldFps=summarize(world,'minecraftFps'),javaWorldFrameTimeNs=summarize(world,'minecraftFrameTimeNs'),heapUsedBytes=summarize(metrics,'heapUsedBytes'),worldAndPlayerObservedInSamples=bool(world),worldAndPlayerObservedInNativeState=any(s.get('worldAndPlayerObserved') is True for s in native),savedAllDimensionsLogObserved='All dimensions are saved' in text and all('ThreadedAnvilChunkStorage ('+dimension+'): All chunks are saved' in text for dimension in ('Demo_World','DIM-1','DIM1')),stoppingLogObserved='Stopping!' in text,watchdogRecoveryObserved=any(s.get('operation')=='startup-unresponsive-recovery' for s in traces),nativeFaultFileNonempty=bool(fault and fault.stat().st_size),possibleJavaExceptions=exceptions[-20:],exit=exitdata,intervalCallWallMeasurements=intervals,rawJavaMetrics=metrics,nativeGameplayVerified=False,sustainedUsablePerformanceVerified=False,scope='World/player and save-log observations are evidence only. User controls/save-reload, complete receiver gates and sustained performance still require assessment. Do not sum overlapping timers or label all unmeasured time Java. Existing 162 histogram includes loading frames; use phase-filtered Java and raw interval native values.',inputs=list(r['files']))
 out=Path('D:/PS4-Java-Builds/minecraft-performance-1.63')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);target=out/'analysis.json';target.write_text(json.dumps(status,indent=2)+'\n');print(json.dumps(dict(report=str(target),worldAndPlayerObserved=status['worldAndPlayerObservedInSamples'],titleFps=status['javaTitleFps'],worldFps=status['javaWorldFps'],nativeFault=status['nativeFaultFileNonempty'],watchdog=status['watchdogRecoveryObserved'])),flush=True)
if __name__=='__main__':main()
