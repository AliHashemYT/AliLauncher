"""Preserve this delivered candidate and its limits for the next developer."""
from pathlib import Path
from datetime import datetime, timezone
import json
from common import ROOT, HERE, bind

target=ROOT/'artifacts/native-launcher-handoff-1.95-v1.json'
assert not target.exists()
names=['native-launcher-build-1.95-v1.json','native-launcher-review-1.95-v3.json',
       'native-launcher-package-1.95-v3.json','native-launcher-delivery-1.95-v1.json',
       'native-launcher-preservation-1.95-v3.json','fabric-resource-pool-1.94-v1.json',
       'native-fabric-combined-reference-1.95-v3.json','native-launcher-input-reference-1.95-v1.json',
       'launcher-trust-1.87-v1.json','native-launcher-proprietary-audit-1.86-v1.json',
       'native-account-shared-reference-1.95-v1.json','launcher-modules-1.89-v1.json','launcher-modules-1.89-v2.json','launcher-modules-1.89-v3.json','launcher-platform-storage-reference-1.95-v1.json','launcher-modulepath-1.95-v1.json','launcher-modulepath-reference-1.95-v1.json','launcher-boot-integration-1.95-v3.json','native-auth-bindings-1.95-v3.json','native-launcher-1.91-outcome-v1.json','launcher-file-budget-reference-1.95-v1.json','launcher-core-actions-reference-1.95-v2.json','native-launcher-1.92-outcome-v1.json','launcher-directory-reference-1.95-v2.json','native-launcher-1.93-outcome-v1.json','fabric-resource-pool-1.94-v1.json','fabric-resource-pool-reference-1.94-v1.json','fabric-resource-integration-1.95-v1.json','native-launcher-1.94-outcome-v1.json','launcher-http-integration-1.95-v1.json']
receipts=[bind(ROOT/'artifacts'/name) for name in names]
delivery=json.loads((ROOT/'artifacts'/names[3]).read_text())
assert delivery['transferVerified'] is True and delivery['installOrLaunchPerformed'] is False
source=[]
for file in sorted(HERE.rglob('*')):
    if file.is_file() and '__pycache__' not in file.parts:
        assert not file.is_symlink()
        source.append(bind(file))
docs=[bind(ROOT/'docs/native-launcher-1.95.md'),bind(ROOT/'README.md'),bind(ROOT/'docs/agent-handoff.md')]
result=dict(schema=1,status='delivered_Controlify_HTTP_API_repair_physical_validation_pending',
            utc=datetime.now(timezone.utc).isoformat(),remotePackage=delivery['remote'],
            package=delivery['package'],source=source,receipts=receipts,documents=docs,
            consoleTested=False,fullAuthenticationVerified=False,controlifyPhysicalInputVerified=False,
            nativeSharedMemoryTransferVerified=False,publicRedistributionReady=False,
            nextAction='Install only1.95 manually; keep working login/account. Launch Fabric Safe Mode OFF, report furthest title/world/controller stage or exact failure. No world reset. Keep FTP enabled and preserve error for separate log collection.',
            existingWorldsModified=False,standaloneRescueModified=False,
            sourceProvenance='New source/object/package receipts retained. Historical whole-runtime provenance remains partial; no clean-public-build claim.',
            packageSourceNote='The finalizer generates the post-delivery local handoff receipt; it does not change packaged runtime bytes.')
target.write_text(json.dumps(result,indent=2)+'\n')
# Freeze only the named new candidate, never a computed parent or another checkout.
assert HERE.resolve()==(ROOT/'native/launcher-v195').resolve()
for row in source:Path(row['path']).chmod(0o444)
for path in [ROOT/'docs/native-launcher-1.95.md',target,*[Path(row['path']) for row in receipts]]:path.chmod(0o444)
print(target)
