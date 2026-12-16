"""AliLauncher - created and maintained by AliHashemYT. 2.71: the parts of the start screen that game25.bin and
game263.bin share: compiling ali_splash.c, the VideoOut hook in video_trace.c and the edits of game_main.cpp."""
from pathlib import Path
import shutil, sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'native/launcher-v251'))
from common import bind, run
FONT_H = Path('G:/OrbisCraft-Builds/alilauncher-frontend269/run-20261215T202504986866Z/frontend-source/core/font.h')
TRACE = ROOT / 'native/gpu/window-v116/video_trace.c'
SOURCES = ('ali_splash.c', 'ali_splash.h')


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def at(command, ending, new):
    """Replaces the one argument that ends so; returns its place."""
    hits = [n for n, a in enumerate(command) if a.replace('\\', '/').endswith(ending)]
    assert len(hits) == 1, (ending, hits)
    command[hits[0]] = str(new)
    return hits[0]


def objects(out, graphics_command, steps):
    """graphics_command: the recorded compile of game-graphics.c (same compiler, SDK and flags)."""
    for name in SOURCES: shutil.copyfile(HERE / name, out / name)
    shutil.copyfile(FONT_H, out / 'font.h')
    text = once(TRACE.read_text(encoding='utf8'), '    ps4java_gpu_trace("window-video-before-open",0,0);\n',
                '    {int ali_splash_end(int);int closed=ali_splash_end(1);ps4java_gpu_trace("splash-release",0,closed);} /* the start screen hands the display over */\n'
                '    ps4java_gpu_trace("window-video-before-open",0,0);\n')
    (out / 'video_trace_271.c').write_text(text, encoding='utf8')
    for name in ('ali_splash', 'video_trace_271'):
        cmd = list(graphics_command)
        cmd[1:1] = ['-I', str(out), '-I', str(TRACE.parent)]
        cmd[cmd.index('-c') + 1] = str(out / (name + '.c')); cmd[cmd.index('-o') + 1] = str(out / (name + '.o'))
        steps.append(run(cmd, out, 'compile-' + name.replace('_', '-')))


def link_objects(link, out):
    place = at(link, '/video_trace.c.o', out / 'video_trace_271.o')
    link.insert(place + 1, str(out / 'ali_splash.o'))


def main_edits(t, start):
    """The same calls in both game_main.cpp files. start: the C++ line that opens the start screen."""
    t = once(t, '#include "early.h"\n', '#include "early.h"\n#include "ali_splash.h"\n')
    t = once(t, '    ali25_early_selected(name,value);\n', '    ali25_early_selected(name,value);ali_splash_stage(name,value);\n')
    t = once(t, 'event("experimental-instance-transaction",code);if(code)finish();\n', 'event("experimental-instance-transaction",code);if(code)finish();\n    ' + start + '\n')
    t = once(t, '{sceKernelUsleep(1000000);if(++heartbeat%15==0){', '{sceKernelUsleep(50000);ali_splash_tick();if(++heartbeat%300==0){')
    return once(t, 'ali263_process_exit(int result){event("actual-process-exit",result);', 'ali263_process_exit(int result){event("actual-process-exit",result);event("splash-end",ali_splash_end(0));')


def sources(): return {n: bind(HERE / n) for n in (*SOURCES, 'splash_build.py')} | {'video_trace.c': bind(TRACE), 'font.h': bind(FONT_H)}


NEED = (b'splash-release', b'splash-start', b'/app0/launcher/font.bin', b'Loading Minecraft', b'Starting %s')
SYMBOLS = ('ali_splash_start', 'ali_splash_stage', 'ali_splash_files', 'ali_splash_progress', 'ali_splash_tick', 'ali_splash_end', '__wrap_sceVideoOutOpen')
