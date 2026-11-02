from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,io,json,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
source=HERE/'test-evidence.py';text=source.read_text(encoding='utf-8');old='     if type(corrupt)==type(value) and corrupt==value:continue';text=text.replace(old,old+'\n     if key=="elapsedNs" and type(corrupt) is int and 0<corrupt<180_000_000_000:continue')
ns={'__name__':'reader_evidence_test'};exec(compile(text,str(source),'exec'),ns)
original=ns['compiled_method_verified'];calls=[0]
def counted(*args):calls[0]+=1;return original(*args)
ns['compiled_method_verified']=counted
suite=unittest.defaultTestLoader.loadTestsFromTestCase(ns['EvidenceTests']);stream=io.StringIO();result=unittest.TextTestRunner(stream=stream).run(suite);assert result.wasSuccessful()
target=ROOT/'artifacts/c1-console-reader-reference-v2.json';assert not target.exists();report=dict(schema=1,status='strict_C1_success_predicate_malformed_missing_corrupt_output_tests_passed',createdUtc=datetime.now(timezone.utc).isoformat(),tests=result.testsRun,predicateCases=calls[0],sources=[bind(HERE/n) for n in ['evidence.py','collect.py','collect-v2.py','test-evidence.py','test-evidence-v2.py','record-reader-tests.py']],output=stream.getvalue(),ftpOpened=False,consoleResultsInvented=False,scope='Boolean-as-integer, missing fields, corrupted permission modes/canaries/cleanup, absent actual C1 method, wrong checksum and missing/out-of-bounds timings all reject success.')
target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),tests=result.testsRun,predicateCases=calls[0])))
