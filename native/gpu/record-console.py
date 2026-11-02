"""Collect an exact frozen GPU-probe run by read-only FTP and record its limits.

No FTP command in this module uploads, removes, renames, or launches anything.
Local validation expects run-N.json and the sibling ftp-report.json produced by
collect(). A filename absent from the pre-upload inventory is an association,
not an attestation of the installed package or origin of the console record.
"""
import argparse
from datetime import datetime, timezone
import ftplib
import hashlib
import json
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[2]
REMOTE_DIRECTORY = '/data/ps4java/gpu-probe'
REMOTE_PACKAGE = '/data/pkg/PS4-Java-GPU-Probe-1.00.pkg'
PACKAGE_SHA256 = 'e94c7ce1ee4156e10ea6fe37febc6acbbd36502e00478119b2e6987014b989ed'
PACKAGE_BYTES = 150732800
PACKAGE_REPORT_SHA256 = '8fbe67452f9e3827a057d52b339dfa9c5e31951362c731b47256b14174096996'
RUN_NAME = re.compile(r'run-[0-9]{1,20}\.json\Z')
MAX_RECORD_BYTES = 16384
MAX_INVENTORY_FILES = 4096
EXACT_RED_RGBA = 0xff0000ff
# Frozen ac_orbis_drm.c assigns 0x9920 and RADV serializes that PCI identity.
# Matching this driver-assigned value does not attest physical PCI hardware.
LIVERPOOL_DEVICE_ID = 0x9920
FIRMWARE_LABEL = '11.00 (user target; not automatically attested)'
LIMITS = [
    'Frozen main.c writes no run ID, package hash, device type, or firmware attestation into JSON.',
    'The exact filename, pre-upload absence, stable read inventories, repeated identical JSON reads, and full uploaded-package readback associate this observation with the frozen delivery.',
    'FTP files and inventories cannot attest record origin, installed package identity, or firmware; same-name process-time collisions remain possible.',
    'Device ID 0x9920 is assigned by the frozen Orbis driver; its match is not independent hardware attestation.',
    'Four offscreen pixel samples do not establish full image correctness, presentation, OpenGL compatibility, Java integration, or gameplay.',
]
RETURN_KEYS = {
    'schema', 'status', 'targetFirmware', 'code', 'stage', 'nativeBuild',
    'deviceSelected', 'softwareRejected', 'deviceName', 'vendorId', 'deviceId',
    'apiVersion', 'zinkExtensionMask', 'drawSubmitted', 'drawCompleted',
    'readbackVerified', 'cleanupComplete', 'sampledRgba', 'videoOutPresented',
    'openGL32Verified', 'nativePlay',
}
BOOL_KEYS = {
    'nativeBuild', 'deviceSelected', 'softwareRejected', 'drawSubmitted',
    'drawCompleted', 'readbackVerified', 'cleanupComplete', 'videoOutPresented',
    'openGL32Verified', 'nativePlay',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def equal(actual, expected, message):
    require(type(actual) is type(expected) and actual == expected, message)


def now():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def timestamp(value):
    require(type(value) is str and value.endswith('Z'), 'Missing UTC capture time')
    parsed = datetime.fromisoformat(value[:-1] + '+00:00')
    require(parsed.utcoffset().total_seconds() == 0, 'Non-UTC capture time')
    return parsed


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': digest(path)}


def validate_binding(row):
    require(type(row) is dict and type(row.get('path')) is str and row['path'], 'Malformed file binding')
    require(type(row.get('bytes')) is int and row['bytes'] >= 0, 'Malformed bound size')
    require(type(row.get('sha256')) is str and re.fullmatch(r'[0-9a-f]{64}', row['sha256']), 'Malformed bound SHA-256')
    return row


def verify_binding(row):
    validate_binding(row)
    actual = binding(row['path'])
    equal(actual['bytes'], row['bytes'], 'Bound file size changed: ' + row['path'])
    equal(actual['sha256'], row['sha256'], 'Bound file hash changed: ' + row['path'])
    return actual


def strict_json(data):
    require(type(data) is bytes and 0 < len(data) <= MAX_RECORD_BYTES, 'GPU record exceeds bounded size or is empty')
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError('Invalid JSON numeric constant: ' + value)
    result = json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)
    require(type(result) is dict, 'GPU record must be a JSON object')
    return result


