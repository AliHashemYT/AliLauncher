"""Preserve this delivered candidate and its limits for the next developer."""
from pathlib import Path
from datetime import datetime, timezone
import json
from common import ROOT, HERE, bind

target=ROOT/'artifacts/native-launcher-handoff-1.90-v1.json'
assert not target.exists()
names=['native-launcher-build-1.90-v1.json','native-launcher-review-1.90-v1.json',
       'native-launcher-package-1.90-v1.json','native-launcher-delivery-1.90-v1.json',
       'native-launcher-preservation-1.90-v1.json','native-fabric-seed-1.87-v3.json',
       'native-fabric-combined-reference-1.90-v1.json','native-launcher-input-reference-1.90-v1.json',
       'launcher-trust-1.87-v1.json','native-launcher-proprietary-audit-1.86-v1.json',
       'native-account-shared-reference-1.90-v1.json','launcher-modules-1.89-v1.json','launcher-modules-1.89-v2.json','launcher-modules-1.89-v3.json','launcher-platform-storage-reference-1.90-v1.json','launcher-outgoing-reference-1.90-v1.json','runtime-image-contract-1.90-v1.json','runtime-image-contract-reference-1.90-v1.json','runtime-image-contract-integration-1.90-v1.json','native-auth-bindings-1.90-v1.json','native-launcher-1.89-outcome-v1.json']
receipts=[bind(ROOT/'artifacts'/name) for name in names]
delivery=json.loads((ROOT/'artifacts'/names[3]).read_text())
assert delivery['transferVerified'] is True and delivery['installOrLaunchPerformed'] is False
source=[]
for file in sorted(HERE.rglob('*')):
    if file.is_file() and '__pycache__' not in file.parts:
        assert not file.is_symlink()
        source.append(bind(file))
docs=[bind(ROOT/'docs/native-launcher-1.90.md'),bind(ROOT/'README.md'),bind(ROOT/'docs/agent-handoff.md')]
result=dict(schema=1,status='delivered_repair_candidate_frozen_awaiting_physical_saved_login_outbound_Fabric_gates',
            utc=datetime.now(timezone.utc).isoformat(),remotePackage=delivery['remote'],
            package=delivery['package'],source=source,receipts=receipts,documents=docs,
            consoleTested=False,fullAuthenticationVerified=False,controlifyPhysicalInputVerified=False,
            nativeSharedMemoryTransferVerified=False,publicRedistributionReady=False,
            nextAction='Install1.90 manually and check QR/account startup first. Report furthest screen or code, keep FTP enabled. If sign-in works, reopen for saved-login behavior. Do not reset worlds or send credentials/device codes.',
            existingWorldsModified=False,standaloneRescueModified=False,
            sourceProvenance='New source/object/package receipts retained. Historical whole-runtime provenance remains partial; no clean-public-build claim.',
            packageSourceNote='The finalizer generates the post-delivery local handoff receipt; it does not change packaged runtime bytes.')
target.write_text(json.dumps(result,indent=2)+'\n')
# Freeze only the named new candidate, never a computed parent or another checkout.
assert HERE.resolve()==(ROOT/'native/launcher-v190').resolve()
for row in source:Path(row['path']).chmod(0o444)
for path in [ROOT/'docs/native-launcher-1.90.md',target,*[Path(row['path']) for row in receipts]]:path.chmod(0o444)
print(target)
