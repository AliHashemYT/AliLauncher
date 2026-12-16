"""AliLauncher by AliHashemYT. 2.71: downloads what the generic Java 17 PC runs need, outside the repository.

  python fetch_inputs.py game 1.20.4 1.20.2 ...   client, libraries, asset index and assets (Mojang, SHA-1 checked)
  python fetch_inputs.py fabric 1.20.4 ...        intermediary (Fabric maven, SHA-1 file checked)

Everything goes to G:/OrbisCraft-Builds/version-cache. Assets that are already in another Minecraft installation on
this PC (ALI_ASSET_SOURCE) are copied after the same SHA-1 check instead of being downloaded again."""
import hashlib
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/versions'))
from common import CACHE, client_jar, library_path, load_json, manifest, sha1_file, version_json  # noqa: E402
from fetch_meta import java_libraries  # noqa: E402

HOSTS = ('piston-meta.mojang.com', 'piston-data.mojang.com', 'launchermeta.mojang.com', 'launcher.mojang.com',
         'libraries.minecraft.net', 'resources.download.minecraft.net', 'maven.fabricmc.net', 'cdn.modrinth.com')
LOCAL = Path(os.environ.get('ALI_ASSET_SOURCE', 'D:/Modded Minecraft/Install/assets'))
ASSETS = CACHE / 'assets'


def get(url, dest, sha1=None, size=None, sha512=None):
    """One checked file. An existing good file is kept."""
    if url.split('/')[2] not in HOSTS:
        raise ValueError('refusing host ' + url)
    dest = Path(dest)
    if dest.exists() and (sha1 is None or sha1_file(dest) == sha1) and (size is None or dest.stat().st_size == size) \
            and (sha512 is None or hashlib.sha512(dest.read_bytes()).hexdigest() == sha512):
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + '.part%d' % threading.get_ident())
    last = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'generic-host-test/1'}), timeout=60) as r:
                data = r.read()
            if size is not None and len(data) != size or sha1 and hashlib.sha1(data).hexdigest() != sha1 \
                    or sha512 and hashlib.sha512(data).hexdigest() != sha512:
                raise IOError('checksum mismatch')
            part.write_bytes(data)
            os.replace(part, dest)
            return True
        except Exception as e:  # retry what is temporary
            last = e
            time.sleep(1 + attempt)
    raise IOError(f'{url}: {last}')


def text(url):
    if url.split('/')[2] not in HOSTS:
        raise ValueError('refusing host ' + url)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'generic-host-test/1'}), timeout=60) as r:
        return r.read().decode()


def asset(sha1, size):
    dest = ASSETS / 'objects' / sha1[:2] / sha1
    if dest.exists() and dest.stat().st_size == size:
        return False
    local = LOCAL / 'objects' / sha1[:2] / sha1
    if local.exists() and local.stat().st_size == size:
        data = local.read_bytes()
        if hashlib.sha1(data).hexdigest() == sha1:
            dest.parent.mkdir(parents=True, exist_ok=True)
            part = dest.with_name(sha1 + '.part%d' % threading.get_ident())
            part.write_bytes(data)
            os.replace(part, dest)
            return True
    return get(f'https://resources.download.minecraft.net/{sha1[:2]}/{sha1}', dest, sha1, size)


def game(v, pool):
    by = {x['id']: x for x in manifest()['versions']}[v]
    get(by['url'], CACHE / 'versions' / v / f'{v}.json', by['sha1'])
    j = version_json(v)
    c = j['downloads']['client']
    jobs = [(c['url'], client_jar(v), c['sha1'], c['size'])]
    jobs += [(l['url'], library_path(l['path']), l['sha1'], l['size']) for l in java_libraries(j)]
    a = j['assetIndex']
    index = ASSETS / 'indexes' / (a['id'] + '.json')
    jobs.append((a['url'], index, a['sha1'], a['size']))
    new = sum(pool.map(lambda x: get(*x), jobs))
    objects = {(o['hash'], o['size']) for o in load_json(index)['objects'].values()}
    fresh = sum(pool.map(lambda o: asset(*o), sorted(objects)))
    print(f'{v}: {len(jobs)} files ({new} new), index {a["id"]} with {len(objects)} assets ({fresh} new)', flush=True)


def intermediary(v, _pool=None):
    url = f'https://maven.fabricmc.net/net/fabricmc/intermediary/{v}/intermediary-{v}.jar'
    dest = CACHE / 'libraries/net/fabricmc/intermediary' / v / f'intermediary-{v}.jar'
    get(url, dest, text(url + '.sha1').strip())
    print(f'intermediary {v} ok', flush=True)


if __name__ == '__main__':
    with ThreadPoolExecutor(24) as p:
        for x in sys.argv[2:]:
            {'game': game, 'fabric': intermediary}[sys.argv[1]](x, p)
