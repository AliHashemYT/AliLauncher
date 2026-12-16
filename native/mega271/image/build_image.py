"""AliLauncher - created and maintained by AliHashemYT. 2.71: the Java 25 image with what Fabric and its mods need.

The 2.57 image had no module java.compiler, and Mixin's first injector needs javax.annotation.processing.Messager: every
Fabric start of 26.4 would have ended there. YACL (which Controlify needs) reads java.awt.Color at its start. Both are
built from the same OpenJDK 25 source as the rest. Color has no ColorSpace and no Paint here: those need the desktop.
Everything that was in the 2.57 image stays byte-identical. Output: receipt artifacts/desktop271.json."""
import json, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'minecraft-263'))
from common import ROOT, JDK, SOURCE, bind, output, report, run, verify_sources
from prepare_jlink_host import prepare


def color(text):
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S); text = re.sub(r'//[^\n]*', '', text)
    text = re.sub(r'import java\.(awt|beans)\.[^\n]*\n', '', text)
    text = text.replace('implements Paint, java.io.Serializable', 'implements java.io.Serializable')
    text = re.sub(r'@ConstructorProperties\([^)]*\)', '', text)
    parts = []; i = 0
    # Members: drop those that name a class of the desktop.
    start = text.index('{', text.index('public class Color')) + 1
    body = text[start:text.rindex('}')]
    while i < len(body):
        j = i; depth = 0
        while j < len(body):
            c = body[j]
            if c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if not depth: break
            elif c == ';' and not depth: break
            j += 1
        parts.append(body[i:j + 1]); i = j + 1
    gone = [p for p in parts if re.search(r'\b(ColorSpace|PaintContext|ColorPaintContext|Transparency|ColorModel)\b', p)]
    keep = [p for p in parts if p not in gone]
    print('Color without:', [' '.join(p.split('{')[0].split())[:90] for p in gone])
    return text[:start] + ''.join(keep) + '\n}\n'


def main():
    verify_sources()
    modules = json.loads((ROOT / 'artifacts/java25-game-modules-v2.json').read_text())['modules']
    prev = json.loads((ROOT / 'artifacts/desktop257.json').read_text()); assert bind(prev['image']['path']) == prev['image']
    old = Path(prev['image']['path']).parents[2]
    out = output('java25-game-modules271'); steps = []

    def checked(label, command):
        row = run(command, out, label, 300); steps.append(row)
        if row['exitCode']: raise RuntimeError(row['log']['path'])
        return Path(row['log']['path']).read_text(encoding='utf8')

    jmods = out / 'jmods'; jmods.mkdir()
    for p in sorted((old / 'jmods').glob('*.jmod')):
        if p.name != 'java.desktop.jmod': shutil.copyfile(p, jmods / p.name)
    legal = old.parents[1]; legal = Path(json.loads((ROOT / 'artifacts/java25-game-modules-v2.json').read_text())['outputDirectory']) / 'legal'
    pack = lambda name, classes: checked('pack-' + name, [JDK / 'jmod.exe', 'create', '--class-path', classes, '--target-platform', 'bsd-amd64', '--legal-notices', legal,
                                                           '--date', '2026-12-16T00:00:00Z', jmods / (name + '.jmod')])
    flags = ['--system', 'none', '--module-path', jmods, '-source', '25', '-target', '25', '-encoding', 'UTF-8', '-proc:none']
    # java.compiler: the whole module, interfaces and small helpers only.
    src = SOURCE / 'src/java.compiler/share/classes'
    compiler = out / 'compiler-classes'
    (out / 'compiler-sources.txt').write_text('\n'.join('"' + p.as_posix() + '"' for p in sorted(src.rglob('*.java')) if p.name != 'package-info.java' and 'snippet-files' not in p.parts))
    checked('compile-java.compiler', [JDK / 'javac.exe', *flags, '-d', compiler, '@' + str(out / 'compiler-sources.txt')])
    pack('java.compiler', compiler)
    # java.desktop: the classes of 2.57 unchanged, java.awt.Color, and the new descriptor.
    desktop = out / 'desktop-classes'; shutil.copytree(old / 'classes', desktop)
    descriptor = out / 'module-info.java'
    descriptor.write_text('module java.desktop { exports java.awt; exports java.beans; exports java.awt.font; exports javax.sound.sampled; }\n')
    source = out / 'Color.java'; source.write_text(color((SOURCE / 'src/java.desktop/share/classes/java/awt/Color.java').read_text(encoding='utf8')), encoding='utf8')
    before = {p.relative_to(desktop): p.read_bytes() for p in desktop.rglob('*.class') if p.name != 'module-info.class'}
    checked('compile-java.desktop', [JDK / 'javac.exe', *flags, '--patch-module', 'java.desktop=' + str(desktop), '-d', desktop, descriptor, source])
    assert all((desktop / n).read_bytes() == b for n, b in before.items())
    pack('java.desktop', desktop)

    patch = prepare(out, checked); image = out / 'image'
    checked('link-target-image', [JDK / 'jlink.exe', '-J--patch-module=java.base=' + str(patch), '--module-path', jmods, '--add-modules', ','.join([*modules, 'java.compiler']),
                                  '--output', image, '--endian', 'little', '--disable-plugin', 'generate-jli-classes', '--no-man-pages', '--no-header-files'])
    file = image / 'lib/modules'
    checked('verify-image', [JDK / 'jimage.exe', 'verify', file])
    trees = {}
    for label, path in (('old', prev['image']['path']), ('new', file)):
        trees[label] = out / ('extracted-' + label); checked('extract-' + label, [JDK / 'jimage.exe', 'extract', '--dir', trees[label], path])
    files = {k: {p.relative_to(t).as_posix(): p.read_bytes() for p in t.rglob('*') if p.is_file()} for k, t in trees.items()}
    lost = set(files['old']) - set(files['new']); added = sorted(set(files['new']) - set(files['old']))
    changed = sorted(n for n in files['old'] if n in files['new'] and files['old'][n] != files['new'][n])
    print('changed', changed, 'added', len(added)); assert not lost
    assert all(n.startswith('java.compiler/') or n == 'java.desktop/java/awt/Color.class' for n in added), added
    assert all(n == 'java.desktop/module-info.class' or n.startswith('java.base/jdk/internal/module/SystemModules') or n.startswith('java.base/jdk/internal/') for n in changed), changed
    for need in ('java.compiler/javax/annotation/processing/Messager.class', 'java.desktop/java/awt/Color.class'): assert need in added
    # What else comes with the image on the console (lib/security, conf, release, tzdb.dat).
    side = sorted(p.relative_to(image).as_posix() for p in image.rglob('*') if p.is_file() and 'legal' not in p.parts)
    report('desktop271.json', dict(image=bind(file), release=bind(image / 'release'), base=prev['image'], added=added, changed=changed, side=side, extracted=str(trees['new']), outputDirectory=str(out),
                                   commands=steps, physicalTested=False))


if __name__ == '__main__': main()
