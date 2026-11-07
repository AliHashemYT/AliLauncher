"""AliLauncher by AliHashemYT. Verify every extracted private USB candidate byte."""
import argparse, hashlib, importlib.util, json, re, shutil, subprocess, zipfile
import xml.etree.ElementTree as ET
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume-stage',type=Path);args=parser.parse_args()
    buildPath=ROOT/'artifacts/alilauncher-dev251-build-v1.json'
    build=json.loads(buildPath.read_text(encoding='utf8'))
    gamePath=ROOT/'artifacts/minecraft263-game-build-v251.json';game=json.loads(gamePath.read_text(encoding='utf8'))
    benchPath=ROOT/'artifacts/alilauncher-c2-benchmark251.json';bench=json.loads(benchPath.read_text(encoding='utf8'))
    prior=json.loads(BASE_PACKAGE.read_text(encoding='utf8'))
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    assert commit==build['sourceCommit'], 'Rebuild after source changes'
    assert commit==game['sourceCommit'], 'Rebuild Java25 after source changes'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    for row in [build['executable'],build['observerJar'],*build['sources']]:assert bind(row['path'])==row
    for row in [game['executable'],*game['sources'],bench['binary'],*bench['sources']]:assert bind(row['path'])==row
    for row in bench['runtimeFiles']:assert bind(row['file']['path'])==row['file']
    assert bind(prior['package']['path'])==prior['package']
    out=args.resume_stage.resolve() if args.resume_stage else output('alilauncher-dev251-package');stage=out/'package';commands=[]
    if args.resume_stage:
        assert out.is_relative_to(Path('G:/OrbisCraft-Builds/alilauncher-dev251-package').resolve()) and stage.is_dir()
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
    # The experimental processes are additional files, never replacements of
    # the working Java17/C1 game runtime or any console instance data.
    sysmoduleValidator=ROOT/'native/minecraft-263/verify_package_structure.py'
    spec=importlib.util.spec_from_file_location('experimental_package_validator',sysmoduleValidator);experimental=importlib.util.module_from_spec(spec);spec.loader.exec_module(experimental)
    additional={}
    gameOelf=out/'game263.oelf'
    commands.append(run([SDK/'bin/windows/create-fself.exe','-in',game['executable']['path'],'-out',gameOelf,'--eboot',stage/'game263.bin','--paid','0x3800000000000011','--authinfo',auth],out,'convert-real-Java25-game-SELF'))
    additional['game263']=dict(lifecycle=validator.validate_lifecycle(Path(game['executable']['path'])),tls=validator.validate_tls_layout(Path(game['executable']['path']),gameOelf),self=validator.validate_self(stage/'game263.bin',gameOelf,True,bytes.fromhex(auth)),oelf=experimental.validate_oelf(gameOelf,{'libkernel.prx','libSceGnmDriver.prx','libSceVideoOut.prx','libSceSystemService.prx','libSceSysmodule.prx','libSceUserService.prx','libScePad.prx','libSceKeyboard.prx','libSceMouse.prx','libSceAudioOut.prx','libSceNet.prx'}))
    shutil.copytree(game['imageDirectory'],stage/'jre25',dirs_exist_ok=True)
    for row in game['packaged']:
        dest=stage/row['target'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(row['file']['path'],dest)
    (stage/'game263/ready.ini').write_text('schema=1\nminecraft=26.3\njava=25\nstatus=experimental\nrenderer=vulkan\nphysicalTitleScreenVerified=false\n',encoding='ascii')
    shutil.copytree(bench['runtimeDirectory'],stage/'runtime-c2',dirs_exist_ok=True);shutil.copyfile(bench['binary']['path'],stage/'c2bench.bin')
    benchOut=Path(bench['outputDirectory']);additional['c2bench']=dict(lifecycle=validator.validate_lifecycle(Path(bench['executable']['path'])),tls=validator.validate_tls_layout(Path(bench['executable']['path']),benchOut/'c2bench.oelf'),self=validator.validate_self(stage/'c2bench.bin',benchOut/'c2bench.oelf',True,bytes.fromhex(auth)),oelf=experimental.validate_oelf(benchOut/'c2bench.oelf',{'libkernel.prx','libSceSystemService.prx','libSceSysmodule.prx'}))
    for row in game['preflight']:
        if row['target'].startswith('/app0/'):assert bind(stage/row['target'][6:])['sha256']==row['file']['sha256']
    for row in bench['runtimeFiles']:assert bind(stage/row['target'][6:])['sha256']==row['file']['sha256']
    shutil.copytree(HERE,stage/'sources/alilauncher-dev251',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT/'native/runtime-next251',stage/'sources/runtime-next251',ignore=shutil.ignore_patterns('__pycache__'))
    legal=stage/'game263/legal';legal.mkdir(exist_ok=True)
    upstream=ROOT/'.deps/openjdk25-freebsd'
    for name in ['LICENSE','ADDITIONAL_LICENSE_INFO','ASSEMBLY_EXCEPTION']:shutil.copyfile(upstream/name,legal/('OpenJDK-'+name+'.txt'))
    graphics=json.loads((ROOT/'native/minecraft-263/game/graphics-sources.lock.json').read_text(encoding='utf8'))
    for row in graphics['sources']:
        folder=legal/row['name'];folder.mkdir(exist_ok=True)
        for p in Path(row['directory']).iterdir():
            if p.is_file()and any(s in p.name.upper()for s in ['LICENSE','COPYING','NOTICE','AUTHORS']):shutil.copyfile(p,folder/p.name)
    for name,source in [('LWJGL-LICENSE.md','G:/OrbisCraft-Builds/sources/lwjgl3-3.4.3/LICENSE.md'),('SDL-LICENSE.txt','G:/OrbisCraft-Builds/sources/SDL-3.4.14/LICENSE.txt'),('libffi-LICENSE.txt','G:/OrbisCraft-Builds/sources/libffi-3.8.0/LICENSE')]:shutil.copyfile(source,legal/name)
    shutil.copyfile(ROOT/'native/runtime-next251/licenses/XZ-COPYING.txt',stage/'ALILAUNCHER-XZ-COPYING.txt')
    shutil.copyfile(ROOT/'docs/alilauncher-mega251.md',stage/'ALILAUNCHER-MEGA-DEV-2.51.md')
    for name in ['CREDITS.md','THIRD_PARTY_NOTICES.md']:shutil.copyfile(ROOT/name,stage/('ALILAUNCHER-'+name))
    for doc in ['cyrene-runtime-comparison.md','alilauncher-dev251-mega.md','alilauncher-runtime-recovery251.md']:
        source=ROOT/'docs'/doc
        if source.exists():shutil.copyfile(source,stage/('ALILAUNCHER-'+doc))
    tool=SDK/'bin/windows/PkgTool.Core.exe';content='IV0000-PSJV00004_00-ORBISCRAFT000000'
    for name,value,size in [('TITLE_ID','PSJV00004',12),('CONTENT_ID',content,48),('APP_VER','2.51',8),('VERSION','2.51',8),('TITLE','AliLauncher Mega Dev by AliHashemYT',128)]:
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
    metadata=dict(schema=1,version='2.51',brand='AliLauncher by AliHashemYT',sourceCommit=commit,
        buildId=build['buildId'],privateOnly=True,publicRedistributionReady=False,accountStorageUnchanged=True,
        java17VmUnchanged=True,gpuAudioNetworkingUnchanged=True,worldsMigrated=False,c2GameActivationEnabled=False,game263BuildId=game['buildId'],
        physicalPS4Tested=False,measuredChunkSpeedup=None,rollback=prior['package'])
    (stage/'alilauncher-build.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf8')
    manifest=stage/'c1-payload-manifest.json'
    payload={p.relative_to(stage).as_posix():bind(p) for p in sorted(stage.rglob('*')) if p.is_file() and p!=manifest and p.suffix!='.gp4'}
    manifest.write_text(json.dumps(dict(schema=1,buildId=build['buildId'],payloads=payload),indent=2)+'\n',encoding='utf8')
    targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file() and p.suffix!='.gp4')
    gp4=stage/'dev251.gp4'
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
    # Execute the real native SHA contract against the fully extracted PKG,
    # covering all70 Java25 inputs and its early aliases (including policy).
    commands.append(run(['python',ROOT/'native/runtime-next251/verify_game.py','--stage',extract/'uroot'],out,'execute-all70-extracted-game-input-checks'))
    for row in bench['runtimeFiles']:assert bind(extract/'uroot'/row['target'][6:])['sha256']==row['file']['sha256']
    report('alilauncher-dev251-package-v1.json',dict(schema=1,status='private_package_verified_not_PS4_executed',
        appVersion='2.51',titleId='PSJV00004',sourceCommit=commit,buildId=build['buildId'],
        outputDirectory=str(out),package=bind(pkg),payloads=verified,commands=commands,keystone=keystone,
        lifecycle=lifecycle,tls=tls,structure=structure,converted=converted,changedInheritedPayloads=changed,
        all15Java17PreflightMatchesExtractedPackage=True,worldsMigrated=False,accountStorageUnchanged=True,
        proprietaryGameContentBundled=False,physicalPS4Tested=False,privateOnly=True,additionalNativeImages=additional,
        all70Java25PreflightMatchesExtractedPackage=True,c2RuntimeFilesVerified=len(bench['runtimeFiles']),sourceBuiltC2Benchmark=bind(benchPath),java25Game=bind(gamePath)))

if __name__=='__main__':main()
