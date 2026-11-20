"""Create installer inventories from the two pinned Orbis archives for AliLauncher."""
import hashlib
import json
import tarfile
from pathlib import Path


def write_index(archive, artifact, destination):
    with archive.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != artifact['sha256'] or archive.stat().st_size != artifact['bytes']:
        raise ValueError('Runtime archive differs from its lock')
    files = []
    with tarfile.open(archive, 'r|xz') as tar:
        for item in tar:
            if item.isdir():
                continue
            if not item.isfile() or not item.name.startswith(artifact['root'] + '/'):
                raise ValueError('Unexpected runtime archive entry')
            files.append(dict(path=item.name, bytes=item.size,
                              sha256=hashlib.file_digest(tar.extractfile(item), 'sha256').hexdigest()))
    destination.write_text(json.dumps(dict(archiveSha256=digest, files=files), separators=(',', ':')), encoding='utf8')
