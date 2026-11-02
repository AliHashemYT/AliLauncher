from pathlib import Path
HERE=Path(__file__).resolve().parent
t=(HERE/'session_policy.c').read_text().replace('if(phase==4){','if(phase==4||phase==8){');p=HERE/'session_policy_v2.c';assert not p.exists();p.write_text(t)
t=(HERE/'test-policy.py').read_text().replace('minecraft-interactive-policy-v1','minecraft-interactive-policy-v2').replace("HERE/'session_policy.c'","HERE/'session_policy_v2.c'")
p=HERE/'test-policy-v2.py';assert not p.exists();p.write_text(t)
