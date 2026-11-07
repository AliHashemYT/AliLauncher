"""AliLauncher — created and maintained by AliHashemYT.

Private incremental development: retained dependencies are explicit, not a
claim that this archive-backed build is independently reproducible.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SDK = ROOT / '.deps/openorbis-0.5.4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK = ROOT / '.deps/jdk-17.0.16+8/bin'
BASE = Path('G:/OrbisCraft-Builds/dev234/build-001/build.json')
BASE_PACKAGE = Path('G:/OrbisCraft-Builds/dev234/package-001/package.json')
sys.path.insert(0,str(ROOT/'native/runtime-next251'))
from dependencies import xz_jar,LOCK as RUNTIME_LOCK

def bind(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def output(name):
    path = Path('G:/OrbisCraft-Builds') / name / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    path.mkdir(parents=True, exist_ok=False)
    return path

def report(name, value):
    path = ROOT / 'artifacts' / name
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')
    print(str(path), flush=True)

def run(command, out, label, timeout=600, cwd=None):
    command = list(map(str, command)); execute = command
    if '-pie' in command:
        rsp = out / (label + '.rsp')
        rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in command[1:]), encoding='utf8')
        execute = [command[0], '@'+str(rsp)]
    env = dict(os.environ, OO_PS4_TOOLCHAIN=str(SDK), DOTNET_ROLL_FORWARD='Major')
    for key in ['JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH']:
        env.pop(key, None)
    result = subprocess.run(execute, cwd=cwd or out, env=env, capture_output=True,
                            text=True, encoding='utf8', errors='replace', timeout=timeout)
    log = out / (label+'.log'); log.write_text(result.stdout+result.stderr, encoding='utf8')
    print(label, result.returncode, flush=True)
    if result.returncode:
        raise RuntimeError(str(log))
    return dict(command=command, exitCode=result.returncode, log=bind(log))
