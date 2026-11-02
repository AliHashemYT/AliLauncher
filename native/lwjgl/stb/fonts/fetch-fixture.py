"""Fetch the unmodified, pinned OFL Abel TTF and independently inspect SFNT tables."""
from pathlib import Path
import hashlib, json, struct, urllib.request

HERE = Path(__file__).resolve().parent
PIN = '3b99d83d2625944fc0b8bd328d793fa819b92381'
BASE = 'https://raw.githubusercontent.com/google/fonts/' + PIN + '/ofl/abel/'
FILES = {
    'Abel-Regular.ttf': ('8809dcad25318225052f88333e208c5aad4adcb7b2c934c135735ec19aa410b4', 35220),
    'OFL.txt': ('4f4bc3806a1e55789c6ef75ca5fc628297b05292f74966474dc0d40324abc609', 4418),
}

def inspect(data):
    """Bounded independent table reader; this is not an untrusted-font sanitizer."""
    def unpack(fmt, off):
        size = struct.calcsize('>' + fmt)
        if off < 0 or off + size > len(data): raise ValueError('SFNT read outside fixture')
        return struct.unpack_from('>' + fmt, data, off)
    def u16(off): return unpack('H', off)[0]
    def i16(off): return unpack('h', off)[0]
    def u32(off): return unpack('I', off)[0]
    if data[:4] != b'\0\1\0\0': raise ValueError('Require static TrueType fixture')
    count = u16(4)
    if not 0 < count <= 64 or 12 + 16 * count > len(data): raise ValueError('SFNT directory bounds')
    tables = {}
    for i in range(count):
        tag, checksum, off, size = unpack('4sIII', 12 + 16 * i)
        if off < 12 + 16 * count or off + size > len(data): raise ValueError('SFNT table bounds')
        key = tag.decode('ascii')
        if key in tables: raise ValueError('Duplicate SFNT table')
        tables[key] = {'offset': off, 'bytes': size, 'checksum': checksum}
    def table(tag, minimum):
        row = tables[tag]
        if row['bytes'] < minimum: raise ValueError('Short required table: ' + tag)
        return row['offset']
    head, hhea, maxp = table('head', 54), table('hhea', 36), table('maxp', 6)
    cmap, hmtx, loca, glyf = table('cmap', 4), table('hmtx', 4), table('loca', 2), table('glyf', 10)
    glyphs, metrics = u16(maxp + 4), u16(hhea + 34)
    if not 0 < metrics <= glyphs: raise ValueError('Invalid hmetrics count')
    if tables['hmtx']['bytes'] < 4 * metrics + 2 * (glyphs - metrics): raise ValueError('hmtx bounds')
    long_loca = i16(head + 50)
    if long_loca not in (0, 1): raise ValueError('loca format')
    if tables['loca']['bytes'] < (glyphs + 1) * (4 if long_loca else 2): raise ValueError('loca bounds')
    offsets = [(u32(loca + 4*i) if long_loca else u16(loca + 2*i)*2) for i in range(glyphs+1)]
    if offsets != sorted(offsets) or offsets[-1] > tables['glyf']['bytes']: raise ValueError('glyf bounds')
    sub = None
    for i in range(u16(cmap + 2)):
        platform, encoding, off = unpack('HHI', cmap + 4 + 8*i)
        if platform == 0 or (platform == 3 and encoding in (1, 10)): sub = cmap + off
    if sub is None or u16(sub) != 4: raise ValueError('Expected cmap format 4')
    length, segments = u16(sub + 2), u16(sub + 6)//2
    if sub + length > cmap + tables['cmap']['bytes'] or 16 + 8*segments > length: raise ValueError('cmap bounds')
    ends, starts = sub+14, sub+16+2*segments
    deltas, ranges = sub+16+4*segments, sub+16+6*segments
    def glyph(cp):
        if cp > 65535: return 0
        for i in range(segments):
            if u16(starts+2*i) <= cp <= u16(ends+2*i):
                delta, ro = i16(deltas+2*i), u16(ranges+2*i)
                if ro == 0: value = (cp + delta) & 65535
                else:
                    address = ranges+2*i+ro+2*(cp-u16(starts+2*i))
                    if address+2 > sub+length: raise ValueError('cmap glyph address bounds')
                    value = u16(address)
                    if value: value = (value+delta) & 65535
                if value >= glyphs: raise ValueError('cmap glyph id outside maxp')
                return value
        return 0
    rows = []
    for cp in [*range(32, 127), 233, 937, 0x10ffff]:
        g = glyph(cp)
        if g < metrics: advance, bearing = unpack('Hh', hmtx+4*g)
        else: advance, bearing = u16(hmtx+4*(metrics-1)), i16(hmtx+4*metrics+2*(g-metrics))
        start, end = offsets[g], offsets[g+1]
        box = [0,0,0,0] if start == end else list(unpack('hhhh', glyf+start+2))
        rows.append({'codepoint': cp, 'glyph': g, 'advance': advance, 'bearing': bearing,
                     'box': box, 'empty': start == end})
    return {'tables': tables, 'numGlyphs': glyphs, 'unitsPerEm': u16(head+18),
            'ascent': i16(hhea+4), 'descent': i16(hhea+6), 'lineGap': i16(hhea+8),
            'fontBox': list(unpack('hhhh', head+36)), 'cmapFormat': 4, 'glyphs': rows}

def properties(metadata):
    lines = ['font.sha256='+FILES['Abel-Regular.ttf'][0], 'font.bytes=35220']
    for key in ['numGlyphs','unitsPerEm','ascent','descent','lineGap']:
        lines.append('font.'+key+'='+str(metadata[key]))
    lines.append('font.box='+','.join(map(str,metadata['fontBox'])))
    for row in metadata['glyphs']:
        lines.append('cp.'+str(row['codepoint'])+'='+','.join(map(str,[row['glyph'],row['advance'],row['bearing'],*row['box'],int(row['empty'])])))
    return '\n'.join(lines)+'\n'

def main():
    fixture = HERE / 'fixture'; fixture.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, (digest, size) in FILES.items():
        path = fixture / name
        data = path.read_bytes() if path.exists() else urllib.request.urlopen(BASE+name, timeout=45).read()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest: raise ValueError('Pinned fixture mismatch: '+name)
        if not path.exists(): path.write_bytes(data)
        rows.append({'path': str(path.resolve()), 'file': name, 'sha256': digest, 'bytes': size, 'sourceUrl': BASE+name})
    metadata = inspect((fixture/'Abel-Regular.ttf').read_bytes())
    manifest = {'schema': 1, 'font': 'Abel Regular', 'sourceRepository': 'https://github.com/google/fonts',
                'sourceCommit': PIN, 'license': 'SIL Open Font License 1.1', 'modified': False,
                'reservedFontName': 'Abel', 'licenseIncludedInProbeJar': True, 'files': rows,
                'independentSfntMetadata': metadata,
                'safety': 'Full font parsing and rasterization use exact SHA-256 approved bytes; synthetic native header tests use source-audited bounded read paths.'}
    (fixture/'fixture.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    (fixture/'expected.properties').write_text(properties(metadata), encoding='ascii')
    print(json.dumps({'fontBytes':35220,'sha256':FILES['Abel-Regular.ttf'][0], 'metadata':str(fixture/'fixture.json'),
                      'selectedGlyphs':[r for r in metadata['glyphs'] if r['codepoint'] in (32,65,103,233,937,0x10ffff)]}))

if __name__ == '__main__': main()
