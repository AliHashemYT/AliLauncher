"""Pin real upstream shader/font dependencies outside the repository.

AliLauncher — created and maintained by AliHashemYT. Notices stay in each
verified source tree. No desktop binary is used as an Orbis library.
"""
import ast,hashlib,json,sys,tarfile,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,HERE,bind,output,report

def main():
    dest=Path('G:/OrbisCraft-Builds/sources/minecraft263');dest.mkdir(parents=True,exist_ok=True)
    lockPath=HERE/'game/graphics-sources.lock.json'
    old=json.loads(lockPath.read_text(encoding='utf8')) if lockPath.exists() else {'sources':[]}
    sources=[]
    def get(name,repo,commit,tag=None):
        assert len(commit)==40 and all(x in '0123456789abcdef' for x in commit)
        url='https://codeload.github.com/'+repo+'/tar.gz/'+commit
        archive=dest/(name+'-'+commit+'.tar.gz');tree=dest/(name+'-'+commit)
        previous=next((x for x in old['sources'] if x['name']==name),None)
        if not archive.exists():
            temporary=archive.with_suffix('.partial')
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AliLauncher-by-AliHashemYT'}),timeout=60) as response,temporary.open('xb') as f:
                total=0
                while block:=response.read(1024*1024):
                    total+=len(block)
                    if total>100*1024*1024:raise ValueError('Source archive exceeds bound')
                    f.write(block)
            temporary.rename(archive)
        row=bind(archive)
        if previous:assert row==previous['archive'],'Pinned graphics archive changed'
        if not tree.exists():
            stage=dest/(name+'-'+commit+'-extract');stage.mkdir()
            with tarfile.open(archive,'r:gz') as tar:
                members=tar.getmembers();roots={m.name.split('/')[0] for m in members};assert len(roots)==1
                for m in members:
                    p=Path(m.name)
                    if p.is_absolute() or '..' in p.parts or m.issym() or m.islnk() or not (m.isfile() or m.isdir()):raise ValueError('Unsafe source archive member')
                tar.extractall(stage,filter='data')
            (stage/next(iter(roots))).rename(tree)
        result=dict(name=name,repository='https://github.com/'+repo,commit=commit,tag=tag,url=url,archive=row,directory=str(tree))
        sources.append(result);print('PINNED_SOURCE',name,commit,flush=True);return tree
    shaderc=get('shaderc','google/shaderc','baec0c74d6dca70c52d937e2e5bf6ffcd449e430','v2026.2')
    # DEPS is inspected as Python literals only, never executed.
    assignments=ast.parse((shaderc/'DEPS').read_text(encoding='utf8'))
    values={}
    for node in assignments.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='vars' for t in node.targets):values=ast.literal_eval(node.value)
    for name,repo,key in [('glslang','KhronosGroup/glslang','glslang_revision'),('spirv-tools','KhronosGroup/SPIRV-Tools','spirv_tools_revision'),('spirv-headers','KhronosGroup/SPIRV-Headers','spirv_headers_revision')]:get(name,repo,values[key])
    get('spirv-cross','KhronosGroup/SPIRV-Cross','a0fba56c34a6700f1724bf9b751da5b488a3775c','vulkan-sdk-1.4.341.0')
    get('freetype','freetype/freetype','3bd82b5f543bc84ccf2b1d0cdb63b95218099ee6','VER-2-14-1')
    result=dict(schema=1,creator='AliHashemYT',sources=sources,desktopNativeBinariesUsed=False)
    lockPath.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    report('minecraft263-graphics-sources-v1.json',result)
if __name__=='__main__':main()
