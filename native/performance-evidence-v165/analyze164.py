"""Phase-specific 1.64 findings from SHA-bound preserved console bytes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, statistics

ROOT=Path(__file__).resolve().parents[2]
RECEIPT=Path('D:/PS4-Java-Builds/minecraft-console-1.64/run-20261021T222249136418Z/console-receipt.json')
def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def require(c,m):
    if not c:raise ValueError(m)
def tagged(text,prefix):
    result=[]
    for i,line in enumerate(text.splitlines()):
        at=line.find(prefix+' {')
        if at>=0:
            value=json.loads(line[at+len(prefix)+1:]);value['line']=i+1;result.append(value)
    return result
def weighted_cpu(rows):
    samples={r['nativePerformance']['sampleCount']:r['nativePerformance'] for r in rows if r['nativePerformance'].get('processDeltaValid')}
    wall=sum(r['intervalUs'] for r in samples.values());cpu=sum(r['processCpuDeltaUs'] for r in samples.values())
    require(wall>0,'No valid CPU duration')
    return dict(samples=len(samples),wallUs=wall,cpuUs=cpu,coreEquivalents=cpu/wall,notPerThreadAttribution=True)
def main():
    receipt=json.loads(RECEIPT.read_text(encoding='utf-8'))
    require(receipt['buildId']=='5d69b3be-f47b-4aae-b16a-825d25f768ce','Wrong build')
    for row in receipt['files']:require(bind(row['path'])==row,'Changed raw input')
    def file(suffix):
        matches=[x for x in receipt['files'] if x['path'].endswith(suffix)]
        require(len(matches)==1,'Absent/ambiguous '+suffix);return Path(matches[0]['path'])
    game=file('-minecraft.log').read_text(encoding='utf-8')
    metrics=tagged(game,'REAL_MINECRAFT_METRIC');wm=tagged(game,'REAL_MINECRAFT_WORLD_METRIC');threads=tagged(game,'REAL_MINECRAFT_THREAD')
    native=[json.loads(l) for l in file('-telemetry.jsonl').read_text().splitlines()]
    pre=json.loads(file('-pregame.json').read_text());recovery=json.loads(file('-diagnostic-recovery.json').read_text())
    title=next(m for m in metrics if m['titleObserved']);before=[m for m in metrics if m['line']<title['line']]
    # The original button is queued immediately after stable-title recognition.
    # Its blocking synchronous callback prevents independent steady menu samples.
    stable=next(i+1 for i,l in enumerate(game.splitlines()) if 'actual_title_screen_stable_no_loading_overlay' in l)
    request=next(i+1 for i,l in enumerate(game.splitlines()) if 'original_demo_button_request_queued' in l)
    menu=[m for m in metrics if stable<m['line']<request]
    load=[m for m in wm if m['phase']=='world-loading'];a,b=load[0],load[-1]
    loading_native=[m for m in native if 700000<=m['elapsedMs']<=840000]
    na,nb=loading_native[0],loading_native[-1];frames=nb['frames']-na['frames'];duration=nb['elapsedMs']-na['elapsedMs']
    require(frames>0 and duration>0,'No completed loading frames')
    server=[m for m in threads if m['name']=='Server thread'];workers=[m for m in threads if m['name'].startswith('Worker-Main-') and m['elapsedMs']>=673090]
    bench=[]
    for line in file('-cpu-benchmarks.jsonl').read_text().splitlines():
        prefix,_,body=line.partition(' ')
        if body.startswith('{'):bench.append(dict(type=prefix,actual=json.loads(body)))
    proof=pre['jitExecutionProof'];bits=pre['cpuBenchmarks']
    require(proof['code']==0 and proof['generatedCodeExecuted'] and proof['checks']==100 and proof['executions']==121,'RX proof failed')
    require(bits['code']==0 and bits['rawBitsChecks']==[96,96] and bits['checksum']==[9516446150656]*2,'Bitcast A/B failed')
    pdelta={}
    for key in ('swap','pollIncludingJavaCallbacks','drawApi','uploadApi','syncApi','cursor','trace','fsyncAllIncludingGameFiles'):
        x,y=na['profileCpuWallCalls'][key],nb['profileCpuWallCalls'][key]
        require(y['calls']>=x['calls'] and y['microseconds']>=x['microseconds'],'Counter regression')
        pdelta[key]=dict(calls=y['calls']-x['calls'],microseconds=y['microseconds']-x['microseconds'],msPerFrame=(y['microseconds']-x['microseconds'])/1000/frames)
    baseline=ROOT/'artifacts/minecraft-performance-1.63-phase-correct-v1.json'
    old=json.loads(baseline.read_text(encoding='utf-8'))['candidate']
    result=dict(schema=1,status='phase_specific_console_analysis_not_gameplay_certification',createdUtc=datetime.now(timezone.utc).isoformat(),analyzer=bind(__file__),receipt=bind(RECEIPT),rawFiles=receipt['files'],packageSha256=receipt['packageSha256'],buildId=receipt['buildId'],runId='1909161',firstTitleJavaBridgeBoundsMs=[before[-1]['elapsedMs'],title['elapsedMs']],nativeFirstTitleMs=recovery['interactiveSession']['firstTitleMs'],steadyMenuSamples=menu,menuFpsComparable=False,menuLimitation='Automatic button queued at stable title; later title flags/FPS are historical during a 126.607-second synchronous callback. No uncontaminated steady-menu interval.',worldMetrics=load,loadingDurationMs=b['elapsedMs']-a['elapsedMs'],gcTimeDeltaMs=b['gcTimeMs']-a['gcTimeMs'],gcTimeFraction=(b['gcTimeMs']-a['gcTimeMs'])/(b['elapsedMs']-a['elapsedMs']),peakSampledLoadingHeapBytes=max(m['heapUsedBytes'] for m in load),serverSamples=server,workerSamples=workers,serverFinding='RUNNABLE RSA at 642986ms, then WAITING on CompletableFuture.join in server-level construction at all seven 673090..853395ms samples. Two workers remain RUNNABLE in changing noise/biome stacks. This is sampled compute activity, not proof of chunk completion or absence of every deadlock.',spawnChunkNotifications=[m['progress'] for m in load],worldAndPlayerObserved=False,loadingNativeWindow=dict(startMs=na['elapsedMs'],endMs=nb['elapsedMs'],frames=frames,durationMs=duration,fps=frames*1000/duration,msPerFrame=duration/frames,processCpu=weighted_cpu(loading_native),apiWall=pdelta),executionProof=proof,javaBenchmarks=bench,rawBitSpeedRatio=bits['rawRoundtripNs'][0]/bits['rawRoundtripNs'][1],bufferSpeedRatio=bits['directBufferPutFloatNs'][0]/bits['directBufferPutFloatNs'][1],reportedProcessors=sorted({m['reportedProcessors'] for m in wm}),shutdown=recovery,baseline=bind(baseline),comparison=dict(baselineFirstTitleBounds=old['firstTitleBounds'],baselineMenu=old['menu'],baselineLoadingFps=old['steadyLoadingNativeProfile']['completedFrameRate'],baselineProcessors=1,candidateProcessors=3,noControlledSpeedupClaim=True),limitations=['Java and native elapsed times have different origins; no direct subtraction between them.', 'Process CPU is self-process aggregate, not server or worker CPU.', 'Native call-wall categories overlap and do not measure GPU busy time.', 'Name-filtered native thread counters are incomplete and not PID-certified; not used for per-thread conclusions.', 'Zero bitcast A/B is synthetic and ordered, not a whole-game speedup or working C1.', '0 completed spawn notifications before recovery does not establish no computation or a permanent hang.'])
    out=ROOT/'artifacts/minecraft-performance-1.64-outcome-v1.json';require(not out.exists(),'Immutable output exists');out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(out),titleBounds=result['firstTitleJavaBridgeBoundsMs'],loadingFps=result['loadingNativeWindow']['fps'],processCores=result['loadingNativeWindow']['processCpu']['coreEquivalents'],gcPercent=100*result['gcTimeFraction'],rawBitRatio=result['rawBitSpeedRatio'],bufferRatio=result['bufferSpeedRatio'],exitCode=recovery['exitCode'])))
if __name__=='__main__':main()
