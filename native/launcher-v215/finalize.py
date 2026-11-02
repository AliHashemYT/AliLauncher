"""Freeze delivered frontend default/template change and retained physical baseline."""
from pathlib import Path
from datetime import datetime,timezone
import json
from common import ROOT,HERE,bind

target=ROOT/'artifacts/native-launcher-handoff-2.15-v1.json';assert not target.exists()
required=['native-launcher-build-2.15-v1.json','native-launcher-package-2.15-v1.json','native-launcher-delivery-2.15-v1.json','launcher-keystone-reference-2.15-v1.json','launcher-package-preservation-2.15-v1.json','launcher-standard-template-2.15-v1.json','launcher-standard-default-reference-2.15-v1.json','launcher-gpu-demand-2.14-v1.json','launcher-gpu-demand-reference-2.14-v1.json','native-launcher-2.14-outcome-v1.json','launcher-guard-alias-reference-2.14-v1.json','launcher-fragment-backing-reference-2.14-v2.json','launcher-census-reference-2.14-v1.json']
for name in required:assert(ROOT/'artifacts'/name).is_file(),name
bpath=ROOT/'artifacts/native-launcher-build-2.15-v1.json';b=json.loads(bpath.read_text());p=json.loads((ROOT/'artifacts/native-launcher-package-2.15-v1.json').read_text());d=json.loads((ROOT/'artifacts/native-launcher-delivery-2.15-v1.json').read_text())
assert p['sourceSession']==bind(bpath) and d['package']==p['package'] and d['transferVerified'] and not d['installOrLaunchPerformed']
receipts=sorted(set([ROOT/'artifacts'/name for name in required]+list((ROOT/'artifacts').glob('*2.15-v1.json'))))
source=[p for p in sorted(HERE.rglob('*'))if p.is_file()and '__pycache__'not in p.parts];assert all(not p.is_symlink()for p in source)
result=dict(schema=1,status='delivered_standard_profile_candidate_physical_selection_and_clean_template_pending',utc=datetime.now(timezone.utc).isoformat(),remote=d['remote'],package=d['package'],buildId=b['buildId'],receipts=[bind(p)for p in receipts],source=[bind(p)for p in source],documents=[bind(ROOT/'docs/native-launcher-2.15.md'),bind(ROOT/'docs/agent-handoff.md'),bind(ROOT/'README.md')],analysisParser=bind(ROOT/'scripts/analyze-streaming-benchmark-215.py'),physical214SuccessfulTestedWorkload=True,preferredExistingInstance='i-bench204-fo',defaultPreference='/data/ps4java/launcher/v1/default-profile.ini',freshTemplateContainsBenchmarkWorldOrPlayerData=False,nativeArchivesByteIdenticalTo214=True,runtimeJavaBodyChangesBeyondVersionStrings=[],controllerFpsFixRetained=True,modJarsPreserved=49,heapMiB=2048,physical215Verified=False,physicalRestartPersistenceVerified=False,existingInstanceDataModified=False,rescueModified=False,publicRedistributionReady=False,nextAction='Manual install215; confirm Bench204FabricSmooth automatically selected, quit/reopen and confirm again. Optional CreateInstance/FabricOptimized produces separate clean profile with49mods/2048MiB andemptyworldlist. FullPS4restartcheck at next normal restart. No repeated long gameplay test or world reset required.',sourceProvenance='New frontend source/object/template/package inputs bound. Historical whole engine clean-public-build provenance remains partial.')
target.write_text(json.dumps(result,indent=2)+'\n')
assert HERE.resolve()==(ROOT/'native/launcher-v215').resolve()
for path in source+[ROOT/'docs/native-launcher-2.15.md',target]+receipts:path.chmod(0o444)
print(target)
