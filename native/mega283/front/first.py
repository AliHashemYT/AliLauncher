"""AliLauncher - created and maintained by AliHashemYT. 2.83: the first start on a new PS4 and the real downloads of 1.20.1 and 26.4,
on the PC. usage: python first.py <package folder of the last package> [versions]"""
import json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import disk
from common import ROOT, JDK, bind, output, report
# The launcher on the PS4 starts its Java with these too: 1.20.1 is prepared with the class tools inside Java.
OPEN = [f'--add-exports=java.base/jdk.internal.org.objectweb.asm{p}=ALL-UNNAMED' for p in ('', '.tree', '.tree.analysis', '.util', '.commons')]
front = json.loads((ROOT / 'artifacts/frontend283.json').read_text(encoding='utf8')); assert bind(front['jar']['path']) == front['jar']
out = output('alilauncher-first283-test'); env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'CLASSPATH')}; tests = [HERE.parent / f'services/{n}283.java' for n in ('AddContent', 'Needed')]
subprocess.run([str(JDK / 'javac.exe'), '-encoding', 'UTF-8', '-cp', front['jar']['path'], '-d', str(out / 'classes'), *map(str, tests)], check=True, env=env)
r = subprocess.run([str(JDK / 'java.exe'), *OPEN, '-cp', str(out / 'classes') + os.pathsep + front['jar']['path'], 'org.ps4java.services.Needed283', str(out / 'run'), sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '1.20.1,26.4'], capture_output=True, text=True, env=env)
print(r.stdout[-5000:], r.stderr[-3000:]); assert not r.returncode
shutil.rmtree(out / 'run')  # Minecraft itself, 1.5 GB
report('first283-test.json', dict(schema=1, front=bind(ROOT / 'artifacts/frontend283.json'), result=r.stdout.strip().splitlines()[-1], sources=[bind(__file__), *map(bind, tests)], physicalPS4Tested=False))
