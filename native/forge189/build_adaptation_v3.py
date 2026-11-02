"""Redirect only four instructions in FML's superclass metadata lookup.

The separate getFieldType visitor still uses authentic child ASM5. Append a
helper class and three methodrefs; preserve every other method/code attribute.
"""
from pathlib import Path
import hashlib,json,struct,sys,zipfile,importlib.util
import build_adaptation as v1
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('legacy_class',HERE.parent/'legacy-runtime/generate_bridge.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
OWNER='net/minecraftforge/fml/common/asm/transformers/deobf/FMLDeobfuscatingRemapper.class'
SHA='701e8afb6beb80763070b63d2305ae2af1919656034105bcf9f6b9e3cccf2168'
def patch(raw):
 if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('Unreviewed FML metadata lookup')
 c=m.Class(raw);method=next(x for x in c.methods if x[1:3]==('findAndMergeSuperMaps','(Ljava/lang/String;)V'));attr=method[3]['Code'];length=int.from_bytes(attr[4:8],'big');code=bytearray(attr[8:8+length]);count=int.from_bytes(raw[8:10],'big')
 # Original pinned constant-pool references and exact bytecode offsets.
 assert code[30:33]==b'\xbb\x01\x69'and code[36:39]==b'\xb7\x01\x6c'and code[43:46]==b'\xb6\x01\xd7'and code[49:52]==b'\xb6\x01\xdb'
 text=b'org/ps4java/legacy/LegacyClassHeader';addition=b'\x01'+struct.pack('>H',len(text))+text+b'\x07'+struct.pack('>H',count)
 helper=count+1
 for offset,old,new in [(36,364,count+2),(43,471,count+3),(49,475,count+4)]:
  tag,owner,nt=c.cp[old];assert tag==10 and owner==361
  addition+=b'\x0a'+struct.pack('>HH',helper,nt);code[offset+1:offset+3]=struct.pack('>H',new)
 code[31:33]=struct.pack('>H',helper);changed=attr[:8]+bytes(code)+attr[8+length:];assert raw.count(attr)==1
 # Find the original pool end without rewriting any old entries.
 p=10;k=1;sizes={3:4,4:4,5:8,6:8,7:2,8:2,9:4,10:4,11:4,12:4,15:3,16:2,17:4,18:4,19:2,20:2}
 while k<count:
  tag=raw[p];p+=1
  if tag==1:n=int.from_bytes(raw[p:p+2],'big');p+=2+n
  else:p+=sizes[tag];k+=tag in(5,6)
  k+=1
 remainder=raw[p:].replace(attr,changed,1);result=raw[:8]+struct.pack('>H',count+5)+raw[10:p]+addition+remainder
 after=m.Class(result)
 for old,new in zip(c.methods,after.methods):
  if old[1]!='findAndMergeSuperMaps':assert old==new
 return result
def build(universal,commons,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=False);base=v1.build(universal,commons,out/'pack200-base-v1')
 with zipfile.ZipFile(universal)as z:original=z.read(OWNER)
 patched=patch(original)
 with zipfile.ZipFile(base)as z:entries={n:z.read(n)for n in z.namelist()}
 entries[OWNER]=patched;entries['META-INF/NOTICE-OrbisCraft.txt']+=b'V3 redirects exactly four instructions only in FMLDeobfuscatingRemapper.findAndMergeSuperMaps to LegacyClassHeader (parent ASM9); other methods including getFieldType and authentic ASM5 transforms are byte-identical. Class versions and all patch checks retained. Reproduction: native/forge189/build_adaptation_v3.py.\n'
 target=out/'forge17-adaptation.jar'
 with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED)as z:
  for n,b in sorted(entries.items()):info=zipfile.ZipInfo(n,(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
 r=dict(schema=3,source=v1.bind(HERE/'LegacyClassHeader.java'),builder=v1.bind(__file__),baseV1Build=v1.bind(out/'pack200-base-v1/adaptation-receipt.json'),upstreamForge=v1.bind(universal),adaptation=v1.bind(target),onlyMetadataMethod='findAndMergeSuperMaps(Ljava/lang/String;)V',instructionsChanged=4,allOtherMethodAttributesByteIdentical=True,classVersionsPreserved=True,physicalPS4Verified=False,minecraftIncluded=False)
 (out/'adaptation-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));return target
if __name__=='__main__':build(*sys.argv[1:])
