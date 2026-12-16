"""AliLauncher, created and maintained by AliHashemYT. 2.70: the admission rules of CONTRACT-FORMAT.md on the PC.

Reference for the launcher's Java version (services/) and gate of the contract build. Standard library only.
usage: python admission_reference.py <contract folder> <version json> [client.jar]"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools/versions'))
from classfile import parse
ORBIS = {'lwjgl', 'lwjgl-openal', 'lwjgl-opengl', 'lwjgl-vma', 'lwjgl-vulkan'}
CONTENT = '/data/ps4java/port25/content/'

class No(Exception):
    """A verdict with rule and reason."""
    def __init__(self, rule, reason): super().__init__(f'{rule}: {reason}'); self.rule, self.reason = rule, reason

def load(folder):
    folder = Path(folder)
    c = json.loads((folder / 'contract.json').read_text(encoding='ascii'))
    assert (folder / 'contract.ini').read_bytes() == (c['contractId'] + '\n').encode()
    return c, set((folder / 'provided-classes.txt').read_text(encoding='ascii').splitlines())

def linux(lib):
    if 'rules' not in lib: return True
    ok = False
    for r in lib['rules']:
        if 'features' in r or r.get('os', {}).get('name', 'linux') != 'linux': continue
        ok = r['action'] == 'allow'
    return ok

def stage_a(c, asked, j):
    if j.get('id') != asked or not re.fullmatch(r'[0-9][A-Za-z0-9._-]{0,31}', asked) or '..' in asked or j.get('type') not in c['versionTypes']:
        raise No('A1', 'Its version file is not one this launcher knows.')
    if j.get('mainClass') != c['mainClass']: raise No('A2', 'It starts in a new way. AliLauncher needs an update.')
    java = j.get('javaVersion', {}).get('majorVersion', 8)
    if java != c['javaMajor']: raise No('A3', f'It needs Java {java}. This AliLauncher has Java {c["javaMajor"]}.')
    have = {}
    for l in j['libraries']:
        p = l['name'].split(':')
        if p[0] == 'org.lwjgl' and len(p) == 3: have[p[1]] = l.get('downloads', {}).get('artifact', {}).get('sha1')
    if not any(have == {m: r['sha1'] for m, r in s['modules'].items()} for s in c['lwjglSets']):
        raise No('A4', 'It uses a newer graphics and window library. AliLauncher needs an update.')
    if {a for a in j['arguments']['game'] if isinstance(a, str)} != set(c['gameArguments']): raise No('A5', 'It has new start options. AliLauncher needs an update.')
    for l in j['libraries']:
        if (l['name'].count(':') >= 3 or 'natives' in l or 'classifiers' in l.get('downloads', {})) and ':'.join(l['name'].split(':')[:2]) not in c['nativeLibraries']:
            raise No('A6', 'It needs a new system library: ' + l['name'].split(':')[1] + '.')
    files, path, limits = [(j['downloads']['client'], CONTENT + f'versions/{asked}/client.jar')], len(CONTENT + f'versions/{asked}/client.jar') + 1, c['limits']
    for l in j['libraries']:
        a = l.get('downloads', {}).get('artifact')
        if l['name'].count(':') != 2 or not a or not linux(l): continue
        if l['name'].startswith('org.lwjgl:') and l['name'].split(':')[1] in ORBIS: path += 60; continue
        files.append((a, CONTENT + 'libraries/' + a['path'])); path += len(files[-1][1]) + 1
    bad = not re.fullmatch(c['assetIndexPattern'], j.get('assetIndex', {}).get('id', '')) or len(files) + 1 > limits['inputs'] or path > limits['classpathBytes']
    for a, p in files:
        bad |= not (re.fullmatch('[0-9a-f]{40}', a.get('sha1', '')) and a.get('url', '').startswith('https://') and 1 <= a.get('size', 0) <= limits['inputBytes'])
        bad |= len(p) > limits['pathChars'] or not re.fullmatch(r'(/[A-Za-z0-9._+-]+)+', p) or any(s in ('.', '..') for s in p.split('/'))
    if bad: raise No('A7', 'Its file list is too big or damaged.')

def names(ci):
    for n in ci.class_refs:
        n = n.lstrip('[') if n.startswith('[') else n
        if n.startswith('L') and n.endswith(';'): n = n[1:-1]
        yield n

def fits(shape, classes):
    data = classes.get(shape['class'])
    if data is None: return not shape['required']
    ci = parse(data)
    if 'ifMethodNamed' in shape and shape['ifMethodNamed'] not in {m[0] for m in ci.methods}: return True
    refs = {(r[0], r[2], r[3]) for r in ci.member_refs if r[1] == 'M'}
    return all(tuple(m) in ci.methods for m in shape['methods']) and all(tuple(r) in refs for r in shape['memberRefs']) and not any(tuple(r) in refs for r in shape['absentMemberRefs'])

def stage_b(c, provided, version, jar):
    """Returns the notes (misfits that do not stop the game)."""
    with zipfile.ZipFile(jar) as z:
        v = json.loads(z.read('version.json'))
        if v.get('id') != version or v.get('java_version') != c['javaMajor']: raise No('B1', 'Its game file does not match its version.')
        classes = {n[:-6]: z.read(n) for n in z.namelist() if n.endswith('.class')}
    prefixes, unknown = tuple(c['checkedPrefixes']), set()
    for data in classes.values(): unknown |= {n for n in names(parse(data, members=False)) if n.startswith(prefixes) and n not in provided and n not in classes}
    if unknown: raise No('B2', 'It uses a system part this AliLauncher does not have.' + str(sorted(unknown)[:5]))
    notes = []
    for s in c['patchShapes']:
        if fits(s, classes): continue
        if s['onMisfit'] == 'no': raise No('B3', s['reason'])
        notes.append(s['class'])
    return notes

if __name__ == '__main__':
    c, provided = load(sys.argv[1]); j = json.loads(Path(sys.argv[2]).read_text(encoding='utf8'))
    try:
        stage_a(c, j['id'], j); print('A ok')
        if len(sys.argv) > 3: print('B ok', stage_b(c, provided, j['id'], sys.argv[3]))
    except No as no: print('no', no); sys.exit(1)
