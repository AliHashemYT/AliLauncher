"""AliLauncher by AliHashemYT. 2.78: the objects of this folder for the PS4, linked in front of the C library that has the old ones."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
FLAGS = ['--target=x86_64-pc-freebsd12-elf', '-D__PS4__', '-D__ORBIS__', '-D_BSD_SOURCE=1', '-funwind-tables', '-fPIC', '-O2', '-Wall', '-Werror', '-fno-builtin']


def build(out, run, clang, toolchain, names):
    made = []
    for n in names:
        o = Path(out) / (n + '.o'); run([clang, *FLAGS, '-isysroot', toolchain, '-isystem', Path(toolchain) / 'include', '-c', HERE / (n + '.c'), '-o', o], Path(out), 'compile-' + n); made.append(o)
    return made
