"""AliLauncher by AliHashemYT. 2.65 game25.bin: the 2.64 recipe (native/mega264/build_game25.py) plus:
- JVM sees the 6 processors the console allows (-XX:ActiveProcessorCount=6, was 4), and Game263 lets
  Minecraft use 4 background workers (max.bg.threads=4, was 3) when the pipeline compile lock is in;
  without the lock game25.bin's max.bg.threads=1 stays.
- a GC + safepoint log next to the other run logs (port25/j25-<run>-gc.log, 1 MiB cap);
- GameSampler in the boot jar: once-a-second thread samples while a world is open, summarised in java.log.
"""
from pathlib import Path
HERE = Path(__file__).resolve().parent
M264 = HERE.parent / 'mega264'
source = M264 / 'build_game25.py'
text = source.read_text(encoding='utf8')
def once(a, b):
    global text
    assert text.count(a) == 1, a
    text = text.replace(a, b)
once("\nHERE = Path(__file__).resolve().parent\nM263 = HERE.parent / 'mega263'\n",
     "\nHERE = Path(" + repr(str(HERE)) + ")\nM263 = HERE.parent / 'mega263'\nM264 = HERE.parent / 'mega264'\n")
once("'PipelineCompileLock.java', 'GameDistances.java')\")",
     "'PipelineCompileLock.java', 'GameDistances.java', 'GameSampler.java')\")")
once("'org/alilauncher/port263/GameDistances.class' in entries\")",
     "'org/alilauncher/port263/GameDistances.class' in entries and 'org/alilauncher/port263/GameSampler.class' in entries\")")
once("output('minecraft-game25-264')", "output('minecraft-game25-265')")
once("'alilauncher-game25-v264-'", "'alilauncher-game25-v265-'")
once("\"source.read_bytes() + (HERE / 'build_game25.py').read_bytes()", "\"source.read_bytes() + (M264 / 'build_game25.py').read_bytes() + (HERE / 'build_game25.py').read_bytes()")
# Native: two more edits to the copied game_main.cpp, after the 2.63 path edits.
NATIVE = '''
    t = edit_once(t, '"-XX:ActiveProcessorCount=4"', '"-XX:ActiveProcessorCount=6"')
    t = edit_once(t, 'static_assert(sizeof(strings)/sizeof(strings[0])+5<=', 'static_assert(sizeof(strings)/sizeof(strings[0])+6<=')
    t = edit_once(t, 'options[count++].optionString=c1log;',
                  'options[count++].optionString=c1log;'
                  'char gclog[450];snprintf(gclog,sizeof(gclog),"-Xlog:gc,safepoint:file=%s-gc.log:uptime,level,tags:filecount=1,filesize=1m",prefix);options[count++].optionString=gclog;')'''
once("once(\"report('game25-263.json'\", \"report('game25-264.json'\")",
     "once(\"report('game25-263.json'\", \"report('game25-264.json'\")\n"
     "once(\"    t = edit_once(t, 'lc_atomic(\\\"/data/ps4java/port263/last-game-error.ini\\\",notice)', 'lc_atomic(\\\"/data/ps4java/port25/last-game-error.ini\\\",notice)')\",\n"
     "     \"    t = edit_once(t, 'lc_atomic(\\\"/data/ps4java/port263/last-game-error.ini\\\",notice)', 'lc_atomic(\\\"/data/ps4java/port25/last-game-error.ini\\\",notice)')\" + " + repr(NATIVE) + ")")
once("report('game25-264.json'", "report('game25-265.json'")
once("+ \")\\nM263 = Path(\" + repr(str(M263)) + \")\")", "+ \")\\nM263 = Path(\" + repr(str(M263)) + \")\\nM264 = Path(\" + repr(str(M264)) + \")\")")
exec(compile(text, str(source), 'exec'), {'__name__': '__main__', '__file__': str(source)})
