"""AliLauncher by AliHashemYT. usage: python real_code_test.py <work folder> <program.elf>...  See real_code_test.c."""
import re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; LLVM = HERE.parents[2] / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'


def check(work, elf):
    exe = Path(work) / 'real_code_test.exe'; subprocess.run([str(LLVM / 'x86_64-w64-mingw32-clang.exe'), '-O1', '-static', '-w', str(HERE / 'real_code_test.c'), '-o', str(exe)], check=True)
    nm = subprocess.run([str(LLVM / 'llvm-nm.exe'), '--defined-only', str(elf)], capture_output=True, text=True, check=True).stdout
    at = [re.search(rf'^(\w+) \w {n}$', nm, re.M).group(1) for n in ('malloc', 'realloc', '__mmap', '__munmap', '__madvise', '__errno_location')]
    r = subprocess.run([str(exe), str(elf), *at], capture_output=True, text=True); return r.returncode, r.stdout


if __name__ == '__main__':
    for e in sys.argv[2:]: print(Path(e).name, *check(sys.argv[1], e))
