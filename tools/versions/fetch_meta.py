"""Download Mojang's version manifest, version JSONs, and optionally client jars and
LWJGL library jars into the local cache, checking every file against its sha1.

  python tools/versions/fetch_meta.py                 # manifest + all release JSONs
  python tools/versions/fetch_meta.py --clients all   # + every release client jar
  python tools/versions/fetch_meta.py --clients 1.20.1,26.4 --libraries

Mojang files stay in the cache (see common.CACHE) and never go into Git.
"""
import argparse, sys
from concurrent.futures import ThreadPoolExecutor
from common import CACHE, MANIFEST_URL, fetch, load_json, manifest, version_json, client_jar, library_path, releases


def library_allowed(lib, os_name='linux'):
    rules = lib.get('rules')
    if not rules:
        return True
    ok = False
    for r in rules:
        if 'os' in r and r['os'].get('name') not in (None, os_name):
            continue
        ok = r['action'] == 'allow'
    return ok


def java_libraries(vjson):
    """Class-bearing libraries for the version (natives-only entries skipped)."""
    out = []
    for lib in vjson.get('libraries', []):
        if ':natives-' in lib['name'] or not library_allowed(lib):
            continue
        art = lib.get('downloads', {}).get('artifact')
        if art and art.get('url'):
            out.append({'name': lib['name'], 'path': art['path'], 'url': art['url'],
                        'sha1': art.get('sha1'), 'size': art.get('size')})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clients', default='', help="'all' or comma list of release ids")
    ap.add_argument('--libraries', action='store_true', help='also fetch LWJGL library jars')
    ap.add_argument('--all-libraries', default='', help='comma list of versions whose every class library is fetched')
    ap.add_argument('--jobs', type=int, default=8)
    a = ap.parse_args()

    fetch(MANIFEST_URL, CACHE / 'version_manifest_v2.json')
    man = manifest()
    by_id = {v['id']: v for v in man['versions']}
    rel = releases()
    print(f"manifest: latest release {man['latest']['release']}, {len(rel)} releases")

    def get_json(vid):
        v = by_id[vid]
        return fetch(v['url'], CACHE / 'versions' / vid / f'{vid}.json', sha1=v['sha1'])

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(get_json, rel))
    print(f'version JSONs ok: {len(rel)}')

    want = rel if a.clients == 'all' else [x for x in a.clients.split(',') if x]
    unknown = [x for x in want if x not in by_id]
    if unknown:
        sys.exit('unknown versions: ' + ', '.join(unknown))
    for vid in want:
        if vid not in rel:
            get_json(vid)

    jobs = []
    for vid in want:
        c = version_json(vid).get('downloads', {}).get('client')
        if c:
            jobs.append((c['url'], client_jar(vid), c['sha1'], c.get('size')))
        if a.libraries:
            for lib in java_libraries(version_json(vid)):
                if lib['name'].startswith('org.lwjgl'):
                    jobs.append((lib['url'], library_path(lib['path']), lib['sha1'], lib['size']))
    for vid in [x for x in a.all_libraries.split(',') if x]:
        for lib in java_libraries(version_json(vid)):
            jobs.append((lib['url'], library_path(lib['path']), lib['sha1'], lib['size']))
    jobs = list({str(j[1]): j for j in jobs}.values())
    failed = []

    def run(job):
        try:
            fetch(*job)
        except Exception as e:
            failed.append(f'{job[0]}: {e}')

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(run, jobs))
    print(f'jars ok: {len(jobs) - len(failed)}/{len(jobs)}')
    for f in failed:
        print('FAILED', f)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
