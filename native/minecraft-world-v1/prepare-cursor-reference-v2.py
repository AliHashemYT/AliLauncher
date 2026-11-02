from pathlib import Path
HERE=Path(__file__).resolve().parent
p=HERE/'CursorGpuReferenceV2.java';assert not p.exists();t=(HERE/'CursorGpuReference.java').read_text().replace('public final class CursorGpuReference','public final class CursorGpuReferenceV2')
t=t.replace('glClear(GL_COLOR_BUFFER_BIT);glEnable(GL_SCISSOR_TEST);','glClear(GL_COLOR_BUFFER_BIT);int background=pixel(1,1);glEnable(GL_SCISSOR_TEST);')
t=t.replace('(pixel(1,1)>>>8)==0x334d66','pixel(1,1)==background');p.write_text(t)
p=HERE/'cursor_reference_v2.c';assert not p.exists();p.write_text((HERE/'cursor_reference.c').read_text().replace('Java_CursorGpuReference_draw','Java_CursorGpuReferenceV2_draw'))
p=HERE/'test-cursor-v2.py';assert not p.exists();p.write_text((HERE/'test-cursor.py').read_text().replace('minecraft-cursor-gl-reference-v1','minecraft-cursor-gl-reference-v2').replace('CursorGpuReference','CursorGpuReferenceV2').replace("HERE/'cursor_reference.c'","HERE/'cursor_reference_v2.c'"))
