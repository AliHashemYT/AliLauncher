"""Create new editable 1.78 helpers; never change frozen delivered sources."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OLD=ROOT/'native/minecraft-c1-v177'
for name in ['common.py','runtime_v2.c','runtime.h','frame_hooks.c','output_status.c','session.cpp','session_reference.cpp','alloc_status.c','collect_v3.py','collect-all-v3.py','collect-klog.py','evidence.py','test_evidence.py','package-with-runtime.py','package.py','stage.py','reentrant_allocator_reference.c']:
 p=HERE/name;assert not p.exists(),p
 p.write_text((OLD/name).read_text(encoding='utf-8').replace('v177','v178').replace('1.77','1.78'),encoding='utf-8')
for name in ['fps.c','fps.h']:(HERE/name).write_text((ROOT/'native/minecraft-c1-v175'/name).read_text(encoding='utf-8'),encoding='utf-8')
