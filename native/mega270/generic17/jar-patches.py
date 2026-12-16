"""AliLauncher by AliHashemYT. 2.70: what the launch jar needs from the generic Java 17 route (Minecraft 1.13 to 1.20.4).

For the builder of the launch jar (services/services_jar.py):
  apply(classes_dir, javac)   edits classes_dir/org/ps4java/launch/RealMinecraftStart.class in place (one branch at the
                              start of run); every other method is checked to be the same. Safe to run twice.
  classpath()                 jars that generic17/java needs to compile besides the launch jar (Orbis LWJGL core, GLFW)
  OPTIONS                     javac options it needs besides the usual ones (java.management is not a root module)
None of those jars goes into the launch jar; they are on the console's class path already."""
import hashlib
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
JAVA25 = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin/java.exe'
RUNTIME = Path('G:/OrbisCraft-Builds/alilauncher-mega269-package/run-20261215T203041638867Z/extracted/uroot/runtime')
OPTIONS = ['--add-modules', 'ALL-MODULE-PATH']
LWJGL = {'lwjgl-orbis-core-3.3.1.jar': 'e0702911864407bacbb097b098868d1c69bfd7e4fe166103f24012ff0ddeffee',
         'lwjgl-orbis-glfw-3.3.1.jar': '3e88357305d8f16fdd6a4e4dfeed656bd52a973c2ec1bee209847e9228b94ed8'}
TARGET = 'org/ps4java/launch/RealMinecraftStart.class'


def classpath():
    for name, sha in LWJGL.items():
        assert hashlib.sha256((RUNTIME / name).read_bytes()).hexdigest() == sha, name
    return [RUNTIME / n for n in LWJGL]


def apply(classes_dir, javac=None):
    target = Path(classes_dir) / TARGET
    env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH')}
    r = subprocess.run([str(JAVA25), str(HERE / 'PatchStart.java'), str(target)], capture_output=True, text=True, env=env)
    if r.returncode:
        raise RuntimeError('PatchStart: ' + r.stdout + r.stderr)
    print(r.stdout.strip(), flush=True)
    return [TARGET]
