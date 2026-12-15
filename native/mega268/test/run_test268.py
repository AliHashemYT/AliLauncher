"""AliLauncher by AliHashemYT. 2.68: run Boot268Test against the built boot.jar and the Fabric stage."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools/versions'))
import boot_link_check
os.environ.pop('_JAVA_OPTIONS', None)
JDK = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
game25 = json.loads((ROOT / 'artifacts/game25-268.json').read_text())
fabric = json.loads((ROOT / 'artifacts/fabric26-268.json').read_text())
cp = boot_link_check.classpath('26.4')
out = Path(tempfile.mkdtemp(prefix='boot268-'))
subprocess.run([str(JDK / 'javac.exe'), '--release', '25', '-encoding', 'UTF-8', '-cp', ';'.join([game25['bootJar']['path'], *cp]), '-d', str(out), str(HERE / 'Boot268Test.java')], check=True)
r = subprocess.run([str(JDK / 'java.exe'), '-cp', ';'.join([str(out), game25['bootJar']['path'], *cp]), 'org.alilauncher.port263.Boot268Test', cp[0], fabric['stage']], capture_output=True, text=True)
print(r.stdout + r.stderr); sys.exit(r.returncode)
