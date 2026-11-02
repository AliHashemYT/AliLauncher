"""Exercise the exact presentation observer with typed PC firmware responses."""
from common import *
out=output('sdl3-video-observer-reference');commands=[]
sources=[ROOT/'native/gpu/window-reference-v116/video.c',ROOT/'native/gpu/window-v116/video_trace.c']
exe=out/'video-reference.exe'
for label,c in [('compile',[LLVM/'clang.exe','-std=gnu11','-O1','-Wall','-Wextra','-Werror',
    '-DPS4JAVA_GPU_VIDEO_REFERENCE=1','-idirafter',SDK/'include',*sources,'-static','-lpthread','-o',exe]),('execute',[exe])]:
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path']
result=json.loads(Path(commands[-1]['log']['path']).read_text(encoding='utf8'))
assert result['status']=='passed_typed_video_forwarding_reference' and result['consoleTested'] is False
report('sdl3-video-observer-reference-v1.json',dict(schema=1,status='PC_actual_observer_with_supplied_firmware_responses_passed',
    result=result,commands=commands,sources=[bind(p) for p in sources],
    testScope='actual forwarding, exact/stale/delayed flip IDs, native errors, timeouts, buffer ownership and canaries; not PS4 output'))
