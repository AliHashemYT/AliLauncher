"""Read-only class-reference inventory of the cached official1.20.1 client.

No game execution, downloads, remapping, disassembly publication, or packaging.
Constant-pool references are possible dependencies, not a startup call graph.
"""
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,struct,zipfile

ROOT=Path(__file__).resolve().parents[2]

def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def pool(data):
    assert data[:4]==b'\xca\xfe\xba\xbe'
    count=struct.unpack_from('>H',data,8)[0];items=[None]*count;i=1;offset=10
    while i<count:
        tag=data[offset];offset+=1
        if tag==1:
            n=struct.unpack_from('>H',data,offset)[0];offset+=2
            value=data[offset:offset+n].decode('utf-8',errors='replace');offset+=n
        elif tag in (3,4):value=None;offset+=4
        elif tag in (5,6):value=None;offset+=8
        elif tag in (7,8,16,19,20):value=struct.unpack_from('>H',data,offset)[0];offset+=2
        elif tag in (9,10,11,12,17,18):value=struct.unpack_from('>HH',data,offset);offset+=4
        elif tag==15:value=struct.unpack_from('>BH',data,offset);offset+=3
        else:raise ValueError('Unrecognized constant tag '+str(tag))
        items[i]=(tag,value);i+=2 if tag in (5,6) else 1
    def utf(index):
        assert items[index][0]==1
        return items[index][1]
    def cls(index):
        assert items[index][0]==7
        return utf(items[index][1])
    references=set();methods=[]
    for entry in items[1:]:
        if entry is None:continue
        tag,value=entry
        if tag==7:
            name=utf(value)
            if name.startswith('['):references.update(re.findall(r'L([^;]+);',name))
            else:references.add(name)
        elif tag in (12,16):
            descriptor=utf(value[1] if tag==12 else value)
            references.update(re.findall(r'L([^;]+);',descriptor))
        elif tag in (10,11):
            owner,nat=value;assert items[nat][0]==12
            name,desc=items[nat][1]
            methods.append(dict(owner=cls(owner),name=utf(name),descriptor=utf(desc)))
    name=cls(struct.unpack_from('>H',data,offset+2)[0])
    assert offset<=len(data)
    return name,references,methods

def mappings(text):
    lines=text.splitlines();assert lines[0].startswith('tiny\t2\t0\t')
    return {row[1]:row[2] for line in lines if line.startswith('c\t') for row in [line.split('\t')]}

