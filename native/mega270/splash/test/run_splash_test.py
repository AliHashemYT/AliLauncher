"""AliLauncher - created and maintained by AliHashemYT. Runs the start screen on this PC and renders its pictures.
Output: G:/OrbisCraft-Builds/splash270/*.png"""
import re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]
CORE = Path('G:/OrbisCraft-Builds/alilauncher-frontend269/run-20261215T202504986866Z/frontend-source/core')
FONT = next(Path('G:/OrbisCraft-Builds/alilauncher-mega269-package').glob('run-*/package/launcher/font.bin'))
OUT = Path('G:/OrbisCraft-Builds/splash270'); OUT.mkdir(exist_ok=True)
for p in (*OUT.glob('*.png'), *OUT.glob('*.bmp')): p.unlink()
shutil.copyfile(FONT, OUT / 'font.bin')
source = (HERE.parent / 'ali_splash.c').read_text(encoding='utf8')
assert source.count('"/app0/launcher/font.bin"') == 1
(OUT / 'splash_host.c').write_text(source.replace('/app0/launcher/font.bin', 'font.bin'), encoding='utf8')
exe = OUT / 'splash_test.exe'
subprocess.run([str(ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang.exe'), '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Wno-unused-parameter', '-Werror', '-static', '-D_FILE_OFFSET_BITS=64', '-I', str(HERE / 'inc'), '-I', str(HERE.parent),
    '-I', str(CORE), '-o', str(exe), str(OUT / 'splash_host.c'), str(HERE / 'splash_test.c'), '-lpthread'], check=True)
r = subprocess.run([str(exe)], cwd=OUT, capture_output=True, text=True); print(r.stdout + r.stderr, end='')
for p in OUT.glob('*.bmp'): Image.open(p).convert('RGB').save(p.with_suffix('.png')); p.unlink()
sys.exit(r.returncode)
