"""AliLauncher by AliHashemYT. PC test of 2.77: compiles compile_shaders.c and links it with the driver's objects.
usage: python link_test.py <work folder>"""
import json, re, subprocess, sys
from pathlib import Path
import build_compiler as b
work = Path(sys.argv[1]).resolve(); out = work / 'compiler'
HERE = Path(__file__).resolve().parent
src = Path(json.loads((b.TARGET / 'compile_commands.json').read_text())[0]['file'])
rsp = (out / 'src__amd__vulkan__radv_shader.c.o').with_suffix('.rsp').read_text(encoding='utf8').splitlines()
keep = [l for l in rsp if l.startswith(('"-I', '"-D', '"-std', '"-m'))]
(work / 'test.rsp').write_text('\n'.join(keep), encoding='utf8')
def run(c):
    r = subprocess.run(list(map(str, c)), capture_output=True, text=True, errors='replace', cwd=b.TARGET)
    return r.returncode, r.stdout + r.stderr
code, err = run([b.BIN / 'x86_64-w64-mingw32-clang.exe', '@' + str(work / 'test.rsp'), '-g1', '-w', '-O1', '-c', HERE / 'compile_shaders.c', '-o', work / 'test.o'])
if code: print(err[:3000]); sys.exit(1)
extra = []
for f in ('log_min.c',):
    if (HERE / f).is_file():
        code, err = run([b.BIN / 'x86_64-w64-mingw32-clang.exe', '-O1', '-w', '-c', HERE / f, '-o', work / (f + '.o')])
        if code: print(err[:2000]); sys.exit(1)
        extra.append(work / (f + '.o'))
(work / 'link.rsp').write_text('\n'.join('"' + p.as_posix() + '"' for p in [work / 'test.o', *extra, *sorted(out.glob('*.o'))]), encoding='utf8')
code, err = run([b.BIN / 'x86_64-w64-mingw32-clang++.exe', '-static', '-Wl,--wrap=malloc', '-Wl,--gc-sections', '-Wl,--stack,16777216', '-Wl,--error-limit=0', '@' + str(work / 'link.rsp'), '-lpsapi', '-o', work / 'compile_shaders.exe'])
(work / 'link.log').write_text(err, encoding='utf8')
names = sorted(set(re.findall(r'undefined symbol: (.*)', err)))
print(code, len(names), 'undefined'); print('\n'.join(names)[:3500]); print('\n'.join(sorted(set(re.findall(r'duplicate symbol: .*', err))))[:600])
