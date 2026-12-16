"""AliLauncher - created and maintained by AliHashemYT. 2.71: java.scripting.jar for /app0/runtime/launcher-modules.
log4j 2.8.1 (Minecraft 1.13 to 1.16.5) asks for javax.script.ScriptEngineManager when it starts, and no module of the
packaged Java 17 had it: each of those versions ended at its first log line. Built from the OpenJDK 17 source like its
neighbours in that folder. usage: python build_scripting.py"""
from pathlib import Path
import sys, zipfile
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'launcher-v251'))
from common import ROOT, JDK, bind, output, report, run
JMODS = Path('D:/PS4-Java-Builds/java-minecraft-world-image-v3/run-20261021T100349518405Z/jmods')


def main():
    out = output('java17-scripting271'); steps = []
    source = ROOT / '.deps/openjdk17-bsd/src/java.scripting/share/classes'
    files = sorted(p for p in source.rglob('*.java') if p.name != 'package-info.java'); assert files
    steps.append(run([JDK / 'javac.exe', '--system', 'none', '--module-path', JMODS, '-implicit:none', '-XDstringConcat=inline', '-proc:none', '-encoding', 'UTF-8', '-d', out / 'classes', *files], out, 'compile'))
    jar = out / 'java.scripting.jar'
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted((out / 'classes').rglob('*.class')):
            info = zipfile.ZipInfo(p.relative_to(out / 'classes').as_posix(), (2026, 12, 16, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    names = zipfile.ZipFile(jar).namelist(); assert 'module-info.class' in names and 'javax/script/ScriptEngineManager.class' in names
    report('scripting271.json', dict(jar=bind(jar), packagePath='runtime/launcher-modules/java.scripting.jar', sources=[bind(p) for p in files], commands=steps, physicalTested=False))


if __name__ == '__main__': main()
