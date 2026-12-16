"""AliLauncher, created and maintained by AliHashemYT. 2.70: a fresh copy of Mojang's official version list.

The launcher shows this copy when the PS4 is offline, and puts it in place of an older saved one (platform.cpp,
seedCatalog). Package the file as /app0/launcher/catalog/mojang-manifest-v2.json. Run it again for every release."""
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, bind, output, report

URL = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
MUST_HAVE = ('26.4', '26.3', '1.20.1', '1.8.9')
LIMIT = 8 * 1024 * 1024     # what the launcher reads


def check(data):
    assert 0 < len(data) < LIMIT, len(data)
    assert all(32 <= c < 127 or c in (9, 10, 13) for c in data), 'the launcher copies it as plain text'
    manifest = json.loads(data)
    rows = manifest['versions']
    ids = [r['id'] for r in rows]
    assert len(set(ids)) == len(ids) >= 934, len(ids)
    missing = [v for v in MUST_HAVE if v not in ids]
    assert not missing, missing
    assert {'release', 'snapshot', 'old_beta', 'old_alpha'} >= {r['type'] for r in rows}
    # The launcher compares these texts, so they must all be written the same way.
    assert all(len(r['releaseTime']) == 25 and r['releaseTime'].endswith('+00:00') and r['releaseTime'][10] == 'T' for r in rows)
    assert all(len(r['sha1']) == 40 and r['url'].startswith('https://piston-meta.mojang.com/') for r in rows)
    return manifest


def main():
    request = urllib.request.Request(URL, headers={'User-Agent': 'AliLauncher-build'})
    with urllib.request.urlopen(request, timeout=60) as reply:
        assert reply.status == 200 and reply.geturl() == URL
        data = reply.read(LIMIT + 1)
    manifest = check(data)
    out = output('alilauncher-manifest270')
    path = out / 'mojang-manifest-v2.json'
    path.write_bytes(data)
    report('manifest270.json', dict(schema=1, source=URL, outputDirectory=str(out), manifest=bind(path), packagePath='launcher/catalog/mojang-manifest-v2.json',
                                    versions=len(manifest['versions']), latest=manifest['latest'], newest=max(r['releaseTime'] for r in manifest['versions']),
                                    builder=bind(__file__)))


if __name__ == '__main__':
    main()
