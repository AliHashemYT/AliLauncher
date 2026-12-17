"""AliLauncher - created and maintained by AliHashemYT. 2.79: the Java 25 VM of 26.x with the optimizing compiler (C2) and the parallel collector.

Every unit of the VM in game25.bin of 2.78 is compiled again from its own source with the same flags, except COMPILER2 and PARALLELGC are on, so all
parts agree on the layout of their data. The units a VM without C2 leaves out (opto, libadt, gc/parallel, gc/shared/c2 and the tables ADLC writes) are
added. One change to OpenJDK's source, from the open port CyreneLauncher/orbis-openjdk (GPLv2 with Classpath Exception): all MethodData share one lock,
because each Mutex keeps a pthread mutex and condition from a small fixed pool of the PS4. usage: python build_vm.py [run folder to continue]"""
import hashlib, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'; SOURCE = ROOT / '.deps/openjdk25-freebsd'
HS = SOURCE / 'src/hotspot'; BUILDS = Path('D:/PS4-Java-Builds/java25-c2'); DROP = {'-DCLIENT', '-DINCLUDE_PARALLELGC=0', '-DCOMPILER2'}
LOCK = ('Mutex* MethodData::extra_data_lock() {\n', '''Mutex* MethodData::extra_data_lock() {
  // AliLauncher: one lock for every MethodData. Taken while DumpTimeTable_lock (nosafepoint) may be held, as the lock it replaces.
  static Mutex* volatile shared = nullptr;
  Mutex* only = Atomic::load_acquire(&shared);
  if (only == nullptr) {
    Mutex* created = new Mutex(Mutex::nosafepoint-1, "MDOExtraData_shared_lock");
    only = Atomic::cmpxchg(&shared, (Mutex*)nullptr, created);
    if (only == nullptr) { only = created; } else { delete created; }
  }
  return only;
}
static Mutex* ali279_unused_mdo_lock_body(Mutex* volatile& _extra_data_lock) {
''')


