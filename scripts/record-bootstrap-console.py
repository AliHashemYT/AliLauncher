"""Bind a reviewed blocked JNI entry-point console cycle to its exact package."""
import argparse
import hashlib
import json
from pathlib import Path
from ps4_console_evidence import match_capabilities

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--directory', type=Path, required=True)
parser.add_argument('--reviewed-cycle', action='store_true', required=True,
                    help='Only after reviewing installation, dashboard, export, home return and helper disconnect')
parser.add_argument('--retest', action='store_true',
                    help='Record a second launch with reviewed Cross platform retest; preserve installation receipt')
args = parser.parse_args()
directory = args.directory.resolve()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
ftp = json.loads((directory / 'ftp-report.json').read_text())
cap = json.loads((directory / 'capabilities.json').read_text())
log = (directory / 'diagnostic.log').read_text()
identity = match_capabilities(log, cap)
build_dir = root / 'build/ps4-jni-bootstrap'
build = json.loads((build_dir / 'build-evidence.json').read_text(encoding='utf-8-sig'))
if identity.get('status') != 'matched' or identity.get('appVersion') != '1.18':
    raise ValueError('Expected matching console log and capability identity for 1.18')
if build.get('appVersion') != '1.18' or sha(build_dir / build['pkg']) != build['sha256']:
    raise ValueError('Frozen package changed')
for entry in ftp['files']:
    if sha(directory / entry['name']) != entry['sha256']:
        raise ValueError('FTP file changed: ' + entry['name'])
uploads = [json.loads(p.read_text()) for p in (root / 'artifacts').glob('ftp-package-*.json')]
upload = next(item for item in uploads if item.get('sha256') == build['sha256']
              and item.get('status') == 'uploaded_and_readback_verified')
result = cap['probes']['jvmBootstrap']
expected = {'status': 'blocked', 'code': 0, 'attempted': True, 'createReturnCode': -1,
            'locateCode': 0, 'moduleCode': 0, 'pathsCode': 0, 'vmPresent': False,
            'envPresent': False, 'startupPhase': 2, 'memoryCode': 2,
            'runtimeImageCode': 2, 'jniVmCreated': False, 'javaExecuted': False}
if any(result.get(key) != value for key, value in expected.items()) or cap['nativePlay']:
    raise ValueError('Unexpected JNI startup result; inspect without claiming VM success')
if ftp['lastUsbExportCode'] != 0 or 'stage=shell-exit-request' not in log:
    raise ValueError('Export or exit evidence missing')
if 'JNI_CreateJavaVM returned: -1' not in log:
    raise ValueError('JNI return evidence missing')
if args.retest:
    installed = json.loads((root / 'artifacts/console-launch-1.18.json').read_text())
    if installed['packageSha256'] != build['sha256'] or not installed['reviewedControllerCycle']['installationAutomated']:
        raise ValueError('Matching reviewed installation receipt missing')
    if log.count('stage=JNI_CreateJavaVM begin - production gate retained') != 1 or log.count('JNI_CreateJavaVM returned: -1') != 1:
        raise ValueError('Expected exactly one JNI startup attempt; retest must not retry the JVM')
    if 'retest pthread: 0' not in log or 'retest clock: 0' not in log:
        raise ValueError('Successful platform retest evidence missing')
