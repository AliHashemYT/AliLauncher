import copy,json,unittest
from evidence import evaluate,game_sample
class Reader(unittest.TestCase):
 def sample(self):
  d=dict(buildId='fixture');run='12';identity=dict(appVersion='1.83',buildId='fixture',runId=run)
  pre={**identity,'runtimeMode':dict(mode='gameplay',legacyProbesRequested=False,configCode=0)}
  trace=[identity,dict(operation='shell-exit-request',stage=6,code=0,monotonicUs=100,utcSeconds=1792677600)]
  log='REAL_MINECRAFT legacy_Java_JNI_crypto_GPU_compatibility_suites_skipped_gameplay_mode\nREAL_MINECRAFT actual_title_first_seen_no_loading_overlay\nREAL_MINECRAFT actual_client_world_and_player_present\nStopping!\n'
  raw={'v183-12-trace.jsonl':'\n'.join(json.dumps(x)for x in trace).encode(),'v183-12-pregame.json':json.dumps(pre).encode(),'v183-12-fault.json':b'','v183-12-minecraft.log':log.encode(),'v183-12-minecraft-exit.json':json.dumps({**identity,'requestedExitCode':0,'status':'actual_jvm_exit_hook'}).encode()}
  return raw,d,run
 def test_skipped_never_passed(self):
  r,d,n=self.sample();v=evaluate(r,d,n);self.assertTrue(v['normalGameplayModeVerified']);self.assertTrue(v['normalExitEvidence']);self.assertTrue(v['worldAndPlayerObserved']);self.assertFalse(v['legacySuitesPassed']);self.assertFalse(v['expandedSuiteVerified']);self.assertFalse(v['sustainedStabilityCertified'])
 def test_wrong_build_exit_failure_and_native_fault(self):
  r,d,n=self.sample()
  for field,value in [('buildId','wrong'),('requestedExitCode',-1),('requestedExitCode',False)]:
   bad=copy.deepcopy(r);row=json.loads(bad['v183-12-minecraft-exit.json']);row[field]=value;bad['v183-12-minecraft-exit.json']=json.dumps(row).encode();self.assertFalse(evaluate(bad,d,n)['normalExitEvidence'])
  bad=copy.deepcopy(r);bad['v183-12-fault.json']=b'{"signal":11}';self.assertFalse(evaluate(bad,d,n)['worldAndPlayerObserved'])
 def test_malformed_metric_and_duplicate_key(self):
  r,d,n=self.sample()
  for value in [b'{"frames":1,"frames":2}',b'{"frames":1,"fps":NaN}',b'{"frames":true,"fps":30}']:
   bad=copy.deepcopy(r);bad['v183-12-telemetry.jsonl']=value;v=evaluate(bad,d,n);self.assertTrue(v['errors']);self.assertFalse(v['worldAndPlayerObserved'])
 def test_real_body_descriptor_required(self):
  r=dict(source='actual_HotSpot_metadata',method='enn.orbiscraft$frame$f(Z)V',methodStatus=31,osrMethodStatus=1,osrEntryBci=-1,actualGameMethodCompiledByC1=True,nmethodCount=100,codeCacheCommittedBytes=4194304,codeCacheFreeBytes=60000000,codeCacheMaximumBytes=67108864,compilations=101,bailouts=0,osrCompilations=3,compilerStops=0,compilerAccumulatedMsApproximate=1000,countersAreApproximate=True)
  self.assertTrue(game_sample(r));r['method']='enn.f(Z)V';self.assertFalse(game_sample(r));r['method']='enn.orbiscraft$frame$f(Z)V';r['methodStatus']=1;self.assertFalse(game_sample(r))
 def test_heap_record_cannot_fake_capacity(self):
  r,d,n=self.sample();r['v183-12-minecraft.log']+=b'HEAP_EXPERIMENT {"stage":"passed","stage":"passed"}\n';v=evaluate(r,d,n);self.assertTrue(v['errors']);self.assertFalse(v['normalGameplayModeVerified']);self.assertFalse(v['over1536MiBLiveSetVerified']);self.assertFalse(v['actual2GiBHotspotFlagObserved'])
if __name__=='__main__':unittest.main(verbosity=2)
