from pathlib import Path
HERE=Path(__file__).resolve().parent
p=HERE/'permission_reference_v2.c';assert not p.exists();p.write_text((HERE/'permission_reference.c').read_text().replace('_Alignas(16384)','_Alignas(8192)'))
p=HERE/'test-permission-v2.py';assert not p.exists();p.write_text((HERE/'test-permission.py').read_text().replace('minecraft-execution-permission-reference-v1','minecraft-execution-permission-reference-v2').replace("HERE/'permission_reference.c'","HERE/'permission_reference_v2.c'"))
