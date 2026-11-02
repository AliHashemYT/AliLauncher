"""Local final-v8 reader fixtures; no FTP, target execution or console claims."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime,timezone
import hashlib,importlib.util,io,json,sys,unittest

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path)
 result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result

evidence=module('strict_167_v8_rules',HERE/'evidence-v2.py')
collector=module('strict_167_v8_collector',HERE/'collect-v3.py')
sys.path.insert(0,str(HERE))
try:old=module('preserved_reader_fixtures',HERE/'test_evidence.py')
finally:sys.path.pop(0)

old_fixture=old.fixture
def fixture():
 value=old_fixture()
 for row in value['validation']:
  if row.get('probe')=='C1_expanded_phase' and row.get('event')=='result':row['nativeThreadIdentityErrors']=0
  elif row.get('probe')=='C1_gc_barrier':row.update(fullBefore=2,fullAfter=2)
  elif row.get('probe')=='C1_expanded_summary':row['nativeThreadIdentityErrors']=0
 return value

old.fixture=fixture
old.evaluate_bundle=evidence.evaluate_bundle
old.strict_json_loads=evidence.strict_json_loads
old.decode_record=collector.decode_record

class EvidenceTests(old.EvidenceTests):
 def test_no_legacy_v7_success(self):
  self.assert_rejects(old_fixture())
 def test_full_gc_cannot_rescue_barrier(self):
  good=fixture();self.assertTrue(old.evaluate(good)['suiteVerified'])
  for before,after in [(0,1),(2,3),(3,2),(-1,-1),(True,True),(0,False),(2,2.0),(None,None)]:
   value=fixture();row=next(r for r in value['validation'] if r.get('probe')=='C1_gc_barrier');row.update(fullBefore=before,fullAfter=after);self.assert_rejects(value)
 def test_tls_errors_always_reject(self):
  for index in range(7):
   for bad in [1,2,-1,False,True,None,'0',[],{},2**63]:
    value=fixture();row=next(r for r in value['validation'] if r.get('probe')=='C1_expanded_phase' and r.get('event')=='result' and r.get('index')==index);row['nativeThreadIdentityErrors']=bad;self.assert_rejects(value)
  value=fixture();value['validation'][-1]['nativeThreadIdentityErrors']=1;self.assert_rejects(value)
 def test_nonfinite_and_duplicate_json(self):
  for raw in ['{"nativeThreadIdentityErrors":0,"nativeThreadIdentityErrors":1}','{"fullBefore":2,"fullAfter":NaN}','{"fullBefore":Infinity}','{"fullAfter":-Infinity}','{"fullAfter":1e9999}']:
   if '1e9999' in raw:
    value=evidence.strict_json_loads(raw)
    # Numeric overflow cannot satisfy the exact integer counter contract.
    bundle=fixture();next(r for r in bundle['validation'] if r.get('probe')=='C1_gc_barrier').update(value);self.assert_rejects(bundle)
   else:
    with self.assertRaises(ValueError):evidence.strict_json_loads(raw)
 def test_collector_final_delivery_binding(self):
  text=(HERE/'collect-v3.py').read_text(encoding='utf-8')
  self.assertIn('c1-standalone-delivery-1.67-v2.json',text)
  self.assertIn("with_name('evidence-v2.py')",text)
  self.assertFalse(hasattr(collector,'ftp'))

def bind(path):
 p=Path(path).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def main():
 stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(EvidenceTests)
 result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);print(stream.getvalue())
 if not result.wasSuccessful():raise SystemExit(1)
 target=ROOT/'artifacts/c1-reader-reference-1.67-v2.json';assert not target.exists()
 report=dict(schema=1,status='expanded_C1_v8_strict_reader_local_fixture_tests_passed',createdUtc=datetime.now(timezone.utc).isoformat(),tests=result.testsRun,evaluations=old.EVALUATIONS,output=stream.getvalue(),sources=[bind(HERE/name) for name in ['collect.py','collect-v3.py','evidence.py','evidence-v2.py','test_evidence.py','test_evidence_v2.py']],harnessReference=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json'),syntheticFixturesOnly=True,ftpOpened=False,ps4ExecutionClaimed=False,finalDeliveryArtifact='artifacts/c1-standalone-delivery-1.67-v2.json',addedRequiredEvidence=['nativeThreadIdentityErrors == 0 in all seven phases and final summary','actual old owner and actual young value with a positive measured young-GC delta','fullBefore == fullAfter during bounded allocation pressure'],comparisonScope='Identical bytecode loops in the same x86/C1 VM; no Zero or Minecraft performance result.')
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(report=str(target),tests=result.testsRun,evaluations=old.EVALUATIONS)))

if __name__=='__main__':main()
