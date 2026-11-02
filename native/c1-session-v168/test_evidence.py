"""Offline compatibility and fail-closed checks; no FTP or target execution."""
from pathlib import Path
from datetime import datetime,timezone
from copy import deepcopy
import hashlib,importlib.util,io,json,sys,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
e=load('new168rules',HERE/'evidence.py')
sys.path.insert(0,str(HERE))
try:
 c=load('new168collector',HERE/'collect.py')
 text=(ROOT/'native/c1-session-v167/test_evidence.py').read_text(encoding='utf-8').replace('1.67','1.68')
 old={'__name__':'synthetic_168_reference','__file__':str(HERE/'test_evidence.py')};exec(compile(text,str(HERE/'test_evidence.py'),'exec'),old)
finally:sys.path.pop(0)
base=old['fixture']
def fixture():
 value=base()
 for row in value['validation']:
  if row.get('probe')=='C1_expanded_phase' and row.get('event')=='result':row['nativeThreadIdentityErrors']=0
  elif row.get('probe')=='C1_gc_barrier':row.update(fullBefore=2,fullAfter=2)
  elif row.get('probe')=='C1_expanded_summary':row['nativeThreadIdentityErrors']=0
 return value
old['fixture']=fixture;old['evaluate_bundle']=e.evaluate_bundle;old['strict_json_loads']=e.strict_json_loads;old['decode_record']=c.decode_record
class Tests(old['EvidenceTests']):
 def test_prior_identity_rejected(self):
  value=fixture();value['expectedIdentity']['appVersion']='1.67';self.assert_rejects(value)
 def test_no_v7_shape(self):self.assert_rejects(base())
 def test_full_gc_not_allowed_during_pressure(self):
  for before,after in [(1,2),(2,1),(-1,-1),(True,True),(None,None)]:
   value=fixture();row=next(r for r in value['validation'] if r.get('probe')=='C1_gc_barrier');row.update(fullBefore=before,fullAfter=after);self.assert_rejects(value)
 def test_tls_must_be_zero(self):
  for index in range(7):
   for bad in [1,False,None,'0']:
    value=fixture();row=next(r for r in value['validation'] if r.get('probe')=='C1_expanded_phase' and r.get('event')=='result' and r.get('index')==index);row['nativeThreadIdentityErrors']=bad;self.assert_rejects(value)
  value=fixture();value['validation'][-1]['nativeThreadIdentityErrors']=1;self.assert_rejects(value)
 def test_delivery_binding_and_import_safe(self):
  text=(HERE/'collect.py').read_text(encoding='utf-8');self.assertIn('c1-standalone-delivery-1.68-v1.json',text);self.assertFalse(hasattr(c,'ftp'))
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__':
 stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));print(stream.getvalue());assert result.wasSuccessful()
 report=ROOT/'artifacts/c1-reader-reference-1.68-v1.json';assert not report.exists();report.write_text(json.dumps(dict(schema=1,status='unchanged_v8_predicate_with_168_identity_offline_cases_passed',createdUtc=datetime.now(timezone.utc).isoformat(),tests=result.testsRun,evaluations=old['EVALUATIONS'],output=stream.getvalue(),sources=[bind(HERE/n) for n in ['evidence.py','collect.py','test_evidence.py']],inheritedRules=[bind(ROOT/'native/c1-session-v167'/n) for n in ['evidence.py','evidence-v2.py','collect.py','test_evidence.py']],harnessReference=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json'),syntheticFixturesOnly=True,ftpOpened=False,ps4ExecutionClaimed=False),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(report),tests=result.testsRun,evaluations=old['EVALUATIONS'])))
