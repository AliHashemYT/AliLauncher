"""Validate/freeze the fixed GPU package; optional own-path FTP upload/readback.

No install, launch, remote deletion, retry, overwrite, or generic FTP commands.
"""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT/'artifacts/gpu-prototype-package.json'
REPORT_SHA = '8fbe67452f9e3827a057d52b339dfa9c5e31951362c731b47256b14174096996'
PACKAGE_SHA = 'e94c7ce1ee4156e10ea6fe37febc6acbbd36502e00478119b2e6987014b989ed'
PACKAGE_BYTES = 150732800
REMOTE = '/data/pkg/PS4-Java-GPU-Probe-1.00.pkg'
PROBE_DIR = '/data/ps4java/gpu-probe'
RECORD_NAME = re.compile(r'run-[0-9]{1,20}\.json')
MAX_RECORD_BYTES = 16384


def require(ok, message):
    if not ok:
        raise ValueError(message)


def utc():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': digest(path)}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def validate(out):
    require(binding(REPORT)['sha256'] == REPORT_SHA, 'Frozen GPU package report changed')
    report = read(REPORT)
    require(report['status'] == 'native_gpu_experimental_package_structurally_validated' and
            report['titleId'] == 'PSJV00003' and report['appVersion'] == '1.00' and
            report['contentId'] == 'IV0000-PSJV00003_00-PS4JAVAGPU000000' and
            report['package']['sha256'] == PACKAGE_SHA and report['package']['bytes'] == PACKAGE_BYTES,
            'GPU package identity/proof mismatch')
    require(all(report[key] is False for key in ('consoleTested', 'gpuAccelerated', 'videoOutPresented',
            'openGL32Verified', 'nativePlay', 'softwareFallbackAllowed', 'sourceElfRebuiltOrPatched',
            'reproducibleSourceBuildEstablished')), 'Package exceeds its static/reference scope')
    require(report['sourceProvenanceStatus'] == 'partial_historical_builder_divergence', 'Historical provenance status changed')
    differences = report['historicalInputDivergences']
    require(len(differences) == 1 and Path(differences[0]['historicalBinding']['path']).resolve() == ROOT/'native/gpu/build.py' and
            differences[0]['historicalBinding']['sha256'] == 'bdd7bdaf9332971071897a11dcc9cc8951e75eb331ed918a959d2573803c08df' and
            differences[0]['currentBinding']['sha256'] == '148a852452acafcc072b0f468d1a0001867e449ac79230d283c4588d4b6ccfdb',
            'Undocumented historical recipe divergence')
    verified = {}
    def verify(row):
        require(type(row) is dict and type(row.get('bytes')) is int and row['bytes'] >= 0 and
                type(row.get('sha256')) is str and re.fullmatch(r'[a-f0-9]{64}', row['sha256']), 'Malformed file binding')
        path = Path(row['path']).resolve()
        if path in verified:
            require(verified[path] == row, 'Conflicting file binding: '+str(path))
        else:
            require(binding(path) == row, 'Changed frozen input: '+str(path))
            verified[path] = row
    require(len(report['inputs']) == len({row['path'] for row in report['inputs']}) == 305, 'Require305 distinct recorded inputs')
    for row in report['inputs']:
        verify(row)
    # Explicit flat binding avoids interpreting historicalBinding as a current
    # recipe. Preserve that old receipt and divergence as metadata, unchanged.
    for key in ('package', 'sourceExecutable', 'convertedOelf', 'eboot', 'privateValidator', 'gp4',
                'embeddedMetadata', 'embeddedBuildManifest', 'gpuBuildReport', 'gpuLinkReport', 'gpuSourceFetchReport'):
        verify(report[key])
    for command in report['commands']:
        require(command['exitCode'] == 0, 'Recorded package command failed')
        verify(command['log'])
    verify(binding(REPORT))
    verify(binding(__file__))
    context = {'__name__': 'gpu_package_readonly', '__file__': str(ROOT/'native/gpu/package.py')}
    exec(compile((ROOT/'native/gpu/package.py').read_text(encoding='utf-8'), context['__file__'], 'exec'), context)
    validator = {'__name__': 'gpu_private_readonly'}
    exec(compile(Path(report['privateValidator']['path']).read_text(encoding='utf-8'), report['privateValidator']['path'], 'exec'), validator)
    original = object.__new__(context['PackageBuild'])
    original.elf = Path(report['sourceExecutable']['path'])
    original.validator = validator
    require(original.audit_lifecycle() == report['lifecycle'], 'Changed lifecycle proof')
    elf, oelf, eboot = [Path(report[key]['path']) for key in ('sourceExecutable', 'convertedOelf', 'eboot')]
    auth = bytes.fromhex((ROOT/'native/ps4/self-authinfo.hex').read_text().strip())
    require(validator['validate_oelf'](oelf) == report['oelfStructure'] and
            validator['validate_tls_layout'](elf, oelf) == report['tls'] and
            validator['validate_self'](eboot, oelf, True, auth) == report['selfStructure'], 'Changed SELF/OELF/TLS proof')
    imports = report['convertedImportAudit']
    require(imports['status'] == 'passed' and imports['strongImportCount'] == 140 and imports['optionalWeakImportCount'] == 1 and
            imports['independentNidHashesMatched'] == 141 and imports['allStrongAndOptionalWeakHavePublicSdkProvider'] is True and
            imports['symbolBindingAndAllImportRelocationsPreserved'] is True and
            imports['hardwareLoaderResolutionOrWeakNullBehaviorVerified'] is False, 'Import proof changed')
    stage = Path(report['outputDirectory'])/'package'
    metadata, entries = validator['package_metadata'](Path(report['package']['path']), report['contentId'],
                                                      report['stagedSfo'], (stage/'sce_sys/icon0.png').read_bytes())
    require(metadata == report['packageValidation']['packageMetadata'], 'Package metadata proof changed')
    require(report['packageValidation']['status'] == 'passed' and report['packageValidation']['fileCount'] == 108 and
            len(report['packageValidation']['files']) == 108, 'Expected108 payload proofs')
    extracted = Path(report['packageValidation']['extractedDirectory'])
    if (extracted/'uroot').is_dir():
        extracted = extracted/'uroot'
    targets, byte_matches, sfo_matches = set(), 0, 0
    for item in report['packageValidation']['files']:
        target = item['target']
        require(type(target) is str and target not in targets and not target.startswith('/') and '\\' not in target and
                all(part not in ('', '.', '..') for part in target.split('/')), 'Unsafe/duplicate payload target')
        targets.add(target)
        verify(item['staged'])
        require(Path(item['staged']['path']).resolve() == (stage/target).resolve(), 'Payload location mismatch')
        actual = extracted/target
        data = actual.read_bytes() if actual.is_file() else entries.get({'sce_sys/param.sfo': 0x1000, 'sce_sys/icon0.png': 0x1200}.get(target))
        require(type(data) is bytes, 'Extracted GPU payload missing: '+target)
        if target == 'sce_sys/param.sfo':
            fields = validator['parse_sfo'](data)
            require(all(fields.get(key) == value for key, value in report['stagedSfo'].items()), 'Extracted SFO identity changed')
            sfo_matches += 1
        else:
            require(hashlib.sha256(data).hexdigest() == item['staged']['sha256'] and len(data) == item['staged']['bytes'], 'Extracted GPU payload changed: '+target)
            byte_matches += 1
        if actual.is_file():
            verify(binding(actual))
    gp4_targets = [item.get('targ_path') for item in ET.parse(stage/'gpu-probe.gp4').getroot().findall('./files/file')]
    require(len(gp4_targets) == 108 and set(gp4_targets) == targets and byte_matches == 107 and sfo_matches == 1, 'Payload inventory/proof mismatch')
    verify(differences[0]['currentBinding'])
    result = {'schema': 1, 'status': 'passed', 'packageInputsVerified': 305, 'payloadFilesVerified': 108,
              'payloadByteMatches': 107, 'payloadSfoFieldMatches': 1, 'sourceProvenanceStatus': report['sourceProvenanceStatus'],
              'reproducibleSourceBuildEstablished': False, 'historicalInputDivergences': differences,
              'selfOelfTlsLifecycleVerified': True, 'package': report['package'], 'packageReport': binding(REPORT),
              'consoleTested': False, 'gpuAccelerated': False, 'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False}
    path = out/'stage-validation.json'
    path.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    verify(binding(path))
    return report, result, verified


def freeze(out, report, rows):
    directory = out/'preserved'
    directory.mkdir()
    files = []
    for original, row in sorted(rows.items(), key=lambda pair: str(pair[0])):
        identity = hashlib.sha256(str(original).encode('utf-8')).hexdigest()[:16]
        destination = directory/(identity+'-'+row['sha256']+'-'+original.name)
        if not destination.exists():
            shutil.copyfile(original, destination)
        require(destination.stat().st_size == row['bytes'] and digest(destination) == row['sha256'], 'Frozen copy mismatch')
        files.append({'originalPath': str(original), 'preservedPath': str(destination), 'bytes': row['bytes'], 'sha256': row['sha256']})
    index = {'schema': 1, 'status': 'gpu_package_inputs_frozen', 'createdAtUtc': utc(),
             'packageSha256': PACKAGE_SHA, 'packageReportSha256': REPORT_SHA,
             'sourceProvenanceStatus': report['sourceProvenanceStatus'], 'reproducibleSourceBuildEstablished': False,
             'historicalInputDivergences': report['historicalInputDivergences'], 'files': files, 'preservedFileCount': len(files)}
    path = out/'preservation-index.json'
    path.write_text(json.dumps(index, indent=2)+'\n', encoding='utf-8')
    return index, path


def ftp_names(ftp, directory, deadline):
    ftp.cwd(directory)
    names = []
    def add(value):
        require(time.monotonic() < deadline and len(names) < 4096 and len(value) <= 1024 and
                '\r' not in value and '\n' not in value, 'FTP listing exceeds bounds')
        path = PurePosixPath(value)
        require(str(path.parent) in ('.', directory), 'FTP listing returned another directory')
        if path.name not in ('.', '..'):
            names.append(path.name)
    ftp.retrlines('NLST', add)
    ftp.voidcmd('TYPE I')
    require(len(names) == len(set(names)), 'Duplicate FTP listing names')
    return names


def retrieve(ftp, remote, path, maximum, deadline, exact_bytes=None, expected_sha=None):
    require(type(maximum) is int and maximum > 0, 'Invalid retrieval bound')
    ftp.voidcmd('TYPE I')
    size = ftp.size(remote)
    require(type(size) is int and 0 <= size <= maximum and (exact_bytes is None or size == exact_bytes), 'Remote file size outside exact/bounded scope')
    count, hasher = 0, hashlib.sha256()
    with path.open('xb') as stream:
        def block(data):
            nonlocal count
            count += len(data)
            require(time.monotonic() < deadline and count <= maximum and count <= size, 'FTP retrieval exceeds bound/deadline')
            stream.write(data)
            hasher.update(data)
        ftp.retrbinary('RETR '+remote, block, blocksize=65536)
    require(count == size and (expected_sha is None or hasher.hexdigest() == expected_sha), 'FTP readback length/hash mismatch')
    return {**binding(path), 'remote': remote}


def inventory(ftp, out, label, deadline):
    parent = '/data/ps4java'
    names = ftp_names(ftp, parent, deadline)
    result = {'remoteDirectory': PROBE_DIR, 'capturedAtUtc': utc(), 'files': [], 'recordSnapshots': [], 'status': 'absent'}
    if 'gpu-probe' in names:
        names = ftp_names(ftp, PROBE_DIR, deadline)
        records = sorted(name for name in names if RECORD_NAME.fullmatch(name))
        require(len(records) <= 1024, 'Too many GPU records for bounded inventory')
        directory = out/(label+'-records')
        directory.mkdir()
        for name in records:
            row = retrieve(ftp, PROBE_DIR+'/'+name, directory/name, MAX_RECORD_BYTES, deadline)
            result['files'].append({'name': name, 'bytes': row['bytes'], 'sha256': row['sha256']})
            result['recordSnapshots'].append(row)
        result['status'] = 'listed'
    result['absenceProof'] = 'Successful parent directory listing; no550-as-empty assumption'
    path = out/(label+'-inventory.json')
    path.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    result['snapshot'] = binding(path)
    return result


def upload(ftp, frozen_package, out, receipt, index, index_path, deadline):
    # Both listing and SIZE are required immediately before the only STOR.
    before = inventory(ftp, out, 'before', deadline)
    receipt['beforeInventory'] = before
    name = PurePosixPath(REMOTE).name
    require(name not in ftp_names(ftp, '/data/pkg', deadline), 'Refusing to overwrite existing GPU package')
    try:
        size = ftp.size(name)
    except error_perm as error:
        require(str(error).startswith('550'), 'Unexpected FTP SIZE response')
        size = None
    require(size is None, 'Refusing to overwrite existing GPU package')
    require(binding(frozen_package)['sha256'] == PACKAGE_SHA and frozen_package.stat().st_size == PACKAGE_BYTES, 'Preserved upload source changed')
    sent = 0
    receipt['uploadStarted'] = True
    def block(data):
        nonlocal sent
        sent += len(data)
        require(sent <= PACKAGE_BYTES and time.monotonic() < deadline, 'Upload exceeds bound/deadline')
    with frozen_package.open('rb') as stream:
        ftp.storbinary('STOR '+name, stream, blocksize=65536, callback=block)
    require(sent == PACKAGE_BYTES, 'Upload byte count mismatch')
    receipt['uploadedBytes'] = sent
    receipt['packageReadback'] = retrieve(ftp, REMOTE, out/'gpu-package-readback.pkg', PACKAGE_BYTES, deadline,
                                           exact_bytes=PACKAGE_BYTES, expected_sha=PACKAGE_SHA)
    receipt['afterUploadInventory'] = inventory(ftp, out, 'after-upload', deadline)
    for row in (receipt['packageReadback'], before['snapshot'], receipt['afterUploadInventory']['snapshot']):
        index['files'].append({'originalPath': row['path'], 'preservedPath': row['path'], 'bytes': row['bytes'], 'sha256': row['sha256']})
    for snapshot in (before, receipt['afterUploadInventory']):
        for row in snapshot['recordSnapshots']:
            index['files'].append({'originalPath': row['path'], 'preservedPath': row['path'], 'bytes': row['bytes'], 'sha256': row['sha256']})
    index['preservedFileCount'] = len(index['files'])
    index_path.write_text(json.dumps(index, indent=2)+'\n', encoding='utf-8')
    receipt['preservationIndex'] = binding(index_path)
    receipt['transferVerified'] = True
    receipt['status'] = 'uploaded_gpu_probe_frozen_and_readback_verified'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--validate-only', action='store_true')
    actions.add_argument('--prepare-only', action='store_true')
    actions.add_argument('--upload', action='store_true')
    parser.add_argument('--host', default='192.168.1.18')
    parser.add_argument('--port', type=int, default=2121)
    args = parser.parse_args()
    out = Path('D:/PS4-Java-Builds/gpu-delivery')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    report, proof, rows = validate(out)
    if not args.prepare_only and not args.upload:
        target = ROOT/'artifacts/gpu-stage-reference.json'
        target.write_text(json.dumps(proof, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status': 'passed_gpu_stage_validation', 'packageInputsVerified': 305, 'payloadFilesVerified': 108, 'report': str(target)}))
        return
    for name in ('record-console.py', 'test-receipt.py'):
        path = ROOT/'native/gpu'/name
        require(path.is_file(), 'Receipt support missing before preservation')
        rows[path.resolve()] = binding(path)
    schema_path = ROOT/'artifacts/gpu-console-receipt-reference.json'
    require(schema_path.is_file(), 'Receipt schema gate missing')
    schema = read(schema_path)
    require(schema['status'] == 'passed_negative_only_gpu_receipt_schema' and type(schema['checks']) is int and schema['checks'] >= 238 and
            schema['consoleTested'] is False and schema['hardwarePositiveAccepted'] is False and
            schema['newConsoleExecution'] is False and schema['realFtpUsed'] is False and
            schema['validator'] == binding(ROOT/'native/gpu/record-console.py'), 'Receipt schema gate missing or changed')
    for row in schema.get('inputs', []):
        require(binding(row['path']) == row, 'Schema gate input changed')
        rows[Path(row['path']).resolve()] = row
    rows[schema_path.resolve()] = binding(schema_path)
    index, index_path = freeze(out, report, rows)
    package_copy = Path(next(row['preservedPath'] for row in index['files'] if row['originalPath'] == report['package']['path']))
    receipt = {'schema': 1, 'status': 'gpu_probe_frozen_pending_upload', 'createdAtUtc': utc(),
        'titleId': 'PSJV00003', 'contentId': report['contentId'], 'appVersion': '1.00',
        'package': report['package'], 'packageReport': binding(REPORT), 'preservedPackage': binding(package_copy),
        'preservationIndex': binding(index_path), 'stageValidation': proof, 'remotePackage': REMOTE,
        'endpoint': args.host+':'+str(args.port),
        'sourceProvenanceStatus': report['sourceProvenanceStatus'], 'reproducibleSourceBuildEstablished': False,
        'remoteOverwriteGuard': 'Successful directory listing and absent SIZE before STOR; FTP offers no atomic exclusive-create guarantee',
        'uploadStarted': False, 'transferVerified': False, 'consoleTested': False, 'gpuAccelerated': False,
        'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False,
        'associationLimit': 'Original native record has no runID, packageHash, or deviceType. Receipt can associate a new exact filename with this verified upload and inventories; it cannot attest installed executable identity, firmware, or device type.'}
    target = ROOT/'artifacts/gpu-probe-delivery.json'
    if args.upload:
        require(not target.exists(), 'GPU delivery already recorded; no retry or overwrite')
        try:
            with FTP(timeout=20) as ftp:
                ftp.connect(args.host, args.port)
                ftp.login()
                ftp.voidcmd('TYPE I')
                upload(ftp, package_copy, out, receipt, index, index_path, time.monotonic()+900)
        except (OSError, ValueError, error_perm) as error:
            receipt['status'] = 'gpu_probe_upload_or_readback_failed'
            receipt['error'] = str(error)
            receipt['preservationIndex'] = binding(index_path)
            (out/'delivery-report.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
            raise
        target.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    local = out/'delivery-report.json'
    local.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': receipt['status'], 'preservationIndex': receipt['preservationIndex'], 'report': str(target if args.upload else local)}))


if __name__ == '__main__':
    main()
