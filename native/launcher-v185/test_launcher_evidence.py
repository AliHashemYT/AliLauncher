import json,unittest,copy
from test_evidence import Reader
from evidence_launcher import evaluate
class LifecycleEvidence(unittest.TestCase):
 def test_vm_exit_without_shell_record_is_not_a_certified_launcher_return(self):
  raw,d,n=Reader().sample();raw['v185-12-trace.jsonl']=raw['v185-12-trace.jsonl'].splitlines()[0]+b'\n'
  v=evaluate(raw,d,n);self.assertTrue(v['normalMinecraftExitHookObserved']);self.assertFalse(v['normalExitToPS4ShellObserved']);self.assertFalse(v['launcherReturnLifecycleVerified'])
  row=json.loads(raw['v185-12-minecraft-exit.json']);row['buildId']='wrong';raw['v185-12-minecraft-exit.json']=json.dumps(row).encode();self.assertFalse(evaluate(raw,d,n)['normalMinecraftExitHookObserved'])
 def test_error_or_fault_is_not_normal_hook(self):
  raw,d,n=Reader().sample();row=json.loads(raw['v185-12-minecraft-exit.json']);row['requestedExitCode']=-1;raw['v185-12-minecraft-exit.json']=json.dumps(row).encode();self.assertFalse(evaluate(raw,d,n)['normalMinecraftExitHookObserved'])
if __name__=='__main__':unittest.main(verbosity=2)
