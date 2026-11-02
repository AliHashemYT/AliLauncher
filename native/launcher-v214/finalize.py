"""Preserve the delivered fragmented-backing repair and its physical validation limits."""
from pathlib import Path
from datetime import datetime,timezone
import json
from common import ROOT,HERE,bind

target=ROOT/'artifacts/native-launcher-handoff-2.14-v1.json';assert not target.exists()
required=['native-launcher-build-2.14-v1.json','native-launcher-package-2.14-v1.json','native-launcher-delivery-2.14-v1.json','launcher-keystone-reference-2.14-v1.json','launcher-package-preservation-2.14-v1.json','launcher-gpu-demand-2.14-v1.json','launcher-gpu-demand-reference-2.14-v1.json','native-launcher-2.13-outcome-v1.json','launcher-guard-alias-reference-2.14-v1.json','launcher-fragment-backing-reference-2.14-v2.json','launcher-census-reference-2.14-v1.json','native-launcher-2.14-internal-reference-v1-superseded.json']
for name in required:assert(ROOT/'artifacts'/name).is_file(),name
bpath=ROOT/'artifacts/native-launcher-build-2.14-v1.json';b=json.loads(bpath.read_text());p=json.loads((ROOT/'artifacts/native-launcher-package-2.14-v1.json').read_text());d=json.loads((ROOT/'artifacts/native-launcher-delivery-2.14-v1.json').read_text())
assert p['sourceSession']==bind(bpath) and d['package']==p['package'] and d['transferVerified'] and not d['installOrLaunchPerformed']
receipts=sorted(set([ROOT/'artifacts'/name for name in required]+list((ROOT/'artifacts').glob('*2.14-v1.json'))))
source=[p for p in sorted(HERE.rglob('*'))if p.is_file()and '__pycache__'not in p.parts];assert all(not p.is_symlink()for p in source)
result=dict(schema=1,status='delivered_fragmented_backing_candidate_physical_GPU_and_stability_pending',utc=datetime.now(timezone.utc).isoformat(),remote=d['remote'],package=d['package'],buildId=b['buildId'],receipts=[bind(p)for p in receipts],source=[bind(p)for p in source],documents=[bind(ROOT/'docs/native-launcher-2.14.md'),bind(ROOT/'docs/agent-handoff.md'),bind(ROOT/'README.md')],analysisParser=bind(ROOT/'scripts/analyze-streaming-benchmark-214.py'),physical211AllThreeUsedLegacyFallback=True,physical211NewDemandAdapterVerified=False,nativeArchiveChangesFrom213=['RADV:ac_orbis_drm.c.o'],runtimeJavaBodyChangesFrom213BeyondVersionStrings=[],controllerFpsFixRetained=True,modJarsPreserved=49,preferredVirtualWindowBytes=2147483648,fallbackVirtualWindowBytes=[1879048192,1610612736],privatePhysicalBytes=33570816,initialReserveAlignmentBytes=16384,maximumInitialAttempts=12,automaticLegacyFallback=False,physical212SingleViewCpuPreflightPassed=True,physical212GpuSubmissions=0,physical213GpuPathVerified=True,physical213SessionCrashed=True,physical214Verified=False,authoritativeDemandReference=bind(ROOT/'artifacts/launcher-gpu-demand-reference-2.14-v1.json'),postPackageHostOnlyEdits=[],worldsOrOriginalInstancesModified=False,rescueModified=False,publicRedistributionReady=False,nextAction='Manual install214 after full readback; existingBench204FabricSmooth16chunks/shadersOFF,sameresolution. Explore8-10min/checkterrain/controller/audio,SaveQuit/reopenifstable. LeaveerrorwithFTP,noreset/newworld/F9/resolutionexercise. Inspect actual split recovery counters and first failure; shader test follows ordinary stability.',sourceProvenance='New source/object/native archive/package inputs bound. Historical whole engine clean-public-build provenance remains partial.')
target.write_text(json.dumps(result,indent=2)+'\n')
assert HERE.resolve()==(ROOT/'native/launcher-v214').resolve()
for path in source+[ROOT/'docs/native-launcher-2.14.md',target]+receipts:path.chmod(0o444)
print(target)
