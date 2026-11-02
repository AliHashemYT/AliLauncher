"""Read exact Java/GPU1.10 records; never upload or control the console."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('frozen_gpu_egl109_reader', ROOT/'native/gpu/egl-delivery-v109/record.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
base, require, binding, strict_json = native.base, native.require, native.binding, native.strict_json
MAX_BYTES = native.MAX_BYTES
REMOTE = native.REMOTE
PROBE = 'native-java-gpu-v110'
IDENTITY_KEYS = native.IDENTITY_KEYS
JAVA_BOOLS = {'vmCreateReturned', 'vmPresent', 'envPresent', 'javaExecuted', 'destroyAttempted', 'destroyReturned',
              'glInputVerified', 'glFixturesVerified', 'glCallAttempted', 'glCallReturned',
              'glLocalFramePushed', 'glLocalFramePopped'}
JAVA_INTS = {'code', 'vmCreateCode', 'destroyCode', 'glCode', 'glStage', 'glExceptionStage', 'glResult'}
OPS = native.OPS | {'fault-capture-deferred-to-jvm'}


def expected_identity(delivery, run):
    expected = native.expected_identity(delivery, run)
    expected.update(appVersion='1.10', probe=PROBE)
    return expected


identity = native.identity


def trace(data, expected):
    require(type(data) is bytes and 0 < len(data) <= MAX_BYTES, 'Trace size')
    lines = data.splitlines()
    require(2 <= len(lines) <= 16384, 'Trace line count')
    header = strict_json(lines[0])
    require(set(header) == IDENTITY_KEYS, 'Trace header fields')
    identity(header, expected)
    operations = []
    for line in lines[1:]:
        row = strict_json(line)
        if set(row) == {'javaStage'}:
            value = row['javaStage']
            require(type(value) is str and 0 < len(value) <= 256 and all(32 <= ord(c) < 127 for c in value),
                    'Java stage text type/bounds')
        else:
            require(set(row) == {'operation', 'stage', 'code'} and type(row['operation']) is str and row['operation'] in OPS,
                    'Unknown trace operation/fields')
            require(native.number(row['stage'], 0, 6) and native.number(row['code']), 'Trace stage/code type or bounds')
        operations.append(row)
    require(operations[0].get('operation') == 'system-service-init', 'Missing first service-init marker')
    return operations


def java_verified(row):
    return (row['code'] == row['vmCreateCode'] == row['destroyCode'] == row['glCode'] == row['glExceptionStage'] == 0 and
            row['glResult'] == 511 and row['glStage'] == 6 and all(row[k] is True for k in JAVA_BOOLS))


def summary(data, expected):
    row = strict_json(data)
    identity(row, expected)
    require(type(row.get('workerJoined')) is bool and type(row.get('javaIntegrated')) is bool, 'Joined/integrated type')
    if row['workerJoined']:
        require('javaGpu' in row and type(row['javaGpu']) is dict, 'Missing Java GPU result')
        java = row['javaGpu']
        require(set(java) == JAVA_BOOLS | JAVA_INTS, 'Java GPU fields')
        for key in JAVA_BOOLS:
            require(type(java[key]) is bool, 'Java boolean type: ' + key)
        for key in JAVA_INTS:
            require(native.number(java[key]), 'Java integer type: ' + key)
        require(row['javaIntegrated'] == java_verified(java), 'Java integrated claim disagrees with actual result')
    else:
        require('javaGpu' not in row and row['javaIntegrated'] is False, 'Unjoined Java scope claim')
    # Reuse the frozen native scene parser, preserving its exact narrow scope.
    old = dict(row)
    old.pop('javaGpu', None)
    old['javaIntegrated'] = False
    native.summary(json.dumps(old).encode('ascii'), expected)
    return row


def validate_success(row, operations):
    old = dict(row)
    old.pop('javaGpu', None)
    old['javaIntegrated'] = False
    native.validate_success(old, [r for r in operations if 'operation' in r])
    require(row['javaIntegrated'] is True and java_verified(row['javaGpu']), 'Java/JNI GPU session did not finish cleanly')
    deferred = [i for i, r in enumerate(operations) if r.get('operation') == 'fault-capture-deferred-to-jvm']
    require(len(deferred) == 1 and operations[deferred[0]]['code'] == 0, 'Missing/failed JVM signal ownership marker')
    stages = ['Native GPU Java bootstrap begin', 'Zero JNI_CreateJavaVM begin', 'Zero JNI_CreateJavaVM returned',
              'GL actual Java render calls begin', 'Zero DestroyJavaVM begin', 'Zero DestroyJavaVM returned',
              'Native GPU Java bootstrap returned']
    positions = []
    for name in stages:
        matches = [i for i, r in enumerate(operations) if r.get('javaStage') == name]
        require(len(matches) == 1, 'Missing/repeated Java stage: ' + name)
        positions.append(matches[0])
    require(positions == sorted(positions) and len(set(positions)) == len(positions), 'Java stage order')
    native_done = next(i for i, r in enumerate(operations) if r.get('operation') == 'after-egl-scene-2-readback')
    joined = next(i for i, r in enumerate(operations) if r.get('operation') == 'worker-joined')
    require(deferred[0] < native_done < positions[0] < positions[-1] < joined, 'Native/Java worker lifecycle order')
    region = operations[positions[3]:positions[4]]
    for name in ('sceGnmFlushGarlic', 'sceGnmSubmitCommandBuffers'):
        before = [i for i, r in enumerate(region) if r.get('operation') == 'before-' + name]
        after = [i for i, r in enumerate(region) if r.get('operation') == 'after-' + name and r.get('code') == 0]
        require(before and after and any(a < b for a in before for b in after), 'No actual Java GL native forwarding: ' + name)


def delivery(path):
    d = base.read(path)
    require(d.get('appVersion') == '1.10' and d.get('probe') == PROBE and d.get('transferVerified') is True and
            d.get('remotePackage') == '/data/pkg/PS4-Java-GPU-Probe-1.10.pkg' and d.get('jvmOwnsSignalSetup') is True,
            'Unverified/wrong Java GPU delivery')
    for key in ('package', 'packageReport', 'preservationIndex', 'preservedPackage', 'packageReadback', 'schemaReference'):
        base.verify_binding(d[key])
    p = d['package']
    for key in ('preservedPackage', 'packageReadback'):
        require(d[key]['bytes'] == p['bytes'] and d[key]['sha256'] == p['sha256'], 'Delivery/readback hash mismatch')
    index = base.read(d['preservationIndex']['path'])
    require(index['packageSha256'] == p['sha256'] and index['packageReportSha256'] == d['packageReport']['sha256'], 'Preservation identity')
    copies = {}
    for row in index['files']:
        base.verify_binding({'path': row['preservedPath'], 'bytes': row['bytes'], 'sha256': row['sha256']})
        require(row['originalPath'] not in copies, 'Duplicate preserved original')
        copies[row['originalPath']] = row
    report = base.read(d['packageReport']['path'])
    require(report['status'] == 'native_java_gpu_experimental_package_structurally_validated' and report['appVersion'] == '1.10' and
            report['buildId'] == d['buildId'] and report['driverArchive'] == d['driverArchive'] and
            report['eglArchives'] == d['eglArchives'] and report['eglArchiveSetSha256'] == d['eglArchiveSetSha256'] and report['package'] == p,
            'Package/delivery archive binding mismatch')
    require(re.fullmatch('[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', d['buildId']), 'Build UUID format')
    require(len(d['eglArchives']) == 4 and hashlib.sha256(''.join(r['sha256'] for r in d['eglArchives']).encode('ascii')).hexdigest() == d['eglArchiveSetSha256'],
            'EGL archive aggregate mismatch')
    for row in report['inputs']:
        preserved = copies.get(row['path'])
        require(preserved is not None and preserved['bytes'] == row['bytes'] and preserved['sha256'] == row['sha256'], 'Missing frozen input')
    gate = base.read(d['schemaReference']['path'])
    require(gate['status'] == 'passed_negative_only_java_gpu_receipt_schema' and gate['validator'] == binding(__file__) and
            gate['hardwarePositiveAccepted'] is False and gate['realFtpUsed'] is False, 'Changed receiver/schema gate')
    return d


def collect(args):
    d = delivery(args.delivery)
    expected = expected_identity(d, args.run)
    names = [f'v110-{args.run}-{suffix}' for suffix in ('trace.jsonl', 'summary.json', 'fault.json', 'driver.log')]
    prior_names = {r['name'] for key in ('beforeInventory', 'afterUploadInventory') for r in d[key]['files']}
    require(not set(names) & prior_names, 'Selected run predates upload')
    contents = {}
    with FTP(timeout=15) as ftp:
        ftp.connect(args.host, args.port)
        ftp.login()
        ftp.cwd(REMOTE)
        ftp.voidcmd('TYPE I')
        seen = {Path(n).name for n in ftp.nlst()}
        require(names[0] in seen, 'Exact trace absent')
        for name in names:
            if name not in seen:
                continue
            captures = []
            for attempt in range(2):
                data = bytearray()
                deadline = time.monotonic() + 30
                def append(part):
                    require(len(data) + len(part) <= MAX_BYTES and time.monotonic() < deadline, 'Retrieval exceeds bounds/deadline')
                    data.extend(part)
                ftp.retrbinary('RETR ' + REMOTE + '/' + name, append, blocksize=4096)
                captures.append(bytes(data))
            require(captures[0] == captures[1], 'Record changed while reading')
            contents[name] = captures[0]
    out = Path('D:/PS4-Java-Builds/gpu-java-console-1.10')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    files = []
    for name, data in contents.items():
        p = out/name
        p.write_bytes(data)
        files.append(binding(p))
    # Raw evidence is retained even when parsing or lifecycle checks reject it.
    passed, result, operations = False, None, []
    reason = 'Worker did not produce a complete result; durable markers retained.'
    try:
        operations = trace(contents[names[0]], expected)
        result = summary(contents[names[1]], expected) if names[1] in contents else None
        if names[3] in contents:
            header = strict_json(contents[names[3]].splitlines()[0])
            require(set(header) == IDENTITY_KEYS, 'Driver identity fields')
            identity(header, expected)
        if result:
            require(names[3] in contents and names[2] in contents and contents[names[2]] == b'', 'Missing driver log/empty deferred fault file')
            validate_success(result, operations)
            passed = True
            reason = 'Native scenes and real Java/LWJGL GPU GL511 session passed, with VM destruction and shell-exit request.'
    except (ValueError, KeyError, TypeError, IndexError) as error:
        reason = str(error)
    receipt = {'schema': 1, 'status': 'passed_java_gpu_opengl_correctness' if passed else 'java_gpu_result_incomplete_or_rejected',
               'appVersion': '1.10', 'buildId': d['buildId'], 'runId': args.run, 'packageSha256': d['package']['sha256'],
               'delivery': binding(args.delivery), 'files': files, 'summary': result, 'lastTraceRecord': operations[-1] if operations else None,
               'reason': reason, 'consoleObservationRetrieved': True, 'javaGpuIntegrationVerified': passed,
               'hardwareOpenGLScenesVerified': passed, 'openGLConformanceEstablished': False,
               'videoOutPresented': False, 'nativePlay': False, 'cleanExitUserConfirmed': args.normal_exit_confirmed,
               'userReportedCrash': args.crash_confirmed,
               'scope': 'Source/package-associated native and real Java GL operations. No full conformance, presentation, game/world, performance or firmware attestation.'}
    target = out/'console-receipt.json'
    target.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'status': receipt['status'], 'report': str(target), 'lastTraceRecord': receipt['lastTraceRecord'], 'reason': reason}))
    return 0 if passed else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delivery', type=Path, default=ROOT/'artifacts/gpu-java-delivery-1.10.json')
    parser.add_argument('--host', required=True)
    parser.add_argument('--port', type=int, default=2121)
    parser.add_argument('--run', required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--normal-exit-confirmed', action='store_true')
    group.add_argument('--crash-confirmed', action='store_true')
    return collect(parser.parse_args())


if __name__ == '__main__':
    raise SystemExit(main())
