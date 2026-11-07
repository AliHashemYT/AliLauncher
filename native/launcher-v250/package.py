"""AliLauncher by AliHashemYT. Verify every extracted private USB candidate byte."""
import argparse, hashlib, importlib.util, json, re, shutil, subprocess, zipfile
import xml.etree.ElementTree as ET
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume-stage',type=Path);args=parser.parse_args()
    buildPath=ROOT/'artifacts/alilauncher-dev250-build-v1.json'
    build=json.loads(buildPath.read_text(encoding='utf8'))
    prior=json.loads(BASE_PACKAGE.read_text(encoding='utf8'))
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    assert commit==build['sourceCommit'], 'Rebuild after source changes'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    for row in [build['executable'],build['observerJar'],*build['sources']]:assert bind(row['path'])==row
    assert bind(prior['package']['path'])==prior['package']
    out=args.resume_stage.resolve() if args.resume_stage else output('alilauncher-dev250-package');stage=out/'package';commands=[]
    if args.resume_stage:
        assert out.is_relative_to(Path('G:/OrbisCraft-Builds/alilauncher-dev250-package').resolve()) and stage.is_dir()
        assert not list(out.glob('*.pkg')), 'Never replace a built package'
    else:shutil.copytree(Path(prior['outputDirectory'])/'package',stage)
    for row in prior['payloads']:
        if row['target']=='sce_sys/param.sfo' or args.resume_stage and row['target']=='eboot.bin':continue
        assert bind(stage/row['target'])['sha256']==row['sha256'], row['target']
    for p in stage.rglob('*'):
        if p.is_file():p.chmod(0o666)
    spec=importlib.util.spec_from_file_location('native_package_validator',ROOT/'native/launcher-v231/verify_package_structure.py')
    validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
    auth=prior['commands'][0]['command'][-1];oelf=out/'alilauncher.oelf'
    commands.append(run([SDK/'bin/windows/create-fself.exe','-in',build['executable']['path'],'-out',oelf,'--eboot',stage/'eboot.bin','--paid','0x3800000000000011','--authinfo',auth],out,'convert-native-self'))
    lifecycle=validator.validate_lifecycle(Path(build['executable']['path']))
    tls=validator.validate_tls_layout(Path(build['executable']['path']),oelf)
    structure=validator.validate_oelf(oelf)
    assert set(structure['needed_modules'])==set(prior['oelfStructure']['needed_modules'])
    converted=validator.validate_self(stage/'eboot.bin',oelf,True,bytes.fromhex(auth))
    shutil.copyfile(build['observerJar']['path'],stage/'runtime/ps4-real-minecraft-launch.jar')
    shutil.copytree(HERE,stage/'sources/alilauncher-dev250',ignore=shutil.ignore_patterns('__pycache__'))
    for doc in ['cyrene-runtime-comparison.md','alilauncher-dev250-mega.md','alilauncher-runtime-recovery250.md']:
        source=ROOT/'docs'/doc
        if source.exists():shutil.copyfile(source,stage/('ALILAUNCHER-'+doc))
    tool=SDK/'bin/windows/PkgTool.Core.exe';content='IV0000-PSJV00004_00-ORBISCRAFT000000'
    for name,value,size in [('TITLE_ID','PSJV00004',12),('CONTENT_ID',content,48),('APP_VER','2.50',8),('VERSION','2.50',8),('TITLE','AliLauncher Mega Dev by AliHashemYT',128)]:
        commands.append(run([tool,'sfo_setentry',stage/'sce_sys/param.sfo',name,'--type','Utf8','--maxsize',size,'--value',value],out,'sfo-'+name))
    checked=[]
    elf=Path(build['executable']['path']).read_bytes()
    for row in build['preflightInputs']:
        actual=bind(stage/row['path'].removeprefix('/app0/'))
        assert all(actual[k]==row[k] for k in ['bytes','sha256'])
        assert row['sha256'].encode() in elf
        checked.append(row)
    assert len(checked)==15
    # Private inherited mod licenses remain under review; this is not a public
    # redistribution package. Minecraft client files/assets are never included.
    for p in stage.rglob('*.jar'):
        with zipfile.ZipFile(p) as jar:
            assert not any(n.startswith('net/minecraft/') for n in jar.namelist()),p
    assert not any('/assets/objects/' in p.as_posix() for p in stage.rglob('*'))
    changed=[]
    for row in prior['payloads']:
        if row['target']=='sce_sys/param.sfo' or bind(stage/row['target'])['sha256']!=row['sha256']:changed.append(row['target'])
    allowed={'eboot.bin','sce_sys/param.sfo','runtime/ps4-real-minecraft-launch.jar','alilauncher-build.json','c1-payload-manifest.json'}
    assert set(changed)<=allowed, changed
    metadata=dict(schema=1,version='2.50',brand='AliLauncher by AliHashemYT',sourceCommit=commit,
        buildId=build['buildId'],privateOnly=True,publicRedistributionReady=False,accountStorageUnchanged=True,
        java17VmUnchanged=True,gpuAudioNetworkingUnchanged=True,worldsMigrated=False,
        physicalPS4Tested=False,measuredChunkSpeedup=None,rollback=prior['package'])
    (stage/'alilauncher-build.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf8')
    manifest=stage/'c1-payload-manifest.json'
    payload={p.relative_to(stage).as_posix():bind(p) for p in sorted(stage.rglob('*')) if p.is_file() and p!=manifest and p.suffix!='.gp4'}
    manifest.write_text(json.dumps(dict(schema=1,buildId=build['buildId'],payloads=payload),indent=2)+'\n',encoding='utf8')
    targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file() and p.suffix!='.gp4')
    gp4=stage/'dev250.gp4'
    commands.append(run([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],out,'gp4-template',cwd=stage))
    tree=ET.parse(gp4);files=tree.getroot().find('files');attrs=dict(files.find('file').attrib);files.clear();files.set('img_no','0')
    for rel in targets:ET.SubElement(files,'file',dict(attrs,targ_path=rel,orig_path=rel))
    rootdir=tree.getroot().find('rootdir');rootdir.clear();dirs={'':rootdir}
    for rel in targets:
        parts=rel.split('/')[:-1]
        for n in range(1,len(parts)+1):
            name='/'.join(parts[:n])
            if name not in dirs:dirs[name]=ET.SubElement(dirs['/'.join(parts[:n-1])],'dir',{'targ_name':parts[n-1]})
    tree.write(gp4,encoding='utf-8',xml_declaration=True)
    commands.append(run([tool,'pkg_build',gp4.name,out],out,'build-native-package',cwd=stage))
    pkg=out/(content+'.pkg')
    commands.append(run([tool,'pkg_validate',pkg],out,'validate-package'))
    assert not re.search(r'\[(FAIL|ERROR|BAD)\]',Path(commands[-1]['log']['path']).read_text(encoding='utf8'))
    extract=out/'extracted';commands.append(run([tool,'pkg_extract',pkg,extract],out,'extract-complete-package'))
    sfo=validator.parse_sfo((stage/'sce_sys/param.sfo').read_bytes())
    _,entries=validator.package_metadata(pkg,content,sfo,(stage/'sce_sys/icon0.png').read_bytes());verified=[]
    for rel in targets:
        p=extract/'uroot'/rel
        data=p.read_bytes() if p.is_file() else entries[{'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}[rel]]
        if rel=='sce_sys/param.sfo':assert all(validator.parse_sfo(data).get(k)==v for k,v in sfo.items())
        else:assert data==(stage/rel).read_bytes(),rel
        verified.append(dict(target=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    keystone=bind(extract/'uroot/sce_sys/keystone');assert keystone['sha256']==prior['keystone']['sha256']
    for row in checked:assert bind(extract/'uroot'/row['path'].removeprefix('/app0/'))['sha256']==row['sha256']
    report('alilauncher-dev250-package-v1.json',dict(schema=1,status='private_package_verified_not_PS4_executed',
        appVersion='2.50',titleId='PSJV00004',sourceCommit=commit,buildId=build['buildId'],
        outputDirectory=str(out),package=bind(pkg),payloads=verified,commands=commands,keystone=keystone,
        lifecycle=lifecycle,tls=tls,structure=structure,converted=converted,changedInheritedPayloads=changed,
        all15Java17PreflightMatchesExtractedPackage=True,worldsMigrated=False,accountStorageUnchanged=True,
        proprietaryGameContentBundled=False,physicalPS4Tested=False,privateOnly=True))

if __name__=='__main__':main()