def read(path):
    # Build reports are larger than the console record and have independent hashes.
    return json.loads(Path(path).read_text(encoding='utf-8'))


def validate_record_shape(record):
    require(type(record) is dict, 'GPU record must be a JSON object')
    equal(record.get('schema'), 1, 'Unsupported GPU record schema')
    if record.get('status') == 'starting_native_gpu_probe':
        equal(set(record), {'schema', 'status', 'consoleTested', 'nativePlay'}, 'Unexpected startup fields')
        equal(record.get('consoleTested'), False, 'Startup cannot establish a completed console test')
        equal(record.get('nativePlay'), False, 'Startup cannot establish gameplay')
        return 'startup_only'
    equal(record.get('status'), 'native_gpu_probe_returned', 'Unknown GPU record status')
    equal(set(record), RETURN_KEYS, 'Unexpected or missing returned GPU fields')
    equal(record.get('targetFirmware'), FIRMWARE_LABEL, 'Unexpected target firmware label')
    for key in BOOL_KEYS:
        require(type(record[key]) is bool, 'GPU boolean required: ' + key)
    for key in ('videoOutPresented', 'openGL32Verified', 'nativePlay'):
        equal(record[key], False, 'Out-of-scope GPU claim: ' + key)
    require(type(record['code']) is int and -(1 << 31) <= record['code'] < (1 << 31), 'Invalid GPU result code')
    require(type(record['stage']) is int and 0 <= record['stage'] <= 6, 'Invalid GPU stage')
    for key in ('vendorId', 'deviceId', 'apiVersion'):
        require(type(record[key]) is int and 0 <= record[key] < (1 << 32), 'Invalid GPU uint32: ' + key)
    require(type(record['zinkExtensionMask']) is int and 0 <= record['zinkExtensionMask'] <= 7, 'Invalid Zink extension mask')
    name = record['deviceName']
    require(type(name) is str and len(name.encode('utf-8')) < 256 and all(32 <= ord(c) < 127 for c in name), 'Malformed GPU device name')
    pixels = record['sampledRgba']
    require(type(pixels) is list and len(pixels) == 4, 'Exactly four GPU samples required')
    require(all(type(value) is int and 0 <= value < (1 << 32) for value in pixels), 'GPU samples must be uint32 integers')
    return 'native_gpu_probe_returned'


def validate_success(record):
    equal(validate_record_shape(record), 'native_gpu_probe_returned', 'Completed GPU record required')
    for key, value in {
        'code': 0, 'stage': 6, 'nativeBuild': True, 'deviceSelected': True,
        'softwareRejected': False, 'vendorId': 0x1002, 'deviceId': LIVERPOOL_DEVICE_ID, 'drawSubmitted': True,
        'drawCompleted': True, 'readbackVerified': True, 'cleanupComplete': True,
        'sampledRgba': [EXACT_RED_RGBA] * 4,
    }.items():
        equal(record[key], value, 'Unverified native GPU draw/readback: ' + key)
    require(record['apiVersion'] >= (1 << 22), 'Vulkan 1.0 or greater required')
    require('Liverpool' in record['deviceName'], 'Liverpool device identity required')
    name = record['deviceName'].casefold()
    require(not any(label in name for label in (
        'llvmpipe', 'softpipe', 'lavapipe', 'llvm', 'software', 'swiftshader',
        'emulat', 'virgl', 'v3d', 'cpu renderer',
    )), 'Software or emulated GPU identity rejected')


def classify(record):
    shape = validate_record_shape(record)
    if shape == 'startup_only':
        return shape, ['Startup record was flushed; the native driver call has no completed result.']
    try:
        validate_success(record)
    except ValueError as error:
        return 'native_gpu_probe_failed', [str(error)]
    return 'passed_native_gpu_draw_readback', []


