"""AliLauncher by AliHashemYT. Private2.48 upgrade plus isolated Java25 image.

No proprietary Minecraft client/assets are packaged. Old Java17 runtime payloads
are preserved; every payload is extracted and verified before FTP delivery.
"""
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume-stage',type=Path);args=parser.parse_args()
    frontPath=ROOT/'artifacts/alilauncher-dev248-build-v1.json';gamePath=ROOT/'artifacts/minecraft263-game-build-v248.json';checkPath=ROOT/'artifacts/minecraft263-game-checks-v248.json'
    front=json.loads(frontPath.read_text(encoding='utf8'));game=json.loads(gamePath.read_text(encoding='utf8'));checks=json.loads(checkPath.read_text(encoding='utf8'))
    assert checks['status']=='PC_checks_passed_not_PS4_acceptance'
    assert checks['checkerSource']==bind(HERE/'game248/checks.py')
    assert checks['hookVerifierSource']==bind(HERE/'game248/verify_hooks.py')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    assert front['sourceCommit']==game['sourceCommit']
    runtimeCommit=front['sourceCommit']
    subprocess.run(['git','merge-base','--is-ancestor',runtimeCommit,commit],cwd=ROOT,check=True)
    since=subprocess.check_output(['git','diff','--name-only',runtimeCommit,commit,'--','native/minecraft-263/game248'],cwd=ROOT,text=True).splitlines()
    # Validator-only fixes need no relink. Its exact source is bound above;
    # every compiled runtime source/object/image remains pinned below.
    assert all(Path(p).name in ['package.py','collect.py','deliver.py','checks.py'] for p in since),'Runtime source changed; rebuild the native executables'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    for r in [*front['sources'],*game['sources'],front['executable'],game['executable'],front['observerJar'],game['image']]:assert bind(r['path'])==r
    prior=json.loads(Path('G:/OrbisCraft-Builds/dev234/package-001/package.json').read_text(encoding='utf8'));assert bind(prior['package']['path'])==prior['package']
    out=args.resume_stage.resolve() if args.resume_stage else output('alilauncher-dev248-package');stage=out/'package';commands=[]
    if args.resume_stage:
        assert out.is_relative_to(Path('G:/OrbisCraft-Builds/alilauncher-dev248-package').resolve()) and stage.is_dir()
        assert not list(out.glob('*.pkg')),'Never replace a previously built package'
    else:shutil.copytree(Path(prior['outputDirectory'])/'package',stage)
    for row in prior['payloads']:
        p=stage/row['target']
        if row['target']=='sce_sys/param.sfo' or args.resume_stage and row['target'] in ['eboot.bin','runtime/ps4-real-minecraft-launch.jar','c1-payload-manifest.json','alilauncher-build.json']:continue
        assert bind(p)['sha256']==row['sha256'],'Inherited2.34 stage changed: '+row['target']
    for p in stage.rglob('*'):
        if p.is_file():p.chmod(0o666)
    tool=SDK/'bin/windows/PkgTool.Core.exe'
    def checked(c,label,cwd=None,timeout=900):
        c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=dict(os.environ,OO_PS4_TOOLCHAIN=str(SDK),DOTNET_ROLL_FORWARD='Major'),capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout)
        log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True)
        assert p.returncode==0,str(log);return p.stdout+p.stderr
    spec=importlib.util.spec_from_file_location('package_validator',HERE/'verify_package_structure.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    auth=prior['commands'][0]['command'][-1]
    lifecycles={};tls={};structures={}
    for name,build in [('eboot',front),('game263',game)]:
        oelf=out/(name+'.oelf');target=stage/('eboot.bin' if name=='eboot' else 'game263.bin')
        checked([SDK/'bin/windows/create-fself.exe','-in',build['executable']['path'],'-out',oelf,'--eboot',target,'--paid','0x3800000000000011','--authinfo',auth],'convert-self-'+name)
        lifecycles[name]=v.validate_lifecycle(Path(build['executable']['path']));tls[name]=v.validate_tls_layout(Path(build['executable']['path']),oelf)
        expected=set(prior['oelfStructure']['needed_modules']) if name=='eboot' else {'libkernel.prx','libSceGnmDriver.prx','libSceVideoOut.prx','libSceSystemService.prx','libSceSysmodule.prx','libSceUserService.prx','libScePad.prx','libSceKeyboard.prx','libSceMouse.prx','libSceAudioOut.prx','libSceNet.prx'}
        structures[name]=dict(self=v.validate_self(target,oelf,True,bytes.fromhex(auth)),oelf=v.validate_oelf(oelf,expected))
    shutil.copyfile(front['observerJar']['path'],stage/'runtime/ps4-real-minecraft-launch.jar')
    shutil.copytree(game['imageDirectory'],stage/'jre25',dirs_exist_ok=True)
    for row in game['packaged']:
        dest=stage/row['target'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(row['file']['path'],dest)
    (stage/'game263/ready.ini').write_text('schema=1\nminecraft=26.3\njava=25\nstatus=experimental\nrenderer=vulkan\nphysicalTitleScreenVerified=false\n',encoding='ascii')
    for row in front['preflightInputs']:
        actual=bind(stage/row['path'].removeprefix('/app0/'));assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256'],row['path']
    assert len(front['preflightInputs'])==15
    for row in game['preflight']:
        if row['target'].startswith('/app0/'):
            actual=bind(stage/row['target'].removeprefix('/app0/'));assert {k:actual[k] for k in ['bytes','sha256']}=={k:row['file'][k] for k in ['bytes','sha256']}
    assert bind(stage/'jre25/lib/modules')['sha256']==game['image']['sha256']
    legal=stage/'game263/legal';legal.mkdir(exist_ok=True)
    for name in ['LICENSE','ADDITIONAL_LICENSE_INFO','ASSEMBLY_EXCEPTION']:shutil.copyfile(SOURCE/name,legal/('OpenJDK-'+name+'.txt'))
    dependencies=json.loads((HERE/'game/graphics-sources.lock.json').read_text(encoding='utf8'))
    for row in dependencies['sources']:
        folder=legal/row['name'];folder.mkdir(exist_ok=True)
        source=Path(row['directory'])
        for p in source.iterdir():
            if p.is_file() and any(s in p.name.upper() for s in ['LICENSE','COPYING','NOTICE','AUTHORS']):shutil.copyfile(p,folder/p.name)
        if (source/'docs/FTL.TXT').is_file():shutil.copyfile(source/'docs/FTL.TXT',folder/'FTL.TXT')
    for name,source in [('LWJGL-LICENSE.md','G:/OrbisCraft-Builds/sources/lwjgl3-3.4.3/LICENSE.md'),('SDL-LICENSE.txt','G:/OrbisCraft-Builds/sources/SDL-3.4.14/LICENSE.txt'),('libffi-LICENSE.txt','G:/OrbisCraft-Builds/sources/libffi-3.8.0/LICENSE')]:shutil.copyfile(source,legal/name)
    anchorProof=json.loads((ROOT/'artifacts/minecraft263-host-checks-v248.json').read_text(encoding='utf8'))
    license=anchorProof['upstreamLicense'];assert bind(license['path'])==license
    shutil.copyfile(license['path'],legal/'orbis-compat-LICENSE.txt')
    # Include original integration recipes/derivatives, not upstream game code.
    shutil.copytree(HERE/'game',stage/'sources/minecraft263-game',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
    for revision in ['game236','game237','game238','game239','game240','game241','game242','game243','game244','game245','game246','game247','game248']:shutil.copytree(HERE/revision,stage/'sources'/('minecraft263-'+revision),ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
    retained=json.loads((ROOT/'artifacts/minecraft263-verifier-v237.json').read_text(encoding='utf8'))
    for row in retained['sources']:
        source=Path(row['path']);assert bind(source)==row
        dest=stage/'sources/minecraft263-retained-verifier'/source.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(source,dest)
    for row in game['sources']:
        p=Path(row['path']);dest=stage/'sources/minecraft263-game-generated'/p.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(p,dest)
    for row in front['sources']:
        p=Path(row['path']);dest=stage/'sources/alilauncher-dev248-generated'/p.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(p,dest)
    shutil.copyfile(ROOT/'docs/minecraft263-dev248-anchor.md',stage/'ALILAUNCHER-DEV-2.48.md')
    content='IV0000-PSJV00004_00-ORBISCRAFT000000'
    for name,value,size in [('TITLE_ID','PSJV00004',12),('CONTENT_ID',content,48),('APP_VER','2.48',8),('VERSION','2.48',8),('TITLE','AliLauncher Dev by AliHashemYT',128)]:checked([tool,'sfo_setentry',stage/'sce_sys/param.sfo',name,'--type','Utf8','--maxsize',size,'--value',value],'sfo-'+name)
    for p in stage.rglob('*.jar'):
        with zipfile.ZipFile(p) as z:assert not any(n.startswith('net/minecraft/') for n in z.namelist()),p
    assert not any('/assets/objects/' in p.as_posix() for p in stage.rglob('*'))
    metadata=dict(schema=1,version='2.48',brand='AliLauncher by AliHashemYT',sourceCommit=runtimeCommit,packagingSourceCommit=commit,buildId=front['buildId'],gameBuildId=game['buildId'],privateDevelopmentOnly=True,distributionPermitted=False,registrationPermissionVerified=False,ownRegistrationStillPermanent=True,clientScopedEncryptedStoragePreserved=True,worldsMigrated=False,physicalMinecraft263TitleVerified=False,java17PreflightInputs=15,java25PreflightInputs=len(game['preflight']),rollback=prior['package'])
    (stage/'alilauncher-build.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf8')
    manifest=stage/'c1-payload-manifest.json';payload={p.relative_to(stage).as_posix():bind(p) for p in sorted(stage.rglob('*')) if p.is_file() and p!=manifest and p.suffix!='.gp4'}
    manifest.write_text(json.dumps(dict(schema=1,buildId=front['buildId'],payloads=payload),indent=2)+'\n',encoding='utf8')
    targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file() and p.suffix!='.gp4')
    gp4=stage/'dev248.gp4';checked([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],'gp4-template',stage)
    tree=ET.parse(gp4);node=tree.getroot().find('files');attrs=dict(node.find('file').attrib);node.clear();node.set('img_no','0')
    for rel in targets:ET.SubElement(node,'file',dict(attrs,targ_path=rel,orig_path=rel))
    rootdir=tree.getroot().find('rootdir');rootdir.clear();dirs={'':rootdir}
    for name in targets:
        parts=name.split('/')[:-1]
        for n in range(1,len(parts)+1):
            rel='/'.join(parts[:n])
            if rel not in dirs:dirs[rel]=ET.SubElement(dirs['/'.join(parts[:n-1])],'dir',{'targ_name':parts[n-1]})
    tree.write(gp4,encoding='utf-8',xml_declaration=True)
    checked([tool,'pkg_build',gp4.name,out],'build-real-native-package',stage)
    package=out/(content+'.pkg');text=checked([tool,'pkg_validate',package],'validate-complete-package');assert not re.search(r'\[(FAIL|ERROR|BAD)\]',text)
    extract=out/'extracted';checked([tool,'pkg_extract',package,extract],'extract-complete-package')
    sfo=v.parse_sfo((stage/'sce_sys/param.sfo').read_bytes());_,entries=v.package_metadata(package,content,sfo,(stage/'sce_sys/icon0.png').read_bytes());files=[]
    for rel in targets:
        p=extract/'uroot'/rel;data=p.read_bytes() if p.is_file() else entries[{'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}[rel]]
        if rel=='sce_sys/param.sfo':assert all(v.parse_sfo(data).get(k)==value for k,value in sfo.items())
        else:assert data==(stage/rel).read_bytes(),rel
        files.append(dict(target=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    keystone=bind(extract/'uroot/sce_sys/keystone');assert keystone['sha256']==prior['keystone']['sha256']
    for row in front['preflightInputs']:assert bind(extract/'uroot'/row['path'].removeprefix('/app0/'))['sha256']==row['sha256']
    from contract import package_check
    earlyContract=package_check(game,extract/'uroot')
    result=dict(schema=1,status='private_actual26_candidate_package_verified_not_PS4_executed',titleId='PSJV00004',appVersion='2.48',package=bind(package),outputDirectory=str(out),sourceCommit=runtimeCommit,packagingSourceCommit=commit,buildId=front['buildId'],gameBuildId=game['buildId'],frontend=bind(frontPath),game=bind(gamePath),checks=bind(checkPath),commands=commands,payloads=files,keystone=keystone,lifecycle=lifecycles,tls=tls,structures=structures,all15Java17PreflightMatchesExtractedPackage=True,game263PayloadInputsMatch=True,earlyNativeHashChecksOnExtractedPackage=earlyContract,proprietaryGameContentBundled=False,accountStorageUnchanged=True,worldsMigrated=False,physicalPS4Tested=False,privateOnly=True,distributionPermitted=False)
    report('alilauncher-dev248-package-v1.json',result)
if __name__=='__main__':main()
