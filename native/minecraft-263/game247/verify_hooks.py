"""AliLauncher by AliHashemYT. Verify real ELF registrations, not just symbols."""
import json,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import LLVM,ROOT
def verify(elf):
    p=Path(elf);data=p.read_bytes();assert data[:6]==b'\x7fELF\x02\x01';phoff=struct.unpack_from('<Q',data,32)[0];shoff=struct.unpack_from('<Q',data,40)[0];phsize,phnum,shsize,shnum=struct.unpack_from('<HHHH',data,54);loads=[]
    for i in range(phnum):
        kind,flags,offset,va,pa,size,mem,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*phsize)
        if kind==1:loads.append((offset,va,size))
    rel={}
    for i in range(shnum):
        name,kind,flags,va,offset,size,link,info,align,entsize=struct.unpack_from('<IIQQQQIIQQ',data,shoff+i*shsize)
        if kind==4:
            for k in range(0,size,entsize or 24):
                where,what,addend=struct.unpack_from('<QQq',data,offset+k)
                if what&0xffffffff==8:rel[where]=addend
    text=subprocess.check_output([str(LLVM/'llvm-nm.exe'),'--defined-only',str(p)],text=True);symbols={s.split()[-1]:int(s.split()[0],16) for s in text.splitlines() if len(s.split())>=3 and s.split()[0].strip('0123456789abcdefABCDEF')==''}
    symbol='Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator';needle=symbol.encode()+b'\0';position=0;names=[]
    while True:
        position=data.find(needle,position)
        if position<0:break
        for off,va,size in loads:
            if off<=position<off+size:names.append(va+position-off)
        position+=1
    targets=[]
    for where,addend in rel.items():
        if addend in names and where+8 in rel:targets.append(rel[where+8])
    assert targets and all(t==symbols['__wrap_'+symbol] for t in targets),('JNI registration not wrapped',targets)
    # Retained boundary inventory: this revision does not rebuild a boot JAR.
    WRAPS=json.loads((ROOT/'artifacts/minecraft263-observer-components-v245.json').read_text(encoding='utf8'))['wrapSymbols']
    assert len(WRAPS)==23
    references={}
    for name in WRAPS:
        address=symbols['__wrap_'+name];references[name]=sum(v==address for v in rel.values());assert references[name]>0,('No actual function table reference to wrapper',name)
    return dict(vmaJniRegistrationPointsToTypedWrapper=True,allNineNativeFunctionTablesReferenceWrappers=True,all23NativeFunctionTablesReferenceWrappers=True,relativeReferenceCounts=references)