def inventory(value, allow_absent=False):
    require(type(value) is dict, 'Missing GPU directory inventory')
    equal(value.get('remoteDirectory'), REMOTE_DIRECTORY, 'Wrong GPU inventory directory')
    status = value.get('status')
    require(status == 'listed' or (allow_absent and status == 'absent'), 'Invalid GPU inventory status')
    timestamp(value.get('capturedAtUtc'))
    rows = value.get('files')
    require(type(rows) is list and len(rows) <= MAX_INVENTORY_FILES, 'Invalid or excessive GPU inventory')
    if status == 'absent':
        equal(rows, [], 'Absent GPU directory must have an empty inventory')
    result = {}
    for row in rows:
        require(type(row) is dict and set(row) in ({'name', 'bytes'}, {'name', 'bytes', 'sha256'}), 'Malformed GPU inventory row')
        if 'sha256' in row:
            require(type(row['sha256']) is str and re.fullmatch(r'[0-9a-f]{64}', row['sha256']), 'Malformed GPU inventory hash')
        name = row.get('name')
        require(type(name) is str and RUN_NAME.fullmatch(name), 'Unexpected or unsafe GPU run filename')
        require(name not in result, 'Duplicate GPU inventory filename')
        require(type(row.get('bytes')) is int and 0 <= row['bytes'] <= MAX_RECORD_BYTES, 'Invalid GPU run file size')
        result[name] = row['bytes']
    return result


def validate_delivery_header(delivery):
    require(type(delivery) is dict, 'GPU delivery must be an object')
    equal(delivery.get('schema'), 1, 'Unsupported GPU delivery schema')
    equal(delivery.get('status'), 'uploaded_gpu_probe_frozen_and_readback_verified', 'GPU package delivery was not verified')
    for key, expected in {'titleId': 'PSJV00003', 'contentId': 'IV0000-PSJV00003_00-PS4JAVAGPU000000', 'appVersion': '1.00',
                          'remotePackage': REMOTE_PACKAGE, 'consoleTested': False, 'gpuAccelerated': False,
                          'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False,
                          'transferVerified': True, 'uploadStarted': True, 'uploadedBytes': PACKAGE_BYTES,
                          'sourceProvenanceStatus': 'partial_historical_builder_divergence',
                          'reproducibleSourceBuildEstablished': False}.items():
        equal(delivery.get(key), expected, 'GPU delivery ' + key)
    stage = delivery.get('stageValidation')
    require(type(stage) is dict, 'Missing GPU stage validation')
    for key, expected in {'status': 'passed', 'packageInputsVerified': 305, 'payloadFilesVerified': 108}.items():
        equal(stage.get(key), expected, 'GPU stage ' + key)


