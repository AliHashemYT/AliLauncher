"""Preserve this delivered candidate and its limits for the next developer."""
from pathlib import Path
from datetime import datetime, timezone
import json
from common import ROOT, HERE, bind

target=ROOT/'artifacts/native-launcher-handoff-2.11-v2.json'
assert not target.exists()
names=['native-launcher-build-2.11-v2.json','native-launcher-review-2.11-v2.json',
       'native-launcher-package-2.11-v2.json','native-launcher-delivery-2.11-v2.json',
       'native-launcher-preservation-2.11-v2.json','fabric-resource-pool-1.94-v1.json',
       'native-fabric-combined-reference-2.11-v2.json','native-launcher-input-reference-2.11-v2.json',
       'launcher-trust-1.87-v1.json','native-launcher-proprietary-audit-1.86-v1.json',
       'native-account-shared-reference-2.11-v2.json','launcher-modules-1.89-v1.json','launcher-modules-1.89-v2.json','launcher-modules-1.89-v3.json','launcher-platform-storage-reference-2.11-v2.json','launcher-modulepath-1.95-v1.json','launcher-modulepath-reference-1.95-v1.json','launcher-boot-integration-2.11-v2.json','native-auth-bindings-2.11-v2.json','native-launcher-1.91-outcome-v1.json','launcher-file-budget-reference-2.11-v2.json','launcher-core-actions-reference-2.11-v2.json','native-launcher-1.92-outcome-v1.json','launcher-directory-reference-2.11-v2.json','native-launcher-1.93-outcome-v1.json','fabric-resource-pool-1.94-v1.json','fabric-resource-pool-reference-1.94-v1.json','fabric-resource-integration-2.11-v2.json','native-launcher-1.94-outcome-v1.json','launcher-http-integration-2.11-v2.json']
names += ['launcher-open-contract-1.99-v1.json','launcher-archive-pool-1.99-v2.json','launcher-archive-integration-2.11-v2.json','native-launcher-1.98-outcome-v1.json','launcher-copy-callsite-1.98-v1.json','launcher-fs-copy-1.98-v1.json','launcher-loading-reference-2.11-v2.json','native-launcher-1.97-outcome-v1.json','launcher-vm-policy-1.97-v1.json','native-launcher-1.96-outcome-v1.json','native-launcher-1.95-outcome-v1.json','fabulously-optimized-seed-1.96-v1.json','launcher-metadata-reference-2.11-v2.json','launcher-keystone-reference-2.11-v2.json']
names += ['launcher-controlify-reference-2.11-v2.json','launcher-controlify-integration-2.11-v2.json','native-launcher-1.99-outcome-v2.json']
names += ['launcher-mod-compat-integration-2.11-v2.json','launcher-mod-compat-2.02-v1.json','launcher-gpu-va-2.02-v1.json','launcher-gpu-va-reference-2.02-v1.json','native-launcher-2.01-outcome-v1.json']
names += ['native-launcher-2.00-outcome-v1.json','launcher-headless-color-2.01-v1.json','launcher-headless-color-integration-2.11-v2.json']
names += ['native-launcher-2.02-outcome-v1.json','launcher-vm-align-2.03-v1.json','launcher-vm-align-reference-2.03-v1.json','launcher-pipeline-plan-2.11-v2.json']
names += ['native-launcher-2.03-outcome-v1.json','native-launcher-2.04-outcome-v2.json','native-launcher-2.04-analysis-revision-v1.json','launcher-log-batch-reference-2.11-v2.json','launcher-streaming-reference-2.11-v2.json','launcher-streaming-analysis-reference-2.11-v2.json','launcher-benchmark-copies-2.04-v1.json']
names += ['native-launcher-2.05-outcome-v1.json','native-launcher-2.06-outcome-v1.json','launcher-graphics-reference-2.11-v2.json','launcher-zink-cache-2.07-v1.json','launcher-mesh-growth-reference-2.11-v2.json']
names += ['launcher-package-preservation-2.11-v2.json']
names += ['native-launcher-2.07-outcome-v1.json','launcher-mesh-alignment-reference-2.11-v2.json']
names += ['native-launcher-2.08-outcome-v1.json','launcher-gpu-placement-2.09-v2.json','launcher-gpu-placement-reference-2.09-v2.json','launcher-screenshot-reference-2.11-v2.json']
names += ['launcher-upload-ring-reference-2.11-v2.json','native-launcher-2.09-outcome-v2.json','native-launcher-2.11-internal-v1-superseded.json','native-launcher-2.10-outcome-v1.json','launcher-gpu-demand-2.11-v3.json','launcher-gpu-demand-reference-2.11-v2.json','launcher-final-readiness-2.11-v2.json']
receipts=[bind(ROOT/'artifacts'/name) for name in names]
delivery=json.loads((ROOT/'artifacts'/names[3]).read_text())
assert delivery['transferVerified'] is True and delivery['installOrLaunchPerformed'] is False
source=[]
for file in sorted(HERE.rglob('*')):
    if file.is_file() and '__pycache__' not in file.parts:
        assert not file.is_symlink()
        source.append(bind(file))
