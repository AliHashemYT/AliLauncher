"""Narrow native metadata proof from a hash-bound Diagnostics 1.29 run."""
from pathlib import Path

FIELDS = ('device', 'inode', 'mode', 'links', 'uid', 'gid', 'rdevice', 'bytes',
          'atimeSec', 'atimeNsec', 'mtimeSec', 'mtimeNsec', 'ctimeSec', 'ctimeNsec')

def require(value, message):
    if not value: raise ValueError(message)

def validate_result(result, zero, log):
    require(type(result) is dict and result.get('status') == 'passed' and
            type(result.get('code')) is int and result['code'] == 0 and
            type(result.get('completedCases')) is int and result['completedCases'] == 4 and
            type(result.get('caseCodes')) is list and len(result['caseCodes']) == 4 and
            all(type(code) is int and code == 0 for code in result['caseCodes']) and
            result.get('identityStableAndDistinct') is True and
            all(result.get(key) is False for key in
                ('jniExecuted', 'javaNioMetadataVerified', 'jarClasspathVerified')),
            'Native metadata proof needs four actual cases without Java NIO/JAR claims')
    for key, size in (('first', zero['imageBytes']), ('second', zero['jarBytes'])):
        row = result.get(key)
        require(type(row) is dict and set(row) == set(FIELDS) and
                all(type(row[name]) is int for name in FIELDS), 'Expected 14 typed native stat fields')
        require(all(0 <= row[name] <= 0xffffffff for name in
                    ('device', 'inode', 'mode', 'uid', 'gid', 'rdevice')) and
                0 <= row['links'] <= 0xffff and row['mode'] & 0o170000 == 0o100000 and
                row['bytes'] == size > 0, 'Native field bounds, mode or packaged length mismatch')
        for prefix in ('atime', 'mtime', 'ctime'):
            require(-(1 << 63) <= row[prefix+'Sec'] < (1 << 63) and
                    0 <= row[prefix+'Nsec'] < 1000000000, 'Invalid native timestamp')
    require((result['first']['device'], result['first']['inode']) !=
            (result['second']['device'], result['second']['inode']), 'Distinct files need distinct native identities')
    lines = log.splitlines()
    marker = 'stage=native NIO file identity checks - no Java NIO execution'
    require(lines.count(marker) == 1 and
            lines.count('native NIO stable and distinct file identity: 0') == 1 and
            lines.count('native NIO case: 0') == 4 and
            log.index('stage=Zero DestroyJavaVM returned') < log.index(marker) < log.index('stage=dashboard'),
            'Native file checks must occur after VM destruction and before the dashboard')

def bind_native_metadata(build, history, result, zero, log, read_json):
    validate_result(result, zero, log)
    require(build.get('appVersion') == '1.29' and build.get('nioNativeMetadataProbe') is True,
            'Wrong metadata package identity')
    inputs = build['nioMetadataInputs']
    require(inputs.get('jniExecuted') is False and inputs.get('javaNioMetadataVerified') is False,
            'Native-only package claims Java NIO')
    def bound(item):
        return history.verify(item['path'], item['sha256'])
    def same(left, right):
        bound(left); bound(right)
        return Path(left['path']).resolve() == Path(right['path']).resolve() and left['sha256'] == right['sha256']
    for key in ('source', 'header', 'object'):
        bound({'path':inputs[key], 'sha256':inputs[key+'Sha256']})
    for key in ('backendSource', 'backendObject', 'reference', 'targetBuild'): bound(inputs[key])
    pc = read_json(bound(inputs['reference'])); target = read_json(bound(inputs['targetBuild']))
    require(pc.get('status') == 'passed' and type(pc.get('pinnedAttributeFieldsVerified')) is int and
            pc['pinnedAttributeFieldsVerified'] == 14 and
            all(pc.get(key) is True for key in ('actualDesktopJniExecuted',
                'javaFileKeyEqualityVerifiedWithInjectedStat', 'nativeIdentityProbeAndFormatterVerified', 'injectedKernelStat')) and
            all(pc.get(key) is False for key in ('consoleTested', 'targetJniExecuted', 'fileKeyIdentityHardwareVerified')) and
            all(type(pc.get(key)) is int and pc[key] == 0 for key in ('actualCreateCode', 'actualDestroyCode')) and
            same(pc['buildReport'], inputs['targetBuild']), 'NIO desktop reference scope or binding mismatch')
    require(target.get('status') == 'compiled_and_strict_linked' and
            target.get('sourceCommit') == '4393b4c31a406bdf46aea1c092c1828846a5b962' and
            target.get('currentDirectoryBackendAvailable') is False, 'NIO target provenance mismatch')
    require(same(pc['consoleProbeSource'], {'path':inputs['source'], 'sha256':inputs['sourceSha256']}) and
            same(pc['consoleProbeHeader'], {'path':inputs['header'], 'sha256':inputs['headerSha256']}),
            'Console helper differs from desktop-tested source')
    unit = next(row for row in target['units'] if Path(row['source']['path']).name == 'orbis_metadata.cpp')
    require(same(unit['source'], inputs['backendSource']) and same(unit['object'], inputs['backendObject']),
            'Packaged native backend differs from strict-linked archive')
    history.tree(pc); history.tree(target)
    main_inputs = build['mainInputs']
    main = history.verify(main_inputs['source'], main_inputs['sourceSha256']).read_text()
    require('"/app0/runtime/lib/modules",zeroReport.image_bytes' in main and
            '"/app0/runtime/ps4-java-bootstrap-probe.jar",zeroReport.jar_bytes' in main,
            'Native probe does not bind the packaged runtime files')
    return {'status':'passed_native_metadata_only', 'consoleTested':True, 'completedCases':4,
            'attributeFields':14, 'identityStableAndDistinct':True, 'result':result, 'inputs':inputs,
            'jniExecuted':False, 'javaNioMetadataVerified':False, 'jarClasspathVerified':False,
            'scope':'Actual PS4 kernel stat and stable/distinct identity for two packaged files; no Java NIO provider or JAR loading execution.'}