def inspect_delivery(path):
    delivery_binding = binding(path)
    delivery = read(path)
    validate_delivery_header(delivery)
    for key in ('package', 'packageReport', 'preservationIndex', 'packageReadback'):
        verify_binding(delivery.get(key))
    for key in ('package', 'packageReadback'):
        equal(delivery[key]['sha256'], PACKAGE_SHA256, 'Unexpected frozen GPU package digest')
        equal(delivery[key]['bytes'], PACKAGE_BYTES, 'Unexpected frozen GPU package size')
    equal(delivery['packageReadback'].get('remote'), REMOTE_PACKAGE, 'Readback must bind the exact remote GPU package')
    equal(delivery['packageReport']['sha256'], PACKAGE_REPORT_SHA256, 'Unexpected frozen GPU package report')
    report = read(delivery['packageReport']['path'])
    equal(report.get('status'), 'native_gpu_experimental_package_structurally_validated', 'Frozen GPU package report did not pass')
    equal(report.get('package'), delivery['package'], 'GPU package/report identity mismatch')
    frozen = read(delivery['preservationIndex']['path'])
    equal(frozen.get('schema'), 1, 'Unsupported GPU preservation schema')
    equal(frozen.get('status'), 'gpu_package_inputs_frozen', 'GPU inputs were not frozen')
    equal(frozen.get('packageSha256'), PACKAGE_SHA256, 'Frozen GPU package hash mismatch')
    equal(frozen.get('packageReportSha256'), PACKAGE_REPORT_SHA256, 'Frozen GPU report hash mismatch')
    rows = frozen.get('files')
    require(type(rows) is list and rows, 'Missing frozen GPU input files')
    by_original, by_preserved = {}, set()
    for row in rows:
        require(type(row) is dict and type(row.get('originalPath')) is str and row['originalPath'] and
                type(row.get('preservedPath')) is str and row['preservedPath'], 'Malformed frozen GPU row')
        bound = {'path': row['preservedPath'], 'bytes': row.get('bytes'), 'sha256': row.get('sha256')}
        verify_binding(bound)
        original = str(Path(row['originalPath']).resolve())
        preserved = str(Path(row['preservedPath']).resolve())
        require(original not in by_original and preserved not in by_preserved, 'Duplicate frozen GPU input')
        by_original[original] = bound
        by_preserved.add(preserved)
    def preserved(reference):
        validate_binding(reference)
        actual = by_original.get(str(Path(reference['path']).resolve()))
        require(actual is not None and actual['bytes'] == reference['bytes'] and actual['sha256'] == reference['sha256'],
                'Missing or mismatched frozen GPU binding: ' + reference['path'])
    inputs = report.get('inputs')
    require(type(inputs) is list and len(inputs) == 305, 'Frozen GPU report input count changed')
    for reference in inputs:
        preserved(reference)
    for key in ('package', 'packageReport', 'packageReadback'):
        preserved(delivery[key])
    preserved(binding(__file__))
    schema_original = str((ROOT / 'artifacts/gpu-console-receipt-reference.json').resolve())
    schema_binding = by_original.get(schema_original)
    require(schema_binding is not None, 'Missing frozen GPU receipt schema gate')
    schema = read(schema_binding['path'])
    equal(schema.get('status'), 'passed_negative_only_gpu_receipt_schema', 'GPU receipt rejection gate did not pass')
    equal(schema.get('validator'), binding(__file__), 'Running GPU receiver differs from frozen schema gate')
    for key in ('hardwarePositiveAccepted', 'newConsoleExecution', 'realFtpUsed', 'consoleTested', 'gpuAccelerated',
                'videoOutPresented', 'openGL32Verified', 'nativePlay'):
        equal(schema.get(key), False, 'GPU schema gate claims unsupported hardware: ' + key)
    checks, results = schema.get('checks'), schema.get('results')
    require(type(checks) is int and checks >= 240 and type(results) is list and len(results) == checks,
            'GPU receipt schema gate is incomplete')
    require(all(type(row) is dict and (row.get('rejected') is True or row.get('passedWithoutHardwareSuccess') is True)
                for row in results), 'GPU receipt schema contains an unsupported accepted case')
    for reference in schema.get('inputs', []):
        preserved(reference)
    payloads = report.get('packageValidation', {}).get('files')
    require(type(payloads) is list and len(payloads) == 108, 'Frozen GPU payload count changed')
    extracted = Path(report['packageValidation']['extractedDirectory']) / 'uroot'
    for row in payloads:
        target = row.get('target')
        require(type(target) is str and target and not Path(target).is_absolute() and '..' not in Path(target).parts,
                'Unsafe GPU extracted payload path')
        staged = row.get('staged')
        validate_binding(staged)
        preserved(staged)
        # The original validator compares these two metadata entries directly
        # from the PKG table; pkg_extract produces 106 PFS payload files.
        if target not in ('sce_sys/param.sfo', 'sce_sys/icon0.png'):
            preserved({'path': str(extracted / target), 'bytes': staged['bytes'], 'sha256': staged['sha256']})
    for key in ('beforeInventory', 'afterUploadInventory'):
        snapshot = delivery.get(key)
        listed = inventory(snapshot, allow_absent=True)
        require(type(snapshot.get('recordSnapshots')) is list, 'Missing frozen GPU inventory record snapshots')
        references = snapshot['recordSnapshots']
        equal(len(references), len(listed), 'GPU inventory snapshot count mismatch')
        names = set()
        for reference in references:
            validate_binding(reference)
            remote = reference.get('remote')
            require(type(remote) is str and remote.startswith(REMOTE_DIRECTORY + '/'), 'Wrong frozen GPU record remote')
            name = remote[len(REMOTE_DIRECTORY) + 1:]
            require(name in listed and name not in names, 'Unexpected or duplicate frozen GPU record snapshot')
            names.add(name)
            equal(reference['bytes'], listed[name], 'Frozen GPU inventory record size mismatch')
            row = next(row for row in snapshot['files'] if row['name'] == name)
            equal(reference['sha256'], row.get('sha256'), 'Frozen GPU inventory record hash mismatch')
            preserved(reference)
        saved = verify_binding(snapshot.get('snapshot'))
        preserved(snapshot['snapshot'])
        equal(read(saved['path']), {key: value for key, value in snapshot.items() if key != 'snapshot'}, 'Frozen GPU inventory snapshot changed')
    require(timestamp(delivery['beforeInventory']['capturedAtUtc']) <= timestamp(delivery['afterUploadInventory']['capturedAtUtc']),
            'GPU upload inventory order is invalid')
    equal(binding(path), delivery_binding, 'GPU delivery changed while inspecting it')
    return delivery, delivery_binding, len(rows)


