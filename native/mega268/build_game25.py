"""AliLauncher by AliHashemYT. 2.68 game25.bin: the 2.67 recipe (native/mega267/build_game25.py) plus
- boot jar: KnotHooks, FabricRoots, FabricLaunch, FabricPins (26.4 starts through Fabric Loader by default,
  vanilla fallback after repeated failed starts) and Game263 with the Fabric branch;
- game_main.cpp: -XX:MaxMetaspaceSize=288m (Fabric with Fabric API, Sodium and Controlify used 136 MiB of
  class metadata at the title screen on the PC; 192 MiB left too little for a world). Committed only as used.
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
     r"""'IoPoolCap.java', 'OptionsGuard.java', 'KnotHooks.java', 'FabricRoots.java', 'FabricLaunch.java', 'FabricPins.java')\")")""")
once(r"""OptionsGuard.class' in entries\")""",
     r"""OptionsGuard.class' in entries and 'org/alilauncher/port263/FabricLaunch.class' in entries and 'org/alilauncher/port263/KnotHooks.class' in entries\")""")
once("output('minecraft-game25-267')", "output('minecraft-game25-268')")
once("'alilauncher-game25-v267-'", "'alilauncher-game25-v268-'")
assert text.count("game25-267.json") == 3
text = text.replace("game25-267.json", "game25-268.json")
# One more game_main.cpp edit, next to the 2.67 ones.
once(r"""UseDynamicNumberOfCompilerThreads",\\\')""",
     r"""UseDynamicNumberOfCompilerThreads",\\\')\\n    t = edit_once(t, \\\'"-XX:MaxMetaspaceSize=192m",\\\', \\\'"-XX:MaxMetaspaceSize=288m",\\\')""")
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source), 'source': source})
