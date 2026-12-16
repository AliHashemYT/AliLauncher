"""AliLauncher - created and maintained by AliHashemYT. 2.71 unit checks on this PC: Boot271Test (boot classes, mod sets,
rollback, version ranges; 26.3, 26.4 and 26.4.1-rc-3 client classes) and PadSdlTest. Output: controller270/host.
usage: python run_unit_tests.py [-v]"""
import subprocess, sys
import host as h
cp = h.classpath()
old = h.OUT / 'transient254'
h.javac(old, cp, [h.ROOT / 'native/mega254/TransientBufferFix.java'])
boot = h.boot_classes([h.HERE / 'Boot271Test.java'])
code = 0
tmp = h.OUT / 'tmp'  # about 500 MB while it runs
h.shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
def run(args):
    global code
    r = subprocess.run([str(h.JDK / 'java.exe'), '--enable-native-access=ALL-UNNAMED', f'-Djava.io.tmpdir={tmp}', *map(str, args)], capture_output=True, text=True, cwd=str(h.OUT))
    tail = (r.stdout + (r.stderr if r.returncode else '')).strip().splitlines()
    print('\n'.join(tail if '-v' in sys.argv else tail[-25:] if r.returncode else tail[-1:])); code |= r.returncode
run(['-cp', ';'.join(map(str, [*boot, *cp])), 'org.alilauncher.port263.Boot271Test', h.STAGE, old, *(h.CACHE / f'versions/{v}/{v}.jar' for v in ('26.3', '26.4', '26.4.1-rc-3'))])
api = [h.DEPS / 'x/ctl/META-INF/embeddedJars/sdl-api-fda4ece2775c-12.jar', h.DEPS / 'mods/controlify-4.1.0+mc26.4-universal.jar', h.DEPS / 'libs/fabric-loader-0.20.1.jar']
unit = h.OUT / 'unit'
h.javac(unit, cp + api, [*(h.CONTROLLER / 'src').rglob('*.java'), h.HERE / 'mod/src/ali269test/VirtualPad.java', h.HERE / 'PadSdlTest.java'])
run(['-cp', ';'.join(map(str, [unit, *cp, *api])), 'com.alihashemyt.padlink.PadSdlTest'])
h.shutil.rmtree(tmp, ignore_errors=True)
sys.exit(code)
