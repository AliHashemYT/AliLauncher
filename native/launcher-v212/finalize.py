"""Preserve the delivered reservation repair and its physical validation limits."""
from pathlib import Path
from datetime import datetime,timezone
import json
from common import ROOT,HERE,bind

target=ROOT/'artifacts/native-launcher-handoff-2.12-v2.json';assert not target.exists()
required=['native-launcher-build-2.12-v2.json','native-launcher-package-2.12-v2.json','native-launcher-delivery-2.12-v2.json','launcher-keystone-reference-2.12-v2.json','launcher-package-preservation-2.12-v2.json','launcher-gpu-demand-2.12-v1.json','launcher-gpu-demand-reference-2.12-v2.json','native-launcher-2.11-outcome-v1.json']
for name in required:assert(ROOT/'artifacts'/name).is_file(),name
bpath=ROOT/'artifacts/native-launcher-build-2.12-v2.json';b=json.loads(bpath.read_text());p=json.loads((ROOT/'artifacts/native-launcher-package-2.12-v2.json').read_text());d=json.loads((ROOT/'artifacts/native-launcher-delivery-2.12-v2.json').read_text())
assert p['sourceSession']==bind(bpath) and d['package']==p['package'] and d['transferVerified'] and not d['installOrLaunchPerformed']
receipts=sorted(set([ROOT/'artifacts'/name for name in required]+list((ROOT/'artifacts').glob('*2.12-v2.json'))))
source=[p for p in sorted(HERE.rglob('*'))if p.is_file()and '__pycache__'not in p.parts];assert all(not p.is_symlink()for p in source)
result=dict(schema=1,status='delivered_reservation_repair_candidate_physical_activation_and_gameplay_pending',utc=datetime.now(timezone.utc).isoformat(),remote=d['remote'],package=d['package'],buildId=b['buildId'],receipts=[bind(p)for p in receipts],source=[bind(p)for p in source],documents=[bind(ROOT/'docs/native-launcher-2.12.md'),bind(ROOT/'docs/agent-handoff.md'),bind(ROOT/'README.md')],analysisParser=bind(ROOT/'scripts/analyze-streaming-benchmark-212.py'),physical211AllThreeUsedLegacyFallback=True,physical211NewDemandAdapterVerified=False,nativeArchiveChangesFrom211=['RADV:ac_orbis_drm.c.o'],runtimeJavaBodyChangesFrom211BeyondVersionStrings=[],controllerFpsFixRetained=True,modJarsPreserved=49,preferredVirtualWindowBytes=2147483648,fallbackVirtualWindowBytes=[1879048192,1610612736],privatePhysicalBytes=33570816,initialReserveAlignmentBytes=16384,maximumInitialAttempts=12,automaticLegacyFallback=False,physical212Verified=False,worldsOrOriginalInstancesModified=False,rescueModified=False,publicRedistributionReady=False,nextAction='Manual install212 after full readback; existingBench204FabricSmooth16chunks/shadersOFF,sameresolution. Explore3-5min/checkterrain/controller/audio,SaveQuit/reopenifstable. LeaveerrorwithFTP,noreset/newworld/F9/resolutionexercise. Verify positive demand-enabled marker first; shader test follows ordinary stability.',sourceProvenance='New source/object/native archive/package inputs bound. Historical whole engine clean-public-build provenance remains partial.')
target.write_text(json.dumps(result,indent=2)+'\n')
assert HERE.resolve()==(ROOT/'native/launcher-v212').resolve()
for path in source+[ROOT/'docs/native-launcher-2.12.md',target]+receipts:path.chmod(0o444)
print(target)