receipt = {'schema': 1, 'appVersion': '1.18', 'target': 'base PS4', 'firmware': '11.00',
    'runId': identity['runId'], 'sourceDirectory': str(directory), 'files': ftp['files'],
    'packageSha256': build['sha256'], 'verifiedUpload': upload,
    'source': 'Reviewed live Edge capture-card feed, native Chiaki acknowledgements and matching FTP logs',
    'diagnostics': {'launch': 'passed', 'dashboard': 'reached',
        'foundationProbes': {k: cap['probes'][k] for k in ('display', 'pad', 'storage', 'heap',
            'threads', 'clock', 'networkLoopback', 'executableMapping')},
        'componentProbes': {k: v for k, v in cap['probes'].items() if k not in
            ('display', 'pad', 'storage', 'heap', 'threads', 'clock', 'networkLoopback', 'executableMapping')},
        'usbExport': 'passed', 'exit': 'passed; visually returned to home and logged shell-exit-request'},
    'reviewedControllerCycle': {'exactPackageSelected': 'PS4-Java-Diagnostics-1.18.pkg / PSJV00001 v1.18',
        'existingProjectPackageReplacementConfirmed': not args.retest, 'installationAutomated': not args.retest,
        'launchVisuallyVerified': True, 'dashboardVersion': '1.18', 'cachedHomeBadgeVersion': '1.17',
        'exportVisuallyVerified': True, 'exitHomeScreenVisuallyVerified': True, 'retestPerformed': args.retest,
        'buttonAcknowledgements': 'pressed_and_released', 'releaseAcknowledgement': 'released',
        'disconnectAcknowledgement': 'disconnected', 'helperExitCode': 0, 'imageFilesSaved': False},
    'jniInvocationExecuted': True, 'jniVmCreated': False, 'javaExecuted': False, 'nativePlay': False}
if args.retest:
    receipt['reviewedControllerCycle']['installationReceipt'] = str(root / 'artifacts/console-launch-1.18.json')
    receipt['reviewedControllerCycle']['retestScope'] = 'Heap, thread, clock and loopback checks; JVM entry is not retried'
    receipt['reviewedControllerCycle']['jniAttempts'] = 1
suffix = '-retest' if args.retest else ''
target = root / f'artifacts/console-launch-1.18{suffix}.json'
target.write_text(json.dumps(receipt, indent=2) + '\n')
(root / f'artifacts/openjdk-jni-bootstrap-console{suffix}.json').write_text(json.dumps({
    'schema': 1, 'appVersion': '1.18', 'runId': identity['runId'],
    'packageSha256': build['sha256'], 'sourceDirectory': str(directory),
    'capabilitiesSha256': sha(directory / 'capabilities.json'), 'inputs': build['jvmBootstrapInputs'],
    'hotspotBuild': build['hotspotBootstrapBuild'], 'result': result, 'consoleTested': True,
    'jniInvocationExecuted': True, 'jniVmCreated': False, 'javaExecuted': False,
    'scope': 'Actual JNI_CreateJavaVM returned JNI_ERR at production memory gate; no Java VM created'
}, indent=2) + '\n')
control_path = root / 'artifacts/ps4-controller-console.json'
control = json.loads(control_path.read_text())
control['latestDiagnosticEvidence'] = {'path': str(directory / 'ftp-report.json'), 'appVersion': '1.18',
    'runId': identity['runId'], 'capabilityIdentity': 'matched', 'packageSha256': build['sha256'],
    'lastUsbExportCode': 0}
control['automatedPackageCycles'].append({'receipt': str(target), 'appVersion': '1.18',
    'installationAutomated': not args.retest, 'retestPerformed': args.retest})
control['currentObservation']['controllerSessionLeftConnected'] = False
control_path.write_text(json.dumps(control, indent=2) + '\n')
capture_path = root / 'artifacts/ps4-capture-control-console.json'
previous = root / ('artifacts/ps4-capture-control-console-1.18.json' if args.retest
                   else 'artifacts/ps4-capture-control-console-1.17.json')
if not previous.exists():
    previous.write_bytes(capture_path.read_bytes())
capture = json.loads(capture_path.read_text())
capture.update(appVersion='1.18', runId=identity['runId'], packageSha256=build['sha256'],
               consoleReport=str(target), historicalCaptureReceipt=str(previous))
capture_path.write_text(json.dumps(capture, indent=2) + '\n')
print(json.dumps({'receipt': str(target), 'runId': identity['runId'], 'jniInvocationExecuted': True,
                  'jniVmCreated': False, 'javaExecuted': False}))
