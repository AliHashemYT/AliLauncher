from pathlib import Path
from datetime import datetime,timezone
import subprocess,sys,json
from common import ROOT,HERE,bind
p=ROOT/'artifacts/minecraft-c1-evidence-reference-1.84-v1.json';assert not p.exists()
out=Path('D:/PS4-Java-Builds/minecraft-c1-evidence-reference-1.84')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
c=[sys.executable,str(HERE/'test_evidence.py')];r=subprocess.run(c,capture_output=True,text=True);log=out/'reader-tests.log';log.write_text(r.stdout+r.stderr);assert r.returncode==0
result=dict(schema=1,status='evidence_reader_rejects_malformed_wrong_identity_and_false_pass_records',outputDirectory=str(out),commands=[dict(command=c,exitCode=r.returncode,log=bind(log))],sources=[bind(HERE/n)for n in ['evidence.py','collect_v3.py','collect-all-v3.py','test_evidence.py']],consoleDataUsed=False)
p.write_text(json.dumps(result,indent=2)+'\n');print(str(p))
