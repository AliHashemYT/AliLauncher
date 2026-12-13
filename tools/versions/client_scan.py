"""Scan one client jar against what the PS4 runtimes actually ship.

For each release this records:
  - class-file majors;
  - LWJGL members the client references that the shipped Orbis LWJGL sets do not
    declare (with Mojang's own jars for the same version as a self-check that
    must come out empty);
  - JDK classes the client references that the PS4 Java 17 / Java 25 images lack;
  - java.awt / javax.imageio / javax.swing / javax.sound references;
  - classes named like a pinned patch target, with their sha256 vs the pin;
  - string hints for the graphics backend.
"""
import re, subprocess, zipfile
from collections import Counter
from pathlib import Path
from classfile import ClassIndex, iter_classes
from common import REPO, client_jar, library_path, sha256_bytes

ORBIS343_MODULES = {'lwjgl': 'lwjgl-orbis-game-3.4.3.jar', 'lwjgl-openal': 'lwjgl-openal-orbis-game-3.4.3.jar',
                    'lwjgl-opengl': 'lwjgl-opengl-orbis-game-3.4.3.jar', 'lwjgl-vma': 'lwjgl-vma-orbis-game-3.4.3.jar',
                    'lwjgl-vulkan': 'lwjgl-vulkan-orbis-3.4.3.jar'}
ORBIS331 = ['lwjgl-orbis-core-3.3.1.jar', 'lwjgl-orbis-glfw-3.3.1.jar', 'lwjgl-orbis-openal-3.3.1.jar',
            'lwjgl-orbis-stb-3.3.1.jar', 'lwjgl-opengl-3.3.1.jar']
LEGACY_FACADE = ['controller-facade.jar', 'gl-facade.jar', 'platform-facade.jar', 'supplement-facade.jar']
DESKTOP = ('java/awt/', 'javax/imageio/', 'javax/swing/', 'javax/sound/')
JDK_PREFIXES = ('java/', 'javax/', 'jdk/', 'sun/', 'com/sun/')
BACKEND_HINT = re.compile(r'(?i)graphics.?backend|preferredgraphicsbackend|^vulkan$|^opengl$')
LIMIT = 400


def pinned_hashes():
    """name -> {'hashes': set, 'for': version}, from every tracked GameplayPatches (1.20.1)
    and LegacyRepairs (1.8.9)."""
    pins = {}
    files = subprocess.run(['git', '-C', str(REPO), 'ls-files'], capture_output=True, text=True).stdout.split()
    for f in files:
        if f.endswith('GameplayPatches.java'):
            text = (REPO / f).read_text(encoding='utf-8', errors='replace')
            for n, h in re.findall(r'HASHES\.put\("([^"]+)","([0-9a-f]{64})"\)', text):
                pins.setdefault(n, {'hashes': set(), 'for': '1.20.1'})['hashes'].add(h)
        elif f.endswith('LegacyRepairs.java'):
            text = (REPO / f).read_text(encoding='utf-8', errors='replace')
            for n, h in re.findall(r'case "([^"]+)"->"([0-9a-f]{64})"', text):
                pins.setdefault(n, {'hashes': set(), 'for': '1.8.9'})['hashes'].add(h)
    return pins


def jimage_classes(jimage_exe, modules_file, cache_file):
    cache_file = Path(cache_file)
    if not cache_file.exists():
        out = subprocess.run([str(jimage_exe), 'list', str(modules_file)], capture_output=True, text=True, check=True).stdout
        names = sorted(l.strip()[:-6] for l in out.splitlines() if l.strip().endswith('.class'))
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text('\n'.join(names), encoding='utf-8')
    return set(cache_file.read_text(encoding='utf-8').split())


class Baselines:
    def __init__(self, uroot, jdk17_list, jdk25_list, full17, full25):
        uroot = Path(uroot)
        self.orbis331 = ClassIndex([uroot / 'runtime' / j for j in ORBIS331])
        self.legacy = ClassIndex([uroot / 'runtime' / 'legacy189' / j for j in LEGACY_FACADE])
        self.orbis343 = {m: uroot / 'game263' / j for m, j in ORBIS343_MODULES.items()}
        self.jdk = {17: (jdk17_list, full17), 25: (jdk25_list, full25)}
        self.pins = pinned_hashes()


