"""Preserve the frozen162 receiver; correct only its self-binding check in v3."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
old=ROOT/'native/gpu/window-delivery-v162/record-v2.py'
new=old.with_name('record-v3.py');assert not new.exists()
d=json.loads((ROOT/'artifacts/gpu-window-delivery-1.62.json').read_text())
assert binding(old)==d['receiver']
t=old.read_text();a="binding(Path(__file__).with_name('record.py'))";assert t.count(a)==1
new.write_text(t.replace(a,"binding(Path(__file__).with_name('record-v2.py'))"))
report=ROOT/'artifacts/minecraft-console-receiver-1.62-v3.json';assert not report.exists()
report.write_text(json.dumps(dict(schema=1,status='frozen_receiver_self_binding_correction',previous=binding(old),receiver=binding(new),source=binding(__file__),difference='Only self-binding names the frozen record-v2.py, matching delivery; all retrieval and validation code unchanged.',consoleEvidence=False),indent=2)+'\n')
print(str(new))
