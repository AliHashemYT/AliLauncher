"""Negative GPU receipt checks and read-only transport mocks; no console pass.

The hardware-like template exists only to derive rejection cases. The complete
template is never passed to an accepting validator, collected, or saved as a
console observation. Startup and failing return templates establish no draw.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('gpu_console_receipt', Path(__file__).with_name('record-console.py'))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def main():
    results = []
    def reject(name, callback):
        try:
            callback()
        except (ValueError, TypeError, KeyError, OSError, UnicodeError):
            results.append({'case': name, 'rejected': True})
            return
        raise ValueError('Malformed GPU receipt accepted: ' + name)
    def check(name, condition):
        r.require(condition, 'Receipt reference check failed: ' + name)
        results.append({'case': name, 'passedWithoutHardwareSuccess': True})

    # Native main.c's schema: a hardware-like template is only mutated below.
    template = {'schema': 1, 'status': 'native_gpu_probe_returned', 'targetFirmware': r.FIRMWARE_LABEL,
                'code': 0, 'stage': 6, 'nativeBuild': True, 'deviceSelected': True,
                'softwareRejected': False, 'deviceName': 'PlayStation 4 Liverpool (RADV ORBIS)',
                'vendorId': 0x1002, 'deviceId': 0x9920, 'apiVersion': 1 << 22, 'zinkExtensionMask': 0,
                'drawSubmitted': True, 'drawCompleted': True, 'readbackVerified': True,
                'cleanupComplete': True, 'sampledRgba': [r.EXACT_RED_RGBA] * 4,
                'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False}
    for value in (None, [], False, 0, 'passed'):
        reject('non-object-' + repr(value), lambda value=value: r.validate_success(value))
    for key, value in template.items():
        for label, altered in (('missing', None), ('null', None)):
            data = deepcopy(template)
            if label == 'missing':
                del data[key]
            else:
                data[key] = altered
            reject(label + '-' + key, lambda data=data: r.validate_success(data))
        data = deepcopy(template)
        if type(value) is bool:
            data[key] = not value
        elif type(value) is int:
            data[key] = {'schema': 2, 'code': -1, 'stage': 5, 'vendorId': 0x10de,
                         'deviceId': -1, 'apiVersion': 0, 'zinkExtensionMask': 8}[key]
        elif type(value) is list:
            data[key][0] ^= 1
        else:
            data[key] = value + '-invalid' if key != 'deviceName' else 'AMD Radeon desktop'
        reject('altered-' + key, lambda data=data: r.validate_success(data))
        if type(value) in (bool, int):
            data = deepcopy(template)
            data[key] = int(value) if type(value) is bool else bool(value)
            reject('bool-int-confusion-' + key, lambda data=data: r.validate_success(data))
            data = deepcopy(template)
            data[key] = str(value)
            reject('string-coercion-' + key, lambda data=data: r.validate_success(data))
            data = deepcopy(template)
            data[key] = float(value)
            reject('float-coercion-' + key, lambda data=data: r.validate_success(data))
    for field in ('vendorId', 'deviceId', 'apiVersion'):
        for value in (-1, 1 << 32, float('nan'), float('inf')):
            data = deepcopy(template)
            data[field] = value
            reject('uint32-' + field + '-' + repr(value), lambda data=data: r.validate_success(data))
    for value in (0, 0x9921, 0x731f, 0x1b80):
        data = deepcopy(template)
        data['deviceId'] = value
        reject('wrong-frozen-driver-device-id-' + str(value), lambda data=data: r.validate_success(data))
    for value in (-(1 << 31) - 1, 1 << 31):
        data = deepcopy(template)
        data['code'] = value
        reject('int32-result-' + str(value), lambda data=data: r.validate_success(data))
    for value in (-1, 7):
        data = deepcopy(template)
        data['stage'] = value
        reject('stage-range-' + str(value), lambda data=data: r.validate_success(data))
    for name in ('', 'Liverpool llvmpipe', 'Liverpool softpipe', 'Liverpool lavapipe',
                 'Liverpool LLVM', 'Liverpool Software', 'Liverpool SOFTWARE',
                 'Liverpool SwiftShader', 'Liverpool emulator', 'Liverpool virgl',
                 'Liverpool\x00', 'Liverpool\n', 'Liverpool' + 'a' * 256, 'liverpool'):
        data = deepcopy(template)
        data['deviceName'] = name
        reject('identity-' + repr(name), lambda data=data: r.validate_success(data))
    for value in ([], [r.EXACT_RED_RGBA] * 3, [r.EXACT_RED_RGBA] * 5,
                  str([r.EXACT_RED_RGBA] * 4), [False] * 4,
                  [float(r.EXACT_RED_RGBA)] * 4, ['4278190335'] * 4,
                  [-1] * 4, [1 << 32] * 4, [0xff0000fa] * 4,
                  [0xffff0000] * 4, [0x000000ff] * 4, [0xff0000ff, 0xff0000ff, 0xff0000ff, 0]):
        data = deepcopy(template)
        data['sampledRgba'] = value
        reject('pixel-' + repr(value), lambda data=data: r.validate_success(data))
    for key in ('runId', 'packageSha256', 'deviceType', 'consoleTested', 'completeLwjglRuntime'):
        data = deepcopy(template)
        data[key] = True
        reject('invented-native-main-field-' + key, lambda data=data: r.validate_success(data))

    startup = {'schema': 1, 'status': 'starting_native_gpu_probe', 'consoleTested': False, 'nativePlay': False}
    check('startup-only-status', r.classify(startup)[0] == 'startup_only')
    reject('startup-not-hardware', lambda: r.validate_success(startup))
    for field in ('schema', 'consoleTested', 'nativePlay'):
        data = deepcopy(startup)
        data[field] = True if field == 'schema' else 0
        reject('startup-typed-' + field, lambda data=data: r.validate_record_shape(data))
    failed = deepcopy(template)
    failed.update({'code': -3, 'stage': 1, 'nativeBuild': True, 'deviceSelected': False,
                   'softwareRejected': False, 'deviceName': '', 'vendorId': 0, 'deviceId': 0,
                   'apiVersion': 0, 'drawSubmitted': False, 'drawCompleted': False,
                   'readbackVerified': False, 'cleanupComplete': True, 'sampledRgba': [0] * 4})
    check('native-create-instance-failure-status', r.classify(failed)[0] == 'native_gpu_probe_failed')
    timeout = deepcopy(failed)
    timeout.update({'code': 2, 'stage': 5, 'deviceSelected': True, 'deviceName': template['deviceName'],
                    'vendorId': 0x1002, 'deviceId': 0x9920, 'apiVersion': 1 << 22,
                    'drawSubmitted': True, 'cleanupComplete': False})
    check('inflight-timeout-stays-failed', r.classify(timeout)[0] == 'native_gpu_probe_failed')
    for data in (b'', b'null', b'[]', b'{"schema":1,"schema":1}', b'{"code":NaN}',
                 b'{"code":Infinity}', b'{"code":-Infinity}', b'{"broken":', b'\xff',
                 b'{}' + b' ' * r.MAX_RECORD_BYTES, b'{} {}'):
        reject('json-' + repr(data[:32]), lambda data=data: r.strict_json(data))

    header = {'schema': 1, 'status': 'uploaded_gpu_probe_frozen_and_readback_verified',
              'titleId': 'PSJV00003', 'contentId': 'IV0000-PSJV00003_00-PS4JAVAGPU000000',
              'appVersion': '1.00', 'remotePackage': r.REMOTE_PACKAGE, 'consoleTested': False,
              'gpuAccelerated': False, 'videoOutPresented': False, 'openGL32Verified': False,
              'nativePlay': False, 'transferVerified': True, 'uploadStarted': True,
              'uploadedBytes': r.PACKAGE_BYTES, 'sourceProvenanceStatus': 'partial_historical_builder_divergence',
              'reproducibleSourceBuildEstablished': False,
              'stageValidation': {'status': 'passed', 'packageInputsVerified': 305, 'payloadFilesVerified': 108}}
    for key, value in header.items():
        for label in ('missing', 'null', 'altered'):
            data = deepcopy(header)
            if label == 'missing':
                del data[key]
            elif label == 'null':
                data[key] = None
            elif type(value) is bool:
                data[key] = not value
            elif type(value) is int:
                data[key] = value + 1
            elif type(value) is str:
                data[key] = value + '-invalid'
            else:
                data[key] = []
            reject('delivery-' + label + '-' + key, lambda data=data: r.validate_delivery_header(data))
        if type(value) in (bool, int):
            data = deepcopy(header)
            data[key] = int(value) if type(value) is bool else bool(value)
            reject('delivery-type-confusion-' + key, lambda data=data: r.validate_delivery_header(data))
    for key in ('packageInputsVerified', 'payloadFilesVerified'):
        for value in (False, '305', 304, 107):
            data = deepcopy(header)
            data['stageValidation'][key] = value
            reject('stage-validation-' + key + '-' + repr(value), lambda data=data: r.validate_delivery_header(data))

    captured = datetime(2026, 10, 13, tzinfo=timezone.utc)
    def stamp(seconds):
        return (captured + timedelta(seconds=seconds)).isoformat().replace('+00:00', 'Z')
    def listing(rows, seconds, status='listed'):
        return {'status': status, 'remoteDirectory': r.REMOTE_DIRECTORY, 'files': rows, 'capturedAtUtc': stamp(seconds)}
    base_inventory = listing([{'name': 'run-123.json', 'bytes': 100}], 2)
    for name, mutation in (
        ('wrong-directory', lambda v: v.update(remoteDirectory='/data/ps4java')),
        ('missing-status', lambda v: v.pop('status')),
        ('absent-not-allowed', lambda v: v.update(status='absent')),
        ('missing-time', lambda v: v.pop('capturedAtUtc')),
        ('unknown-status', lambda v: v.update(status='unavailable')),
        ('boolean-size', lambda v: v['files'][0].update(bytes=True)),
        ('negative-size', lambda v: v['files'][0].update(bytes=-1)),
        ('excessive-size', lambda v: v['files'][0].update(bytes=r.MAX_RECORD_BYTES + 1)),
        ('unsafe-name', lambda v: v['files'][0].update(name='../run-123.json')),
        ('wrong-name', lambda v: v['files'][0].update(name='latest.json')),
        ('duplicate-name', lambda v: v['files'].append(deepcopy(v['files'][0]))),
        ('bad-inventory-hash', lambda v: v['files'][0].update(sha256='x')),
        ('invented-row-field', lambda v: v['files'][0].update(firmware='11.00')),
        ('too-many-files', lambda v: v.update(files=[{'name': 'run-123.json', 'bytes': 1}] * (r.MAX_INVENTORY_FILES + 1))),
    ):
        value = deepcopy(base_inventory)
        mutation(value)
        reject('inventory-' + name, lambda value=value: r.inventory(value))
    absent = listing([{'name': 'run-123.json', 'bytes': 1}], 0, 'absent')
    reject('absent-directory-with-files', lambda: r.inventory(absent, allow_absent=True))

    with tempfile.TemporaryDirectory(prefix='gpu-receipt-schema-') as temporary:
        folder = Path(temporary)
        selected = folder / 'run-123.json'
        selected.write_bytes(json.dumps(startup).encode('utf-8'))
        selected_binding = r.binding(selected)
        delivery_binding = {'path': str(folder / 'delivery.json'), 'bytes': 999, 'sha256': '1' * 64}
        delivery = {'beforeInventory': listing([], 0, 'absent'), 'afterUploadInventory': listing([], 0, 'absent')}
        identity = {'name': selected.name, 'remote': r.REMOTE_DIRECTORY + '/' + selected.name,
                    'bytes': selected_binding['bytes'], 'sha256': selected_binding['sha256']}
        ftp = {'schema': 1, 'status': 'read_completed', 'readOnly': True, 'delivery': delivery_binding,
               'remoteDirectory': r.REMOTE_DIRECTORY, 'remoteRecord': identity['remote'],
               'packageSha256': r.PACKAGE_SHA256,
               'beforeReadInventory': listing([{'name': selected.name, 'bytes': selected_binding['bytes']}], 1),
               'afterInventory': listing([{'name': selected.name, 'bytes': selected_binding['bytes']}], 2),
               'record': identity, 'repeatedReadback': deepcopy(identity), 'repeatedReadbackMatched': True}
        # Accepted binding below concerns a startup-only record, never a draw.
        check('startup-only-stable-collection-binding', r.validate_collection(delivery, delivery_binding, selected, ftp) == selected_binding)
        for name, mutate in (
            ('schema-bool', lambda d, f: f.update(schema=True)),
            ('status-incomplete', lambda d, f: f.update(status='started')),
            ('read-write', lambda d, f: f.update(readOnly=False)),
            ('read-only-int', lambda d, f: f.update(readOnly=1)),
            ('delivery-hash', lambda d, f: f['delivery'].update(sha256='2' * 64)),
            ('wrong-remote-record', lambda d, f: f.update(remoteRecord=r.REMOTE_DIRECTORY + '/run-124.json')),
            ('wrong-remote-directory', lambda d, f: f.update(remoteDirectory='/data/ps4java')),
            ('package-digest', lambda d, f: f.update(packageSha256='2' * 64)),
            ('reused-filename', lambda d, f: d.update(beforeInventory=listing([{'name': selected.name, 'bytes': 1, 'sha256': 'f' * 64}], 0))),
            ('created-during-upload', lambda d, f: d.update(afterUploadInventory=listing([{'name': selected.name, 'bytes': 1, 'sha256': 'f' * 64}], 0))),
            ('missing-before-read', lambda d, f: f['beforeReadInventory'].update(files=[])),
            ('missing-after-read', lambda d, f: f['afterInventory'].update(files=[])),
            ('changed-size', lambda d, f: f['afterInventory']['files'][0].update(bytes=1)),
            ('changed-file-set', lambda d, f: f['afterInventory']['files'].append({'name': 'run-124.json', 'bytes': 1})),
            ('backwards-read-times', lambda d, f: f['afterInventory'].update(capturedAtUtc=stamp(-1))),
            ('upload-after-read', lambda d, f: d['afterUploadInventory'].update(capturedAtUtc=stamp(4))),
            ('selected-inventory-size', lambda d, f: (f['beforeReadInventory']['files'][0].update(bytes=1), f['afterInventory']['files'][0].update(bytes=1))),
            ('selected-hash', lambda d, f: f['record'].update(sha256='0' * 64)),
            ('selected-size', lambda d, f: f['record'].update(bytes=1)),
            ('selected-remote', lambda d, f: f['record'].update(remote='/data/other/run-123.json')),
            ('second-hash', lambda d, f: f['repeatedReadback'].update(sha256='0' * 64)),
            ('second-size', lambda d, f: f['repeatedReadback'].update(bytes=1)),
            ('second-read-not-matched', lambda d, f: f.update(repeatedReadbackMatched=False)),
            ('second-read-bool-int', lambda d, f: f.update(repeatedReadbackMatched=1)),
        ):
            altered_delivery, altered_ftp = deepcopy(delivery), deepcopy(ftp)
            mutate(altered_delivery, altered_ftp)
            reject('collection-' + name, lambda d=altered_delivery, f=altered_ftp: r.validate_collection(d, delivery_binding, selected, f))
        bad_delivery = folder / 'invalid-delivery.json'
        bad_delivery.write_text('{}', encoding='utf-8')
        unverified = r.record(bad_delivery, selected)
        check('invalid-delivery-classifies-unverified', unverified['status'] == 'unverified' and unverified['gpuAccelerated'] is False and unverified['consoleTested'] is False)

    class MockFTP:
        def __init__(self, data=b'{}', names=('run-123.json',), size=2):
            self.data, self.names, self.remote_size = data, names, size
            self.commands = []
        def retrlines(self, command, callback):
            self.commands.append(command)
            for name in self.names:
                callback(name)
        def cwd(self, directory):
            self.commands.append('CWD ' + directory)
        def voidcmd(self, command):
            self.commands.append(command)
        def size(self, remote):
            self.commands.append('SIZE ' + remote)
            return self.remote_size
        def retrbinary(self, command, callback, blocksize):
            self.commands.append(command)
            for start in range(0, len(self.data), blocksize):
                callback(self.data[start:start + blocksize])
    ftp_mock = MockFTP(data=json.dumps(startup).encode('utf-8'), size=len(json.dumps(startup).encode('utf-8')))
    listed = r._ftp_inventory(ftp_mock)
    retained = r._ftp_exact_read(ftp_mock, r.REMOTE_DIRECTORY + '/run-123.json')
    check('mock-read-preserves-startup-bytes', retained == ftp_mock.data)
    check('mock-read-commands-only', all(command == 'NLST' or command.startswith(('CWD ', 'SIZE ', 'RETR ', 'TYPE ')) for command in ftp_mock.commands))
    check('mock-inventory-exact-size', r.inventory(listed)['run-123.json'] == len(retained))
    reject('transport-path-traversal', lambda: r._ftp_exact_read(MockFTP(), r.REMOTE_DIRECTORY + '/../run-123.json'))
    reject('transport-other-directory', lambda: r._ftp_exact_read(MockFTP(), '/data/pkg/run-123.json'))
    reject('transport-newest-wildcard', lambda: r._ftp_exact_read(MockFTP(), r.REMOTE_DIRECTORY + '/run-*.json'))
    reject('transport-empty', lambda: r._ftp_exact_read(MockFTP(data=b''), r.REMOTE_DIRECTORY + '/run-123.json'))
    reject('transport-excessive-record', lambda: r._ftp_exact_read(MockFTP(data=b'x' * (r.MAX_RECORD_BYTES + 1)), r.REMOTE_DIRECTORY + '/run-123.json'))
    reject('transport-unsafe-listing', lambda: r._ftp_inventory(MockFTP(names=('../other.json',))))
    reject('transport-other-directory-listing', lambda: r._ftp_inventory(MockFTP(names=('/data/other/run-123.json',))))
    reject('transport-duplicate-listing', lambda: r._ftp_inventory(MockFTP(names=('run-123.json', 'run-123.json'))))
    reject('transport-excessive-listing', lambda: r._ftp_inventory(MockFTP(names=('run-123.json',) * (r.MAX_INVENTORY_FILES + 1))))
    reject('transport-excessive-listed-size', lambda: r._ftp_inventory(MockFTP(size=r.MAX_RECORD_BYTES + 1)))
    reject('transport-coerced-listed-size', lambda: r._ftp_inventory(MockFTP(size=True)))

    bindings = [r.binding(path) for path in (
        __file__, Path(__file__).with_name('record-console.py'),
        ROOT / 'native/gpu/main.c', ROOT / 'native/gpu/probe.c',
        ROOT / 'native/gpu/probe.h', ROOT / 'artifacts/gpu-prototype-package.json')]
    for row in bindings:
        r.equal(r.binding(row['path']), row, 'GPU schema test input changed')
    r.require(len(results) >= 150, 'Insufficient GPU receipt rejection coverage')
    report = {'schema': 1, 'status': 'passed_negative_only_gpu_receipt_schema', 'inputs': bindings,
              'validator': r.binding(Path(__file__).with_name('record-console.py')),
              'checks': len(results), 'negativeChecks': sum(row.get('rejected', False) for row in results),
              'results': results, 'hardwarePositiveAccepted': False, 'newConsoleExecution': False,
              'realFtpUsed': False, 'consoleTested': False, 'gpuAccelerated': False,
              'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False,
              'scope': 'Typed malformed, missing, partial, software-device, pixel mismatch, stale filename, changed inventory, exact-path and bounded-read cases. Only startup/failure schema and startup transport bindings were accepted; no synthetic hardware success was accepted or saved.'}
    target = ROOT / 'artifacts/gpu-console-receipt-reference.json'
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': report['checks'], 'negativeChecks': report['negativeChecks'], 'hardwarePositiveAccepted': False}))


if __name__ == '__main__':
    main()
