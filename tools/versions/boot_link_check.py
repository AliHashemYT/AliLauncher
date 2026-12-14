"""Run BootLinkCheck.java for a boot jar against each version's client + platform-neutral libraries (from the cache)."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CACHE
JAVA = Path(__file__).resolve().parents[2] / '.deps/jdk25-host/jdk-25.0.1+8/bin/java.exe'

def classpath(version):
    meta = json.loads((CACHE / f'versions/{version}/{version}.json').read_text())
    out = [str(CACHE / f'versions/{version}/{version}.jar')]
    for lib in meta['libraries']:
        a = lib.get('downloads', {}).get('artifact')
        if a and lib['name'].count(':') == 2 and 'rules' not in lib:
            out.append(str(CACHE / 'libraries' / a['path']))
    return out

def check(boot, version):
    r = subprocess.run([str(JAVA), str(Path(__file__).with_name('BootLinkCheck.java')), str(boot), *classpath(version)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

if __name__ == '__main__':
    bad = 0
    for v in sys.argv[2:]:
        code, text = check(sys.argv[1], v)
        print(v, text.strip().replace('Picked up _JAVA_OPTIONS: -Xmx4G -Xms512M\n', ''))
        bad |= code
    sys.exit(bad)
