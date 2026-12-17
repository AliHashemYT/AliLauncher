"""AliLauncher by AliHashemYT. Which Java classes do popular mods use that the PS4's Java does not have?
Downloads the most downloaded mods of one Minecraft version (Modrinth, hash checked) into a work folder outside the repository and
compares the class names in their constant pools with an extracted PS4 Java image.
usage: python scan_mods.py <minecraft> <loader> <count> <extracted image or folder of classes> <work folder> [Java API list]"""
import collections, concurrent.futures as cf, hashlib, io, json, re, struct, sys, urllib.parse, urllib.request, zipfile
from pathlib import Path
mc, loader, count, image, work = sys.argv[1], sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]) / f'mods-{sys.argv[1]}-{sys.argv[2]}'
work.mkdir(parents=True, exist_ok=True)
JAVA = re.compile(r'^(java|javax|sun|com/sun|jdk|org/w3c|org/xml/sax|org/ietf|netscape)/')


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'AliLauncher'}), timeout=60) as r: return r.read()


def mods():
    rows = []
    while len(rows) < count:
        q = urllib.parse.urlencode({'limit': 100, 'offset': len(rows), 'index': 'downloads', 'facets': json.dumps([['project_type:mod'], [f'versions:{mc}'], [f'categories:{loader}']])})
        hits = json.loads(get('https://api.modrinth.com/v2/search?' + q))['hits']
        if not hits: break
        rows += hits
    return rows[:count]


def fetch(m):
    try:
        q = urllib.parse.urlencode({'game_versions': json.dumps([mc]), 'loaders': json.dumps([loader])})
        v = json.loads(get(f"https://api.modrinth.com/v2/project/{m['project_id']}/version?{q}"))
        if not v: return None
        f = next((f for f in v[0]['files'] if f['primary']), v[0]['files'][0]); p = work / (m['slug'] + '.jar')
        if not p.is_file() or hashlib.sha512(p.read_bytes()).hexdigest() != f['hashes']['sha512']:
            data = get(f['url']); assert hashlib.sha512(data).hexdigest() == f['hashes']['sha512']; p.write_bytes(data)
        return m['slug'], p
    except Exception as e: print('skipped', m['slug'], type(e).__name__); return None


def classes(b):
    """Class names of one class file's constant pool, array types and descriptors included."""
    n, i, k = struct.unpack_from('>H', b, 8)[0], 10, 1; utf, refs, desc = {}, [], []
    while k < n:
        t = b[i]
        if t == 1: l = struct.unpack_from('>H', b, i + 1)[0]; utf[k] = b[i + 3:i + 3 + l].decode('utf8', 'replace'); i += 3 + l
        elif t in (3, 4, 9, 10, 11, 17, 18): i += 5
        elif t == 12: desc.append(struct.unpack_from('>H', b, i + 3)[0]); i += 5
        elif t in (5, 6): i += 9; k += 1
        elif t == 7: refs.append(struct.unpack_from('>H', b, i + 1)[0]); i += 3
        elif t in (8, 16, 19, 20): i += 3
        elif t == 15: i += 4
        else: raise ValueError(t)
        k += 1
    out = set()
    for r in refs: out.update(re.findall(r'L([^;]+);', utf[r]) if utf[r].startswith('[') else [utf[r]])
    for r in desc: out.update(re.findall(r'L([^;<]+)', utf[r]))
    return out


def scan(name, data, found):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for i in z.infolist():
            if i.filename.endswith('.class') and not i.filename.startswith('META-INF/versions'):
                try:
                    for c in classes(z.read(i)):
                        if JAVA.match(c): found[c][name].add(i.filename)
                except Exception: pass
            elif i.filename.endswith('.jar'):
                try: scan(name, z.read(i), found)
                except zipfile.BadZipFile: pass


have = {p.relative_to(image).as_posix()[:-6] for p in image.rglob('*.class')}; have |= {n.split('/', 1)[1] for n in have if '/' in n}
with cf.ThreadPoolExecutor(6) as pool: got = [r for r in pool.map(fetch, mods()) if r]
found = collections.defaultdict(lambda: collections.defaultdict(set)); own = set()
for slug, p in got:
    data = p.read_bytes(); scan(slug, data, found)
    for n in zipfile.ZipFile(io.BytesIO(data)).namelist(): own.add(n[:-6])
missing = {c: u for c, u in found.items() if c not in have and c not in own}
groups = collections.defaultdict(lambda: [set(), set()])
for c, u in missing.items(): g = groups[c.rsplit('/', 1)[0]]; g[0].add(c.rsplit('/', 1)[1]); g[1].update(u)
print('mods', len(got), 'Java classes used', len(found), 'missing', len(missing))
for k, (c, u) in sorted(groups.items(), key=lambda x: -len(x[1][1])): print(len(u), k, sorted(c)[:14], '|', sorted(u)[:8])
(work / 'missing.json').write_text(json.dumps({c: {m: sorted(f)[:3] for m, f in u.items()} for c, u in sorted(missing.items())}, indent=1), encoding='utf8')
