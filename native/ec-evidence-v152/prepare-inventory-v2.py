"""Correct the independently verified PkgTool extraction root, retaining the failed attempt."""
from pathlib import Path
import ast,hashlib,json
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
def binding(p):
    p=p.resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
old=HERE/'record-inventory-erratum.py';new=HERE/'record-inventory-erratum-v2.py';assert not new.exists()
text=old.read_text();before='directory=out/label;actual=';after="directory=out/label/('uroot' if label=='extracted' else '');actual=";assert text.count(before)==1;text=text.replace(before,after);ast.parse(text);new.write_text(text)
target=ROOT/'artifacts/runtime-inventory-extraction-root-correction-v1.json';assert not target.exists()
value=dict(schema=1,status='corrected_actual_pkgtool_uroot_path',failedRecipe=binding(old),selectedRecipe=binding(new),failure='AssertionError before report: original attempted extracted/runtime rather than the actual extracted/uroot/runtime',failedAttemptProducedSuccessReport=False,packageChanged=False,checksRemoved=False,inputs=[binding(Path(__file__))])
target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],recipe=str(new))))
