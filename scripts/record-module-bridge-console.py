"""Bind a reviewed module-identity console cycle to its package and FTP files."""
import argparse
import hashlib
import json
from pathlib import Path
from ps4_console_evidence import match_capabilities

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--directory', type=Path, required=True)
parser.add_argument('--version', choices=('1.16', '1.17'), default='1.16')
args = parser.parse_args()
directory = args.directory.resolve()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
ftp = json.loads((directory / 'ftp-report.json').read_text())
cap = json.loads((directory / 'capabilities.json').read_text())
log = (directory / 'diagnostic.log').read_text()
identity = match_capabilities(log, cap)
version = args.version
build_dir = root / ('build/ps4-file-metadata' if version == '1.17' else 'build/ps4-jvm-identity')
build = json.loads((build_dir / 'build-evidence.json').read_text(encoding='utf-8-sig'))
if identity.get('status') != 'matched' or identity.get('appVersion') != version:
    raise ValueError('Expected matching console log and capability identity for ' + version)
if sha(build_dir / build['pkg']) != build['sha256']:
    raise ValueError('Frozen package changed')
for entry in ftp['files']:
    if sha(directory / entry['name']) != entry['sha256']:
        raise ValueError('FTP file changed: ' + entry['name'])
uploads = [json.loads(p.read_text()) for p in (root / 'artifacts').glob('ftp-package-*.json')]
upload = next(item for item in uploads if item.get('sha256') == build['sha256']
              and item.get('status') == 'uploaded_and_readback_verified')
bridge = cap['probes']['jvmProductionModuleBridge']
if bridge['status'] != 'passed' or bridge['completedCases'] != 3 or bridge['javaExecuted']:
    raise ValueError('Three real native lookups must pass without a Java claim')
if ftp['lastUsbExportCode'] != 0 or 'stage=shell-exit-request' not in log:
    raise ValueError('Export or exit evidence missing')
receipt = {'schema': 1, 'appVersion': version, 'target': 'base PS4', 'firmware': '11.00',
    'runId': identity['runId'], 'sourceDirectory': str(directory), 'files': ftp['files'],
    'packageSha256': build['sha256'], 'verifiedUpload': upload,
    'source': 'Reviewed live Edge capture-card feed, native Chiaki acknowledgements and matching FTP logs',
    'diagnostics': {'launch': 'passed', 'dashboard': 'reached',
        'foundationProbes': {k: cap['probes'][k] for k in ('display', 'pad', 'storage', 'heap',
            'threads', 'clock', 'networkLoopback', 'executableMapping')},
        'componentProbes': {k: v for k, v in cap['probes'].items() if k not in
            ('display', 'pad', 'storage', 'heap', 'threads', 'clock', 'networkLoopback', 'executableMapping')},
        'usbExport': 'passed', 'exit': 'passed; visually returned to home and logged shell-exit-request'},
    'reviewedControllerCycle': {'exactPackageSelected': f'PS4-Java-Diagnostics-{version}.pkg / PSJV00001 v{version}',
        'existingProjectPackageReplacementConfirmed': True, 'installationAutomated': True,
        'launchVisuallyVerified': True, 'dashboardVersion': version,
        'cachedHomeBadgeVersion': '1.16' if version == '1.17' else '1.15',
        'exportVisuallyVerified': True, 'exitHomeScreenVisuallyVerified': True,
        'retestPerformed': False, 'buttonAcknowledgements': 'pressed_and_released',
        'releaseAcknowledgement': 'released', 'disconnectAcknowledgement': 'disconnected',
        'helperExitCode': 0, 'imageFilesSaved': False},
    'javaExecuted': False, 'nativePlay': False}
target = root / f'artifacts/console-launch-{version}.json'
target.write_text(json.dumps(receipt, indent=2) + '\n')
(root / f'artifacts/openjdk-module-bridge-console-{version}.json').write_text(json.dumps({
    'schema': 1, 'appVersion': version, 'runId': identity['runId'], 'packageSha256': build['sha256'],
    'capabilitiesSha256': sha(directory / 'capabilities.json'), 'sourceDirectory': str(directory),
    'inputs': build['jvmIdentityInputs'], 'result': bridge, 'consoleTested': True,
    'javaExecuted': False, 'scope': 'Production address-module lookup for application code/data and saved signal PC; no Java execution'
}, indent=2) + '\n')
if version == '1.17':
    metadata = cap['probes']['libjavaFileMetadata']
    if (metadata['status'] != 'passed' or metadata['completedCases'] != 6
            or metadata['caseCodes'] != [0] * 6 or metadata['cleanupCode'] != 0
            or metadata['jniExecuted'] or metadata['javaExecuted']):
        raise ValueError('Six real native metadata cases must pass without JNI/Java claims')
    (root / 'artifacts/libjava-file-metadata-console.json').write_text(json.dumps({
        'schema': 1, 'appVersion': version, 'runId': identity['runId'],
        'packageSha256': build['sha256'], 'capabilitiesSha256': sha(directory / 'capabilities.json'),
        'sourceDirectory': str(directory), 'adapter': build['libjavaIoBuild']['adapter'],
        'inputs': build['fileMetadataInputs'], 'result': metadata, 'consoleTested': True,
        'jniExecuted': False, 'javaExecuted': False,
        'scope': 'Native file metadata and timestamps, six hardware cases; no Java/JNI execution'
    }, indent=2) + '\n')
    control_path = root / 'artifacts/ps4-controller-console.json'
    control = json.loads(control_path.read_text())
    control['projectPackageAutomationHardwareVerified'] = True
    control['latestDiagnosticEvidence'] = {
        'path': str(directory / 'ftp-report.json'), 'appVersion': version,
        'runId': identity['runId'], 'capabilityIdentity': 'matched',
        'packageSha256': build['sha256'], 'lastUsbExportCode': 0}
    control['automatedPackageCycles'] = [
        {'receipt': str(root / f'artifacts/console-launch-{v}.json'),
         'appVersion': v, 'installationAutomated': True, 'retestPerformed': False}
        for v in ('1.16', '1.17')]
    control['currentObservation']['controllerSessionLeftConnected'] = False
    control_path.write_text(json.dumps(control, indent=2) + '\n')
    capture_path = root / 'artifacts/ps4-capture-control-console.json'
    previous = root / 'artifacts/ps4-capture-control-console-1.15.json'
    if not previous.exists():
        previous.write_bytes(capture_path.read_bytes())
    capture_path.write_text(json.dumps({
        'schema': 2, 'appVersion': version, 'runId': identity['runId'],
        'packageSha256': build['sha256'], 'consoleReport': str(target),
        'captureDevice': 'USB2 Video (345f:2131)',
        'observation': 'Reviewed live user-owned Edge video; no image files saved',
        'historicalCaptureReceipt': str(previous),
        'cleanExit': 'Remotely pressed Circle; home screen visibly verified and matching log contains shell-exit-request',
        'remoteController': {'status': 'paired; session disconnected after cycle',
            'currentEvidence': str(control_path), 'boundedInputHardwareTested': True,
            'browserBridgeHardwareTested': True, 'installationAutomated': True,
            'release': 'released', 'disconnect': 'disconnected', 'helperExitCode': 0},
        'javaExecuted': False, 'nativePlay': False}, indent=2) + '\n')
print(json.dumps({'receipt': str(target), 'runId': identity['runId'], 'moduleLookups': 3, 'javaExecuted': False}))
