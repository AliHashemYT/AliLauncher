"""Normal mode records skipped suites explicitly; never promotes them to passes."""
from pathlib import Path
import importlib.util,json,re
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('prior171',ROOT/'native/minecraft-c1-v171/evidence.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
strict=prior.strict

def game_sample(row):
    if type(row)is not dict:return False
    ints=('methodStatus','osrMethodStatus','osrEntryBci','nmethodCount','codeCacheCommittedBytes','codeCacheFreeBytes','codeCacheMaximumBytes','compilations','bailouts','osrCompilations','compilerStops','compilerAccumulatedMsApproximate')
    if any(type(row.get(k))is not int for k in ints):return False
    if row.get('source')!='actual_HotSpot_metadata'or row.get('method')!='enn.orbiscraft$frame$f(Z)V'or row.get('countersAreApproximate')is not True:return False
    if row.get('actualGameMethodCompiledByC1')is not True:return False
    if not(row['methodStatus']==31 or(row['osrMethodStatus']==31 and row['osrEntryBci']>=0)):return False
    return row['nmethodCount']>0 and row['compilations']>0 and 0<=row['codeCacheFreeBytes']<=row['codeCacheMaximumBytes'] and 0<row['codeCacheCommittedBytes']<=row['codeCacheMaximumBytes']==67108864

def evaluate(raw,delivery,run):
 prefix='v182-'+run;errors=[];expected=dict(appVersion='1.82',buildId=delivery['buildId'],runId=run)
 def parse(suffix,lines=False):
  data=raw.get(prefix+'-'+suffix)
  if data is None:return []if lines else None
  try:return [strict(x)for x in data.splitlines()if x.strip()]if lines else strict(data)
  except (ValueError,UnicodeError)as ex:errors.append('malformed '+suffix+': '+str(ex));return []if lines else None
 def identity(row):return type(row)is dict and all(type(row.get(k))is str and row[k]==v for k,v in expected.items())
 trace=parse('trace.jsonl',True);metrics=parse('telemetry.jsonl',True);cache=parse('codecache.json');records={}
 if not trace or not identity(trace[0]):errors.append('trace identity missing/invalid')
 for suffix in ['pregame.json','minecraft-exit.json','summary.json']:
  row=parse(suffix)
  if row is not None:
   if not identity(row):errors.append('identity invalid '+suffix)
   records[suffix]=row
 pre=records.get('pregame.json',{});mode=pre.get('runtimeMode',{})
 log=raw.get(prefix+'-minecraft.log',b'').decode('utf-8',errors='replace');samples=[];phases=[];scaling=[];progress=[]
 for label,values in [('C1',samples),('PHASE',phases),('CPU_SCALING',scaling),('LOADING_PROGRESS',progress)]:
  start='REAL_MINECRAFT_'+label+' '
  for line in log.splitlines():
   line=re.sub(r'^\[[0-9]{2}:[0-9]{2}:[0-9]{2}\] \[PS4 Java title observer/INFO\]: \[STDOUT\]: ', '', line)
   if line.startswith(start):
    try:values.append(strict(line[len(start):]))
    except ValueError:errors.append('malformed '+start)
 normal=mode.get('mode')=='gameplay'and mode.get('legacyProbesRequested')is False and mode.get('configCode')==0 and 'REAL_MINECRAFT legacy_Java_JNI_crypto_GPU_compatibility_suites_skipped_gameplay_mode'in log
 if not normal:errors.append('normal gameplay mode not established; developer results require separate suite evaluation')
 for row in metrics:
  if type(row)is not dict or type(row.get('frames'))is not int or row['frames']<0 or type(row.get('fps'))not in (int,float)or row['fps']<0:errors.append('invalid frame metric')
 cache_ok=identity(cache)and all(type(cache.get(k))is int and cache[k]==0 for k in ['code','protectCode','restoreCode','releaseCode'])and type(cache.get('bytes'))is int and cache['bytes']==67108864 and cache.get('queryCodes')==[0,0]and cache.get('observedModes')==[7,7]and cache.get('canaries')is True and cache.get('containsQueriedPages')is True and cache.get('javaHeapExecutable')is False
 fault=raw.get(prefix+'-fault.json');fatal=raw.get('hs_err_gpu1.82.log',b'');associated=bool(fatal)and('v182-'+delivery['buildId']+'-'+run+'-class-load.log').encode()in fatal
 safe=fault==b''and not associated;bound=not errors and safe
 exitrow=records.get('minecraft-exit.json',{});normal_exit=identity(exitrow)and type(exitrow.get('requestedExitCode'))is int and exitrow['requestedExitCode']==0 and exitrow.get('status')=='actual_jvm_exit_hook'and bool(trace)and all(trace[-1].get(k)==v and type(trace[-1].get(k))is type(v)for k,v in dict(operation='shell-exit-request',stage=6,code=0).items())and'Stopping!'in log
 heap_rows=[]
 for line in log.splitlines():
  if 'HEAP_EXPERIMENT {'in line:
   try:heap_rows.append(strict(line.split('HEAP_EXPERIMENT ',1)[1]))
   except ValueError:errors.append('malformed heap experiment record')
 bound=bound and not errors
 actual2g=bound and any(x.get('hotspotMaxHeapSizeBytes')==2147483648 for x in samples)
 highwater=bound and any(x.get('stage')=='passed'and x.get('liveArrayBytesVerified')==1744830464 and type(x.get('committedAtHighWaterBytes'))is int and x['committedAtHighWaterBytes']>1610612736 for x in heap_rows)
 pcm=[row.get('audioPcm',{})for row in metrics]+[exitrow.get('audioPcm',{})]
 active_pcm=any(type(a.get('nonzeroBlocks'))is int and a['nonzeroBlocks']>0 and a.get('writeErrors')==0 and a.get('ownershipErrors')==0 and a.get('outputErrors')==0 for a in pcm)
 return dict(actual2GiBHotspotFlagObserved=actual2g,over1536MiBLiveSetVerified=highwater,heapExperimentRecords=heap_rows,heap2GiBSustainedSafe=False,errors=errors,normalGameplayModeVerified=normal and bound,legacyProbesSkipped=normal and bound,legacySuitesPassed=False,expandedSuiteVerified=False,previousGamePrerequisitesVerified=False,codeCachePolicyVerified=cache_ok,actualGameC1MethodObserved=bound and any(game_sample(s)for s in samples),gameC1Samples=samples,phases=phases,cpuScalingRecords=scaling,loadingProgressRecords=progress,telemetry=metrics,titleObserved=bound and 'REAL_MINECRAFT actual_title_first_seen_no_loading_overlay'in log,worldAndPlayerObserved=bound and'REAL_MINECRAFT actual_client_world_and_player_present'in log,normalExitEvidence=bound and normal_exit,persistentOpenALProviderObserved=bound and'REAL_MINECRAFT persistent_original_OpenAL_provider_installed'in log,nonzeroAudioPcmObserved=bound and active_pcm,audibilityConfirmed=False,faultFilePresent=fault is not None,faultBytes=len(fault or b''),associatedFatalError=associated,records=records,gameLogTail=log.splitlines()[-120:],playableWorldCertified=False,sustainedStabilityCertified=False,minecraftSpeedupClaimed=False,scope='Release mode does not rerun legacy suites: skipped is not passed. World presence, nonzero PCM and frames do not certify controls, save/reload, audibility or sustained stability. Compare actual run timings; no host performance projection.')