def validate_collection(delivery, delivery_binding, record_path, ftp):
    record_path = Path(record_path).resolve()
    name = record_path.name
    require(RUN_NAME.fullmatch(name), 'Select an exact run-N.json filename')
    equal(ftp.get('schema'), 1, 'Unsupported GPU FTP receipt schema')
    equal(ftp.get('status'), 'read_completed', 'GPU FTP read did not complete')
    equal(ftp.get('readOnly'), True, 'GPU collection must be read-only')
    equal(ftp.get('delivery'), delivery_binding, 'GPU FTP delivery binding mismatch')
    equal(ftp.get('remoteDirectory'), REMOTE_DIRECTORY, 'Wrong GPU FTP directory')
    equal(ftp.get('remoteRecord'), REMOTE_DIRECTORY + '/' + name, 'GPU FTP must bind the exact selected run')
    equal(ftp.get('packageSha256'), PACKAGE_SHA256, 'GPU FTP package binding mismatch')
    before_upload = inventory(delivery['beforeInventory'], allow_absent=True)
    after_upload = inventory(delivery['afterUploadInventory'], allow_absent=True)
    before_read = inventory(ftp.get('beforeReadInventory'))
    after_read = inventory(ftp.get('afterInventory'))
    require(name not in before_upload, 'Run filename existed before upload; freshness is unverified')
    require(name not in after_upload, 'Run filename existed at upload completion; freshness is unverified')
    require(name in before_read and name in after_read, 'Exact GPU run is absent from a read inventory')
    equal(before_read, after_read, 'GPU inventory changed during record read; retry collection')
    require(timestamp(delivery['afterUploadInventory']['capturedAtUtc']) <= timestamp(ftp['beforeReadInventory']['capturedAtUtc']) <=
            timestamp(ftp['afterInventory']['capturedAtUtc']), 'Invalid GPU inventory capture order')
    record_binding = binding(record_path)
    require(0 < record_binding['bytes'] <= MAX_RECORD_BYTES, 'GPU record outside bounded size')
    equal(before_read[name], record_binding['bytes'], 'GPU record inventory/read size mismatch')
    expected = {'name': name, 'remote': REMOTE_DIRECTORY + '/' + name, 'bytes': record_binding['bytes'], 'sha256': record_binding['sha256']}
    equal(ftp.get('record'), expected, 'GPU record readback binding mismatch')
    equal(ftp.get('repeatedReadback'), expected, 'GPU record changed between exact repeated reads')
    equal(ftp.get('repeatedReadbackMatched'), True, 'GPU repeated readback was not verified')
    return record_binding