docs=[bind(ROOT/'docs/native-launcher-2.11.md'),bind(ROOT/'README.md'),bind(ROOT/'docs/agent-handoff.md')]
result=dict(schema=1,status='delivered_demand_backed_GPU_memory_candidate_ps4_stability_pending',
            utc=datetime.now(timezone.utc).isoformat(),remotePackage=delivery['remote'],
            package=delivery['package'],source=source,receipts=receipts,documents=docs,
            supplementalAnalysis=[bind(ROOT/'scripts/analyze-launcher-runtime.py'),bind(ROOT/'scripts/analyze-streaming-benchmark-211.py'),bind(Path('H:/PS4-Java-Builds/native-launcher-console-2.03/runtime-analysis-20261024.json'))],
            driverArchiveChangesFrom202=['RADV:ac_orbis_drm.c.o','RADV:winsys_amdgpu_radv_amdgpu_bo.c.o','Gallium:zink_bo.c.o'],driverArchiveChangesFromHistoricalEngine=['RADV:ac_orbis_drm.c.o','RADV:winsys_amdgpu_radv_amdgpu_bo.c.o','Gallium:zink_bo.c.o'],preservationLegacyFieldNote='The preservation receipt legacy gpuArchiveOnlyVaMemberChanged field describes the retained historical202 policy reference, not the entire final driver. Exact linked archives and active placement/member receipts are authoritative.',
            baseline202ControllerFpsFixUserConfirmed=True,driverArchiveChangesFrom203=['Gallium:zink_bo.c.o','RADV:ac_orbis_drm.c.o'],driverArchiveChangesFrom208=['RADV:ac_orbis_drm.c.o'],driverArchiveChangesFrom209=['RADV:ac_orbis_drm.c.o'],driverArchiveChangesFrom210=['RADV:ac_orbis_drm.c.o'],gpuDemandPolicy=bind(ROOT/'artifacts/launcher-gpu-demand-2.11-v3.json'),virtualWindowBytes=2147483648,privatePhysicalBytes=33570816,nativeArchiveScopeNote='Only RADV ac_orbis_drm.c.o changes versus210; all other linked members and runtime Java helper bodies beyond version strings identical210. Demand-backed2GiBVA/private33570816bytes plus exact live BO pages; CPU preflight is not GPU proof. Preserve aligned mesh,framebuffer,controllerFPS,64MiB ring,FO49/C1/heap/audio/LAN/worlds.',
            finalReviewClarification='ChunkProfileLoader runtime findClass changed; official installer instrumentation/derivation method bodies and tested installer algorithm remain unchanged and nine actual signed Vanilla classes passed separately. Legacy review installerChange wording must not be read as whole-loader byte identity.',
            consoleTested=False,fullAuthenticationVerified=False,controlifyPhysicalInputVerified=False,
            nativeSharedMemoryTransferVerified=False,publicRedistributionReady=False,
            nextAction='Manually install211 package-v2. ExistingBench204FabricSmooth/settings unchanged: explore3-5minutes,checkterrain/controller/audio,SaveQuit/reopen ifstable. Noreset/newworld/F9/resolutionexercise. LeavefailurewithFTPenabled. Verify positive demand-enabled marker before attributing result to new allocator. No physical211 stability/performance claim.',
            existingWorldsModified=False,standaloneRescueModified=False,
            sourceProvenance='New source/object/package receipts retained. Historical whole-runtime provenance remains partial; no clean-public-build claim.',
            packageSourceNote='Final211 build-v2 consumes demand native-v3. Earlier internal211 build-v1/native-v1,v2 never delivered. Post-package host finalizer/collector documentation does not alter packaged runtime. Exact linked-member and final source receipts govern; inherited whole-engine provenance partial.')

target.write_text(json.dumps(result,indent=2)+'\n')
# Freeze only the named new candidate, never a computed parent or another checkout.
assert HERE.resolve()==(ROOT/'native/launcher-v211').resolve()
for row in source:Path(row['path']).chmod(0o444)
for path in [ROOT/'docs/native-launcher-2.11.md',target,*[Path(row['path']) for row in receipts]]:path.chmod(0o444)
print(target)
