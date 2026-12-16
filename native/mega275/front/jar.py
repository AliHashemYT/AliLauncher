"""AliLauncher - created and maintained by AliHashemYT. 2.75: the launcher jar of 2.71 with the crash report and the update check (2.74), and a quick
check of the installed 1.20.1 files at start."""
import re, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import bind
sys.path.insert(0, str(HERE.parents[1] / 'mega271/services'))
import services_jar
from changes import once
JAVA = HERE.parent / 'services/java'


def build(front, out, steps):
    base = Path(front['jar']['path']); assert bind(base) == front['jar']
    src = out / 'jar-src'; src.mkdir()
    worker = Path(front['outputDirectory']) / 'jar-src/LauncherServicesWorker.java'
    steps.append(services_jar.compile_java([worker], base, out / 'jar-control', out, 'compile-launcher-jar-control'))
    t = worker.read_text(encoding='utf8')
    t = once(t, 'AliLauncher/2.71 (+', 'AliLauncher/2.75 (+')
    # The check of 1.20.1 at the start goes through CheckedFiles, until the first job.
    t = once(t, '    static String hash(Path path,String algorithm)throws Exception{', '    static String hash(Path path,String algorithm)throws Exception{return CheckedFiles.hash(path,algorithm);}\n    static String hashFile(Path path,String algorithm)throws Exception{')
    t, n = re.subn(r'(\n    (?:public )?LauncherServicesWorker\(Path [^)]*Path [^)]*\)\s*(?:throws \w+\s*)?\{)(?!\s*this\()', r'\1CheckedFiles.end();', t); assert n == 1, n
    t = once(t, '"github.com",', '"github.com","api.github.com",')
    t = once(t, '        if(action.equals("network.probe"))', '        if(action.equals("crash.check"))return new CrashReport(this).check(q);\n'
             '        if(action.equals("app.update"))return AppUpdate.check(this,q);\n        if(action.equals("network.probe"))')
    (src / worker.name).write_text(t, encoding='utf8')
    new = sorted(JAVA.rglob('*.java'))
    steps.append(services_jar.compile_java([src / worker.name, *new], base, out / 'jar-classes', out, 'compile-launcher-jar-275'))
    read = lambda d: {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob('*.class')}
    was, now = read(out / 'jar-control'), read(out / 'jar-classes')
    jar = out / 'ps4-real-minecraft-launch.jar'
    with zipfile.ZipFile(base) as old, zipfile.ZipFile(jar, 'w') as z:
        names = old.namelist()
        assert all(old.read(n) == b for n, b in was.items()), 'the sources are not those of the shipped classes'
        added = sorted(set(now) - set(names)); allowed = {p.stem for p in new}
        assert not set(was) - set(now) and all(n.rsplit('/', 1)[1][:-6].split('$')[0] in allowed for n in added), added
        changed = sorted(n for n in now if n not in names or old.read(n) != now[n])
        for info in old.infolist(): z.writestr(info, now.get(info.filename, old.read(info.filename)))
        for n in added:
            info = zipfile.ZipInfo(n, (2026, 12, 16, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; z.writestr(info, now[n])
    return bind(jar), changed