def _gaps(index, refs, missing_classes_too=True):
    miss_members, miss_classes = [], set()
    for owner, kind, name, desc in sorted(refs):
        if owner.startswith('['):
            continue
        if not index.has_class(owner):
            miss_classes.add(owner)
            continue
        if not index.resolve(owner, kind, name, desc):
            miss_members.append(f'{owner}.{name}{desc if kind == "M" else ":" + desc}')
    return {'missingClasses': len(miss_classes), 'missingMembers': len(miss_members),
            'classes': sorted(miss_classes)[:LIMIT], 'members': miss_members[:LIMIT]}


def scan(receipt, base):
    vid = receipt['id']
    jar = client_jar(vid)
    majors = Counter()
    lwjgl_refs, class_refs, desktop, hints, pinned = set(), set(), set(), set(), {}
    for entry, data, ci in iter_classes(jar, members=False):
        majors[ci.major] += 1
        for r in ci.member_refs:
            if r[0].startswith('org/lwjgl/'):
                lwjgl_refs.add(r)
        for c in ci.class_refs | {r[0] for r in ci.member_refs}:
            if c.startswith('org/lwjgl/'):
                lwjgl_refs.add((c, 'C', '', ''))
            elif c.startswith(JDK_PREFIXES):
                class_refs.add(c)
                if c.startswith(DESKTOP):
                    desktop.add(c)
        for s in ci.strings:
            if BACKEND_HINT.search(s):
                hints.add(s)
        short = entry[:-6]
        if short in base.pins:
            h = sha256_bytes(data)
            p = base.pins[short]
            pinned[short] = ('match' if h in p['hashes'] else 'different-bytes') + ' (pin for ' + p['for'] + ')'
    member_refs = {r for r in lwjgl_refs if r[1] != 'C'}
    lw_classes = {r[0] for r in lwjgl_refs}

    mods = receipt['_lwjgl']
    official_jars = [library_path(m['path']) for m in mods.values() if library_path(m['path']).exists()]
    out = {'classCount': sum(majors.values()), 'classMajors': dict(sorted(majors.items())),
           'maxClassMajor': max(majors) if majors else None,
           'lwjglClassesReferenced': len(lw_classes), 'lwjglMembersReferenced': len(member_refs)}
    if official_jars:
        off = ClassIndex(official_jars)
        out['selfCheckOfficialLwjgl'] = _gaps(off, member_refs)
    else:
        out['selfCheckOfficialLwjgl'] = 'library jars not downloaded'

    targets = {}
    if receipt['lwjgl2']:
        targets['legacyFacade'] = base.legacy
    else:
        targets['orbis331'] = base.orbis331
        if receipt['javaMajor'] >= 21:
            eff = [base.orbis343[m] for m in mods if m in base.orbis343]
            eff += [library_path(mods[m]['path']) for m in mods if m not in base.orbis343 and library_path(mods[m]['path']).exists()]
            targets['orbis343Effective'] = ClassIndex(eff)
    for name, idx in targets.items():
        g = _gaps(idx, member_refs)
        g['missingClassesReferenced'] = sorted(c for c in lw_classes if not idx.has_class(c))[:LIMIT]
        g['missingClassCountAll'] = len([c for c in lw_classes if not idx.has_class(c)])
        out[name] = g

    for major, (names, full) in base.jdk.items():
        # Only classes a full desktop JDK has count; library classes (JNA...) are not JDK gaps.
        miss = sorted(c for c in class_refs if c in full and c not in names)
        out[f'jdk{major}MissingClasses'] = {'count': len(miss), 'classes': miss[:LIMIT]}
    out['desktopApiClasses'] = sorted(desktop)
    out['pinnedClassNames'] = pinned
    out['backendStrings'] = sorted(hints)[:20]
    return out


FUNC_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{2,}$')


def _module_surface(jar):
    natives, funcs = set(), set()
    for _, _, ci in iter_classes(jar, 'org/lwjgl/'):
        natives.update(f'{ci.name}.{n}{d}' for n, d in ci.natives)
        funcs.update(s for s in ci.strings if FUNC_NAME.match(s) and ('_' in s or s[:2] in ('gl', 'al', 'vk')))
    return natives, funcs


def native_delta(new_jar, base_jar):
    """JNI natives and C-function-name strings in new_jar that base_jar lacks.
    For modules game263.bin takes from Mojang unchanged, these are what a newer
    version would need linked into the binary."""
    n1, f1 = _module_surface(new_jar)
    n0, f0 = _module_surface(base_jar)
    added_n, added_f = sorted(n1 - n0), sorted(f1 - f0)
    return {'addedNatives': len(added_n), 'addedFunctionNames': len(added_f),
            'natives': added_n[:LIMIT], 'functionNames': added_f[:LIMIT]}
