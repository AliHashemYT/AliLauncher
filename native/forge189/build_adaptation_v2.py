"""V2: retain Pack200 fix and replace only FML's header metadata reader with parent ASM9."""
from pathlib import Path
import hashlib,json,struct,sys,zipfile
import build_adaptation as v1

HERE=Path(__file__).resolve().parent
FML_CLASS='net/minecraftforge/fml/common/asm/transformers/deobf/FMLDeobfuscatingRemapper.class'
FML_SHA='701e8afb6beb80763070b63d2305ae2af1919656034105bcf9f6b9e3cccf2168'
def patch_header_reader(raw):
    if hashlib.sha256(raw).hexdigest()!=FML_SHA:raise ValueError('Unreviewed Forge deobfuscation metadata reader')
    count=struct.unpack_from('>H',raw,8)[0];out=bytearray(raw[:10]);p=10;i=1;changed=0
    sizes={3:4,4:4,5:8,6:8,7:2,8:2,9:4,10:4,11:4,12:4,15:3,16:2,17:4,18:4,19:2,20:2}
    while i<count:
        tag=raw[p];p+=1;out.append(tag)
        if tag==1:
            n=struct.unpack_from('>H',raw,p)[0];p+=2;s=raw[p:p+n];p+=n
            if b'org/objectweb/asm/ClassReader' in s:s=s.replace(b'org/objectweb/asm/ClassReader',b'org/ps4java/legacy/LegacyClassHeader');changed+=1
            out+=struct.pack('>H',len(s))+s
        else:
            n=sizes[tag];out+=raw[p:p+n];p+=n
            if tag in (5,6):i+=1
        i+=1
    out+=raw[p:]
    if changed!=2:raise ValueError('Expected exactly owner and debug local-type entries for the sole header-only ClassReader')
    return bytes(out),changed
def build(universal,commons,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    base=v1.build(universal,commons,out/'pack200-base-v1')
    with zipfile.ZipFile(universal) as z:original=z.read(FML_CLASS)
    patched,n=patch_header_reader(original)
    with zipfile.ZipFile(base) as z:entries={name:z.read(name) for name in z.namelist()}
    entries[FML_CLASS]=patched
    entries['META-INF/NOTICE-OrbisCraft.txt']+=b'V2 additionally redirects the sole FMLDeobfuscatingRemapper ClassReader owner and local type to parent-loaded LegacyClassHeader. This extracts only superclass/interface names using ASM9; Forge retains ASM5 transformations and all original Minecraft patch checks. No class version is falsified. Source: native/forge189/LegacyClassHeader.java and build_adaptation_v2.py.\n'
    entries['META-INF/orbiscraft-forge17-adaptation-v2.json']=(json.dumps({'schema':2,'forgeUniversalSha256':v1.FORGE_SHA,'metadataClass':FML_CLASS,'upstreamMetadataClassSha256':FML_SHA,'change':'Two constant-pool owner/local-type entries for superclass/interface header lookup only','parentHeaderReader':'org.ps4java.legacy.LegacyClassHeader','allClassVersionsPreserved':True,'forgeAsm5TransformationsPreserved':True,'patchDiscrepancyChecksPreserved':True,'minecraftIncluded':False},sort_keys=True,separators=(',',':'))+'\n').encode()
    target=out/'forge17-adaptation.jar'
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(entries.items()):
            entry=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED;entry.external_attr=0o100644<<16;z.writestr(entry,data,compresslevel=9)
    receipt={'schema':2,'source':v1.bind(HERE/'LegacyClassHeader.java'),'builder':v1.bind(__file__),'baseV1Build':v1.bind(out/'pack200-base-v1/adaptation-receipt.json'),'upstreamForge':v1.bind(universal),'adaptation':v1.bind(target),'metadataConstantPoolEntriesChanged':n,'originalMetadataClassSha256':FML_SHA,'adaptedMetadataClassSha256':hashlib.sha256(patched).hexdigest(),'requiredParentClass':'org.ps4java.legacy.LegacyClassHeader','physicalPS4Verified':False,'minecraftIncluded':False,'allClassVersionsPreserved':True}
    (out/'adaptation-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print(json.dumps(receipt,indent=2));return target
if __name__=='__main__':build(*sys.argv[1:])
