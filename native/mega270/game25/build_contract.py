"""AliLauncher, created and maintained by AliHashemYT. 2.70: /app0/game25/contract.{json,ini} and provided-classes.txt.

What a new Minecraft version must look like to run in this game25.bin (CONTRACT-FORMAT.md), taken from the reviewed
versions, the linked native libraries, the shipped Java runtime and the packaged mods; nothing is written by hand
except the patch shapes. Needs: artifacts/fabric26-270.json (fabric/build_fabric.py), a game25 receipt (default
game25-269.json; the 2.70 build passes its own symbols, which must give the same answer).
Receipt: artifacts/game25-contract270.json."""
import argparse, hashlib, json, re, subprocess, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / 'tools/versions'), str(HERE)]
import admission_reference as admission
from classfile import parse
from native_scope_scan import MODULES, table
del sys.modules['common']; sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))  # two modules with this name
from common import ROOT, bind, output, report
CACHE = Path('G:/OrbisCraft-Builds/version-cache')
REVIEWED, SETS = ['26.4'], ['26.4', '26.3']
PREFIXES = ['org/lwjgl/', 'java/', 'javax/', 'jdk/']
ORBIS = {'lwjgl': 'lwjgl-orbis-game-3.4.3.jar', 'lwjgl-openal': 'lwjgl-openal-orbis-game-3.4.3.jar', 'lwjgl-opengl': 'lwjgl-opengl-orbis-game-3.4.3.jar',
         'lwjgl-vma': 'lwjgl-vma-orbis-game-3.4.3.jar', 'lwjgl-vulkan': 'lwjgl-vulkan-orbis-3.4.3.jar'}
ALLOC = 'com/mojang/renderpearl/backend/vulkan/VulkanTransientMemory$VulkanAllocation'
SHAPES = [
    {'class': 'com/mojang/blaze3d/platform/NativeLibrariesBootstrap', 'onMisfit': 'no', 'reason': 'It loads a system library in a new way. AliLauncher needs an update.',
     'ifMethodNamed': 'loadJNA', 'required': False, 'methods': [['loadJNA', '()V']], 'memberRefs': [['com/sun/jna/Native', 'getLastError', '()I']], 'absentMemberRefs': []},
    {'class': 'com/mojang/renderpearl/backend/vulkan/VulkanTransientMemory', 'onMisfit': 'note', 'reason': 'Long games may use more memory.',
     'required': True, 'methods': [['freeVulkanBlock', f'(L{ALLOC};)V']], 'memberRefs': [['org/lwjgl/util/vma/Vma', 'vmaDestroyBuffer', '(JJJ)V'],
     ['org/lwjgl/util/vma/Vma', 'vmaMapMemory', '(JJLorg/lwjgl/PointerBuffer;)I']], 'absentMemberRefs': [['org/lwjgl/util/vma/Vma', 'vmaUnmapMemory', '(JJ)V']]},
    {'class': 'com/mojang/blaze3d/pipeline/PipelineBuilder', 'onMisfit': 'note', 'reason': 'New worlds may load more slowly.', 'required': False,
     'methods': [['compilePipeline', '(Lcom/mojang/blaze3d/pipeline/RenderPipeline;Lcom/mojang/renderpearl/api/pipeline/RenderPassLayout$Subpass;'
                  'Lcom/mojang/blaze3d/pipeline/ShaderSource;)Lcom/mojang/renderpearl/api/pipeline/CompiledRenderPipeline$Pending;']], 'memberRefs': [], 'absentMemberRefs': []},
    {'class': 'net/minecraft/util/Util', 'onMisfit': 'note', 'reason': 'It may use more threads.', 'required': False,
     'methods': [['makeIoExecutor', '(Ljava/lang/String;Z)Lnet/minecraft/TracingExecutor;']],
     'memberRefs': [['java/util/concurrent/Executors', 'newCachedThreadPool', '(Ljava/util/concurrent/ThreadFactory;)Ljava/util/concurrent/ExecutorService;']], 'absentMemberRefs': []},
]

