"""AliLauncher - created and maintained by AliHashemYT. 2.69 PC test: an asset folder for 26.4 (or another version with the same or a known index) made only from
objects that are already on this PC (nothing is downloaded). An object that is missing is replaced by the
same file of an older asset index; sounds that are missing are left out of the index. Test input only."""
import hashlib, json, shutil, sys
from pathlib import Path

CACHE = Path('G:/OrbisCraft-Builds/version-cache')
LOCAL = Path('D:/Modded Minecraft/Install/assets')

def build(out, version='26.4'):
    out = Path(out)
    index_id = json.loads((CACHE / f'versions/{version}/{version}.json').read_text())['assetIndex']['id']
    objects = json.loads((CACHE / f'assets/indexes/{index_id}.json').read_text())['objects']
    older = [json.loads(p.read_text())['objects'] for p in sorted((LOCAL / 'indexes').glob('[0-9]*.json'), key=lambda p: -int(p.stem) if p.stem.isdigit() else 0)]
    path = lambda h: LOCAL / 'objects' / h[:2] / h
    result, exact, old, gone = {}, 0, [], []
    for key, entry in objects.items():
        if key.startswith('minecraft/sounds/') or (key.startswith('minecraft/lang/')): continue
        pick = entry if path(entry['hash']).is_file() else next((o[key] for o in older if key in o and path(o[key]['hash']).is_file()), None)
        if pick is None: gone.append(key); continue
        if pick is entry: exact += 1
        else: old.append(key)
        target = out / 'objects' / pick['hash'][:2] / pick['hash']
        if not target.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            assert hashlib.sha1(path(pick['hash']).read_bytes()).hexdigest() == pick['hash']
            shutil.copyfile(path(pick['hash']), target)
        result[key] = pick
    (out / 'indexes').mkdir(parents=True, exist_ok=True)
    (out / f'indexes/{index_id}.json').write_text(json.dumps({'objects': result}))
    print(f'assets: {exact} exact, older copy {old}, absent {gone}')
    return out, index_id

if __name__ == '__main__': build(sys.argv[1])
