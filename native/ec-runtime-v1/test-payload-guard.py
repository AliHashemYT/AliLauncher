"""Execute the actual old/new inventory guard expressions against component sets."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'native/gpu/window-delivery-v152'
def binding(p):
    p=p.resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def guard(path):
    tree=ast.parse(path.read_text());calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='require' and len(n.args)==2 and isinstance(n.args[1],ast.Constant) and 'Java runtime payloads required' in str(n.args[1].value)]
    assert len(calls)==1
    return compile(ast.Expression(calls[0].args[0]),str(path),'eval')
def main():
    target=ROOT/'artifacts/ec-payload-guard-reference-v152.json';assert not target.exists()
    old=HERE/'stage-v2.py';new=HERE/'stage-v3.py';before=guard(old);after=guard(new)
    pp=ROOT/'artifacts/gpu-java-package-1.52.json';p=json.loads(pp.read_text());actual=set(p['runtimePayloads']);targets={x['target'] for x in p['packageValidation']['files']};assert len(actual)==60 and 'runtime/ps4-ec-runtime-probe.jar' in actual
    def evaluate(code,required=actual,declared=actual,staged=targets):
        return eval(code,{'__builtins__':{'len':len,'set':set}},{'runtime_targets':required,'report':dict(runtimePayloads={k:None for k in declared}),'targets':staged})
    assert not evaluate(before) and evaluate(after);checks=2
    for name in actual:
        for position in range(3):
            args=[set(actual),set(actual),set(targets)];args[position].remove(name);assert not evaluate(after,*args);checks+=1
    for position in range(3):
        args=[set(actual),set(actual),set(targets)];args[position].add('runtime/unexpected-file.bin');assert not evaluate(after,*args);checks+=1
        args=[set(actual),set(actual),set(targets)];args[position].remove('runtime/ps4-ec-runtime-probe.jar');args[position].add('runtime/wrong-ec-name.jar');assert not evaluate(after,*args);checks+=1
    result=dict(schema=1,status='passed_actual_inventory_guard_regression',checks=checks,oldGuardRejectsActualSixty=True,newGuardRequiresExactSixty=True,missingAnyFileRejected=True,extraAndSameCountMismatchRejected=True,completeHardwareReceiptConstructed=False,consoleTested=False,inputs=[binding(Path(__file__)),binding(old),binding(new),binding(pp)],scope='Executes exact AST-extracted guard expressions against the actual package target set. Confirms the old stale count rejection and new exact count/set behavior. Tests component expressions only, not a synthetic complete package or hardware receipt.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=checks)))
if __name__=='__main__':main()