def main():
    target=ROOT/'artifacts/minecraft-entry-class-reference-audit-v1.json'
    assert not target.exists()
    inputs=[binding(__file__)]
    def read(path):
        inputs.append(binding(path));return json.loads(Path(path).read_text())
    inventory=read(ROOT/'artifacts/minecraft-native-inventory-1.20.1.json')
    metadata_path=Path(inventory['source']['path'])
    assert binding(metadata_path)=={k:inventory['source'][k] for k in ('path','bytes','sha256')}
    assert hashlib.sha1(metadata_path.read_bytes()).hexdigest()=='c0a00f47b3dae01d83e21be9a646c9232379d9ab'
    meta=read(metadata_path);assert meta['id']=='1.20.1' and meta['mainClass']=='net.minecraft.client.main.Main'
    jar=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar'
    actual=hashlib.sha1(jar.read_bytes()).hexdigest()
    assert actual==meta['downloads']['client']['sha1'] and jar.stat().st_size==meta['downloads']['client']['size']
    inputs.append(binding(jar))
    intermediary=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/intermediary-v2.tiny'
    inputs.append(binding(intermediary));official_to_inter=mappings(intermediary.read_text())
    candidates=list((ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/net.fabricmc/yarn/1.20.1+build.10').glob('*/*-v2.jar'))
    assert len(candidates)==1;yarn=candidates[0];inputs.append(binding(yarn))
    with zipfile.ZipFile(yarn) as z:inter_to_named=mappings(z.read('mappings/mappings.tiny').decode())
    def named(name):return inter_to_named.get(official_to_inter.get(name,''),name)
    image=read(ROOT/'artifacts/java-xml-image-v1.json')
    image_path=Path(image['runtimeImage']['path']);assert binding(image_path)==image['runtimeImage']
    inputs.append(binding(image_path));available=set();module_counts={}
    for module in image['bootstrapModules']:
        p=Path(image['outputDirectory'])/'jmods'/(module+'.jmod');inputs.append(binding(p))
        with zipfile.ZipFile(p) as z:classes={n[8:-6] for n in z.namelist() if n.startswith('classes/') and n.endswith('.class')}
        available.update(classes);module_counts[module]=len(classes)
    host_owner={}
    for p in sorted((ROOT/'.deps/jdk-17.0.16+8/jmods').glob('*.jmod')):
        inputs.append(binding(p))
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.startswith('classes/') and n.endswith('.class'):host_owner[n[8:-6]]=p.stem
    assert host_owner
    selected_names={'net/minecraft/client/main/Main','net/minecraft/client/MinecraftClient',
        'net/minecraft/SharedConstants','net/minecraft/util/SystemDetails',
        'com/mojang/blaze3d/systems/RenderSystem','com/mojang/blaze3d/platform/GlStateManager'}
    users=defaultdict(set);selected=[];class_count=0
    with zipfile.ZipFile(jar) as z:
        for entry in z.namelist():
            if not entry.endswith('.class'):continue
            name,refs,methods=pool(z.read(entry));assert entry==name+'.class';class_count+=1
            for ref in refs:
                if ref in host_owner:users[ref].add(named(name))
            if named(name) in selected_names:
                jdk=sorted(r for r in refs if r in host_owner)
                selected.append(dict(originalClass=name,namedClass=named(name),
                    jdkReferences=jdk,missingTargetJdkClasses=[r for r in jdk if r not in available],
                    methodReferences=[dict(**m,namedOwner=named(m['owner'])) for m in methods]))
    found={x['namedClass'] for x in selected}
    assert 'net/minecraft/client/main/Main' in found and 'net/minecraft/client/MinecraftClient' in found
    missing=[dict(className=r,hostModule=host_owner[r],referringClassCount=len(users[r]),
        exampleNamedReferrers=sorted(users[r])[:8]) for r in sorted(users) if r not in available]
    result=dict(schema=1,status='official_client_static_class_reference_inventory_only',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(),targetMinecraft='1.20.1',
        officialClient=inputs[3],officialClientSha1=actual,officialClientBytes=jar.stat().st_size,
        mainClass=meta['mainClass'],scannedClassCount=class_count,targetModuleClassCounts=module_counts,
        referencedJdkClasses=len(users),targetAvailableReferencedJdkClasses=sum(r in available for r in users),
        missingTargetJdkClassReferences=missing,selectedClasses=selected,selectedNamedClassesAbsent=sorted(selected_names-found),
        naming='Local Fabric intermediary plus Yarn1.20.1+build.10 maps identify classes only; source method names remain official/obfuscated.',
        classification='References are constant-pool class/type/method entries. They are not proof a class is loaded or method called. Optional server GUI, crash-report and dormant code are included in the whole-client scan. Host JDK is used only as a module/name catalog; no host class bytes are copied into the target image.',
        gameExecuted=False,consoleTested=False,minecraftClientPackaged=False,gameFilesRedistributed=False,nativePlay=False,
        inputs=inputs,scope='Read-only cached official-client identity and static reference inventory to prioritize a later real startup. No call graph, runtime compatibility, ownership/authentication, gameplay or performance claim.')
    assert result['officialClient']['path']==str(jar.resolve())
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],report=str(target),classes=class_count,
        selected=len(selected),jdkReferences=len(users),missingTargetJdkClasses=len(missing))))

if __name__=='__main__':main()
