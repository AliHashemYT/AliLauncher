"""Finish UTF8 root handoff after the already-qualified upload; no rewriting receipts."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-socket-handoff-1.58.json';assert not target.exists()
 qp=ROOT/'artifacts/minecraft-socket-delivery-1.58.json';q=json.loads(qp.read_text(encoding='utf-8'));assert q['status']=='missing_socket_native_repair_uploaded_pending_manual_game_test'
 dp=ROOT/'artifacts/gpu-window-delivery-1.58.json';d=json.loads(dp.read_text(encoding='utf-8'));assert binding(dp)==q['delivery'] and d['transferVerified']
 for k in ('preservationIndex','packageReport','sessionReport','receiver'):assert binding(d[k]['path'])==d[k]
 for k in ('deliveryDoc','buildDoc','sourceJsseDoc'):assert binding(q[k]['path'])==q[k]
 index=json.loads(Path(d['preservationIndex']['path']).read_text(encoding='utf-8'));originals={str(Path(r['originalPath']).resolve()) for r in index['files']}
 paths=[ROOT/'README.md',ROOT/'docs/agent-handoff.md'];assert not originals&{str(p.resolve()) for p in paths}
 source=HERE/'record-delivery.py';tree=ast.parse(source.read_text(encoding='utf-8'));updates=[ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='current'];assert len(updates)==2
 before=[binding(p) for p in paths]
 for p,head,text in zip(paths,['# Orbis Java Launcher\n','# Continuation and release handoff\n'],updates):
  old=p.read_text(encoding='utf-8');assert old.startswith(head) and text not in old
  p.write_text(head+text+old[len(head):],encoding='utf-8')
 result=dict(schema=1,status='uploaded_delivery_qualified_and_utf8_handoff_updated',delivery=binding(dp),qualification=binding(qp),source=binding(__file__),previousQualifier=binding(source),rootFilesExcludedFromPreservation=True,before=before,after=[binding(p) for p in paths],sourceOfCorrection='Original qualifier verified delivery/evidence and wrote immutable receipt/doc, then its default cp1252 read failed on existing UTF8 README. This revision uses explicit UTF8 and completes only the excluded root updates.',nativePlay=False,consoleTitleVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
