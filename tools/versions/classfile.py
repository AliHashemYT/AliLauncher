"""Minimal class-file reader: constant-pool references and declared members.

Pure Python (no ASM) so the M0 tools run with only the Python standard library.
"""
import struct, zipfile

ACC_NATIVE = 0x0100


class ClassInfo:
    __slots__ = ('name', 'major', 'super', 'interfaces', 'methods', 'fields', 'natives',
                 'class_refs', 'member_refs', 'strings')


def _u2(b, o):
    return (b[o] << 8) | b[o + 1]


def parse(data, members=True):
    """Parse a class file. members=False skips field/method tables (refs only)."""
    if data[:4] != b'\xca\xfe\xba\xbe':
        raise ValueError('not a class file')
    ci = ClassInfo()
    ci.major = _u2(data, 6)
    count = _u2(data, 8)
    cp = [None] * count
    o = 10
    i = 1
    while i < count:
        tag = data[o]
        if tag == 1:
            n = _u2(data, o + 1)
            cp[i] = (1, data[o + 3:o + 3 + n].decode('utf-8', 'replace'))
            o += 3 + n
        elif tag in (3, 4):
            o += 5
        elif tag in (5, 6):
            o += 9
            i += 1
        elif tag in (7, 8, 16, 19, 20):
            cp[i] = (tag, _u2(data, o + 1))
            o += 3
        elif tag in (9, 10, 11, 12, 17, 18):
            cp[i] = (tag, _u2(data, o + 1), _u2(data, o + 3))
            o += 5
        elif tag == 15:
            o += 4
        else:
            raise ValueError(f'bad cp tag {tag}')
        i += 1

    def utf(k):
        return cp[k][1]

    def cls(k):
        return utf(cp[k][1])

    ci.class_refs = set()
    ci.member_refs = set()
    ci.strings = set()
    for e in cp:
        if not e:
            continue
        t = e[0]
        if t == 7:
            ci.class_refs.add(utf(e[1]))
        elif t == 8:
            ci.strings.add(utf(e[1]))
        elif t in (9, 10, 11):
            nat = cp[e[2]]
            kind = 'F' if t == 9 else 'M'
            ci.member_refs.add((cls(e[1]), kind, utf(nat[1]), utf(nat[2])))
    ci.name = cls(_u2(data, o + 2))
    sup = _u2(data, o + 4)
    ci.super = cls(sup) if sup else None
    n = _u2(data, o + 6)
    o += 8
    ci.interfaces = [cls(_u2(data, o + 2 * j)) for j in range(n)]
    o += 2 * n
    ci.methods, ci.fields, ci.natives = set(), set(), set()
    if not members:
        return ci
    for table in (ci.fields, ci.methods):
        n = _u2(data, o)
        o += 2
        for _ in range(n):
            acc, name, desc, na = struct.unpack_from('>HHHH', data, o)
            o += 8
            for _ in range(na):
                o += 6 + struct.unpack_from('>I', data, o + 2)[0]
            table.add((utf(name), utf(desc)))
            if table is ci.methods and acc & ACC_NATIVE:
                ci.natives.add((utf(name), utf(desc)))
    return ci


def iter_classes(jar_path, prefix='', members=True):
    """Yield (entry_name, bytes, ClassInfo) for classes in a jar, skipping
    META-INF/versions overlays and module-info."""
    with zipfile.ZipFile(jar_path) as z:
        for e in z.infolist():
            n = e.filename
            if not n.endswith('.class') or n.startswith('META-INF/') or n.endswith('module-info.class'):
                continue
            if prefix and not n.startswith(prefix):
                continue
            data = z.read(e)
            try:
                yield n, data, parse(data, members)
            except Exception:
                continue


class ClassIndex:
    """Declared members of a set of library classes, with inheritance lookup."""

    def __init__(self, jars, prefix='org/lwjgl/'):
        self.classes = {}
        self.sources = [str(j) for j in jars]
        for j in jars:
            for _, _, ci in iter_classes(j, prefix):
                self.classes.setdefault(ci.name, ci)

    def has_class(self, name):
        return name in self.classes

    def resolve(self, owner, kind, name, desc):
        """True if the member is declared by owner or a supertype in the index.
        Supertypes outside the index (java/...) are assumed to provide it."""
        seen, stack = set(), [owner]
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            ci = self.classes.get(c)
            if ci is None:
                if c != owner and not c.startswith('org/lwjgl/'):
                    return True
                continue
            table = ci.fields if kind == 'F' else ci.methods
            if (name, desc) in table:
                return True
            if kind == 'M' and name in ('clone',) and desc.startswith('()'):
                return True
            if ci.super:
                stack.append(ci.super)
            stack.extend(ci.interfaces)
        return False

    def natives(self):
        return {(c, n, d) for c, ci in self.classes.items() for n, d in ci.natives}
