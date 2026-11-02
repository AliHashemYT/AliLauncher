from pathlib import Path
H=Path(__file__).parent;S=H/'r3';S.mkdir(exist_ok=False)
for p in(H/'r2').iterdir():
 if p.is_file():(S/p.name).write_bytes(p.read_bytes())
p=S/'ui.cpp';t=p.read_text().replace('"JAVA ON PLAYSTATION 4"','"JAVA ON PS4"').replace('"CONTROLLER READY"','"GAMEPAD READY"').replace('"NATIVE PREVIEW 1.85"','"PREVIEW 1.85"');p.write_text(t)
t=(H/'build_v2.py').read_text().replace('native-launcher-build-1.85-v2.json','native-launcher-build-1.85-v3.json').replace("HERE/'r2","HERE/'r3")
(H/'build_final.py').write_text(t)
t=(H/'verify.py').read_text().replace('native-launcher-build-1.85-v2.json','native-launcher-build-1.85-v3.json').replace('native-launcher-reference-1.85-v1.json','native-launcher-reference-1.85-v2.json').replace("HERE/'r2","HERE/'r3")
(H/'verify_final.py').write_text(t)
