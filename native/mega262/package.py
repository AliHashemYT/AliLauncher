"""AliLauncher by AliHashemYT. Assemble 2.62 from the delivered 2.61 payload: game263 (locks, LAN, file stores,
smooth pointer), eboot.bin (every Java 17 game on C2 + Parallel GC) and game-c2.bin (relinked with the same
platform object, so its bootstrap accepts those instances)."""
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, SDK, bind, output, report, run


def load(name):
    return json.loads((ROOT/'artifacts'/name).read_text(encoding='utf8'))


def validator(version):
    path=HERE.parent/version/'verify_package_structure.py'
    spec=importlib.util.spec_from_file_location('validator_'+version,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only','--',str(HERE)],text=True).strip()
    source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    old=load('alilauncher-dev261-package-v1.json')
    front=load('frontend253.json')
    game=load('minecraft263-game262.json')
    front262=load('frontend262.json')
    c2=load('game-c2-262.json')
    assert load('mega253-regression.json')['front']==bind(ROOT/'artifacts/frontend253.json')
    for row in front['sourceRecipes']+[front['jar'],game['recipe'],old['package'],c2['executable'],front262['executable']]:
        assert bind(row['path'])==row
    swapped=[v for v in front['replacements'].values() if v not in c2['link']['command']]
    assert [Path(v).name for v in swapped]==['frontend-platform.o'] and front262['platformObject']['path'] in c2['link']['command']
    out=output('alilauncher-mega262-package')
    print(out,flush=True)
    stage=out/'package'
    shutil.copytree(Path(old['outputDirectory'])/'package',stage)
    for row in old['payloads']:
        if row['target']!='sce_sys/param.sfo':
            assert bind(stage/row['target'])['sha256']==row['sha256'],row['target']
    v=validator('launcher-v231')
    v25=validator('minecraft-263')
    prior=load('alilauncher-dev251-package-v1.json')
    auth=prior['commands'][0]['command'][-1]
    commands=[]
    images={}
    modules=prior['structure']['needed_modules']
    images_info=[('eboot.bin',front262['executable'],modules),('game-c2.bin',c2['executable'],modules),('game263.bin',game['executable'],prior['additionalNativeImages']['game263']['oelf']['needed_modules'])]
    for target,row,allowed in images_info:
        elf=Path(row['path'])
        assert bind(elf)==row
        dest=stage/target
        dest.chmod(0o666) if dest.exists() else None
        oelf=out/(target+'.oelf')
        commands.append(run([SDK/'bin/windows/create-fself.exe','-in',elf,'-out',oelf,'--eboot',dest,'--paid','0x3800000000000011','--authinfo',auth],out,'convert-'+target))
        images[target]=dict(lifecycle=v.validate_lifecycle(elf),tls=v.validate_tls_layout(elf,oelf),
            converted=v.validate_self(dest,oelf,True,bytes.fromhex(auth)),imports=v25.validate_oelf(oelf,set(allowed)))
    boot=next(r['file'] for r in game['preflight'] if r['target']=='/app0/game263/boot.jar')
    assert bind(boot['path'])==boot
    assert bind(stage/'game263/boot.jar')['sha256']==boot['sha256']
    image=next(r['file'] for r in game['preflight'] if r['target']=='/app0/jre25/lib/modules')
    assert bind(image['path'])==image
    shutil.copyfile(image['path'], stage/'jre25/lib/modules')
    meta=stage/'alilauncher-build.json'
    metadata=json.loads(meta.read_text())
    build_id='alilauncher-mega-dev262-'+game['executable']['sha256'][:16]
    metadata.update(version='2.62',frontendVersion='2.62',buildId=build_id,game263BuildId=game['buildId'],
        sourceCommit=source,frontendSourceCommit=metadata['frontendSourceCommit'],c2GameActivationEnabled=True,c2GameProfile='all-java17-instances-except-i-c1-1201-or-runtime-c1.ini',physicalPS4Tested=False)
    meta.write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf8')
    shutil.copytree(HERE,stage/'sources/mega262',ignore=shutil.ignore_patterns('__pycache__'))
    doc='alilauncher-mega262.md'
    shutil.copyfile(ROOT/'docs'/doc,stage/doc)
    tool=SDK/'bin/windows/PkgTool.Core.exe'
    sfo_file=stage/'sce_sys/param.sfo'
    sfo_file.chmod(0o666)
    for key in ['APP_VER','VERSION']:
        commands.append(run([tool,'sfo_setentry',sfo_file,key,'--type','Utf8','--maxsize','8','--value','2.62'],out,'sfo-'+key))
    manifest=stage/'c1-payload-manifest.json'
    payload={p.relative_to(stage).as_posix():dict(bytes=p.stat().st_size,sha256=bind(p)['sha256']) for p in sorted(stage.rglob('*')) if p.is_file() and p!=manifest and p.suffix!='.gp4'}
    manifest.write_text(json.dumps(dict(schema=1,buildId=build_id,version='2.62',payloads=payload),indent=2)+'\n')
    targets=sorted([*payload,manifest.name])
    content='IV0000-PSJV00004_00-ORBISCRAFT000000'
    for g in stage.glob('dev2*.gp4'): g.unlink()
    gp4=stage/'dev262.gp4'
    commands.append(run([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],out,'gp4',cwd=stage))
    tree=ET.parse(gp4);files=tree.getroot().find('files');attrs=dict(files.find('file').attrib)
    files.clear();files.set('img_no','0')
    root=tree.getroot().find('rootdir');root.clear();dirs={'':root}
    for rel in targets:
        ET.SubElement(files,'file',dict(attrs,targ_path=rel,orig_path=rel))
        path=Path(rel).parent
        for directory in reversed([path,*path.parents]):
            key=directory.as_posix()
            if key!='.' and key not in dirs:
                dirs[key]=ET.SubElement(dirs.get(directory.parent.as_posix(),root),'dir',{'targ_name':directory.name})
    tree.write(gp4,encoding='utf-8',xml_declaration=True)
    commands.append(run([tool,'pkg_build',gp4.name,out],out,'build-integrated-package',cwd=stage))
    pkg=out/(content+'.pkg')
    commands.append(run([tool,'pkg_validate',pkg],out,'validate-full-package'))
    assert not re.search(r'\[(FAIL|ERROR|BAD)\]',Path(commands[-1]['log']['path']).read_text())
    extract=out/'extracted'
    commands.append(run([tool,'pkg_extract',pkg,extract],out,'extract-package'))
    sfo=v.parse_sfo(sfo_file)
    _,entries=v.package_metadata(pkg,content,sfo,(stage/'sce_sys/icon0.png').read_bytes())
    verified=[]
    for rel in targets:
        p=extract/'uroot'/rel
        if rel=='sce_sys/param.sfo':
            data=p.read_bytes() if p.is_file() else entries[0x1000]
            actual=v.parse_sfo(data)
            assert all(actual.get(k)==value for k,value in sfo.items()) and set(actual)-set(sfo)<={'PUBTOOLINFO','PUBTOOLVER'}
            size=len(data);sha=hashlib.sha256(data).hexdigest()
        elif p.is_file():
            row=bind(p);size=row['bytes'];sha=row['sha256']
            assert sha==bind(stage/rel)['sha256'],rel
        else:
            assert rel=='sce_sys/icon0.png' and entries[0x1200]==(stage/rel).read_bytes()
            size=len(entries[0x1200]);sha=hashlib.sha256(entries[0x1200]).hexdigest()
        verified.append(dict(target=rel,bytes=size,sha256=sha))
    digests={r['target']:r['sha256'] for r in verified}
    changes=[r['target'] for r in old['payloads'] if digests[r['target']]!=r['sha256']]
    assert set(changes)=={'game263.bin','eboot.bin','game-c2.bin','sce_sys/param.sfo',
                          'alilauncher-build.json','c1-payload-manifest.json'},changes
    assert len(front['inputs'])==15 and len(game['preflight'])==70
    for row in front['inputs']:
        assert digests[row['path'][6:]]==row['sha256']
    for row in game['preflight']:
        if row['target'].startswith('/app0/'):assert digests[row['target'][6:]]==row['file']['sha256']
    commands.append(run([sys.executable,HERE/'verify_contract.py','--stage',extract/'uroot'],out,'verify-70-input-game-contract'))
    commands.append(run([sys.executable,HERE/'verify_menu_deps.py',extract/'uroot'],out,'verify-client-jdk-dependencies'))
    report('alilauncher-dev262-package-v1.json',dict(appVersion='2.62',titleId=old['titleId'],sourceCommit=source,buildId=build_id,
        gameBuildId=game['buildId'],outputDirectory=str(out),package=bind(pkg),keystone=old['keystone'],images=images,commands=commands,
        payloads=verified,changedInheritedPayloads=changes,all15Java17PreflightMatchesExtractedPackage=True,
        all70Java25PreflightMatchesExtractedPackage=True,physicalPS4Tested=False,privateOnly=True))


if __name__=='__main__':
    main()
