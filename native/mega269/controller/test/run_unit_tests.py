"""AliLauncher - created and maintained by AliHashemYT. Runs PadSdlTest, Boot269Test and the 2.68 Boot268Test (with
the 2.69 boot classes) on this PC. Output only under G:/OrbisCraft-Builds/controller269/host."""
import os, subprocess, sys
import run_host_pad as h
os.environ.pop('_JAVA_OPTIONS', None)
cp = h.classpath()
deps = h.Path('G:/OrbisCraft-Builds/fabric26-deps')
stage, pins = h.stage_and_pins()
old = h.OUT / 'old-test/Boot268Test.java'; old.parent.mkdir(exist_ok=True)
old.write_text((h.ROOT / 'native/mega268/test/Boot268Test.java').read_text(encoding='utf8'), encoding='utf8')
classes = h.boot_classes(cp, pins, [h.HERE / 'Boot269Test.java', old])
java = [str(h.JDK / 'java.exe'), '--enable-native-access=ALL-UNNAMED']
code = 0
def run(args):
    global code
    r = subprocess.run(java + list(map(str, args)), capture_output=True, text=True, cwd=str(h.OUT))
    tail = (r.stdout + (r.stderr if r.returncode else '')).strip().splitlines()
    print('\n'.join(tail if '-v' in sys.argv or r.returncode else tail[-1:])); code |= r.returncode
run(['-cp', ';'.join([str(classes), *cp]), 'org.alilauncher.port263.Boot269Test', deps / 'mods/controlify-4.1.0+mc26.4-universal.jar', stage])
run(['-cp', ';'.join([str(classes), *cp]), 'org.alilauncher.port263.Boot268Test', cp[0], stage])
api = [deps / 'x/ctl/META-INF/embeddedJars/sdl-api-fda4ece2775c-12.jar', deps / 'mods/controlify-4.1.0+mc26.4-universal.jar', deps / 'libs/fabric-loader-0.20.1.jar']
unit = h.OUT / 'unit'
h.javac(unit, cp + api, [*(h.CONTROLLER / 'src').rglob('*.java'), h.HERE / 'mod/src/ali269test/VirtualPad.java', h.HERE / 'PadSdlTest.java'])
run(['-cp', ';'.join(map(str, [unit, *cp, *api])), 'com.alihashemyt.padlink.PadSdlTest'])
sys.exit(code)