def bind(p):
    p = Path(p).resolve()
    with p.open('rb') as f: return dict(path=str(p), bytes=p.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def commands(members):
    """The compile command of every member of the VM archive, found by the hash of its object in the receipts."""
    names = {h: n for n, h in members.items()}; found = {}
    def walk(o):
        if isinstance(o, dict):
            c = o.get('command')
            if isinstance(c, list) and '-c' in c and '-o' in c:
                at = o.get('object'); h = at.get('sha256') if isinstance(at, dict) else None; p = Path(c[c.index('-o') + 1])
                if h is None and p.name in members and p.is_file(): h = hashlib.sha256(p.read_bytes()).hexdigest()
                if h in names: found.setdefault(names[h], c)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    for f in sorted((ROOT / 'artifacts').glob('*.json')):
        if any(k in f.name for k in ('java25', '263', 'game25')): walk(json.loads(f.read_text(encoding='utf8')))
    return found


def main():
    BUILDS.mkdir(exist_ok=True); out = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILDS / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(exist_ok=True); print(out, flush=True)
    base = json.loads((ROOT / 'artifacts/game25-278.json').read_text(encoding='utf8')); link = next(s['command'] for s in base['commands'] if Path(s['log']['path']).stem == 'link-game25')
    archive = next(a for a in link if 'hotspot25' in a); old = out / 'members'; old.mkdir(exist_ok=True); subprocess.run([LLVM / 'llvm-ar.exe', 'x', '--output', old, archive], check=True)
    members = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in old.iterdir()}; known = commands(members); kept = sorted(set(members) - set(known)); assert kept == ['direct_heap.o', 'orbis_heap.o'], kept
    run = lambda c, label: subprocess.run(list(map(str, c)), cwd=out, stdout=(out / (label + '.log')).open('wb'), stderr=subprocess.STDOUT).returncode
    # ADLC: the x86 instruction tables of C2
    gen = out / 'generated'; ad = gen / 'adfiles'; ad.mkdir(parents=True, exist_ok=True); adlc = out / 'adlc.exe'
    if not adlc.is_file():
        assert not run([LLVM / 'clang++.exe', '-std=c++17', '-O2', '-static', '-DAMD64', '-DASSERT', '-I', HS / 'share', *sorted((HS / 'share/adlc').glob('*.cpp')), HS / 'share/opto/opcodes.cpp', '-o', adlc], 'adlc')
        (ad / 'all.ad').write_bytes(b'\n'.join((HS / 'cpu/x86' / n).read_bytes() for n in ('x86_64.ad', 'x86.ad')))
        assert not run([adlc, '-q', '-T', '-D_ALLBSD_SOURCE=1', '-D_BSDONLY_SOURCE', '-DAMD64=1', '-D_LP64=1', ad / 'all.ad', '-c%s' % (ad / 'ad_x86.cpp'), '-h%s' % (ad / 'ad_x86.hpp'), '-a%s' % (ad / 'dfa_x86.cpp'), '-v%s' % (ad / 'adGlobals_x86.hpp')], 'ad-tables')
    patched = out / 'methodData.cpp'; text = (HS / 'share/oops/methodData.cpp').read_text(encoding='utf8'); assert text.count(LOCK[0]) == 1; patched.write_text(text.replace(*LOCK), encoding='utf8')
    sample = known['share-oops-method.o']; jobs = {}
    def command(c, source, obj):
        new = [a for a in c[:c.index('-c')] if a not in DROP]; new = ['-DJVM_VARIANT="server"' if a == '-DJVM_VARIANT="client"' else '-DVERSION_VM_INFO="C1 C2 ParallelGC"' if a.startswith('-DVERSION_VM_INFO=') else a for a in new]
        if Path(c[0]).stem == 'clang++': new += ['-DCOMPILER2', '-DINCLUDE_PARALLELGC=1', '-I', str(gen), '-I', str(ad)]
        return new + ['-c', str(source), '-o', str(obj)]
    for name, c in known.items(): jobs[name] = command(c, patched if name == 'share-oops-methodData.o' else c[c.index('-c') + 1], out / 'o' / name)
    extra = [p for d in ('share/opto', 'share/libadt', 'share/gc/shared/c2', 'share/gc/parallel', 'cpu/x86/gc/parallel', 'cpu/x86/gc/shared/c2') for p in (HS / d).glob('*.cpp')]
    extra += [HS / 'share/ci/bcEscapeAnalyzer.cpp', HS / 'share/ci/ciTypeFlow.cpp', *(HS / 'cpu/x86').glob('c2_*.cpp'), *(HS / 'cpu/x86').glob('runtime_*.cpp'), *ad.glob('*.cpp')]
    for p in extra:
        name = (p.relative_to(HS).as_posix() if p.is_relative_to(HS) else 'ad/' + p.name).replace('/', '-')[:-4] + '.o'
        if name not in jobs and 'x86_32' not in name: jobs[name] = command(sample, p, out / 'o' / name)
    (out / 'o').mkdir(exist_ok=True); print(len(jobs), 'units', flush=True); done = [0]
    def one(item):
        name, c = item; obj = Path(c[-1]); log = obj.with_suffix('.log'); stamp = obj.with_suffix('.cmd'); line = '\n'.join(c)
        if not (obj.is_file() and stamp.is_file() and stamp.read_text(encoding='utf8') == line):
            with log.open('wb') as f: code = subprocess.run(c, cwd=out, stdout=f, stderr=subprocess.STDOUT).returncode
            if code: print('FAILED', name, flush=True); return dict(command=c, exitCode=code, log=bind(log))
            stamp.write_text(line, encoding='utf8')
        done[0] += 1
        if done[0] % 50 == 0: print(done[0], flush=True)
        return dict(command=c, exitCode=0, source=bind(c[-3]), object=bind(obj))
    with ThreadPoolExecutor(9) as pool: rows = list(pool.map(one, sorted(jobs.items())))
    bad = [r for r in rows if r['exitCode']]; print('failed', len(bad), flush=True)
    if bad: sys.exit(1)
    made = out / 'libhotspot25-c2.a'; made.unlink(missing_ok=True); rsp = out / 'archive.rsp'; rsp.write_text('\n'.join('"%s"' % p.replace('\\', '/') for p in [r['object']['path'] for r in rows] + [str(old / k) for k in kept]), encoding='utf8')
    subprocess.run([LLVM / 'llvm-ar.exe', 'rcs', made, '@%s' % rsp], check=True)
    receipt = dict(schema=1, status='java25_vm_c1_c2_serial_parallel', outputDirectory=str(out), base=bind(archive), archive=bind(made), recipe=bind(__file__), kept=[bind(old / k) for k in kept], generated=[bind(p) for p in sorted(ad.iterdir())], units=rows, physicalTested=False)
    (ROOT / 'artifacts/java25-c2-vm279.json').write_text(json.dumps(receipt, indent=1), encoding='utf8'); print('JAVA25_C2_VM_BUILT', made, flush=True)


if __name__ == '__main__': main()
