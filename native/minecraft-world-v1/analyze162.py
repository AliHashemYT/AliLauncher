"""Bind the actual162 Java world-entry failure and measured menu samples."""
from pathlib import Path
import hashlib,json,re,statistics,collections
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
p=Path('D:/PS4-Java-Builds/minecraft-console-1.62/run-20261021T094438970659Z/console-receipt.json');r=json.loads(p.read_text())
for row in r['files']:assert bind(row['path'])==row
base=p.parent;run='1709408';prefix=base/('v162-'+run)
log=Path(str(prefix)+'-minecraft.log').read_text();trace=[json.loads(x) for x in Path(str(prefix)+'-trace.jsonl').read_text().splitlines()]
exit=json.loads(Path(str(prefix)+'-minecraft-exit.json').read_text());native=[json.loads(x) for x in Path(str(prefix)+'-telemetry.jsonl').read_text().splitlines()]
metrics=[json.loads(m[1]) for line in log.splitlines() if (m:=re.search(r'REAL_MINECRAFT_METRIC (\{.*\})',line))]
title=[m for m in metrics if m['titleObserved']];assert len(title)==5
assert 'java.lang.NoClassDefFoundError: java/awt/image/RenderedImage' in log and 'java.lang.ClassNotFoundException: java.awt.image.RenderedImage' in log
assert exit['minecraftStartup']['vmExitCode']==-1 and exit['requestedExitCode']==-1 and not exit['minecraftStartup']['phaseError']
assert Path(str(prefix)+'-fault.json').read_bytes()==b'' and not any(x.get('operation')=='startup-unresponsive-recovery' for x in trace)
assert trace[-1]==dict(operation='shell-exit-request',stage=6,code=-1)
calls=sum(x.get('operation')=='after-sceGnmAreSubmitsAllowed' and x.get('code')==1 for x in trace)
result=dict(schema=1,status='real_ps4_world_entry_java_class_resolution_failure',appVersion='1.62',buildId=r['buildId'],runId=run,receipt=bind(p),receiverCorrection=bind(ROOT/'artifacts/minecraft-console-receiver-1.62-v3.json'),gameLog=bind(Path(str(prefix)+'-minecraft.log')),telemetry=bind(Path(str(prefix)+'-telemetry.jsonl')),trace=bind(Path(str(prefix)+'-trace.jsonl')),exit=bind(Path(str(prefix)+'-minecraft-exit.json')),source=bind(__file__),failureClass='java/lang/NoClassDefFoundError',missingClass='java/awt/image/RenderedImage',trigger='Play Demo World loads MinecraftServer; its optional server-icon ImageIO methods reference image types during class verification.',javaCrashTime='2026-10-21 09:38:56',requestedExitCode=-1,nativeFatalSignalObserved=False,watchdogExpired=False,outOfMemoryObserved=False,worldAndPlayerObserved=False,nativeGameplayVerified=False,menuUserReportedResponsive=True,invisibleCursorUserReported=True,titleFrameSamples=title,titleFpsMin=min(x['minecraftFps'] for x in title),titleFpsMax=max(x['minecraftFps'] for x in title),titleFpsMean=statistics.mean(x['minecraftFps'] for x in title),titleFrameTimeMsMean=statistics.mean(x['minecraftFrameTimeNs']/1e6 for x in title),titleHeapUsedBytesMax=max(x['heapUsedBytes'] for x in title),renderThreadSynchronousSuccessfulSubmitTraceWrites=calls,performanceAttribution='Measured menu FPS and frame duration. The existing trace source fsyncs every retained submit record; its actual time fraction, GL/present/poll/GC/Java fractions were not instrumented in162 and must not be fabricated.',runtime='OpenJDK17 Zero interpreter; ActiveProcessorCount=1; SerialGC',renderer='zink / Vulkan1.3 PS4 Liverpool RADV ORBIS / Mesa26.3',nativeHardwareProofAlreadyRuns=True,softwareRasterizerReported=False,softwareFallbackInFinalLink=False,inputs=r['files'])
target=ROOT/'artifacts/minecraft-world-1.62-blocked.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','titleFpsMean','titleFrameTimeMsMean','renderThreadSynchronousSuccessfulSubmitTraceWrites')}))
