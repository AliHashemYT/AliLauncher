"""AliLauncher - created and maintained by AliHashemYT. 2.76: "+ Add more" with the real mod website, into made-up games on the PC.
usage: python live.py <package folder of the last package>"""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, JDK, bind, output, report
front = json.loads((ROOT / 'artifacts/frontend276.json').read_text(encoding='utf8')); assert bind(front['jar']['path']) == front['jar']
out = output('alilauncher-add276-test'); env = {k: v for k, v in os.environ.items() if k not in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'CLASSPATH')}; test = HERE.parent / 'services/AddContent276.java'
subprocess.run([str(JDK / 'javac.exe'), '-encoding', 'UTF-8', '-cp', front['jar']['path'], '-d', str(out / 'classes'), str(test)], check=True, env=env)
r = subprocess.run([str(JDK / 'java.exe'), '-cp', str(out / 'classes') + os.pathsep + front['jar']['path'], 'org.ps4java.services.AddContent276', str(out / 'run'), sys.argv[1]], capture_output=True, text=True, env=env)
print(r.stdout[-4000:], r.stderr[-1500:]); assert not r.returncode
report('add276-test.json', dict(schema=1, front=bind(ROOT / 'artifacts/frontend276.json'), result=r.stdout.strip().splitlines()[-1], sources=[bind(__file__), bind(test)], physicalPS4Tested=False))