def record(delivery_path, record_path):
    result = {'schema': 1, 'status': 'unverified', 'capturedAtUtc': now(), 'validator': binding(__file__),
              'consoleTested': False, 'gpuAccelerated': False, 'nativeGpuDrawReadbackVerified': False,
              'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False,
              'targetFirmwareAttested': False, 'installedPackageAttested': False, 'recordOriginAttested': False,
              'limits': LIMITS, 'scope': 'Frozen separate native Vulkan probe record only; no display, OpenGL, Java or gameplay result.'}
    try:
        delivery, delivery_binding, preserved_files = inspect_delivery(delivery_path)
        record_path = Path(record_path).resolve()
        ftp_path = record_path.with_name('ftp-report.json')
        ftp_binding = binding(ftp_path)
        data = record_path.read_bytes()
        record_binding = validate_collection(delivery, delivery_binding, record_path, read(ftp_path))
        equal(hashlib.sha256(data).hexdigest(), record_binding['sha256'], 'GPU record changed during validation')
        observed = strict_json(data)
        status, reasons = classify(observed)
        success = status == 'passed_native_gpu_draw_readback'
        result.update({'status': status, 'delivery': delivery_binding, 'package': delivery['package'],
                       'packageSha256': PACKAGE_SHA256, 'packageReadback': delivery['packageReadback'],
                       'sourceProvenanceStatus': delivery['sourceProvenanceStatus'], 'reproducibleSourceBuildEstablished': False,
                       'preservationIndex': delivery['preservationIndex'], 'preservedFilesVerified': preserved_files,
                       'consoleRecord': record_binding, 'ftpReceipt': ftp_binding, 'recordFilename': record_path.name,
                       'remoteRecord': REMOTE_DIRECTORY + '/' + record_path.name, 'freshFilename': True,
                       'consoleTested': observed['status'] == 'native_gpu_probe_returned', 'gpuAccelerated': success,
                       'nativeGpuDrawReadbackVerified': success, 'consoleObservation': observed, 'reasons': reasons})
        equal(binding(ftp_path), ftp_binding, 'GPU FTP receipt changed during validation')
        equal(binding(record_path), record_binding, 'GPU record changed during validation')
    except (ValueError, KeyError, TypeError, OSError, UnicodeError) as error:
        result.update({'status': 'unverified', 'consoleTested': False, 'gpuAccelerated': False,
                       'nativeGpuDrawReadbackVerified': False, 'reasons': [str(error)]})
    return result


def _ftp_inventory(ftp):
    started, names = time.monotonic(), []
    # NLST is bounded at the control reader: retrlines invokes this callback.
    def append(line):
        require(time.monotonic() - started <= 30, 'GPU FTP listing exceeded deadline')
        require(len(names) < MAX_INVENTORY_FILES, 'GPU FTP listing exceeded file bound')
        value = line.rsplit('/', 1)[-1]
        if value not in ('.', '..'):
            require(line in (value, REMOTE_DIRECTORY + '/' + value), 'GPU listing returned another directory')
            require(RUN_NAME.fullmatch(value), 'Unexpected GPU directory entry')
            require(value not in names, 'Duplicate GPU directory entry')
            names.append(value)
    ftp.cwd(REMOTE_DIRECTORY)
    ftp.retrlines('NLST', append)
    ftp.voidcmd('TYPE I')
    rows = []
    for name in sorted(names):
        require(time.monotonic() - started <= 30, 'GPU FTP inventory exceeded deadline')
        size = ftp.size(REMOTE_DIRECTORY + '/' + name)
        require(type(size) is int and 0 <= size <= MAX_RECORD_BYTES, 'GPU remote run exceeds bounded size')
        rows.append({'name': name, 'bytes': size})
    return {'status': 'listed', 'remoteDirectory': REMOTE_DIRECTORY, 'files': rows, 'capturedAtUtc': now()}


def _ftp_exact_read(ftp, remote):
    require(remote.startswith(REMOTE_DIRECTORY + '/') and RUN_NAME.fullmatch(remote[len(REMOTE_DIRECTORY) + 1:]),
            'Only an exact GPU run filename may be retrieved')
    output = bytearray()
    started = time.monotonic()
    def append(block):
        require(time.monotonic() - started <= 30, 'GPU FTP record read exceeded deadline')
        require(len(output) + len(block) <= MAX_RECORD_BYTES, 'GPU FTP record exceeded byte bound')
        output.extend(block)
    ftp.retrbinary('RETR ' + remote, append, blocksize=4096)
    require(output, 'Empty GPU FTP record')
    return bytes(output)


