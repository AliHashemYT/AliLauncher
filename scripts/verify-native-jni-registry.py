#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Verify actual ELF name/function relocation pairs for the requested JNI closure.
Symbol presence or a generated source table alone is insufficient evidence.
"""
import argparse,hashlib,json,re,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def verify(elf,names,nm):
    data=Path(elf).read_bytes();assert data[:6]==b'\x7fELF\x02\x01'
    phoff,shoff=struct.unpack_from('<QQ',data,32);phsize,phnum,shsize,shnum=struct.unpack_from('<HHHH',data,54);loads=[];relocations={}
    for i in range(phnum):
        kind,flags,offset,va,pa,size,mem,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*phsize)
        if kind==1:assert offset+size<=len(data);loads.append((offset,va,size))
    for i in range(shnum):
        name,kind,flags,va,offset,size,link,info,align,entsize=struct.unpack_from('<IIQQQQIIQQ',data,shoff+i*shsize)
        if kind==4:
            assert entsize in [0,24] and offset+size<=len(data)
            for j in range(0,size,entsize or 24):
                where,what,addend=struct.unpack_from('<QQq',data,offset+j)
                if what&0xffffffff==8:relocations[where]=addend
    output=subprocess.check_output([str(nm),'--defined-only',str(elf)],text=True);symbols={s.split()[-1]:int(s.split()[0],16) for s in output.splitlines() if len(s.split())>=3 and re.fullmatch('[0-9a-fA-F]+',s.split()[0])}
    counts={}
    for name in names:
        assert re.fullmatch(r'(?:Java_[A-Za-z0-9_]+|JNI_OnLoad_[A-Za-z0-9_]+)',name)
        assert name in symbols,('Missing linked JNI function',name)
        needle=name.encode()+b'\0';start=0;addresses=set()
        while True:
            start=data.find(needle,start)
            if start<0:break
            for offset,va,size in loads:
                if offset<=start<offset+size:addresses.add(va+start-offset)
            start+=1
        targets=[relocations[where+8] for where,value in relocations.items() if value in addresses and where+8 in relocations]
        assert targets and all(t==symbols[name] for t in targets),('JNI registration does not map to actual linked function',name)
        counts[name]=len(targets)
    return dict(schema=1,status='actual_ELF_JNI_name_function_pairs_verified_not_console_execution',elfSha256=hashlib.sha256(data).hexdigest(),jniBindingsChecked=len(names),relativeRegistrationCounts=counts,allNamesMapToActualFunctions=True,physicalPs4Tested=False)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('elf',type=Path);parser.add_argument('symbols_json',type=Path);parser.add_argument('--nm',type=Path,default=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-nm.exe');parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    component=json.loads(args.symbols_json.read_text(encoding='utf8'));names=component['symbols'];assert names==sorted(set(names))
    result=verify(args.elf,names,args.nm);result['verifierSourceSha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();result['componentReceiptSha256']=hashlib.sha256(args.symbols_json.read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in result.items() if k!='relativeRegistrationCounts'},indent=2))
if __name__=='__main__':main()
