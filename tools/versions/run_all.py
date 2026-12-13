"""Build docs/evidence/version-eras-v263.json for every Minecraft release.

  python tools/versions/fetch_meta.py --clients all --libraries
  python tools/versions/run_all.py [--uroot <extracted package uroot>] [--only 1.20.1,26.4]

The uroot is an extracted AliLauncher package (pkg_extract output); its runtime/
and game263/ jars and Java images are the baselines. Defaults to the newest
G:/OrbisCraft-Builds/alilauncher-mega262-package run.
"""
import argparse, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from common import CACHE, REPO, client_jar, library_path, manifest, releases, version_json
import era_receipt, client_scan

JDK17_JIMAGE = REPO / '.deps' / 'jdk-17.0.16+8' / 'bin' / 'jimage.exe'
JDK25_JIMAGE = REPO / '.deps' / 'jdk25-host' / 'jdk-25.0.1+8' / 'bin' / 'jimage.exe'
_base = None


def _init(uroot, j17, j25, f17, f25):
    global _base
    _base = client_scan.Baselines(uroot, j17, j25, f17, f25)


def _scan(receipt):
    try:
        return receipt['id'], client_scan.scan(receipt, _base)
    except Exception as e:
        return receipt['id'], {'error': f'{type(e).__name__}: {e}'}


def default_uroot():
    runs = sorted(Path('G:/OrbisCraft-Builds/alilauncher-mega262-package').glob('run-*/extracted/uroot'))
    if not runs:
        sys.exit('no extracted package found; pass --uroot')
    return runs[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--uroot', type=Path)
    ap.add_argument('--only', default='')
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--out', type=Path, default=REPO / 'docs' / 'evidence' / 'version-eras-v263.json')
    a = ap.parse_args()
    uroot = a.uroot or default_uroot()

    ids = [x for x in a.only.split(',') if x] or releases()
    receipts = [era_receipt.receipt(version_json(v)) for v in ids]
    j17 = client_scan.jimage_classes(JDK17_JIMAGE, uroot / 'runtime' / 'lib' / 'modules', CACHE / 'jimage-java17.txt')
    j25 = client_scan.jimage_classes(JDK25_JIMAGE, uroot / 'jre25' / 'lib' / 'modules', CACHE / 'jimage-java25.txt')
    f17 = client_scan.jimage_classes(JDK17_JIMAGE, JDK17_JIMAGE.parents[1] / 'lib' / 'modules', CACHE / 'jimage-full-java17.txt')
    f25 = client_scan.jimage_classes(JDK25_JIMAGE, JDK25_JIMAGE.parents[1] / 'lib' / 'modules', CACHE / 'jimage-full-java25.txt')
    print(f'baselines: {uroot}; java17 classes {len(j17)}, java25 classes {len(j25)}')

    todo = [r for r in receipts if client_jar(r['id']).exists()]
    scans = {}
    with ProcessPoolExecutor(a.jobs, initializer=_init, initargs=(uroot, j17, j25, f17, f25)) as ex:
        for vid, res in ex.map(_scan, todo):
            scans[vid] = res
            print('scanned', vid, flush=True)

    by_id = {r['id']: r for r in receipts}
    base263 = by_id.get('26.3') or era_receipt.receipt(version_json('26.3'))
    base1201 = by_id.get('1.20.1') or era_receipt.receipt(version_json('1.20.1'))
    mods263 = dict(base263['_lwjgl'])
    mods1201 = dict(base1201['_lwjgl'])
    rows = []
    for r in receipts:
        mods = r.pop('_lwjgl')
        r['lwjglSameAs263'] = sorted(m for m, v in mods.items() if mods263.get(m, {}).get('sha1') == v['sha1'])
        r['lwjglSameAs1201'] = sorted(m for m, v in mods.items() if mods1201.get(m, {}).get('sha1') == v['sha1'])
        r['lwjglSha1'] = {m: v['sha1'] for m, v in sorted(mods.items())}
        if r['hasSdl'] and r['id'] != '26.3':
            delta = {}
            for m, v in mods.items():
                if m in client_scan.ORBIS343_MODULES or m not in mods263 or mods263[m]['sha1'] == v['sha1']:
                    continue
                new, old = library_path(v['path']), library_path(mods263[m]['path'])
                if new.exists() and old.exists():
                    delta[m] = client_scan.native_delta(new, old)
            missing = sorted(m for m in mods if m not in client_scan.ORBIS343_MODULES and m not in mods263)
            r['mojangModulesVs263'] = {'changed': delta, 'modulesNotIn263': missing}
        r['scan'] = scans.get(r['id'], 'client jar not downloaded')
        rows.append(r)

    # JDK gaps beyond what a working baseline already tolerates are the real warnings.
    def gapset(vid, major):
        sc = scans.get(vid, {})
        return set(sc.get(f'jdk{major}MissingClasses', {}).get('classes', [])) if isinstance(sc, dict) else set()
    tolerated = {17: gapset('1.20.1', 17) | gapset('1.8.9', 17), 25: gapset('26.3', 25)}
    for r in rows:
        sc = r['scan']
        if isinstance(sc, dict) and 'error' not in sc:
            major = 25 if r['javaMajor'] >= 21 else 17
            new = sorted(set(sc[f'jdk{major}MissingClasses']['classes']) - tolerated[major])
            sc['jdkGapsBeyondWorkingBaseline'] = {'runtime': major, 'count': len(new), 'classes': new}

    doc = {
        'schema': 'alilauncher-version-eras-v1',
        'note': 'Measured from Mojang metadata and client jars on the PC. Nothing here is verified on a PS4.',
        'latestRelease': manifest()['latest']['release'],
        'baselinePackage': json.loads((uroot / 'alilauncher-build.json').read_text(encoding='utf-8')).get('buildId'),
        'releases': rows,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(doc, indent=1, sort_keys=False) + '\n', encoding='utf-8')
    print('wrote', a.out)


if __name__ == '__main__':
    main()
