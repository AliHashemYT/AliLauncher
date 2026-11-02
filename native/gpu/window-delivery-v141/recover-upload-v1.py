"""Recover the exact validated 1.41 transfer; preserve the failed attempt.

No console control. A partial remote file must match the frozen local prefix
before it can be renamed to a unique quarantine name. No remote deletion,
unverified overwrite, package rebuild, or repeated full source validation.
"""
import argparse
import copy
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parents[3]
PRIOR = Path('D:/PS4-Java-Builds/gpu-window-delivery-1.41/run-20261019T082219929433Z')
INDEX_SHA = '4a13ba9716209e2163281d646c18c900a423fea2b9096dc4856e975a226f6e6f'
PACKAGE_SHA = 'ba5f304c998c94ec23767a8683b9724365c7fa94a0638033a99c059a8e5be4fa'
PACKAGE_BYTES = 556662784
REMOTE = '/data/pkg/PS4-Java-GPU-Probe-1.41.pkg'


def require(value, message):
    if not value:
        raise ValueError(message)


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)


def remote_size(ftp, name):
    ftp.voidcmd('TYPE I')
    try:
        return ftp.size(name)
    except error_perm as error:
        require(str(error).startswith('550'), 'Unexpected SIZE error')
        return None


def transfer(ftp, source, out, base, stamp, deadline):
    """One attempt: verify full existing file, or quarantine prefix and upload."""
    before = base.inventory(ftp, out, 'recovery-before', deadline)
    names = base.ftp_names(ftp, '/data/pkg', deadline)
    name = Path(REMOTE).name
    size = remote_size(ftp, name)
    require((name in names) == (size is not None), 'Listing/SIZE disagree')
    require(size is None or type(size) is int and 0 <= size <= PACKAGE_BYTES,
            'Existing remote size outside exact package bounds')
    result = dict(beforeInventory=before, originalRemoteBytes=size,
                  uploadedBytes=0, partialQuarantined=False)
    if size == PACKAGE_BYTES:
        result['action'] = 'verified_existing_complete_upload'
    else:
        if size is not None:
            prefix_path = out / 'partial-prefix-readback.pkg'
            count, digest = 0, hashlib.sha256()
            with source.open('rb') as local, prefix_path.open('xb') as saved:
                def check(data):
                    nonlocal count
                    count += len(data)
                    require(time.monotonic() < deadline and count <= size,
                            'Partial readback exceeds length/deadline')
                    require(local.read(len(data)) == data,
                            'Existing remote file differs from frozen package prefix')
                    saved.write(data)
                    digest.update(data)
                ftp.retrbinary('RETR ' + name, check, blocksize=65536)
            require(count == size, 'Partial readback length mismatch')
            result['prefixReadback'] = {**binding(prefix_path), 'remote': REMOTE}
            require(result['prefixReadback']['sha256'] == digest.hexdigest(), 'Prefix changed')
            quarantine = name + '.partial-' + stamp
            require(quarantine not in names and remote_size(ftp, quarantine) is None,
                    'Quarantine destination already exists')
            require(remote_size(ftp, name) == size, 'Remote partial size changed')
            ftp.rename(name, quarantine)
            result.update(partialQuarantined=True, quarantineRemote='/data/pkg/' + quarantine)
            require(remote_size(ftp, quarantine) == size and remote_size(ftp, name) is None,
                    'Quarantine rename not confirmed')
        require(name not in base.ftp_names(ftp, '/data/pkg', deadline) and
                remote_size(ftp, name) is None, 'Refusing remote overwrite')
        require(binding(source)['sha256'] == PACKAGE_SHA and source.stat().st_size == PACKAGE_BYTES,
                'Frozen upload source changed')
        sent, milestone = 0, 0
        def block(data):
            nonlocal sent, milestone
            sent += len(data)
            require(sent <= PACKAGE_BYTES and time.monotonic() < deadline,
                    'Upload exceeds length/deadline')
            if sent // (64*1024*1024) > milestone:
                milestone = sent // (64*1024*1024)
                print(json.dumps(dict(operation='upload', bytes=sent, total=PACKAGE_BYTES)), flush=True)
        with source.open('rb') as stream:
            ftp.storbinary('STOR ' + name, stream, blocksize=65536, callback=block)
        require(sent == PACKAGE_BYTES, 'Upload length mismatch')
        result.update(action='quarantined_partial_and_uploaded' if size is not None else 'uploaded_to_absent_destination',
                      uploadedBytes=sent)
    print('Verifying full remote package readback', flush=True)
    result['packageReadback'] = base.retrieve(ftp, REMOTE, out/'gpu-package-readback.pkg',
        PACKAGE_BYTES, deadline, exact_bytes=PACKAGE_BYTES, expected_sha=PACKAGE_SHA)
    result['afterUploadInventory'] = base.inventory(ftp, out, 'recovery-after', deadline)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='192.168.1.18')
    parser.add_argument('--port', type=int, default=2121)
    args = parser.parse_args()
    target = ROOT/'artifacts/gpu-window-delivery-1.41.json'
    require(not target.exists(), 'Canonical successful receipt already exists')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = Path('D:/PS4-Java-Builds/gpu-window-delivery-1.41-recovery')/('run-'+stamp)
    out.mkdir(parents=True)
    previous_path, old_index_path = PRIOR/'delivery-report.json', PRIOR/'preservation-index.json'
    require(binding(old_index_path)['sha256'] == INDEX_SHA, 'Completed frozen index changed')
    previous = json.loads(previous_path.read_text())
    index = json.loads(old_index_path.read_text())
    proof_path = PRIOR/'stage-validation.json'
    require(previous['status'] == 'native_java_gpu_upload_or_readback_failed' and
            previous['uploadStarted'] and not previous['transferVerified'] and
            previous['remotePackage'] == REMOTE and previous['appVersion'] == '1.41' and
            previous['buildId'] == '70c52144-8389-4a14-95fa-6f8043fb8c15', 'Wrong failed attempt')
    require(previous['preservationIndex'] == binding(old_index_path) and
            previous['stageValidation'] == json.loads(proof_path.read_text()) and
            previous['stageValidation']['completeSessionSourceClosureReverified'] and
            previous['stageValidation']['receiptSchemaChecks'] == 1087, 'Incomplete original validation')
    for row in (previous['preservedPackage'], previous['packageReport'], previous['stageValidation']['validator']):
        require(binding(row['path']) == row, 'Recovery input changed: '+row['path'])
    source = Path(previous['preservedPackage']['path'])
    require(previous['package']['sha256'] == index['packageSha256'] == PACKAGE_SHA and
            previous['package']['bytes'] == PACKAGE_BYTES and
            previous['preservedPackage']['sha256'] == PACKAGE_SHA and
            previous['preservedPackage']['bytes'] == PACKAGE_BYTES, 'Package identity mismatch')
    require(index['preservedFileCount'] == len(index['files']) and
            len({r['originalPath'] for r in index['files']}) == len(index['files']), 'Malformed frozen index')
    spec = importlib.util.spec_from_file_location('recovery_base', ROOT/'native/gpu/stage.py')
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.RECORD_NAME = re.compile(r'v141-[0-9]{1,20}-(?:trace\.jsonl|summary\.json|fault\.json|driver\.log)')
    base.MAX_RECORD_BYTES = 2*1024*1024
    receipt = copy.deepcopy(previous)
    receipt.pop('error', None)
    receipt.update(createdAtUtc=base.utc(), status='native_java_gpu_recovery_pending', endpoint=f'{args.host}:{args.port}')
    receipt['transferRecovery'] = dict(uploader=binding(__file__), previousFailedReceipt=binding(previous_path),
        originalFrozenIndex=binding(old_index_path), completedValidation=binding(proof_path),
        originalFullSourceValidationReused=True, entireFrozenClosureRehashedDuringRecovery=False,
        remoteDeletionAllowed=False, controllerInputUsed=False,
        scope='Reuse the completed source/schema validation and immutable frozen index; rehash exact frozen PKG and full remote readback. Collector rechecks every frozen input before accepting console evidence.')
    try:
        with FTP(timeout=30) as ftp:
            ftp.connect(args.host, args.port); ftp.login(); ftp.voidcmd('TYPE I')
            result = transfer(ftp, source, out, base, stamp, time.monotonic()+1200)
        receipt.update({k: result[k] for k in ('packageReadback', 'beforeInventory', 'afterUploadInventory', 'uploadedBytes')})
        receipt['transferRecovery'].update(result)
        new_files = [binding(__file__), binding(previous_path), binding(old_index_path), binding(proof_path),
                     result['packageReadback'], result['beforeInventory']['snapshot'], result['afterUploadInventory']['snapshot']]
        if 'prefixReadback' in result:
            new_files.append(result['prefixReadback'])
        for snapshot in (result['beforeInventory'], result['afterUploadInventory']):
            new_files.extend(snapshot['recordSnapshots'])
        known = {r['originalPath']: r for r in index['files']}
        for row in new_files:
            if row['path'] in known:
                old = known[row['path']]
                require(old['bytes'] == row['bytes'] and old['sha256'] == row['sha256'], 'Conflicting preserved binding')
            else:
                frozen = dict(originalPath=row['path'], preservedPath=row['path'], bytes=row['bytes'], sha256=row['sha256'])
                index['files'].append(frozen); known[row['path']] = frozen
        index.update(preservedFileCount=len(index['files']), transferRecoveryParent=binding(old_index_path),
                     recoveryPolicy='Original index and failure receipt remain unchanged; verified transfer evidence appended in a new index.')
        index_path = out/'preservation-index.json'
        index_path.write_text(json.dumps(index, indent=2)+'\n')
        receipt.update(preservationIndex=binding(index_path), transferVerified=True,
                       status='uploaded_native_java_gpu_probe_frozen_and_readback_verified')
        receipt['remoteOverwriteGuard'] = 'Verified matching partial prefix quarantined by guarded rename; final path absent before STOR, or existing full package read back exactly. No atomic exclusive-create guarantee in FTP.'
        require(binding(old_index_path)['sha256'] == INDEX_SHA, 'Original index mutated')
        require(not target.exists(), 'Canonical receipt created concurrently')
        with target.open('x') as stream:
            stream.write(json.dumps(receipt, indent=2)+'\n')
    except Exception as error:
        receipt.update(status='native_java_gpu_transfer_recovery_failed', error=str(error), transferVerified=False)
        (out/'delivery-report.json').write_text(json.dumps(receipt, indent=2)+'\n')
        raise
    (out/'delivery-report.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(dict(status=receipt['status'], report=str(target), recovery=str(out),
                         packageSha256=PACKAGE_SHA, packageBytes=PACKAGE_BYTES)), flush=True)


if __name__ == '__main__':
    main()
