"""AliLauncher by AliHashemYT. 2.64 game25.bin: the 2.63 recipe (native/mega263/build_game25.py) with a new boot jar.

Same native sources and gates as 2.63; game25.bin changes only because it hashes the new /app0/game25/boot.jar:
- PipelineCompileLock: PipelineBuilder.compilePipeline runs under one class-wide lock (both native compilers, shaderc
  and Mesa, stay one-at-a-time as the 2.55 max.bg.threads=1 limit made them);
- Game263 raises max.bg.threads to 3 when that lock is installed (Minecraft's worker pool generates and meshes chunks),
  and leaves game25.bin's 1 in place when it is not;
- GameDistances: render/simulation distance 8/6 once per instance (fresh options.txt, or Minecraft's 16/12 defaults).
"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
M263 = HERE.parent / 'mega263'
source = M263 / 'build_game25.py'
text = source.read_text(encoding='utf8')
def once(a, b):
    global text
    assert text.count(a) == 1, a
    text = text.replace(a, b)
once("HERE = Path(__file__).resolve().parent", "HERE = Path(" + repr(str(HERE)) + ")\nM263 = Path(" + repr(str(M263)) + ")")
once("sources = ('Game263.java', 'JnaBootstrapFix.java', 'NetworkStartup247.java')",
     "sources = ('Game263.java', 'JnaBootstrapFix.java', 'NetworkStartup247.java', 'PipelineCompileLock.java', 'GameDistances.java')")
once("    assert 'org/alilauncher/port263/JnaBootstrapFix.class' in entries",
     "    assert 'org/alilauncher/port263/JnaBootstrapFix.class' in entries\n"
     "    assert 'org/alilauncher/port263/PipelineCompileLock.class' in entries and 'org/alilauncher/port263/GameDistances.class' in entries")
once("CHANGED = {'org/alilauncher/port263/Game263.class', 'org/alilauncher/port263/NetworkStartup247.class'}",
     "CHANGED = {'org/alilauncher/port263/Game263.class', 'org/alilauncher/port263/NetworkStartup247.class'}  # base 2.54 classes replaced")
for name in ('receipt25.hpp', 'transaction25.cpp'):
    n = text.count("HERE / '" + name + "'")
    assert n >= 1, name
    text = text.replace("HERE / '" + name + "'", "M263 / '" + name + "'")
once("output('minecraft-game25-263')", "output('minecraft-game25-264')")
once("'alilauncher-game25-v263-'", "'alilauncher-game25-v264-'")
once("(HERE / 'build_game25.py').read_bytes()", "source.read_bytes() + (HERE / 'build_game25.py').read_bytes()\n        + b''.join((HERE / 'game25' / s).read_bytes() for s in sorted(p.name for p in (HERE / 'game25').glob('*.java')))")
once("report('game25-263.json'", "report('game25-264.json'")
once("sources={n: bind(HERE / n) for n in ('receipt25.hpp', 'transaction25.cpp', 'game25/Game263.java', 'game25/JnaBootstrapFix.java', 'game25/NetworkStartup247.java')}",
     "sources={**{n: bind(M263 / n) for n in ('receipt25.hpp', 'transaction25.cpp')}, **{'game25/' + p.name: bind(p) for p in sorted((HERE / 'game25').glob('*.java'))}}")
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source), 'source': source})
