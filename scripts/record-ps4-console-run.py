"""Record a retrieved hardware run only when its saved log/report hashes match."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from ps4_console_evidence import match_capabilities

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source-dir', type=Path, required=True)
parser.add_argument('--package-build', type=Path, required=True)
parser.add_argument('--clean-exit-confirmed', action='store_true',
                    help='Use only after the user explicitly confirms normal return to the home screen')
args = parser.parse_args()
source, build = args.source_dir.resolve(), args.package_build.resolve()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


ftp = load(source / 'ftp-report.json')
files = {entry['name']: entry for entry in ftp['files']}
for name in ('diagnostic.log', 'capabilities.json'):
    if files.get(name, {}).get('sha256') != sha(source / name):
        raise ValueError('Saved FTP file hash mismatch: ' + name)
log = (source / 'diagnostic.log').read_text(encoding='utf-8')
caps = load(source / 'capabilities.json')
identity = match_capabilities(log, caps)
if identity.get('status') != 'matched' or caps.get('evidence') != 'console-diagnostic':
    raise ValueError('A matching actual console run is required')
version = identity['appVersion']
if not re.fullmatch(r'\d+\.\d+', version):
    raise ValueError('Invalid application version')
package = load(build / 'build-evidence.json')
if package['appVersion'] != version or sha(build / package['pkg']) != package['sha256']:
    raise ValueError('Package version or hash differs from the console run')
uploads = [load(path) for path in sorted((root / 'artifacts').glob('ftp-package-*.json'))]
uploads = [item for item in uploads if item.get('appVersion') == version
           and item.get('sha256') == package['sha256']
           and item.get('status') == 'uploaded_and_readback_verified']
if not uploads:
    raise ValueError('No verified upload of this exact package is recorded')
usb_path = source / 'usb-readback.json'
usb = load(usb_path) if usb_path.exists() else {}
usb_verified = {}
for item in usb.get('files', []):
    name = item.get('name', '')
    # Only fixed diagnostic filenames are accepted from this local receipt.
    if name not in ('diagnostic.log', 'capabilities.json', 'mesa-probe.ppm'):
        continue
    actual = source / ('usb-' + name)
    internal = source / name
    usb_verified[name] = (actual.is_file() and internal.is_file()
                          and sha(actual) == item.get('sha256') and sha(actual) == sha(internal))
if args.clean_exit_confirmed and 'stage=shell-exit-request' not in log:
    raise ValueError('No exit request was logged for the user-confirmed clean exit')
keys = ('display', 'pad', 'storage', 'heap', 'threads', 'clock',
        'networkLoopback', 'executableMapping')
report = {
    'schema': 1, 'appVersion': version, 'target': 'base PS4', 'firmware': '11.00',
    'source': 'User completed test; matching version/run FTP report and exported image read-back',
    'runId': identity['runId'], 'sourceDirectory': str(source), 'files': ftp['files'],
    'packageSha256': package['sha256'], 'verifiedUpload': uploads[-1],
    'diagnostics': {'launch': 'passed', 'dashboard': 'reached' if 'stage=dashboard' in log else 'not_confirmed',
                    'foundationProbes': {key: caps['probes'][key] for key in keys},
                    'componentProbes': {key: value for key, value in caps['probes'].items() if key not in keys},
                    'usbExport': 'passed' if ftp.get('lastUsbExportCode') == 0 else 'failed_or_not_run',
                    'usbReadBackVerified': usb_verified.get('capabilities.json', False),
                    'imageReadBackVerified': usb_verified.get('mesa-probe.ppm', False),
                    'serviceModules': caps.get('serviceModules', {}),
                    'exit': 'passed; user confirmed normal return to home screen' if args.clean_exit_confirmed
                            else 'requested; clean return not independently confirmed' if 'stage=shell-exit-request' in log
                            else 'not requested in retrieved log'},
    'nativePlay': caps.get('nativePlay', False),
}
destination = root / 'artifacts' / ('console-launch-' + version + '.json')
if destination.exists() and load(destination).get('runId') != identity['runId']:
    raise ValueError('Preserve the existing run before replacing its version report')
core = caps.get('probes', {}).get('lwjglCore')
image = caps.get('probes', {}).get('jimageReader')
os_report = None
io_report = None
if package.get('libjavaIoProbe'):
    io_build = load(root / 'artifacts/libjava-io-probe-build.json')
    if package.get('libjavaIoBuild') != io_build:
        raise ValueError('I/O diagnostic build/package binding mismatch')
    for obj in io_build['objects']:
        if sha(Path(obj['path'])) != obj['sha256']:
            raise ValueError('I/O object hash mismatch')
        if obj.get('source'):
            for key in ('source', 'header'):
                if sha(Path(obj[key])) != obj[key + 'Sha256']:
                    raise ValueError('I/O source/header changed')
    adapter = io_build['adapter']
    if sha(root / 'native/openjdk/orbis_file_stat.h') != adapter['nativeStatHeaderSha256']:
        raise ValueError('Native stat ABI input hash mismatch')
    for key in ('source', 'header', 'object'):
        if sha(Path(adapter[key])) != adapter[key + 'Sha256']:
            raise ValueError('I/O adapter changed')
    for overlay in adapter['overlays']:
        for key in ('original', 'generated'):
            if sha(Path(overlay[key])) != overlay[key + 'Sha256']:
                raise ValueError('I/O overlay changed')
    io_result = caps.get('probes', {}).get('libjavaFileIo')
    audit_result = caps.get('probes', {}).get('jvmAddressAudit')
    if not isinstance(io_result, dict) or io_result.get('jniExecuted') is not False or io_result.get('javaExecuted') is not False:
        raise ValueError('Native descriptor checks must not claim JNI/Java execution')
    if io_result.get('status') == 'passed' and (io_result.get('code') != 0 or io_result.get('completedCases') != 7 or
        io_result.get('bytesMatch') is not True or io_result.get('lengthBytes') != 32768 or
        io_result.get('availableBytes') != 28672 or io_result.get('cleanupCode') != 0):
        raise ValueError('Passing I/O result lacks file-operation/cleanup evidence')
    if not isinstance(audit_result, dict) or audit_result.get('javaExecuted') is not False:
        raise ValueError('Address audit is missing or claims Java execution')
    io_report = {'schema': 1, 'appVersion': version, 'runId': identity['runId'],
        'evidence': 'console-diagnostic', 'packageSha256': package['sha256'], 'build': io_build,
        'fileIo': io_result, 'addressAudit': audit_result, 'sourceDirectory': str(source),
        'capabilitiesSha256': sha(source / 'capabilities.json'), 'diagnosticLogSha256': sha(source / 'diagnostic.log'),
        'consoleTested': True, 'jniExecuted': False, 'javaExecuted': False, 'nativePlay': False,
        'scope': 'Actual OpenJDK descriptor helpers without a VM; pending-byte ioctl separate; raw read-only module/range audit'}
if package.get('jvmOsProbe'):
    os_build = load(root / ('build/openjdk-protection-context-probes/build-evidence.json' if package.get('jvmProtectionProbe')
                            else 'build/openjdk-module-context-probes/build-evidence.json' if package.get('jvmModuleProbe')
                            else 'build/openjdk-context-probes/build-evidence.json' if package.get('jvmContextProbe')
                            else 'build/openjdk-os-probes/build-evidence.json'))
    if package.get('jvmOsObjects') != os_build.get('objects') or len(os_build.get('objects', [])) != 2:
        raise ValueError('Native OS probe/package object binding mismatch')
    for obj in os_build['objects']:
        for path_key, hash_key in (('path', 'sha256'), ('source', 'sourceSha256'), ('header', 'headerSha256')):
            if sha(Path(obj[path_key])) != obj[hash_key]:
                raise ValueError('Native OS probe input hash mismatch: ' + obj[path_key])
    results = {key: caps.get('probes', {}).get(key) for key in ('jvmNativePools', 'jvmSelfSignal')}
    if package.get('jvmContextProbe'):
        if package.get('contextOverlay') != os_build.get('overlay'):
            raise ValueError('Context overlay/package binding mismatch')
        overlay = os_build['overlay']
        for key in ('source', 'generated', 'extension'):
            if sha(Path(overlay[key])) != overlay[key + 'Sha256']:
                raise ValueError('Context overlay hash mismatch: ' + key)
        results['jvmSignalContext'] = caps.get('probes', {}).get('jvmSignalContext')
    if package.get('jvmModuleProbe'):
        results['jvmModuleAddress'] = caps.get('probes', {}).get('jvmModuleAddress')
    if package.get('jvmProtectionProbe'):
        for key in ('jvmExecutableAddresses', 'jvmSignalRestoration', 'jvmModuleValidation'):
            results[key] = caps.get('probes', {}).get(key)
        ranges = results['jvmExecutableAddresses']
        if not isinstance(ranges, dict):
            raise ValueError('Executable address evidence is missing')
        if ranges.get('status') == 'passed':
            if (ranges.get('code') != 0 or ranges.get('pcCode') != 0 or ranges.get('controlCode') != 0 or
                ranges.get('canariesIntact') is not True or ranges.get('pcExecutable') is not True or
                ranges.get('controlExecutable') is not True or
                not 16384 <= ranges.get('pcStart', 0) <= ranges.get('pc', 0) < ranges.get('pcEnd', 0) or
                not 16384 <= ranges.get('controlStart', 0) <= ranges.get('control', 0) < ranges.get('controlEnd', 0) or
                ranges.get('pcProtection', 0) & 5 != 5 or ranges.get('controlProtection', 0) & 5 != 5):
                raise ValueError('Passing executable addresses lack range containment')
    if any(not isinstance(value, dict) or value.get('javaExecuted') is not False for value in results.values()):
        raise ValueError('Native OS probes must be present and must not claim Java execution')
    pools, signal = results['jvmNativePools'], results['jvmSelfSignal']
    if pools.get('physicalRamMeasured') is not False:
        raise ValueError('Pool measurements must not be promoted to physical RAM')
    if signal.get('status') == 'passed' and (signal.get('delivered') != 1 or
        signal.get('infoSignal') != 30 or (not package.get('jvmProtectionProbe') and signal.get('contextLayoutMatches') is not True) or
        signal.get('canariesIntact') is not True or (not package.get('jvmProtectionProbe') and
        (signal.get('restoreCode') != 0 or signal.get('handlerRetained') is not False))):
        raise ValueError('Passing signal probe lacks confirmed delivery/context/restore details')
    if package.get('jvmProtectionProbe'):
        restoration = results['jvmSignalRestoration']
        if restoration.get('status') == 'passed' and (restoration.get('code') != 0 or
            restoration.get('handlerRetained') is not False or signal.get('restoreCode') != 0):
            raise ValueError('Passing restoration lacks original handler restoration')
    if package.get('jvmContextProbe') and (results['jvmSignalContext'].get('status') == 'passed'
            if package.get('jvmProtectionProbe') else signal.get('status') == 'passed'):
        context = results['jvmSignalContext']
        if (context.get('status') != 'passed' or context.get('contextBaseBytes') != 64 or
            context.get('selectorsMatch') is not True or context.get('mappingCanariesIntact') is not True or
            (not package.get('jvmModuleProbe') and
             (context.get('mappingCode') != 0 or context.get('pcExecutableMapping') is not True))):
            raise ValueError('Passing context lacks selector/executable mapping anchors')
        if package.get('jvmModuleProbe') and not package.get('jvmProtectionProbe'):
            module = results['jvmModuleAddress']
            if (module.get('status') != 'passed' or module.get('listCode') != 0 or module.get('infoCode') != 0 or
                not 0 < module.get('moduleCount', 0) <= 256 or module.get('canariesIntact') is not True or
                module.get('pcExecutable') is not True or module.get('controlExecutable') is not True or
                not module.get('segmentStart', 0) <= module.get('savedPc', 0) < module.get('segmentEnd', 0) or
                module.get('segmentProtection', 0) & 5 != 5):
                raise ValueError('Passing context lacks independent executable module/control anchors')
    os_report = {'schema': 1, 'appVersion': version, 'runId': identity['runId'],
        'evidence': 'console-diagnostic', 'packageSha256': package['sha256'],
        'objects': os_build['objects'], 'results': results,
        'capabilitiesSha256': sha(source / 'capabilities.json'),
        'diagnosticLogSha256': sha(source / 'diagnostic.log'), 'sourceDirectory': str(source),
        'consoleTested': True, 'javaExecuted': False, 'nativePlay': False,
        'scope': 'Native pool queries and controlled self-signal only; no fault recovery or JVM execution'}
    if package.get('jvmContextProbe'):
        os_report['contextOverlay'] = os_build['overlay']
if image is not None:
    reader = load(root / 'build/jimage-ps4/build-evidence.json')
    probe = load(root / 'build/jimage-ps4/console-probe-build.json')
    for path, digest, key in (
        (reader['archive'], reader['archiveSha256'], 'jimageReaderArchiveSha256'),
        (probe['probe']['path'], probe['probe']['sha256'], 'jimageProbeSha256'),
        (probe['memory']['path'], probe['memory']['sha256'], 'memoryQueryObjectSha256'),
        (probe['fixture']['path'], probe['fixture']['sha256'], 'jimageFixtureSha256')):
        if sha(Path(path)) != digest or package.get(key) != digest:
            raise ValueError('Jimage/memory console package binding mismatch: ' + key)
    if probe['readerArchiveSha256'] != reader['archiveSha256']:
        raise ValueError('Reader/probe build binding mismatch')
    if image.get('javaExecuted') is not False or image.get('fixtureOrbisRuntimeCompatible') is not False:
        raise ValueError('Data-only fixture must never be promoted to Java or an Orbis runtime')
    if image.get('status') == 'passed' and (image.get('completedCases') != 4 or
        image.get('bytesMatch') is not True or image.get('imageBytes') != probe['fixture']['bytes'] or
        image.get('readBytes') != probe['fixture']['objectBytes']):
        raise ValueError('Passing image probe details differ from the packaged fixture')
    image_report = {'schema': 1, 'appVersion': version, 'runId': identity['runId'],
        'evidence': 'console-diagnostic', 'readerArchiveSha256': reader['archiveSha256'],
        'packageSha256': package['sha256'], 'probeBuild': probe,
        'imageResult': image, 'memoryResult': caps['probes']['jvmMemoryQueries'],
        'capabilitiesSha256': sha(source / 'capabilities.json'), 'sourceDirectory': str(source),
        'consoleTested': True, 'javaExecuted': False, 'nativePlay': False}
if core is not None:
    component = load(root / 'artifacts/lwjgl-native-build.json')
    for path_key, hash_key, package_key in (
            ('archive', 'archiveSha256', 'lwjglCoreArchiveSha256'),
            ('probeObject', 'probeObjectSha256', 'lwjglCoreProbeSha256')):
        digest = sha(Path(component[path_key]))
        if digest != component[hash_key] or digest != package[package_key]:
            raise ValueError('LWJGL console package/component binding mismatch: ' + path_key)
    ffi = component['libffiArchive']
    if sha(Path(ffi['path'])) != ffi['sha256']:
        raise ValueError('LWJGL libffi archive differs from its build evidence')
    if core['sourceVersion'] != component['sourceVersion'] or core['sourceVersion'] != package['lwjglCoreVersion']:
        raise ValueError('LWJGL source version differs from console evidence')
    component_report = {
        'schema': 1, 'target': 'base PS4 firmware 11.00', 'evidence': 'console-diagnostic',
        'appVersion': version, 'runId': identity['runId'], 'status': core['status'],
        'sourceVersion': component['sourceVersion'], 'sourceCommit': component['sourceCommit'],
        'archiveSha256': component['archiveSha256'],
        'probeObjectSha256': component['probeObjectSha256'], 'libffiSha256': ffi['sha256'],
        'packageSha256': package['sha256'], 'consoleTested': True,
        'nativeResult': core, 'capabilitiesSha256': sha(source / 'capabilities.json'),
        'diagnosticLogSha256': sha(source / 'diagnostic.log'), 'sourceDirectory': str(source),
        'jniVmTested': core['jniVmTested'], 'callbacksTested': core['callbacksTested'],
        'completeLwjglRuntime': False, 'nativePlay': report['nativePlay'],
        'scope': 'Actual native core wrappers and ABI; no target JVM or callbacks executed',
    }
    (root / 'artifacts/lwjgl-native-console.json').write_text(
        json.dumps(component_report, indent=2) + '\n', encoding='utf-8')
if image is not None:
    (root / 'artifacts/jimage-native-console.json').write_text(json.dumps(image_report, indent=2) + '\n', encoding='utf-8')
if os_report is not None:
    os_name = ('openjdk-protection-context-console.json' if package.get('jvmProtectionProbe') else
               'openjdk-module-context-console.json' if package.get('jvmModuleProbe') else
               'openjdk-context-probes-console.json' if package.get('jvmContextProbe') else 'openjdk-os-probes-console.json')
    (root / 'artifacts' / os_name).write_text(json.dumps(os_report, indent=2) + '\n', encoding='utf-8')
if io_report is not None:
    (root / 'artifacts/libjava-io-probe-console.json').write_text(json.dumps(io_report, indent=2) + '\n', encoding='utf-8')
destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'saved': str(destination), 'appVersion': version, 'runId': identity['runId'],
                  'graphics': caps.get('probes', {}).get('openGL32', {}).get('status'),
                  'nativePlay': report['nativePlay']}))
