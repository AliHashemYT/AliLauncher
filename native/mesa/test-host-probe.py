"""Exercise exactly the native-port probe against the existing Windows Mesa DLL.

This validates the probe's GL assertions only, not Orbis binaries or performance.
"""
import json
import os
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / 'build/mesa-ps4/host-reference'
out.mkdir(parents=True, exist_ok=True)
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
dll = root / '.deps/mesa-25.0.7/x64'
exports = ['OSMesaCreateContextAttribs', 'OSMesaMakeCurrent', 'OSMesaPixelStore', 'OSMesaGetProcAddress', 'OSMesaDestroyContext']
definition = out / 'osmesa.def'
definition.write_text('LIBRARY osmesa.dll\nEXPORTS\n' + '\n'.join(exports) + '\n', encoding='utf-8')
library = out / 'libosmesa.dll.a'
subprocess.run([str(llvm/'llvm-dlltool.exe'), '-m', 'i386:x86-64', '-d', str(definition), '-l', str(library)], check=True)
executable = out / 'probe-host.exe'
subprocess.run([str(llvm/'clang++.exe'), '-std=c++17', '-O2', '-fno-exceptions', '-fno-rtti',
                '-I', str(root/'.deps/mesa-source/mesa-25.0.7/include'),
                str(root/'native/mesa/probe.cpp'), str(root/'native/mesa/probe_host.cpp'), str(library),
                '-o', str(executable)], check=True)
env = os.environ.copy()
env['PATH'] = str(dll) + os.pathsep + str(llvm) + os.pathsep + env['PATH']
env['GALLIUM_DRIVER'] = 'softpipe'
env['LIBGL_ALWAYS_SOFTWARE'] = 'true'
result = subprocess.run([str(executable), str(out/'render.ppm')], env=env, capture_output=True, text=True, encoding='utf-8')
(out/'trace.log').write_text(result.stderr, encoding='utf-8')
report = json.loads(result.stdout)
report['exitCode'] = result.returncode
report['probeSource'] = 'native/mesa/probe.cpp'
report['render'] = str(out/'render.ppm')
(root/'artifacts/mesa-native-probe-host-reference.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
raise SystemExit(result.returncode)
