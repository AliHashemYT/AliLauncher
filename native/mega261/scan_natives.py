import struct,sys,re
from pathlib import Path
def natives(data):
    if data[:4]!=b'\xca\xfe\xba\xbe':return None,[]
    n=struct.unpack('>H',data[8:10])[0];i=10;cp=[None]*n;k=1
    while k<n:
        t=data[i]
        if t==1:l=struct.unpack('>H',data[i+1:i+3])[0];cp[k]=data[i+3:i+3+l].decode('utf8','replace');i+=3+l
        elif t in(7,8,16,19,20):cp[k]=('r',struct.unpack('>H',data[i+1:i+3])[0]);i+=3
        elif t==15:i+=4
        elif t in(3,4,9,10,11,12,17,18):i+=5
        elif t in(5,6):i+=9;k+=1
        k+=1
    acc,this=struct.unpack('>HH',data[i:i+4]);i+=6
    name=cp[cp[this][1]]
    ic=struct.unpack('>H',data[i:i+2])[0];i+=2+2*ic
    def skipattrs(i):
        c=struct.unpack('>H',data[i:i+2])[0];i+=2
        for _ in range(c):l=struct.unpack('>I',data[i+2:i+6])[0];i+=6+l
        return i
    fc=struct.unpack('>H',data[i:i+2])[0];i+=2
    for _ in range(fc):i=skipattrs(i+6)
    mc=struct.unpack('>H',data[i:i+2])[0];i+=2;out=[]
    for _ in range(mc):
        a,nm,ds=struct.unpack('>HHH',data[i:i+6]);i=skipattrs(i+6)
        if a&0x100:out.append((cp[nm],cp[ds]))
    return name,out
def mangle(s):
    o=''
    for ch in s:
        if ch=='/':o+='_'
        elif ch=='_':o+='_1'
        elif ch==';':o+='_2'
        elif ch=='[':o+='_3'
        elif ch.isalnum() and ord(ch)<128:o+=ch
        else:o+='_0%04x'%ord(ch)
    return o
root=Path(sys.argv[1]);table=set(re.findall(r'Java_[A-Za-z0-9_]+',Path(sys.argv[2]).read_text()))
missing=[]
for f in root.rglob('*.class'):
    cls,ms=natives(f.read_bytes())
    for nm,ds in ms:
        short='Java_'+mangle(cls)+'_'+mangle(nm)
        longn=short+'__'+mangle(ds[1:ds.index(')')])
        if short not in table and longn not in table:missing.append((f.relative_to(root).parts[0],cls,nm,ds))
for m in sorted(missing):print(*m)
