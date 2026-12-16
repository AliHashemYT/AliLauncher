"""AliLauncher by AliHashemYT. PC check of 2.75: the test of 2.73 (real 26.4 + Fabric + Controlify, every controller settings page)
with the Java classes of the PS4 image and, new,
its own list of system modules. usage: python settings_screen.py"""
from pathlib import Path
import json, shutil, sys
HERE = Path(__file__).resolve().parent
path = HERE.parents[0] / 'mega273/test/settings_screen.py'
text = path.read_text(encoding='utf8')
def once(t, a, b):
    assert t.count(a) == 1, a; return t.replace(a, b)
text = once(text, "str(HERE.parent)]\nimport host as h, sources\n", "str(HERE.parents[1] / 'mega274')]\nimport host as h, sources\nh.console_java = console_java\n")
text = once(text, "mega273-host') / ('old' if OLD else 'new')", "mega275-host') / 'new'")
text = once(text, "sources.merged(h.OUT / 'game25-sources', not OLD)", "merged(sources.sources(), h.OUT / 'game25-sources')")


def merged(files, folder):
    if folder.exists(): shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for name, p in files.items(): shutil.copyfile(p, folder / name)
    return folder


def console_java():
    import host as h
    row = json.loads((h.ROOT / 'artifacts/desktop275.json').read_text(encoding='utf8'))
    names = next(l for l in Path(row['release']['path']).read_text().splitlines() if l.startswith('MODULES=')).split('"')[1].split()
    desktop = h.OUT / 'console-desktop'
    if desktop.exists(): shutil.rmtree(desktop)
    shutil.copytree(Path(row['extracted']) / 'java.desktop', desktop); (desktop / 'module-info.class').unlink()
    linked = Path(row['outputDirectory']) / 'linked'; assert (linked / 'jdk/internal/module/ModuleLoaderMap.class').is_file()
    return ['--patch-module=java.base=' + str(linked), '--limit-modules=' + ','.join(n for n in names if n != 'java.desktop'), '-Xbootclasspath/a:' + str(desktop)]


exec(compile(text, str(path), 'exec'), {'__name__': '__main__', '__file__': str(path), 'merged': merged, 'console_java': console_java})