def version(v): return json.loads((CACHE / f'versions/{v}/{v}.json').read_text(encoding='utf8'))
def mangle(s): return ''.join({'_': '_1', ';': '_2', '[': '_3', '/': '_'}.get(c, c) for c in s)

def lwjgl_classes(metadata, orbis, symbols, tables):
    """Classes of the LWJGL jars on the console class path, without bindings whose native side is not linked."""
    safe, unsafe = set(), set()
    for lib in metadata['libraries']:
        p = lib['name'].split(':')
        if p[0] != 'org.lwjgl' or len(p) != 3: continue
        with zipfile.ZipFile(orbis[ORBIS[p[1]]] if p[1] in ORBIS else CACHE / 'libraries' / lib['downloads']['artifact']['path']) as z:
            for n in z.namelist():
                if not n.endswith('.class') or n.startswith('META-INF/') or n.endswith('module-info.class'): continue
                ci = parse(z.read(n)); safe.add(ci.name)
                missing = any('Java_' + mangle(ci.name) + '_' + mangle(m) not in symbols
                              and 'Java_' + mangle(ci.name) + '_' + mangle(m) + '__' + mangle(d[1:d.index(')')]) not in symbols for m, d in ci.natives)
                if ci.name.endswith('$Functions') and p[1] in tables:
                    names = {s for s in ci.strings if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', s) and not s.startswith(('org', 'java'))}
                    missing |= bool(names - tables[p[1]])
                if missing: unsafe.add(ci.name.split('$')[0])
    return {c for c in safe if c.split('$')[0] not in unsafe}, unsafe, safe

def runtime_classes(modules):
    text = subprocess.run([str(ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin/jimage.exe'), 'list', str(modules)], capture_output=True, text=True, check=True).stdout
    return {l.strip()[:-6] for l in text.splitlines() if l.startswith('    ') and l.endswith('.class')}

def references(jar):
    out, own = set(), set()
    with zipfile.ZipFile(jar) as z:
        for n in z.namelist():
            if n.endswith('.class'): own.add(n[:-6]); out |= set(admission.names(parse(z.read(n), members=False)))
    return {n for n in out - own if n.startswith(tuple(PREFIXES))}

def build(out, game25, symbols_file, shaderc):
    fabric = json.loads((ROOT / 'artifacts/fabric26-270.json').read_text(encoding='utf8'))
    orbis = {p['target'].rsplit('/', 1)[-1]: p['file']['path'] for p in game25['preflight'] if p['target'].startswith('/app0/')}
    symbols = {l.split()[-1] for l in Path(symbols_file).read_text(encoding='utf8', errors='replace').splitlines() if l.split()}
    tables = {m: table(p) for m, p in MODULES.items()}; tables['lwjgl-shaderc'] |= table([shaderc])
    sets = [lwjgl_classes(version(v), orbis, symbols, tables) for v in SETS]
    safe = set.intersection(*(s[0] for s in sets))
    runtime = {c for c in runtime_classes(orbis['modules']) if c.startswith(tuple(PREFIXES))}
    used = set().union(*(references(CACHE / f'versions/{v}/{v}.jar') for v in SETS))
    extra = used - safe - runtime
    # Code parts that never run on the PS4 (the server's own window, the Java profiler, other systems): one more class of them is no reason to refuse.
    harmless = {c for c in runtime_classes(ROOT / '.deps/jdk25-host/jdk-25.0.1+8/lib/modules') if c.startswith(('java/awt/', 'javax/swing/', 'jdk/jfr/'))}
    harmless |= {c for s in sets for c in s[2] if c.startswith(('org/lwjgl/system/windows/', 'org/lwjgl/system/macosx/'))}
    harmless = {c for c in harmless if not re.search(r'\$\d', c)}
    provided = sorted(safe | runtime | used | harmless)
    assert all(c.isascii() and '\n' not in c for c in provided)
    body = ('\n'.join(provided) + '\n').encode('ascii')
    (out / 'provided-classes.txt').write_bytes(body); assert len(body) <= 1 << 20
    base = version('26.4')
    native = sorted({':'.join(l['name'].split(':')[:2]) for v in SETS for l in version(v)['libraries'] if l['name'].count(':') >= 3 or l['name'].startswith('ca.weblite:java-objc-bridge')})
    contract = {
        'schema': 1, 'contractId': '0' * 64, 'baseline': {'id': base['id'], 'releaseTime': base['releaseTime']}, 'reviewed': REVIEWED,
        'mainClass': base['mainClass'], 'javaMajor': base['javaVersion']['majorVersion'], 'versionTypes': ['release', 'snapshot'],
        'lwjglSets': [{'from': v, 'modules': {l['name'].split(':')[1]: {'name': l['name'], 'sha1': l['downloads']['artifact']['sha1']}
                       for l in version(v)['libraries'] if l['name'].startswith('org.lwjgl:') and l['name'].count(':') == 2}} for v in SETS],
        'gameArguments': [a for a in base['arguments']['game'] if isinstance(a, str)], 'nativeLibraries': native,
        'assetIndexPattern': '[A-Za-z0-9._-]{1,32}',
        'limits': {'inputs': 512, 'classpathBytes': 48 * 1024, 'inputBytes': 512 << 20, 'pathChars': 400, 'receiptBytes': 256 * 1024},
        'checkedPrefixes': PREFIXES, 'providedClasses': {'file': 'provided-classes.txt', 'sha256': hashlib.sha256(body).hexdigest(), 'count': len(provided)},
        'patchShapes': SHAPES,
        'mods': {'fabricLoader': fabric['loader'], 'java': 25, 'packaged': fabric['mods'], 'link': fabric['link'],
                 'controlify': {'class': 'dev/isxander/controlify/impl/driver/sdl/SDLNativesLoader', 'method': 'loadFromLwjgl',
                                'descriptor': '(Ljava/util/List;)Ljava/util/Optional;', 'sdlApi': fabric['sdlApi']}}}
    assert all(len(s['modules']) == 11 for s in contract['lwjglSets'])
    text = json.dumps(contract, indent=1).encode('ascii') + b'\n'
    identity = hashlib.sha256(text + body).hexdigest()
    text = text.replace(b'0' * 64, identity.encode()); assert text.count(identity.encode()) == 1 and len(text) <= 64 << 10
    (out / 'contract.json').write_bytes(text); (out / 'contract.ini').write_bytes((identity + '\n').encode())
    # Gate: the reviewed versions pass their own contract, and nothing else was needed for that than what extra lists.
    c, classes = admission.load(out)
    for v in SETS:
        admission.stage_a(c, v, version(v)); notes = admission.stage_b(c, classes, v, CACHE / f'versions/{v}/{v}.jar'); assert notes == [], (v, notes)
    return identity, {n: bind(out / n) for n in ('contract.json', 'contract.ini', 'provided-classes.txt')}, sorted(extra), sorted(set().union(*(s[1] for s in sets)))

def main(game25=None, symbols=None, shaderc=None, write=True):
    game25 = game25 or json.loads((ROOT / 'artifacts/game25-269.json').read_text(encoding='utf8'))
    out = output('game25-contract270')
    identity, files, extra, unsafe = build(out, game25, symbols or Path(game25['outputDirectory']) / 'final-symbols.log', shaderc or game25['shadercScope']['path'])
    row = dict(schema=1, contractId=identity, outputDirectory=str(out), files=files, reviewed=REVIEWED, lwjglFrom=SETS, recipe=bind(__file__),
               fabric=bind(ROOT / 'artifacts/fabric26-270.json'), reviewedButNotProvided=extra, lwjglWithoutNativeSide=unsafe, physicalTested=False)
    if write: report('game25-contract270.json', row)
    return row

if __name__ == '__main__':
    r = main(); print(r['contractId']); print('mentioned by 26.3/26.4 but absent:', r['reviewedButNotProvided']); print('not linked:', r['lwjglWithoutNativeSide'])
