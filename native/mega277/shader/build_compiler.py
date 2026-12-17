"""AliLauncher by AliHashemYT. PC test of 2.77: builds the shader compiler of the PS4 graphics driver (same sources, same
options where Windows allows it) as Windows objects, so that saved shaders can be compiled without a PS4.
CHECK=1 in the environment keeps the driver's own checks (assert, nir_validate).
usage: python build_compiler.py <work folder>"""
import concurrent.futures as cf, json, os, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
BIN = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
TARGET = Path('D:/PS4-Java-Builds/gpu-prototype/run-20261013T061201121139Z/mesa-target')
WANT = ('src/compiler/nir/', 'src/compiler/spirv/', 'src/compiler/builtin_types', 'src/compiler/glsl_types', 'src/compiler/shader_enums', 'src/util/', 'src/c11/',
        'src/amd/common/', 'src/amd/compiler/', 'src/amd/vulkan/', 'src/vulkan/util/', 'src/vulkan/runtime/', 'src/amd/addrlib/')
NO = re.compile(r'/winsys/|spirv2nir|vtn_bindgen2|ac_ib_parser|_test\.c|/tools/|/layers/|radv_wsi|ac_orbis_drm|radv_orbis|/glsl/|xmlconfig|/rmv/')
DROP = re.compile(r'^-D(_GNU_SOURCE|HAVE_(ORBIS_PLATFORM|SYS_|ENDIAN|DLFCN|CET|PTHREAD|POLL|MKOSTEMP|MEMFD|FLOCK|GETRANDOM|POSIX_|SECURE|SYSCONF|PROGRAM|DIRENT|STRTOD_L|DLADDR|DL_|FMEMOPEN|STRTOK_R)|MAJOR_|HAS_SCHED|ALLOW_KCMP|ETIME|_BSD_SOURCE|_FILE_OFFSET)')


def split(c):
    return [a.replace('\\"', '"').strip('"') if not a.startswith('"') else a[1:-1].replace('\\"', '"').replace('\\\\', '\\') for a in re.findall(r'"(?:\\.|[^"\\])*"|\S+', c)]


def main():
    work = Path(sys.argv[1]).resolve() / 'compiler'; work.mkdir(parents=True, exist_ok=True)
    jobs = []
    for row in json.loads((TARGET / 'compile_commands.json').read_text(encoding='utf8')):
        f = (TARGET / row['file']).resolve(); n = f.as_posix(); n = n[n.index('/src/') + 1:] if '/src/' in n else n
        if not n.startswith(WANT) or NO.search(n): continue
        args = [a for a in split(row['command'])[1:] if a.startswith(('-I', '-D', '-std', '-O', '-m', '-f')) and not DROP.match(a) and not re.match(r'-f(PIC|visibility|diagn|data|funct)|--target|-march', a)]
        args = [('-I' + str((TARGET / a[2:]).resolve())) if a.startswith('-I') else a for a in args]
        args = [a for a in args if not re.search(r'orbis-compat|openorbis', a)]
        if os.environ.get('CHECK'): args = [a for a in args if a != '-DNDEBUG']
        obj = work / (n.replace('/', '__') + '.o')
        cc = BIN / ('x86_64-w64-mingw32-clang++.exe' if f.suffix in ('.cpp', '.cc') else 'x86_64-w64-mingw32-clang.exe')
        jobs.append((n, obj, [str(cc), *args, '-g1', '-w', '-ffunction-sections', '-fdata-sections', '-D_USE_MATH_DEFINES', '-DWINDOWS_NO_FUTEX', '-DHAVE_TIMESPEC_GET=1', '-c', str(f), '-o', str(obj)]))

    def one(j):
        n, obj, cmd = j
        if obj.is_file(): return n, 0, ''
        rsp = obj.with_suffix('.rsp'); rsp.write_text('\n'.join('"' + a.replace('\\', '\\\\').replace('"', '\\"') + '"' for a in cmd[1:]), encoding='utf8')
        r = subprocess.run([cmd[0], '@' + str(rsp)], capture_output=True, text=True, errors='replace', cwd=TARGET)
        return n, r.returncode, r.stderr

    bad = []
    with cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2)) as pool:
        for n, code, err in pool.map(one, jobs):
            if code: bad.append((n, next((l for l in err.splitlines() if 'error' in l), err[:200])))
    print(len(jobs), 'files,', len(bad), 'failed')
    (work / 'failed.txt').write_text('\n'.join(f'{n}: {e}' for n, e in bad), encoding='utf8')
    for n, e in bad[:40]: print(n, '|', e[-170:])


if __name__ == '__main__': main()
