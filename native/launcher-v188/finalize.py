"""Preserve this delivered candidate and its limits for the next developer."""
from pathlib import Path
from datetime import datetime, timezone
import json
from common import ROOT, HERE, bind

target=ROOT/'artifacts/native-launcher-handoff-1.88-v1.json'
assert not target.exists()
names=['native-launcher-build-1.88-v4.json','native-launcher-review-1.88-v1.json',
       'native-launcher-package-1.88-v1.json','native-launcher-delivery-1.88-v1.json',
       'native-launcher-preservation-1.88-v1.json','native-fabric-seed-1.87-v3.json',
       'native-fabric-combined-reference-1.88-v6.json','native-launcher-input-reference-1.88-v1.json',
       'launcher-trust-1.87-v1.json','native-launcher-proprietary-audit-1.86-v1.json',
       'native-account-shared-reference-1.88-v1.json','native-launcher-1.87-outcome-v1.json']
receipts=[bind(ROOT/'artifacts'/name) for name in names]
delivery=json.loads((ROOT/'artifacts'/names[3]).read_text())
assert delivery['transferVerified'] is True and delivery['installOrLaunchPerformed'] is False
source=[]
for file in sorted(HERE.rglob('*')):
    if file.is_file() and '__pycache__' not in file.parts:
        assert not file.is_symlink()
        source.append(bind(file))
docs=[bind(ROOT/'docs/native-launcher-1.88.md'),bind(ROOT/'README.md'),bind(ROOT/'docs/agent-handoff.md')]
result=dict(schema=1,status='delivered_candidate_frozen_awaiting_physical_QR_Fabric_handoff_gate',
            utc=datetime.now(timezone.utc).isoformat(),remotePackage=delivery['remote'],
            package=delivery['package'],source=source,receipts=receipts,documents=docs,
            consoleTested=False,fullAuthenticationVerified=False,controlifyPhysicalInputVerified=False,
            nativeSharedMemoryTransferVerified=False,publicRedistributionReady=False,
            nextAction='Manual install/startup; direct QR with app notice or local vault unlock; use Microsoft consent only for the expected registration. Play genuine 1.20.1 Fabric with Safe Mode off; report furthest stage or visible error. Keep FTP enabled; no credentials or device code in chat.',
            existingWorldsModified=False,standaloneRescueModified=False,
            sourceProvenance='New source/object/package receipts retained. Historical whole-runtime provenance remains partial; no clean-public-build claim.',
            packageSourceNote='The finalizer generates the post-delivery local handoff receipt; it does not change packaged runtime bytes.')
target.write_text(json.dumps(result,indent=2)+'\n')
# Freeze only the named new candidate, never a computed parent or another checkout.
assert HERE.resolve()==(ROOT/'native/launcher-v188').resolve()
for row in source:Path(row['path']).chmod(0o444)
for path in [ROOT/'docs/native-launcher-1.88.md',target,*[Path(row['path']) for row in receipts]]:path.chmod(0o444)
print(target)
