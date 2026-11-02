"""Create1.46 tools without altering completed1.45 sources or hash literals."""
from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v145';NEW=ROOT/'native/gpu/window-delivery-v146'
FIELDS=('heapVmBuild','heapPolicyReference','heapPreviousSession','heapPatch')
def identity(t):return t.replace('1.45','1.46').replace('v145','v146')
def put(p,t):
    assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t)
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
    for folder in ('native/gpu/audio-v145','native/gpu/elf-fast-v145'):
        for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v145','v146')/p.name,identity(p.read_text()))
    package=identity((OLD/'package.py').read_text())
    package=once(package,"+ ('entryProbeReference'","+ "+repr(FIELDS)+"+ ('entryProbeReference'")
    package=once(package,"for folder in ('native/minecraft-entry-probe-v1'","for folder in ('native/heap128-v1','native/heap128-diagnostics-v146','native/minecraft-entry-probe-v1'")
    digest=lambda s:sorted({n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value) in (40,64) and all(c in '0123456789abcdef' for c in n.value)})
    assert digest(package)==digest((OLD/'package.py').read_text());put(NEW/'package.py',package)
    stage=identity((OLD/'stage.py').read_text()).replace("HERE/'entry_gates.py'","HERE/'heap_gates.py'");put(NEW/'stage.py',stage)
    for name in ('record.py','schema-reference.py','freeze_inputs.py','test-freeze.py'):
        text=identity((OLD/name).read_text())
        if name=='record.py':
            anchor="'entryPatch','managementImageBuild'";text=once(text,anchor,"'entryPatch',"+','.join(repr(k) for k in FIELDS)+",'managementImageBuild'")
        put(NEW/name,text)
    put(ROOT/'native/gpu/stb-runtime-v146/test-session-link.py',identity((ROOT/'native/gpu/stb-runtime-v145/test-session-link.py').read_text()))
    target=ROOT/'artifacts/heap128-recipe-preflight-v146.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='created_new_heap128_tools_with_unchanged_digest_literals',selectedPackage=str(NEW/'package.py'),digestLiteralSetUnchanged=True,digestLiterals=digest(package)),indent=2)+'\n')
    print(json.dumps(dict(status='created_new_heap128_tools_with_unchanged_digest_literals')))
if __name__=='__main__':main()
