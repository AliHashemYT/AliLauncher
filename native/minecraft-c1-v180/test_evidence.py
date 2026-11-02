import copy,json,unittest
from evidence import evaluate
class Reader(unittest.TestCase):
 def sample(self):
  d=dict(buildId='fixture');run='12';identity=dict(appVersion='1.80',buildId='fixture',runId=run)
  pre={**identity,'runtimeMode':dict(mode='gameplay',legacyProbesRequested=False,configCode=0)}
  trace=[identity,dict(operation='shell-exit-request',stage=6,code=0,monotonicUs=100,utcSeconds=1792677600)]
  log='REAL_MINECRAFT legacy_Java_JNI_crypto_GPU_compatibility_suites_skipped_gameplay_mode\nREAL_MINECRAFT actual_title_first_seen_no_loading_overlay\nREAL_MINECRAFT actual_client_world_and_player_present\nStopping!\n'
  raw={'v180-12-trace.jsonl':'\n'.join(json.dumps(x)for x in trace).encode(),'v180-12-pregame.json':json.dumps(pre).encode(),'v180-12-fault.json':b'','v180-12-minecraft.log':log.encode(),'v180-12-minecraft-exit.json':json.dumps({**identity,'requestedExitCode':0,'status':'actual_jvm_exit_hook'}).encode()}
  return raw,d,run
 def test_skipped_never_passed(self):
  r,d,n=self.sample();v=evaluate(r,d,n);self.assertTrue(v['normalGameplayModeVerified']);self.assertTrue(v['normalExitEvidence']);self.assertTrue(v['worldAndPlayerObserved']);self.assertFalse(v['legacySuitesPassed']);self.assertFalse(v['expandedSuiteVerified']);self.assertFalse(v['sustainedStabilityCertified'])
 def test_wrong_build_exit_failure_and_native_fault(self):
  r,d,n=self.sample()
  for field,value in [('buildId','wrong'),('requestedExitCode',-1),('requestedExitCode',False)]:
   bad=copy.deepcopy(r);row=json.loads(bad['v180-12-minecraft-exit.json']);row[field]=value;bad['v180-12-minecraft-exit.json']=json.dumps(row).encode();self.assertFalse(evaluate(bad,d,n)['normalExitEvidence'])
  bad=copy.deepcopy(r);bad['v180-12-fault.json']=b'{"signal":11}';self.assertFalse(evaluate(bad,d,n)['worldAndPlayerObserved'])
 def test_malformed_metric_and_duplicate_key(self):
  r,d,n=self.sample()
  for value in [b'{"frames":1,"frames":2}',b'{"frames":1,"fps":NaN}',b'{"frames":true,"fps":30}']:
   bad=copy.deepcopy(r);bad['v180-12-telemetry.jsonl']=value;v=evaluate(bad,d,n);self.assertTrue(v['errors']);self.assertFalse(v['worldAndPlayerObserved'])
if __name__=='__main__':unittest.main(verbosity=2)
