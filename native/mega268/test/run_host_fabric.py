"""AliLauncher by AliHashemYT. 2.68: compile the Fabric boot classes and start 26.4 + Fabric on this PC."""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools/versions'))
import boot_link_check
JDK = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
OUT = Path('G:/OrbisCraft-Builds/fabric26-orbis/host')
NATIVES = Path('G:/OrbisCraft-Builds/fabric26-hostnatives')
CACHE = Path('G:/OrbisCraft-Builds/version-cache')
import os
os.environ.pop('_JAVA_OPTIONS', None)
seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 150
fresh = '--keep' not in sys.argv
classes = OUT / 'classes'
if classes.exists(): shutil.rmtree(classes)
classes.mkdir(parents=True)
cp = boot_link_check.classpath('26.4') + sorted(str(p) for p in NATIVES.glob('*.jar'))
srcs = [ROOT / 'native/mega254/TransientBufferFix.java'] + [HERE.parent / 'game25' / n for n in
        ('KnotHooks.java', 'FabricRoots.java', 'FabricLaunch.java', 'FabricPins.java', 'PipelineCompileLock.java', 'IoPoolCap.java', 'JnaBootstrapFix.java')] + [HERE / 'HostFabric26.java']
subprocess.run([str(JDK / 'javac.exe'), '--release', '25', '-encoding', 'UTF-8', '-cp', ';'.join(cp), '-d', str(classes), *map(str, srcs)], check=True)
game = OUT / 'game'
if fresh and game.exists(): shutil.rmtree(game)
index = json.loads((CACHE / 'versions/26.4/26.4.json').read_text())['assetIndex']['id']
cmd = [str(JDK / 'java.exe'), '-Xms256m', '-Xmx1536m', '-XX:CompressedClassSpaceSize=64m', '-XX:MaxMetaspaceSize=192m', '-XX:+UseSerialGC', '-Xlog:metaspace*=info,gc+metaspace=info:file=' + str(OUT / 'metaspace.log'), '-XX:+UnlockDiagnosticVMOptions', '-XX:-UseBASE64Intrinsics', '--enable-native-access=ALL-UNNAMED',
       '-cp', ';'.join([str(classes)] + cp), 'org.alilauncher.port263.HostFabric26',
       str(Path('G:/OrbisCraft-Builds/fabric26-orbis/stage')), str(game), str(CACHE / 'assets'), index]
log = OUT / 'host-run.log'
with open(log, 'w', encoding='utf8') as f:
    p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=str(OUT))
    try: code = p.wait(seconds)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(); code = 'still running after %ds (stopped)' % seconds
print('exit', code, 'log', log)
