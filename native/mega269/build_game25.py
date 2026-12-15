"""AliLauncher by AliHashemYT. 2.69 game25.bin: the 2.67 recipe with the 2.68 edits, plus
- boot jar: ControlifySdlFix (Controlify uses the SDL that Minecraft 26.4 already runs);
- the SDL archive from controller/build_sdl_input.py (correct DualShock button numbers, hand-over to Controlify).
"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
source = HERE.parent / 'mega267' / 'build_game25.py'
text = source.read_text(encoding='utf8')
def once(a, b):
    global text
    assert text.count(a) == 1, a
    text = text.replace(a, b)
once("HERE = Path(__file__).resolve().parent\n", "HERE = Path(" + repr(str(HERE)) + ")\n")
once(r"""'IoPoolCap.java', 'OptionsGuard.java')\")")""",
     r"""'IoPoolCap.java', 'OptionsGuard.java', 'KnotHooks.java', 'ControlifySdlFix.java', 'FabricRoots.java', 'FabricLaunch.java', 'FabricPins.java')\")")""")
once(r"""OptionsGuard.class' in entries\")""",
     r"""OptionsGuard.class' in entries and 'org/alilauncher/port263/FabricLaunch.class' in entries and 'org/alilauncher/port263/KnotHooks.class' in entries and 'org/alilauncher/port263/ControlifySdlFix.class' in entries\")""")
once("output('minecraft-game25-267')", "output('minecraft-game25-269')")
once("'alilauncher-game25-v267-'", "'alilauncher-game25-v269-'")
assert text.count("game25-267.json") == 3
text = text.replace("game25-267.json", "game25-269.json")
# The SDL archive whose DualShock has the right button numbers and hands itself over to Controlify.
once("(ROOT / 'artifacts/sdl-input-266.json')", "Path('G:/OrbisCraft-Builds/controller269/sdl-input/sdl-input-269.json')")
# One more game_main.cpp edit, next to the 2.67 ones.
once(r"""UseDynamicNumberOfCompilerThreads",\\\')""",
     r"""UseDynamicNumberOfCompilerThreads",\\\')\\n    t = edit_once(t, \\\'"-XX:MaxMetaspaceSize=192m",\\\', \\\'"-XX:MaxMetaspaceSize=288m",\\\')""")
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source), 'source': source})
