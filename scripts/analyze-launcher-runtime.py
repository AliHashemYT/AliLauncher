"""Read already-sanitized per-run archives; distinguish sparse stack samples from CPU timing.
Usage: python scripts/analyze-launcher-runtime.py <collection directory> <absent output.json>
No network, save mutation, token collection or inferred physical pass.
"""
from pathlib import Path
from collections import Counter
import json,re,sys,zipfile,hashlib

root=Path(__file__).resolve().parents[1]
collection=Path(sys.argv[1]).resolve();output=Path(sys.argv[2]).resolve();assert not output.exists()
def bind(p):
 p=p.resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
official={}
mapping=Path('D:/PS4-Java-Builds/minecraft-launch-content-v1/mappings/client-1.20.1.txt')
for line in mapping.read_text(encoding='utf-8').splitlines():
 if line and not line[0].isspace() and not line.startswith('#'):
  match=re.fullmatch(r'(.+) -> (.+):',line)
  if match:official[match[2]]=match[1]
seed=json.loads((root/'artifacts/fabric-resource-pool-1.94-v1.json').read_text())
intermediary=Path(seed['packageRoot'])/'runtime/fabric/intermediary-1.20.1.jar'
with zipfile.ZipFile(intermediary)as z:tiny=z.read('mappings/mappings.tiny').decode('utf-8').splitlines()
header=tiny[0].split('\t');namespaces=header[1:]if header[0]=='v1'else header[3:];assert namespaces==['official','intermediary']
names={}
for line in tiny[1:]:
 row=line.split('\t')
 if row[0]in ['c','CLASS']:names[row[2].replace('/','.')]=official.get(row[1],row[1]).replace('/','.')
def normalize(frame):
 owner,sep,method=frame.rpartition('.')
 return names.get(owner,owner)+sep+method
def category(stack,state):
 if 'glfwSwapBuffers' in stack:return 'present_call_including_GPU_or_flip_wait'
 if 'DefaultPromise.await' in stack:return 'Netty_promise_wait'
 if state in ['WAITING','TIMED_WAITING','BLOCKED']:return 'parked_or_waiting_not_CPU_time'
 if any(n in stack for n in ['ChunkBuilderMeshingTask','ChunkRenderDispatcher','ChunkBuilder.build','ChunkRebuildTask']):return 'chunk_mesh_related'
 if any(n in stack for n in ['NoiseBasedChunkGenerator','DensityFunctions','levelgen.synth.','BiomeSource','NoiseChunk']):return 'terrain_noise_or_biome_related'
 if any(n in stack for n in ['LightEngine','LightChunk','ThreadedLevelLightEngine']):return 'lighting_related'
 if any(n in stack for n in ['RegionFile','ChunkSerializer','ChunkStorage','storage.IOWorker']):return 'chunk_storage_related'
 if any(n in stack for n in ['levelgen.feature.','levelgen.structure.']):return 'feature_or_structure_related'
 return 'other_running_sample'
results=[]
for directory in sorted(collection.iterdir()):
 if not directory.is_dir():continue
 games=list(directory.glob('*minecraft.log'));telemetry=list(directory.glob('*telemetry.jsonl'))
 if not games or not telemetry:continue
 game=games[0];samples=[];metrics=[];bad=0
 for line in game.read_text(encoding='utf-8',errors='replace').splitlines():
  match=re.search(r'(REAL_MINECRAFT_THREAD|REAL_MINECRAFT_METRIC) (\{.*)',line)
  if not match:continue
  try:row=json.loads(match[2])
  except json.JSONDecodeError:bad+=1;continue
  (samples if match[1].endswith('THREAD')else metrics).append(row)
 threads={}
 for row in samples:
  name=row['name'];stack=' | '.join(normalize(x)for x in row['stack'].split(' | '));tag=category(stack,row['state'])
  group='render'if name=='Render thread'else 'server'if name=='Server thread'else 'worker'if name.startswith(('Worker-','Chunk Render','IO-Worker','ForkJoinPool.'))else 'other_java'
  counter=threads.setdefault(group,Counter());counter[tag]+=1
 rows=[json.loads(l)for l in telemetry[0].read_text().splitlines()if l.startswith('{')];last=rows[-1]
 native=last['profileCpuWallCalls'];wsi=last['wsiPresentation'];world=[r for r in metrics if r.get('worldAndPlayerPresent')]
 results.append(dict(runId=directory.name,game=bind(game),telemetry=bind(telemetry[0]),sampleCategoryCounts={k:dict(v)for k,v in threads.items()},sampleTimes=sorted(set(r['elapsedMs']for r in samples)),sparseSamplesAreNotStageCpuOrElapsedDurations=True,methodStageProfileAvailable=any(l.startswith('CHUNK_PROFILE {')for l in game.read_text(errors='replace').splitlines()),firstWorldAndPlayerMetricElapsedMs=world[0]['elapsedMs']if world else None,firstWorldTimeIncludesStartupAndUserMenuDelay=True,lastGcCollectionTimeMs=metrics[-1].get('gcCollectionTimeMs')if metrics else None,lastGcCollectionCount=metrics[-1].get('gcCollectionCount')if metrics else None,lastNativeMaxFrameMs=last['maxFrameMs'],nativePollMeanUs=native['pollIncludingJavaCallbacks']['microseconds']/max(1,native['pollIncludingJavaCallbacks']['calls']),pollScopeExcludesJoystickGettersOutsidePollWrapper=True,meanWsiCompletionWaitPerPresentMs=wsi['gpuCompletionWaitNs']/max(1,wsi['presentCalls'])/1000000,waitIsNotGpuBusyPercentage=True,parsedThreadSamples=len(samples),incompleteJsonRecords=bad))
output.write_text(json.dumps(dict(schema=1,readOnly=True,collection=bind(collection/'receipt.json'),officialMapping=bind(mapping),intermediaryMapping=bind(intermediary),results=results,chunkThroughputAndPerChunkPercentilesAvailable=False,noOptimizationSpeedupInferred=True),indent=2)+'\n',encoding='utf-8')
print(output)
