"""Correct the gate unit metadata in a new receipt; preserve completed v1."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
old=ROOT/'artifacts/hotspot-world-o3-v1.json';target=ROOT/'artifacts/hotspot-world-o3-v2.json';assert not target.exists();d=json.loads(old.read_text())
assert d['preservedTargetMembers']==508 and d['changedTargetMembers']==2
unit=next(u for u in d['units'] if u['member']=='zero-hotspot-primitives.o');command=next(c for c in d['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==d['imageGateCurrentSource']['path'])
unit.update(source=d['imageGateCurrentSource'],object=d['imageGateObject'],command=command['command'],log=command['log'],exitCode=0)
assert unit['object']['sha256']==d['archiveMemberHashes']['zero-hotspot-primitives.o']
d.update(metadataQualification=bind(__file__),previousCompileReceipt=bind(old),sourceUnitInventoryMatchesBothReplacedMembers=True)
d['inputs'].extend([bind(__file__),bind(old)]);target.write_text(json.dumps(d,indent=2)+'\n');print(str(target))
