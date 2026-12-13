"""Shared helpers for the version-era tools (M0).

Everything downloaded from Mojang goes to a local cache outside the repository
(default G:/OrbisCraft-Builds/version-cache, or ALI_VERSION_CACHE). Nothing in
the cache is ever committed.
"""
import hashlib, json, os, time, urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get('ALI_VERSION_CACHE', 'G:/OrbisCraft-Builds/version-cache'))
MANIFEST_URL = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
USER_AGENT = 'version-era-scan/1'
ALLOWED_HOSTS = ('piston-meta.mojang.com', 'piston-data.mojang.com', 'launchermeta.mojang.com',
                 'launcher.mojang.com', 'libraries.minecraft.net')


def sha1_file(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def fetch(url, dest, sha1=None, size=None, tries=4):
    """Download url to dest, verifying sha1/size. Reuses a verified existing file."""
    host = url.split('/')[2]
    if host not in ALLOWED_HOSTS:
        raise ValueError('refusing non-Mojang host: ' + host)
    dest = Path(dest)
    if dest.exists() and (sha1 is None or sha1_file(dest) == sha1):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + '.part')
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, 'wb') as f:
                for block in iter(lambda: r.read(1 << 20), b''):
                    f.write(block)
            if size is not None and tmp.stat().st_size != size:
                raise IOError(f'size mismatch {tmp.stat().st_size} != {size}')
            if sha1 is not None and sha1_file(tmp) != sha1:
                raise IOError('sha1 mismatch')
            os.replace(tmp, dest)
            return dest
        except Exception as e:  # retry transient failures
            last = e
            time.sleep(2 * (attempt + 1))
    raise IOError(f'{url}: {last}')


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def manifest():
    return load_json(CACHE / 'version_manifest_v2.json')


def version_json(vid):
    return load_json(CACHE / 'versions' / vid / f'{vid}.json')


def client_jar(vid):
    return CACHE / 'versions' / vid / f'{vid}.jar'


def library_path(artifact_path):
    return CACHE / 'libraries' / artifact_path


def releases():
    """Release ids, oldest first."""
    return [v['id'] for v in reversed(manifest()['versions']) if v['type'] == 'release']
