"""Summarize the actual readback-verified153 delivery; no target TLS claim."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

ROOT = Path(__file__).resolve().parents[2]

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def read(row):
    assert binding(row['path']) == {key: row[key] for key in ('path', 'bytes', 'sha256')}
    return json.loads(Path(row['path']).read_text())

def main():
    target = ROOT / 'artifacts/launcher-progress-tls-1.54-delivered.json'
    assert not target.exists()
    path = ROOT / 'artifacts/gpu-window-delivery-1.54.json'
    delivery = json.loads(path.read_text())
    assert delivery['status'] == 'uploaded_native_java_gpu_probe_frozen_and_readback_verified'
    assert delivery['transferVerified'] and delivery['appVersion'] == '1.54'
    assert not delivery['consoleTested'] and not delivery['nativePlay']
    assert delivery['remotePackage'] == '/data/pkg/PS4-Java-GPU-Probe-1.54.pkg'
    for key in ('package', 'preservedPackage', 'packageReadback'):
        assert binding(delivery[key]['path']) == {k: delivery[key][k] for k in ('path', 'bytes', 'sha256')}
        assert delivery[key]['bytes'] == delivery['package']['bytes']
        assert delivery[key]['sha256'] == delivery['package']['sha256']
    assert delivery['packageReadback']['remote'] == delivery['remotePackage']
    package = read(delivery['packageReport'])
    session = read(package['sessionReport'])
    index = read(delivery['preservationIndex'])
    schema = read(delivery['schemaReference'])
    assert package['buildId'] == session['buildId'] == delivery['buildId']
    assert package['package'] == delivery['package']
    assert len(package['runtimePayloads']) == package['runtimeLayout']['runtimeFileCount'] == 61
    assert session['staticBindings'] == 4424 and session['entryHeapMiB'] == 128
    assert index['packageSha256'] == delivery['package']['sha256']
    assert index['packageReportSha256'] == delivery['packageReport']['sha256']
    assert schema['checks'] == 1203
    proof = delivery['stageValidation']
    assert proof['status'] == 'passed_native_java_gpu_package_validation'
    assert proof['completeSessionSourceClosureReverified'] and proof['selfOelfTlsLifecycleVerified']
    assert proof['receiptSchemaChecks'] == 1203
    reference = read(session['tlsReference'])
    jni = read(session['tlsSessionReference'])
    previous = read(session['tlsPreviousAccepted'])
    assert reference['expectedChecks'] == session['tlsExpectedChecks'] == 53
    assert reference['expectedMask'] == session['tlsExpectedMask'] == 127
    assert reference['expectedCheckpoints'] == session['tlsExpectedCheckpoints'] == 15
    assert len(reference['scenarios']) == 7 and reference['connectionsRestrictedToIpv4Loopback']
    assert not reference['globalTrustBundleApproved'] and not reference['livePrivateKeysOrTokensUsed']
    assert jni['caseCount'] == 12 and jni['callbacksUnregisteredOnAllRegisteredPaths']
    assert previous['selectedCombinedAssertions'] == 358 and previous['sourceEcProviderVerifiedOnPs4']
    assert previous['cleanExitUserConfirmed']
    external = ROOT / 'artifacts/minecraft-entry-client-delivery-v1.json'
    client = json.loads(external.read_text())
    assert client['transferVerified'] and client['sourceClient'] == session['entryClient']
    assert client['remote'] == session['entryClientTarget']
    assert binding(client['readback']['path']) == client['readback']
    value = dict(schema=1, status='tls_loopback_candidate_delivered_console_run_pending',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(), appVersion='1.54',
        buildId=delivery['buildId'], packageSha256=delivery['package']['sha256'],
        packageBytes=delivery['package']['bytes'], delivery=binding(path),
        packageBuild=delivery['packageReport'], preservationIndex=delivery['preservationIndex'],
        sourceFileCount=len(index['files']), runtimePayloads=61,
        tlsReference=session['tlsReference'], tlsJniReference=session['tlsSessionReference'],
        tlsExpectedChecks=53, tlsExpectedMask=127, tlsExpectedCheckpoints=15,
        tlsScenarios=7, publicTestIdentityOnly=True, externalTlsConnectionTested=False,
        globalTrustBundleApproved=False, sourceClosureReverified=True, schemaChecks=1203,
        priorAcceptedConsole=session['tlsPreviousAccepted'], separateClientDelivery=binding(external),
        javaHeapMiB=128, consoleTested=False, tlsLoopbackVerifiedOnPs4=False,
        internetHttpsVerifiedOnPs4=False, actualMinecraftGameStartupTested=False,
        nativePlay=False, jitEnabled=False, publicBinaryRedistributionReady=False,
        inputs=[binding(__file__)], nextAction='Manual install and one automatic run, then actual package/run-bound FTP receipt. No physical input exercise.',
        scope='Actual validated, frozen and full-readback-verified private TLS loopback candidate. Accepted152 remains the target baseline. Public test identity is not production trust; no153 TLS, Internet HTTPS, auth, game/world, JIT or performance claim.')
    target.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(status=value['status'], report=str(target), packageSha256=value['packageSha256'])))

if __name__ == '__main__':
    main()
