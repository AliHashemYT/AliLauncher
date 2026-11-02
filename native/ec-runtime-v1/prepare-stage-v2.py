"""Use the completed freezer proof's actual filename; preserve generated stage recipe."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'native/gpu/window-delivery-v152'
def binding(p):
    p=p.resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
original=HERE/'stage.py';target=HERE/'stage-v2.py';assert not target.exists()
before="ROOT/'artifacts/gpu-freeze-reference-1.52-ancestor151.json'";after="ROOT/'artifacts/gpu-freeze-reference-1.51-ancestor151.json'"
text=original.read_text();assert text.count(before)==1;text=text.replace(before,after);ast.parse(text);target.write_text(text)
report=ROOT/'artifacts/ec-freezer-proof-name-correction-v1.json';assert not report.exists()
value=dict(schema=1,status='selected_existing_completed_freezer_proof_filename',previousRecipe=binding(original),selectedRecipe=binding(target),completedProof=binding(ROOT/'artifacts/gpu-freeze-reference-1.51-ancestor151.json'),freezerImplementationChanged=False,proofRepeated=False,consoleTested=False,inputs=[binding(Path(__file__))],scope='Generated freezer test used the151 ancestor in its output label. It exercises the actual152/freezer implementation. New stage recipe selects that completed, bound five-case proof; no validation or freeze behavior removed.')
report.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],stage=str(target))))
