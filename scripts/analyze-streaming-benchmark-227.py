"""Analyze archived sanitized logs. Per-method totals overlap; camera visibility is not inferred.
python scripts/analyze-streaming-benchmark.py <collection dir> <absent report.json>
"""
from pathlib import Path
import json,re,sys,math,hashlib
collection=Path(sys.argv[1]).resolve();target=Path(sys.argv[2]).resolve();assert not target.exists()
def bind(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def distribution(values):
 values=sorted(v for v in values if isinstance(v,(float,int))and v>=0)
 if not values:return dict(count=0)
 return dict(count=len(values),mean=sum(values)/len(values),p50=values[math.ceil(len(values)*.5)-1],p95=values[math.ceil(len(values)*.95)-1],p99=values[math.ceil(len(values)*.99)-1],worst=values[-1])
reports=[]
for directory in sorted(collection.iterdir()):
 if not directory.is_dir():continue
 games=[p for p in directory.glob('v2*-minecraft.log') if re.fullmatch(r'v(?:20[456789]|21[0123456789]|22[01234567])-[0-9]+-minecraft\.log',p.name)]
 if not games:continue
 assert len(games)==1,'Ambiguous game producer in one run directory'
 game=games[0];version=game.name.split('-')[0];text=game.read_text(encoding='utf-8',errors='replace');parsed={key:[]for key in ['BLOCK_TRACE','CHUNK_TRACE','FRAME_WINDOW','CHUNK_PROFILE','CHUNK_PROFILE_META','FABRIC_NAME_CACHE','MESH_QUEUE','GPU_STORAGE']};bad=0
 for line in text.splitlines():
  match=re.search(r'('+ '|'.join(parsed)+r') (\{.*)',line)
  if not match:continue
  try:parsed[match[1]].append(json.loads(match[2]))
  except json.JSONDecodeError:bad+=1
 stages={}
 for row in parsed['CHUNK_PROFILE']:stages[row['stage']]=row
 loader=re.search(r'ORBIS_INSTANCE_MODE loader=(\w+)',text);policy=re.search(r'ORBIS_STREAM_POLICY meshWorkers=(\d+) asyncNearby=(\w+)',text)
 last=[]
 for e in directory.glob(version+'-*-minecraft-exit.json'):
  try:last.append(json.loads(e.read_text()))
  except json.JSONDecodeError:pass
 exit=last[-1]if last else {}
 breaks=[r for r in parsed['BLOCK_TRACE']if r.get('kind')==23 and r.get('successfulClientResult')]
 valid=[r for r in breaks if 0<=r.get('meshBeginFromActionUs',-1)<=r.get('meshCompleteFromActionUs',-1)<=r.get('activationFromActionUs',-1)<=r.get('nextFrameFromActionUs',-1)]
 extents=[];telemetry=[]
 for file in directory.glob(version+'-*-telemetry.jsonl'):
  for line in file.read_text(errors='replace').splitlines():
   try:row=json.loads(line)
   except json.JSONDecodeError:continue
   telemetry.append(row)
   current=row.get('renderExtents',{})
   dimensions={k:current.get(k) for k in ['windowWidth','windowHeight','glfwFramebufferWidth','glfwFramebufferHeight','eglSurfaceWidth','eglSurfaceHeight']}
   if current.get('queryValid') and (not extents or extents[-1]['dimensions']!=dimensions):extents.append(dict(elapsedMs=row.get('elapsedMs'),dimensions=dimensions))
 reports.append(dict(runId=directory.name,game=bind(game),loader=loader[1]if loader else None,meshWorkers=int(policy[1])if policy else None,asyncNearby=policy[2]if policy else None,requestedExitCode=exit.get('requestedExitCode'),successfulLogicalBreaks=[r for r in parsed['BLOCK_TRACE']if r.get('kind')==23 and r.get('successfulClientResult')],blockClientCallUs=distribution(r.get('clientCallUs')for r in parsed['BLOCK_TRACE']if r.get('kind')==23 and r.get('successfulClientResult')),blockToNextFrameUs=distribution(r.get('nextFrameFromActionUs')for r in parsed['BLOCK_TRACE']if r.get('kind')==23 and r.get('successfulClientResult')),blockWorstFrameBodyUs=distribution(r.get('worstFrameBodyUs')for r in parsed['BLOCK_TRACE']),chunkRequestToNextFrameUs=distribution(r.get('requestToNextFrameUs')for r in parsed['CHUNK_TRACE']),frameWindows=parsed['FRAME_WINDOW'],stageRankingByInclusiveThreadCpu=sorted(stages.values(),key=lambda v:v.get('threadCpuNs',0),reverse=True),lastProfileMetadata=parsed['CHUNK_PROFILE_META'][-1:]or None,mappingCache=parsed['FABRIC_NAME_CACHE'][-1:]or None,allocationFailures=exit.get('gpuDriverBudget',{}).get('allocationFailures'),coordinatesAndTimingsAreCorrelationNotPixels=True,presentAcknowledgmentsRemainSeparate=True,snapshotAndRouteMatchRequireBenchmarkReceiptAndUserTest=True,badJsonRecords=bad))
 legacyProgress=[]
 for match in re.finditer(r'LEGACY189_PROGRESS elapsedMs=(\d+) swaps=(\d+) heapUsed=(\d+) heapCommitted=(\d+) heapMax=(\d+)([^\r\n]*)',text):
  legacyProgress.append(dict(elapsedMs=int(match[1]),swaps=int(match[2]),heapUsed=int(match[3]),heapCommitted=int(match[4]),heapMax=int(match[5]),details=match[6].strip()))
 reports[-1].update(legacyProgress=legacyProgress,legacyThreadSamples=[line for line in text.splitlines()if line.startswith('LEGACY189_THREAD ')],legacyTransitions=[line for line in text.splitlines()if line.startswith('LEGACY189_TRANSITION ')],legacyOrphanShutdownRecoveries=text.count('orphan_stop_task_after_server_termination completing_original_task'),persistentMissingGeometryRequiresUserObservation=True)
 reports[-1].update(producer=version,chronologicalBreakCorrelations=len(valid),blockToNextFrameUs=distribution(r['nextFrameFromActionUs']for r in valid),excludedMissingOrNonmonotonicBreakCorrelations=len(breaks)-len(valid),meshQueueWindows=parsed['MESH_QUEUE'],renderExtentChanges=extents,meshWorkerCountsObserved=sorted(set(map(int,re.findall(r'Started (\d+) worker threads',text)))),legacyV204WorstFrameBodyMayIncludeFollowingThreeSeconds=version=='v204')
 allocation_counts=[r.get('gpuDriverBudget',{}).get('allocationFailures')for r in telemetry]+[exit.get('gpuDriverBudget',{}).get('allocationFailures')]
 allocation_counts=[n for n in allocation_counts if isinstance(n,int)]
 reports[-1].update(allocationFailures=max(allocation_counts)if allocation_counts else None,allocationFailureEvidence='maximum_available_cumulative_counter_exit_or_sample;_missing_is_unknown',exitRecordPresent=bool(last),gpuStorageWindows=parsed['GPU_STORAGE'],glErrorMessageCounts={k:sum(k in line for line in text.splitlines())for k in ['GL_OUT_OF_MEMORY','GL_INVALID_VALUE','GL_INVALID_FRAMEBUFFER_OPERATION']},telemetrySamples=len(telemetry))
target.write_text(json.dumps(dict(schema=1,collection=bind(collection/'receipt.json'),reports=reports,readOnly=True,noSpeedupAutomaticallyClaimed=True,frameWindowsAreDifferentSamplesNotASingleWholeRunPercentile=True),indent=2)+'\n',encoding='utf-8');print(target)
