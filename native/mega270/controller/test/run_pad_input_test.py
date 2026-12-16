"""AliLauncher - created and maintained by AliHashemYT. Builds and runs pad_input_test.cpp for the patched source (2.70 links the SDL archive of 2.69)
and, with --old, for the 2.66 source (to show the button numbers it had). Output: controller270/pad-input-test."""
import json, os, subprocess, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SDK = ROOT / '.deps/openorbis-0.5.4/include'
OUT = Path('G:/OrbisCraft-Builds/controller270/pad-input-test'); OUT.mkdir(parents=True, exist_ok=True)
SDL = Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14/include')
if '--old' in sys.argv: src = Path(json.loads((ROOT / 'artifacts/sdl-input-266.json').read_text())['source']['path'])
else:
    subprocess.run([sys.executable, str(ROOT / 'native/mega269/controller/build_sdl_input.py'), '--source-only', str(OUT / 'src')], check=True)
    src = OUT / 'src/SDL_orbisinput.cpp'
dll = OUT / 'SDL3.dll'
for jar in Path('G:/OrbisCraft-Builds/fabric26-hostnatives').glob('*sdl*.jar'):
    with zipfile.ZipFile(jar) as z:
        for n in z.namelist():
            if n.endswith('SDL3.dll') and 'arm64' not in n: dll.write_bytes(z.read(n))
exe = OUT / 'pad_input_test.exe'
stubs = OUT / 'orbis_stubs.cpp'
# Functions whose SDK prototypes vary: defined without headers, with C names.
stubs.write_text('''#include <stdint.h>
extern "C" { uint64_t fake_time(); int fake_read(int,void*); int fake_vibe(int,const void*);
uint64_t sceKernelGetProcessTime(){return fake_time();} int scePadInit(){return 0;} int scePadOpen(int,int,int,void*){return 5;} int scePadClose(int){return 0;}
int scePadReadState(int h,void*s){return fake_read(h,s);} int scePadSetVibration(int h,const void*p){return fake_vibe(h,p);}
int sceUserServiceInitialize(void*){return 0;} int sceUserServiceGetInitialUser(int*u){*u=1;return 0;}
int sceKeyboardInit(){return -1;} int sceKeyboardOpen(int,int,int,void*){return -1;} int sceKeyboardClose(int){return 0;}
int sceSysmoduleLoadModule(int){return -1;} int sceMouseInit(){return -1;} int sceMouseOpen(int,int,int,const void*){return -1;} int sceMouseClose(int){return 0;} }
''')
inc = [HERE / 'fake', ROOT / 'native/mega262', ROOT / 'native/minecraft-263/game', SDL, ROOT / 'native/launcher-v231/input', ROOT / 'native/lwjgl/glfw/devices']
cmd = [LLVM / 'clang++.exe', '-std=c++17', '-O1', '-static', '-w', '-include', 'pthread.h', '-DINPUT_SOURCE="%s"' % src.as_posix()] + [x for i in inc for x in ('-I', i)] + [
       '-idirafter', SDK, HERE / 'pad_input_test.cpp', stubs, ROOT / 'native/launcher-v231/input/model.cpp', dll, '-o', exe]
env = {k: v for k, v in os.environ.items()}
subprocess.run(list(map(str, cmd)), check=True)
sys.exit(subprocess.run([str(exe)], cwd=str(OUT), env=env).returncode)
