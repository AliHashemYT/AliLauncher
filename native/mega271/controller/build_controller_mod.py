"""AliLauncher - created and maintained by AliHashemYT. 2.71: builds alilauncher-controller-<version>.jar,
the small Fabric mod that gives Controlify the SDL3 Minecraft already runs.

2.71: same classes as 1.0.0; the Minecraft range is the whole 26.4 line (the mod uses no Minecraft class).
Output: G:/OrbisCraft-Builds/controller270/mod/ (byte-identical for identical sources) and receipt.json with
the SHA-256 for fabric26.lock.json. It also checks that every LWJGL member the mod uses exists in the PS4
LWJGL core jar and that every SDL function and JNI bridge behind it is linked into game25."""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools/versions'))
from classfile import parse
from native_scope_scan import SDL as SDL_TABLE, table
JDK = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
OUT = Path('G:/OrbisCraft-Builds/controller270/mod')
DEPS = Path('G:/OrbisCraft-Builds/fabric26-deps')
LWJGL = Path('G:/OrbisCraft-Builds/version-cache/libraries/org/lwjgl')
SDL_JAR = LWJGL / 'lwjgl-sdl/3.4.3-mojang/lwjgl-sdl-3.4.3-mojang.jar'
CORE_JAR = LWJGL / 'lwjgl/3.4.3-mojang/lwjgl-3.4.3-mojang.jar'
NEEDED_BRIDGE = 'org/lwjgl/system/JNI'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def members(jars):
    """class -> (names+descriptors, supertypes)."""
    found = {}
    for j in jars:
        with zipfile.ZipFile(j) as z:
            for n in z.namelist():
                if n.endswith('.class') and not n.startswith('META-INF'): found.setdefault(n[:-6], z.read(n))
    return found

def check_reach(classes):
    receipt = json.loads((ROOT / 'artifacts/game25-269.json').read_text(encoding='utf8'))
    text = json.dumps(receipt)
    core = [Path(p) for p in re.findall(r'"([^"]*lwjgl-orbis-game-3\.4\.3\.jar)"', text.replace('\\\\', '/')) if Path(p).is_file()]
    assert core, 'PS4 LWJGL core jar'
    symbols = {l.split()[-1] for l in (Path(receipt['outputDirectory']) / 'final-symbols.log')
               .read_text(encoding='utf8', errors='replace').splitlines() if l.split()}
    names = table([SDL_TABLE])
    ps4 = members([core[0], SDL_JAR])
    used = set()
    for c in classes.rglob('*.class'):
        used |= {(m[0], m[2], m[3]) for m in parse(c.read_bytes(), members=False).member_refs if m[0].startswith('org/lwjgl/')}
    for owner, name, desc in sorted(used):
        seen, todo = set(), [owner]
        while todo:
            o = todo.pop()
            if o in seen or o not in ps4: continue
            seen.add(o)
            blob = ps4[o]
            if name.encode() in blob and desc.encode() in blob: break
            todo += [c for c in parse(blob, members=False).class_refs if c.startswith('org/lwjgl/')]
        else: raise SystemExit(f'not in the PS4 LWJGL: {owner}.{name}{desc}')
    modules = sorted({u[0] for u in used if re.fullmatch(r'org/lwjgl/sdl/SDL[A-Z]\w*', u[0])})
    for m in modules:
        fn = {s for s in parse(ps4[m + '$Functions'], members=False).strings if re.fullmatch(r'SDL_\w+', s)}
        assert not fn - names and not fn - symbols, (m, fn - names, fn - symbols)
        for r in parse(ps4[m], members=False).member_refs:
            if r[0] != NEEDED_BRIDGE or not r[3].startswith('('): continue
            sig = r[3][1:r[3].index(')')].replace('_', '_1').replace('[', '_3')
            base = 'Java_org_lwjgl_system_JNI_' + r[2]
            assert base in symbols or f'{base}__{sig}' in symbols, (m, r)
    print(f'PS4 reach: {len(used)} LWJGL members, {len(modules)} SDL modules {[m.split("/")[-1] for m in modules]}, all linked')

def main():
    os.environ.pop('_JAVA_OPTIONS', None)
    meta = json.loads((HERE / 'fabric.mod.json').read_text(encoding='utf8'))
    work = OUT / 'classes'
    if work.exists(): shutil.rmtree(work)
    work.mkdir(parents=True)
    api = DEPS / 'x/ctl/META-INF/embeddedJars/sdl-api-fda4ece2775c-12.jar'
    subprocess.run([sys.executable, str(HERE / 'gen_defaults.py'), str(JDK / 'javap.exe'), str(api)], check=True)
    cp = [api, DEPS / 'mods/controlify-4.1.0+mc26.4-universal.jar', DEPS / 'libs/fabric-loader-0.20.1.jar', SDL_JAR, CORE_JAR]
    for p in cp: assert p.is_file(), p
    subprocess.run([str(JDK / 'javac.exe'), '--release', '25', '-encoding', 'UTF-8', '-g:source,lines', '-cp', ';'.join(map(str, cp)), '-d', str(work),
                    *map(str, sorted((HERE / 'src').rglob('*.java')))], check=True)
    check_reach(work)
    for c in work.rglob('*.class'):  # what makes the wide range safe
        refs = parse(c.read_bytes(), members=False).class_refs
        assert not [r for r in refs if r.lstrip('[L').startswith(('net/minecraft', 'com/mojang'))], c
    jar = OUT / f"{meta['id']}-{meta['version']}.jar"
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in [('fabric.mod.json', (HERE / 'fabric.mod.json').read_bytes())] + [
                (p.relative_to(work).as_posix(), p.read_bytes()) for p in sorted(work.rglob('*.class'))]:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    receipt = dict(schema=1, jar=str(jar).replace('\\', '/'), bytes=jar.stat().st_size, sha256=sha(jar))
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt))
    return jar

if __name__ == '__main__': main()
