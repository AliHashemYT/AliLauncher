"""Bind actual153 preservation to TLS gates and the corrected runtime inventory."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

ROOT = Path(__file__).resolve().parents[2]

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def main():
    target = ROOT / 'artifacts/gpu-delivery-1.54-qualification.json'
    assert not target.exists()
    path = ROOT / 'artifacts/gpu-window-delivery-1.54.json'
    delivery = json.loads(path.read_text())
    assert delivery['appVersion'] == '1.54' and delivery['transferVerified']
    assert delivery['status'] == 'uploaded_native_java_gpu_probe_frozen_and_readback_verified'
    assert binding(delivery['preservationIndex']['path']) == delivery['preservationIndex']
    index = json.loads(Path(delivery['preservationIndex']['path']).read_text())
    assert index['packageSha256'] == delivery['package']['sha256']
    lookup = {row['originalPath']: row for row in index['files']}
    assert len(lookup) == len(index['files'])
    def frozen(path):
        row = binding(path)
        copy = lookup[row['path']]
        assert (copy['bytes'], copy['sha256']) == (row['bytes'], row['sha256'])
        assert binding(copy['preservedPath']) == dict(path=copy['preservedPath'], bytes=row['bytes'], sha256=row['sha256'])
        return row
    required = [
        'native/gpu/window-delivery-v154/stage.py',
        'native/gpu/window-delivery-v154/phase_gates.py',
        'native/gpu/window-delivery-v154/record.py',
        'native/gpu/window-delivery-v154/README.md',
        'docs/native-gpu-stb-1.54.md',
        'artifacts/java-tls-loopback-reference-v1.json',
        'artifacts/tls-jni-session-reference-v1.json',
        'artifacts/tls-receipt-reference-v154.json',
        'artifacts/phase-final-reference-v154.json',
        'artifacts/gpu-window-console-1.52-success.json',
        'artifacts/gpu-window-console-1.53-partial.json',
        'artifacts/phase-trace-reference-v1.json',
        'artifacts/gpu-runtime-inventory-1.52-erratum.json',
        'native/gpu/window-delivery-v152/stage-v3.py',
        'native/gpu/window-delivery-v152/ec_gates-v2.py',
    ]
    retained = [frozen(ROOT / name) for name in required]
    package = json.loads(Path(delivery['packageReport']['path']).read_text())
    assert binding(delivery['packageReport']['path']) == delivery['packageReport']
    assert package['package'] == delivery['package']
    assert package['runtimeLayout']['runtimeFileCount'] == len(package['runtimePayloads']) == 61
    assert all(str((ROOT / name).resolve()) not in lookup for name in ('README.md', 'docs/agent-handoff.md'))
    value = dict(schema=1, status='qualified_verified_tls_loopback_candidate_delivery',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(), appVersion='1.54',
        buildId=delivery['buildId'], package=delivery['package'], delivery=binding(path),
        preservationIndex=delivery['preservationIndex'], preservedQualifications=retained,
        actualRuntimeFileCount=61, reportedRuntimeFileCount=61,
        historical152CountQualificationRetained=True,
        selectedStage='native/gpu/window-delivery-v154/stage.py',
        readmeAndHandoffAbsentFromPreservationIndex=True,
        consoleTested=False, nativePlay=False, tlsLoopbackVerifiedOnPs4=False,
        internetHttpsVerifiedOnPs4=False, productionTrustPolicyApproved=False,
        inputs=[binding(__file__), binding(path)],
        scope='Actual verified153 upload/readback is bound to rehashed preserved TLS references, gates and accepted152 qualifications. Dynamic inventory count matches61. No console or Internet HTTPS/authentication claim.')
    target.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(status=value['status'], report=str(target), preservedFiles=len(index['files']), reusedFiles=index['reusedPreviouslyFrozenFiles'])))

if __name__ == '__main__':
    main()
