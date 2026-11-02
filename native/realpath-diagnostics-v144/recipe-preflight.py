"""Reject accidental digest edits before expensive package assembly."""
from pathlib import Path
import ast,hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def literals(p):
    return {n.value for n in ast.walk(ast.parse(p.read_text())) if isinstance(n,ast.Constant) and isinstance(n.value,str) and re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}',n.value)}
def main():
    target=ROOT/'artifacts/realpath-recipe-preflight-v144-v2.json';assert not target.exists()
    old=ROOT/'native/gpu/window-delivery-v143/package.py';new=ROOT/'native/gpu/window-delivery-v144/package-v2.py'
    before=literals(old);after=literals(new);assert before==after
    pinned='4393b4c31a406bdf46aea1c092c1828846a5b962';assert pinned in after
    head=subprocess.check_output(['git','-c','safe.directory='+str(ROOT/'.deps/openjdk17-bsd'),'-C',str(ROOT/'.deps/openjdk17-bsd'),'rev-parse','HEAD'],text=True).strip();assert head==pinned
    text=new.read_text();assert "OPENJDK_REV = '"+pinned+"'" in text and "target=ROOT/'artifacts/gpu-java-package-1.44-v2.json'" in text
    stage=ROOT/'native/gpu/window-delivery-v144/stage-realpath-v2.py';s=stage.read_text()
    assert "HERE/'package-v2.py'" in s and "HERE/'stb_gates_realpath_v2.py'" in s and 'gpu-java-package-1.44-v2.json' in s and 'gpu-window-schema-reference-1.44-v2.json' in s
    value=dict(schema=1,status='passed_selected_recipe_pins_and_revision_scope',source=binding(__file__),previousRecipe=binding(old),selectedRecipe=binding(new),selectedStage=binding(stage),
        preservedDigestLiterals=sorted(after),sourceCommit=pinned,packageReportName='gpu-java-package-1.44-v2.json',
        digestLiteralSetUnchanged=True,sourceCheckoutChanged=False,gameOrRuntimeChanged=False,consoleTested=False,nativePlay=False,
        scope='AST comparison of all40/64-character digest literals to the actual preceding recipe and current pinned checkout; selected v2 paths and separate report checked. No package extraction/full closure or target claim.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],digestLiterals=len(after),report=str(target))))
if __name__=='__main__':main()
