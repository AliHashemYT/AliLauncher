"""Narrow reproducible Java17 adaptation; never repack Minecraft or disable Forge's patch checks."""
from pathlib import Path
import hashlib,json,struct,subprocess,sys,zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
FORGE_SHA='596512ad5f12f95d8a3170321543d4455d23b8fe649c68580c5f828fe74f6668'
def bind(path):
    p=Path(path);b=p.read_bytes();return {'path':str(p.resolve()),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def rewrite_pack200(raw):
    if raw[:4]!=b'\xca\xfe\xba\xbe':raise ValueError('Expected class file')
    count=struct.unpack_from('>H',raw,8)[0];out=bytearray(raw[:10]);p=10;i=1;changed=0
    sizes={3:4,4:4,5:8,6:8,7:2,8:2,9:4,10:4,11:4,12:4,15:3,16:2,17:4,18:4,19:2,20:2}
    while i<count:
        tag=raw[p];p+=1;out.append(tag)
        if tag==1:
            n=struct.unpack_from('>H',raw,p)[0];p+=2;s=raw[p:p+n];p+=n
            if b'java/util/jar/Pack200' in s:s=s.replace(b'java/util/jar/Pack200',b'org/ps4java/forge189/Pack200Bridge');changed+=1
            out+=struct.pack('>H',len(s))+s
        else:
            n=sizes[tag];out+=raw[p:p+n];p+=n
            if tag in (5,6):i+=1
        i+=1
    out+=raw[p:]
    if changed!=3:raise ValueError(f'Pinned Pack200 adaptation changed {changed} entries instead of three')
    return bytes(out),changed
def build(universal,commons,out):
    universal=Path(universal);commons=Path(commons);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if bind(universal)['sha256']!=FORGE_SHA:raise ValueError('Unreviewed Forge universal')
    classes=out/'bridge-classes';classes.mkdir(exist_ok=True)
    javac=ROOT/'.deps/jdk-17.0.16+8/bin/javac.exe'
    subprocess.run([str(javac),'--release','8','-encoding','UTF-8','-g:none','-cp',str(commons),'-d',str(classes),str(HERE/'Pack200Bridge.java')],check=True)
    with zipfile.ZipFile(universal) as z:
        original=z.read('net/minecraftforge/fml/common/patcher/ClassPatchManager.class')
        licenses={n:z.read(n) for n in ('LICENSE-fml.txt','MinecraftForge-License.txt')}
    patched,n=rewrite_pack200(original)
    target=out/'forge17-adaptation.jar'
    entries={'net/minecraftforge/fml/common/patcher/ClassPatchManager.class':patched}
    for name,data in licenses.items():entries['META-INF/'+name]=data
    entries['META-INF/NOTICE-OrbisCraft.txt']=b'Only ClassPatchManager Pack200 owner/descriptor constants are adapted. Upstream Forge/FML LGPL sources: https://github.com/MinecraftForge/MinecraftForge/tree/1.8.9 . Reproduction and exact modification source: native/forge189/build_adaptation.py and Pack200Bridge.java. Original Forge universal and Minecraft client are retained unchanged; Minecraft files are not in this adaptation. Apache Commons Compress and dependencies retain their own licenses and notices in separate original JARs.\n'
    for p in classes.rglob('*.class'):entries[p.relative_to(classes).as_posix()]=p.read_bytes()
    entries['META-INF/orbiscraft-forge17-adaptation.json']=(json.dumps({'schema':1,'forgeUniversalSha256':FORGE_SHA,'class':'net.minecraftforge.fml.common.patcher.ClassPatchManager','change':'Three constant-pool owner/descriptor references from removed java.util.jar.Pack200 to standalone Pack200Bridge; every other byte retained','patchDiscrepancyChecksPreserved':True,'minecraftIncluded':False},sort_keys=True,separators=(',',':'))+'\n').encode()
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(entries.items()):
            entry=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o100644<<16;z.writestr(entry,data,compresslevel=9)
    receipt={'schema':1,'source':bind(HERE/'Pack200Bridge.java'),'builder':bind(__file__),'upstreamForge':bind(universal),'pack200Library':bind(commons),'adaptation':bind(target),'constantPoolEntriesChanged':n,'originalClassSha256':hashlib.sha256(original).hexdigest(),'adaptedClassSha256':hashlib.sha256(patched).hexdigest(),'physicalPS4Verified':False,'minecraftIncluded':False}
    (out/'adaptation-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print(json.dumps(receipt,indent=2));return target
if __name__=='__main__':build(*sys.argv[1:])
