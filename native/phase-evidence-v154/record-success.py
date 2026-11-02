"""Accept TLS loopback only from a complete actual153 package/run receipt."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, importlib.util, json

ROOT = Path(__file__).resolve().parents[2]

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def read(row):
    assert binding(row['path']) == row
    return json.loads(Path(row['path']).read_text())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    target = ROOT / 'artifacts/gpu-window-console-1.54-success.json'
    progress = ROOT / 'artifacts/launcher-progress-tls-1.54-success.json'
    assert not target.exists() and not progress.exists()
    receipt = json.loads(args.receipt.read_text())
    assert receipt['status'] == 'passed_java_gpu_window_correctness' and receipt['appVersion'] == '1.54'
    assert receipt['cleanExitUserConfirmed'] and not receipt['userReportedCrash']
    path = ROOT / 'artifacts/gpu-window-delivery-1.54.json'
    delivery = json.loads(path.read_text())
    assert delivery['transferVerified'] and receipt['delivery'] == binding(path)
    assert receipt['buildId'] == delivery['buildId'] and receipt['packageSha256'] == delivery['package']['sha256']
    reader = ROOT / 'native/gpu/window-delivery-v154/record.py'
    spec = importlib.util.spec_from_file_location('actual153_tls_receiver', reader)
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert read(delivery['schemaReference'])['validator'] == binding(reader)
    files = {}
    for row in receipt['files']:
        assert binding(row['path']) == row
        files[Path(row['path']).name] = Path(row['path']).read_bytes()
    prefix = 'v154-' + receipt['runId']
    expected = validator.expected_identity(delivery, receipt['runId'])
    operations = validator.trace(files[prefix + '-trace.jsonl'], expected)
    summary = validator.summary(files[prefix + '-summary.json'], expected)
    assert summary == receipt['summary'] and files[prefix + '-fault.json'] == b''
    validator.identity(validator.strict_json(files[prefix + '-driver.log'].splitlines()[0]), expected)
    validator.validate_success(summary, operations)
    assert operations[-1] == receipt['lastTraceRecord'] == dict(operation='shell-exit-request', stage=6, code=0)
    assert [event['javaStage'] for event in operations if event.get('javaStage', '').startswith('Zero runtime gate ')] == ['Zero runtime gate ' + str(n) for n in range(1, 11)]
    package = read(delivery['packageReport'])
    session = read(package['sessionReport'])
    previous = read(session['tlsPreviousAccepted'])
    reference = read(session['tlsReference'])
    assert previous['selectedCombinedAssertions'] == 358 and previous['sourceEcProviderVerifiedOnPs4'] and previous['cleanExitUserConfirmed']
    assert len(package['runtimePayloads']) == package['runtimeLayout']['runtimeFileCount'] == 61
    assert session['staticBindings'] == 4424 and session['entryHeapMiB'] == 128
    assert session['tlsExpectedChecks'] == reference['expectedChecks'] == summary['javaTls']['checks'] == 53
    assert session['tlsExpectedMask'] == summary['javaTls']['result'] == 127
    assert session['tlsExpectedCheckpoints'] == summary['javaTls']['checkpoints'] == 15
    assert reference['connectionsRestrictedToIpv4Loopback'] and not reference['globalTrustBundleApproved']
    value = dict(schema=1, status='passed_tls_loopback_and_retained_ec_network_gpu_workload',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(), appVersion='1.54', runId=receipt['runId'],
        buildId=receipt['buildId'], packageSha256=receipt['packageSha256'], consoleReceipt=binding(args.receipt),
        delivery=binding(path), packageBuild=delivery['packageReport'], nativeBuild=package['sessionReport'],
        previousAcceptedConsole=session['tlsPreviousAccepted'], rawRecords=receipt['files'], summary=summary,
        selectedCombinedAssertions=411, previousSelectedAssertions=358, tlsAssertions=53, tlsScenarios=7,
        javaManagementChecks=19, sourceEcProviderVerifiedOnPs4=True, tlsLoopbackVerifiedOnPs4=True,
        tlsProtocol='TLSv1.3', tlsCipherSuite='TLS_AES_128_GCM_SHA256',
        loopbackCertificateAndHostnameRejectionsVerifiedOnPs4=True, publicTestIdentityOnly=True,
        internetHttpsVerifiedOnPs4=False, productionTrustPolicyApproved=False,
        secureEntropyVerified=False, cryptographicEntropyStrengthEstablished=False,
        dnsLookupVerifiedOnPs4=True, applicationDnsRouter='192.168.1.1', consoleSystemDnsChanged=False,
        credentialsUsed=False, cleanExitUserConfirmed=True, consoleTested=True,
        actualMinecraftGameStartupTested=False, worldStarted=False, fabricTested=False,
        nativePlay=False, jitEnabled=False, gamePerformanceMeasured=False,
        reproducibleSourceBuildEstablished=False, publicBinaryRedistributionReady=False,
        sourceProvenanceStatus=package['sourceProvenanceStatus'],
        inputs=[binding(__file__), binding(reader), binding(ROOT / 'docs/native-gpu-stb-1.54.md')],
        scope='Complete actual package/run proves53 TLS loopback assertions using standard PKIX/HTTPS identity with PUBLIC TEST identity, all358 prior selected assertions, management and GPU/audio/input/lifecycle. No external HTTPS, production trust/entropy certification, account, game/world, JIT or performance claim.')
    target.write_text(json.dumps(value, indent=2) + '\n')
    state = dict(schema=1, status='native_tls_loopback_operational_external_https_and_auth_pending',
        appVersion='1.54', runId=receipt['runId'], buildId=receipt['buildId'], consoleEvidence=binding(target),
        consoleReceipt=binding(args.receipt), selectedCombinedAssertions=411, javaManagementChecks=19,
        nativePlay=False, jitEnabled=False, secureEntropyVerified=False,
        tlsLoopbackVerifiedOnPs4=True, internetHttpsVerifiedOnPs4=False, productionTrustPolicyApproved=False,
        remaining=['Production trust/entropy policy review and actual public HTTPS',
            'Authorized account/ownership/official install and native profile UI integration',
            'Authenticated client startup and remaining Java/native dependencies',
            'World/save/reload, Fabric/controller mods, JIT/performance/stability',
            'Source reproducibility, license review and public component release'])
    progress.write_text(json.dumps(state, indent=2) + '\n')
    print(json.dumps(dict(status=value['status'], report=str(target), progress=str(progress))))

if __name__ == '__main__':
    main()
