"""AliLauncher by AliHashemYT. 2.67 game25.bin: the 2.66 recipe plus
- boot jar: IoPoolCap (at most 4 threads each in Minecraft's IO-Worker and Download pools) and OptionsGuard
  (every launch: Realms notifications off, render distance at most 12, simulation distance at most 8);
- game_main.cpp: no C1 jit+compilation log (it filled the 1 MiB vm.log within a minute), vm.log cap 8 MiB,
  os+thread at info level, -XX:-UseDynamicNumberOfCompilerThreads.
2.66 on top of the 2.64 recipe (native/mega264/build_game25.py):
- the SDL archive from build_sdl_input.py (Shift/Ctrl/Alt reach Minecraft);
- boot jar: Netty and common-pool threads capped at 2, CrashWatchdog (exit to the launcher 90 s after a crash
  report if the game hangs). Same JVM options as 2.64 (4 processors, max.bg.threads=3); no 2.65 sampler.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
M264 = HERE.parent / 'mega264'
source = M264 / 'build_game25.py'
text = source.read_text(encoding='utf8')
sdl = json.loads((ROOT / 'artifacts/sdl-input-266.json').read_text(encoding='utf8'))
def once(a, b):
    global text
    assert text.count(a) == 1, a
    text = text.replace(a, b)
once("\nHERE = Path(__file__).resolve().parent\nM263 = HERE.parent / 'mega263'\n",
     "\nHERE = Path(" + repr(str(HERE)) + ")\nM263 = HERE.parent / 'mega263'\n")
once("'PipelineCompileLock.java', 'GameDistances.java')\")",
     "'PipelineCompileLock.java', 'GameDistances.java', 'CrashWatchdog.java', 'IoPoolCap.java', 'OptionsGuard.java')\")")
once("'org/alilauncher/port263/GameDistances.class' in entries\")",
     "'org/alilauncher/port263/GameDistances.class' in entries and 'org/alilauncher/port263/CrashWatchdog.class' in entries and 'org/alilauncher/port263/IoPoolCap.class' in entries and 'org/alilauncher/port263/OptionsGuard.class' in entries\")")
once("output('minecraft-game25-264')", "output('minecraft-game25-267')")
once("'alilauncher-game25-v264-'", "'alilauncher-game25-v267-'")
once("\"source.read_bytes() + (HERE / 'build_game25.py').read_bytes()",
     "\"source.read_bytes() + (HERE / 'build_game25.py').read_bytes() + bytes.fromhex(" + repr(sdl['archive']['sha256']) + ")")
# Link the 2.66 SDL archive instead of the 2.62 one.
SWAP = ("    link = list(cmds['link-game263'])\\n"
        "    _sdl = [a for a in link if Path(a).name == 'libsdl3-game263.a']\\n"
        "    assert len(_sdl) == 1 and Path(_sdl[0]) == Path(" + repr(sdl['baseArchive']['path'].replace(chr(92), '/')) + ")\\n"
        "    link[link.index(_sdl[0])] = " + repr(sdl['archive']['path'].replace(chr(92), '/')))
text = text.replace("exec(compile(text, str(source)",
    "once(\"    link = list(cmds['link-game263'])\", \"" + SWAP + "\")\nexec(compile(text, str(source)", 1)
once("report('game25-264.json'", "report('game25-267.json'")
once('once("report(\'game25-263.json\'", "report(\'game25-267.json\'")', 'once("report(\'game25-263.json\'", "report(\'game25-267.json\'")\nonce(\'    t = edit_once(t, \\\'lc_atomic("/data/ps4java/port263/last-game-error.ini",notice)\\\', \\\'lc_atomic("/data/ps4java/port25/last-game-error.ini",notice)\\\')\', \'    t = edit_once(t, \\\'lc_atomic("/data/ps4java/port263/last-game-error.ini",notice)\\\', \\\'lc_atomic("/data/ps4java/port25/last-game-error.ini",notice)\\\')\\n    t = edit_once(t, \\\'vmBytes+count<=1024*1024\\\', \\\'vmBytes+count<=8*1024*1024\\\')\\n    t = edit_once(t, \\\'"-Xlog:os+thread=debug,class+init=warning:file=\\\', \\\'"-Xlog:os+thread=info,class+init=warning:file=\\\')\\n    t = edit_once(t, \\\'options[count++].optionString=c1log;\\\', \\\'(void)c1log;\\\')\\n    t = edit_once(t, \\\'"-XX:CICompilerCount=2",\\\', \\\'"-XX:CICompilerCount=2","-XX:-UseDynamicNumberOfCompilerThreads",\\\')\')')
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source), 'source': source})
