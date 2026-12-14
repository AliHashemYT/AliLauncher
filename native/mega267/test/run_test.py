"""AliLauncher by AliHashemYT. Host test of the 2.64 and 2.67 boot additions against each listed version's real classpath."""
import subprocess, sys, tempfile, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools/versions'))
from boot_link_check import classpath
JDK = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
work = Path(tempfile.mkdtemp())
srcs = [HERE.parent / 'game25/PipelineCompileLock.java', HERE.parent / 'game25/GameDistances.java', HERE.parent / 'game25/IoPoolCap.java', HERE.parent / 'game25/OptionsGuard.java', HERE / 'Boot264Test.java', HERE / 'Boot267Test.java']
subprocess.run([str(JDK / 'javac.exe'), '--release', '25', '-d', str(work), *map(str, srcs)], check=True)
bad = 0
import json, argparse
ap = argparse.ArgumentParser(); ap.add_argument('versions', nargs='*', default=['26.4']); ap.add_argument('--real-options'); args = ap.parse_args()
from boot_link_check import CACHE
for v in args.versions:
    world = str(json.loads(__import__('zipfile').ZipFile(CACHE / f'versions/{v}/{v}.jar').read('version.json'))['world_version'])
    extra = [args.real_options] if args.real_options else []
    r = subprocess.run([str(JDK / 'java.exe'), '-cp', ';'.join([str(work), *classpath(v)]), 'org.alilauncher.port263.Boot264Test', world, *extra], capture_output=True, text=True)
    print(v, (r.stdout + r.stderr).replace('Picked up _JAVA_OPTIONS: -Xmx4G -Xms512M\n', '').strip()); bad |= r.returncode
    r = subprocess.run([str(JDK / 'java.exe'), '-cp', ';'.join([str(work), *classpath(v)]), 'org.alilauncher.port263.Boot267Test'], capture_output=True, text=True)
    print(v, (r.stdout + r.stderr).replace('Picked up _JAVA_OPTIONS: -Xmx4G -Xms512M\n', '').strip()); bad |= r.returncode
shutil.rmtree(work)
sys.exit(bad)