def collect(delivery_path, host, port, record_name, destination, user='anonymous', password='anonymous@', timeout=15):
    require(type(host) is str and host and '\r' not in host and '\n' not in host, 'Invalid GPU FTP host')
    require(type(port) is int and 1 <= port <= 65535, 'Invalid GPU FTP port')
    require(type(timeout) in (int, float) and 0 < timeout <= 30, 'GPU FTP timeout must be in (0,30]')
    require(type(record_name) is str and RUN_NAME.fullmatch(record_name), 'Select one exact run-N.json')
    delivery, delivery_binding, _ = inspect_delivery(delivery_path)
    require(record_name not in inventory(delivery['beforeInventory'], allow_absent=True), 'Selected GPU record was present before upload')
    require(record_name not in inventory(delivery['afterUploadInventory'], allow_absent=True), 'Selected GPU record was present at upload completion')
    destination = Path(destination).resolve()
    require(not destination.exists(), 'Preserve prior GPU collection directory')
    remote = REMOTE_DIRECTORY + '/' + record_name
    with ftplib.FTP() as ftp:
        ftp.connect(host, port, timeout=timeout)
        ftp.login(user, password)
        ftp.set_pasv(True)
        before = _ftp_inventory(ftp)
        require(record_name in inventory(before), 'Selected GPU record does not exist')
        first = _ftp_exact_read(ftp, remote)
        second = _ftp_exact_read(ftp, remote)
        require(first == second, 'GPU record changed between repeated reads')
        after = _ftp_inventory(ftp)
        equal(inventory(before), inventory(after), 'GPU run inventory changed during collection')
        require(inventory(after)[record_name] == len(first), 'GPU FTP record size changed during collection')
    identity = {'name': record_name, 'remote': remote, 'bytes': len(first), 'sha256': hashlib.sha256(first).hexdigest()}
    ftp_report = {'schema': 1, 'status': 'read_completed', 'readOnly': True, 'host': host, 'port': port,
                  'capturedAtUtc': now(), 'delivery': delivery_binding, 'packageSha256': PACKAGE_SHA256,
                  'remoteDirectory': REMOTE_DIRECTORY, 'remoteRecord': remote,
                  'beforeReadInventory': before, 'afterInventory': after, 'record': identity,
                  'repeatedReadback': identity, 'repeatedReadbackMatched': True,
                  'maxRecordBytes': MAX_RECORD_BYTES, 'maxInventoryFiles': MAX_INVENTORY_FILES,
                  'limits': LIMITS}
    # Create local output only after all network reads and stability checks pass.
    destination.mkdir(parents=True)
    record_path = destination / record_name
    record_path.write_bytes(first)
    (destination / 'ftp-report.json').write_text(json.dumps(ftp_report, indent=2) + '\n', encoding='utf-8')
    return record_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delivery', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--record', type=Path, help='Retained exact run-N.json with sibling ftp-report.json')
    mode.add_argument('--host', help='Read-only console FTP host')
    parser.add_argument('--port', type=int, default=2121)
    parser.add_argument('--record-name', help='Exact fresh run-N.json; never selects the newest file automatically')
    parser.add_argument('--collection-directory', type=Path)
    parser.add_argument('--user', default='anonymous')
    parser.add_argument('--password', default='anonymous@')
    parser.add_argument('--timeout', type=float, default=15)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.host:
        require(args.record_name, '--host requires --record-name')
        destination = args.collection_directory or (Path('D:/PS4-Java-Builds/gpu-console') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'))
        selected = collect(args.delivery, args.host, args.port, args.record_name, destination, args.user, args.password, args.timeout)
    else:
        require(args.record_name is None and args.collection_directory is None, 'FTP options require --host')
        selected = args.record
    receipt = record(args.delivery, selected)
    output = args.output or Path(selected).with_name('console-receipt.json')
    require(not output.exists(), 'Preserve existing GPU console receipt')
    output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': receipt['status'], 'report': str(output.resolve()), 'reasons': receipt.get('reasons', [])}))
    return 0 if receipt['status'] == 'passed_native_gpu_draw_readback' else 2


if __name__ == '__main__':
    raise SystemExit(main())
