"""Execute the real bounded stack walker on supplied PC frames, not a crash."""
from common import *
out=output('sdl3-stack-reference');commands=[];exe=out/'stack-reference.exe'
for label,c in [('compile',[LLVM/'clang.exe','-std=c11','-O2','-static','-DALI_SDL_STACK_REFERENCE','-Dfsync=_commit',
    '-I',HERE/'sdl','-I',ROOT/'native/openjdk',HERE/'sdl/fault_stack.c',HERE/'sdl/fault_stack_reference.c','-o',exe]),
    ('execute',[exe,out/'stack.jsonl'])]:
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path']
frames=json.loads((out/'stack.jsonl').read_text(encoding='utf8'))
assert frames['returnAddresses']==['0x0000000000401111','0x0000000000402222','0x0000000000403333'] and not frames['recoveryAttempted']
report('sdl3-stack-reference-v1.json',dict(schema=1,status='PC_actual_bounded_frame_walker_passed_supplied_frames',
    directory=str(out),commands=commands,frames=bind(out/'stack.jsonl'),
    sources=[bind(HERE/'sdl/fault_stack.c'),bind(HERE/'sdl/fault_stack_reference.c')],
    realPs4FaultGenerated=False,signalContextModified=False,crashRecoveryAttempted=False))
