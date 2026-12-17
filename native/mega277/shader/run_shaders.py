"""AliLauncher by AliHashemYT. usage: python run_shaders.py <compile_shaders.exe> <folder with .spv>   exit 1 if a shader crashes"""
import concurrent.futures as cf, collections, subprocess, sys
from pathlib import Path
exe, folder = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
def one(f):
    try: r = subprocess.run([str(exe), f.name], cwd=folder, capture_output=True, text=True, errors='replace', timeout=120); return f.name, r.returncode, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired: return f.name, 'timeout', '', ''
with cf.ThreadPoolExecutor(8) as p: rows = list(p.map(one, sorted(folder.glob('*.spv'))))
bad = [r for r in rows if r[1]]
print('shaders', len(rows), 'good', len(rows) - len(bad), collections.Counter(r[2].split()[-1] for r in rows if not r[1]))
for n, c, o, e in bad[:12]: print(n, hex(c) if isinstance(c, int) else c, o[-60:], '|', e[-300:])
sys.exit(bool(bad))
