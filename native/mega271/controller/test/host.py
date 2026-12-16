"""AliLauncher - created and maintained by AliHashemYT. Shared by the 2.71 PC checks: class path, boot classes, folders."""
import json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
CONTROLLER = HERE.parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / 'tools/versions'), str(HERE)]
import boot_link_check
os.environ.pop('_JAVA_OPTIONS', None)
JDK = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
CACHE = Path('G:/OrbisCraft-Builds/version-cache')
OUT = Path('G:/OrbisCraft-Builds/controller270/host'); OUT.mkdir(parents=True, exist_ok=True)
DEPS = Path('G:/OrbisCraft-Builds/fabric26-deps')
GAME25 = ROOT / 'native/mega271/game25'
STAGE = Path(json.loads((ROOT / 'artifacts/fabric26-270.json').read_text(encoding='utf8'))['stage'])
# LauncherAccount, Json and the other boot classes that 2.71 does not change.
BOOT_JAR = Path(json.loads((ROOT / 'artifacts/game25-269.json').read_text(encoding='utf8'))['bootJar']['path'])

def classpath(version='26.4'): return boot_link_check.classpath(version) + sorted(str(p) for p in Path('G:/OrbisCraft-Builds/fabric26-hostnatives').glob('*.jar'))

def javac(out, cp, sources):
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    subprocess.run([str(JDK / 'javac.exe'), '--release', '25', '-encoding', 'UTF-8', '-nowarn', '-cp', ';'.join(map(str, cp)), '-d', str(out), *map(str, sources)], check=True)

def boot_classes(extra=()):
    """The 2.71 boot classes compiled from the sources, in front of the 2.69 boot jar."""
    out = OUT / 'classes'
    javac(out, [BOOT_JAR, *classpath()], [*sorted(GAME25.glob('*.java')), *extra])
    return [out, BOOT_JAR]

def console_java():
    """Java as it is on the console: the modules of the packaged image and its few desktop classes, not those of a full JDK."""
    row = json.loads((ROOT / 'artifacts/desktop271.json').read_text(encoding='utf8'))
    names = next(l for l in Path(row['release']['path']).read_text().splitlines() if l.startswith('MODULES=')).split('"')[1].split()
    desktop = OUT / 'console-desktop'
    if desktop.exists(): shutil.rmtree(desktop)
    shutil.copytree(Path(row['extracted']) / 'java.desktop', desktop); (desktop / 'module-info.class').unlink()
    return ['--limit-modules=' + ','.join(n for n in names if n != 'java.desktop'), '-Xbootclasspath/a:' + str(desktop)]
