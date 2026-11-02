"""Historical190 contract is superseded by the pinned195 image/module policy."""
from common import ROOT,HERE,bind
import json,subprocess,sys
p=ROOT/'artifacts/launcher-boot-integration-2.18-v2.json'
if not p.exists():subprocess.run([sys.executable,'-X','utf8',HERE/'verify_boot_integration.py'],check=True)
r=json.loads(p.read_text());assert r['build']==bind(ROOT/'artifacts/native-launcher-build-2.18-v2.json') and r['workingImageBytePreserved'] and r['addedModuleHashesCheckedBeforeVm']
print('Current195 boot/image contract verified in '+str(p)+'; historical190 fixture not applicable')
