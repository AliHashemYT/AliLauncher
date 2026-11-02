"""Bounded local protocol checks for the actual transfer recovery function."""
from ftplib import error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('recover', HERE/'recover-upload-v1.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
payload = b'known project package fixture'
name = Path(module.REMOTE).name
module.PACKAGE_BYTES = len(payload)
module.PACKAGE_SHA = hashlib.sha256(payload).hexdigest()


class FakeFTP:
    def __init__(self, initial):
        self.files = {} if initial is None else {name: initial}
        self.mutations = []

    def voidcmd(self, cmd):
        assert cmd == 'TYPE I'

    def size(self, path):
        key = Path(path).name
        if key not in self.files:
            raise error_perm('550 absent')
        return len(self.files[key])

    def retrbinary(self, command, callback, blocksize):
        data = self.files[Path(command.removeprefix('RETR ')).name]
        for offset in range(0, len(data), 3):
            callback(data[offset:offset+3])

    def rename(self, old, new):
        assert old == name and new not in self.files
        self.files[new] = self.files.pop(old)
        self.mutations.append('rename')

    def storbinary(self, command, stream, blocksize, callback):
        key = command.removeprefix('STOR ')
        assert key == name and key not in self.files
        data = stream.read()
        self.files[key] = data
        callback(data)
        self.mutations.append('upload')


class Base:
    def inventory(self, ftp, out, label, deadline):
        return dict(files=[], recordSnapshots=[])

    def ftp_names(self, ftp, directory, deadline):
        assert directory == '/data/pkg'
        return list(ftp.files)

    def retrieve(self, ftp, remote, path, maximum, deadline, exact_bytes, expected_sha):
        data = ftp.files[Path(remote).name]
        assert len(data) == exact_bytes == maximum
        assert hashlib.sha256(data).hexdigest() == expected_sha
        path.write_bytes(data)
        return {**module.binding(path), 'remote': remote}


cases = []
with TemporaryDirectory(prefix='ps4-gpu-upload-recovery-', dir='D:/PS4-Java-Builds') as directory:
    root = Path(directory)
    source = root/'fixture.pkg'; source.write_bytes(payload)
    scenarios = [('absent', None, ['upload']), ('partial', payload[:7], ['rename','upload']),
                 ('empty', b'', ['rename','upload']), ('complete', payload, []),
                 ('wrong-prefix', b'wrong', []), ('oversized', payload+b'x', []),
                 ('quarantine-exists', payload[:7], []), ('wrong-full', b'x'*len(payload), [])]
    for label, initial, expected in scenarios:
        out = root/label; out.mkdir()
        ftp = FakeFTP(initial)
        if label == 'quarantine-exists':
            ftp.files[name+'.partial-test'] = b'keep'
        rejected = False
        try:
            result = module.transfer(ftp, source, out, Base(), 'test', time.monotonic()+30)
        except (ValueError, AssertionError):
            rejected = True
        assert rejected == (label in ('wrong-prefix','oversized','quarantine-exists','wrong-full')), label
        assert ftp.mutations == expected, (label, ftp.mutations)
        if not rejected:
            assert ftp.files[name] == payload
            assert result['uploadedBytes'] == (len(payload) if expected else 0)
            if initial is not None and len(initial) < len(payload):
                assert ftp.files[name+'.partial-test'] == initial
        cases.append(dict(case=label, rejected=rejected, mutations=ftp.mutations))
print(json.dumps(dict(status='passed_local_transfer_recovery_protocol_reference', cases=cases,
    actualProductionTransferFunctionUsed=True, realFtpUsed=False, consoleEvidenceAccepted=False)))
