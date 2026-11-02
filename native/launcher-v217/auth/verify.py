"""Current authentication verification entry. The immutable 1.86 harness is historical."""
from pathlib import Path
import sys,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,HERE,bind
receipt=ROOT/'artifacts/native-launcher-review-2.17-v2.json'
if not receipt.exists():
 subprocess.run([sys.executable,'-X','utf8',str(HERE/'verify_final.py')],check=True)
r=json.loads(receipt.read_text());bp=ROOT/'artifacts/native-launcher-build-2.17-v2.json';b=json.loads(bp.read_text())
assert r['build']==bind(bp) and r['authenticationBeforeInstances'] and r['gameCannotStartDeviceCodeLogin']
for source in b['sources']+b['javaSources']:assert bind(source['path'])==source
for command in r['commands']:assert command['exitCode']==0 and bind(command['log']['path'])==command['log']
assert any('actual-final-auth-protocol-vault-guard' in c['log']['path'] for c in r['commands'])
print('AUTH_EXACT_FINAL_REFERENCE_PASS '+str(receipt)+' (retained exact final fixtures; no live credentials)')
