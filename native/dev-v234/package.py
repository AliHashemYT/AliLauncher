"""AliLauncher — created and maintained by AliHashemYT. Private Dev2.34 packaging over frozen2.31."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,shutil,subprocess,os,zipfile,xml.etree.ElementTree as ET
import argparse
from build import ROOT,HERE,bind
args=argparse.ArgumentParser();args.add_argument("--build",type=Path,required=True);args.add_argument("--output",type=Path,required=True);args.add_argument('--private-personal',action='store_true');args=args.parse_args()
if not args.private_personal:raise ValueError('Explicit --private-personal selection is required')
from private_config import validate_capsule
validate_capsule((HERE/'private-personal.ini').read_text(encoding='utf8'))
def validate_package(contract,root):
 checked=[]
 for row in contract['inputs']:
  actual=bind(Path(root)/row['path'].removeprefix('/app0/'))
  assert all(actual[k]==row[k]for k in ['bytes','sha256']),row['path']
  checked.append(dict(target=row['path'],bytes=actual['bytes'],sha256=actual['sha256']))
 return checked
SDK=ROOT/'.deps/openorbis-0.5.4'
sourcePath=args.build;session=json.loads(sourcePath.read_text(encoding='utf8'))
priorPath=ROOT/'artifacts/alilauncher-package-2.31.json';prior=json.loads(priorPath.read_text(encoding='utf8'))
referencePath=Path(session['checks']['path']);reference=json.loads(referencePath.read_text(encoding='utf8'));assert reference['status']=='pc_source_checks_passed' and all(x['exitCode']==0 for x in reference['steps'])
assert session['privatePersonalAuthentication'] and session['clientScopedEncryptedStorage'] and not session['distributionPermitted'] and not session['prismPermissionVerified']
assert session['sourceBranch']=='dev/private-2.34' and session['trackedSourceCleanAtBuild']
assert all(bind(r['path'])==r for r in session['sources']),'Source changed after final build'
assert all(bind(r['path'])==r for r in session['configurationInputs'].values()),'Packaged configuration changed after build'
out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);stage=out/'package'
env=dict(os.environ,OO_PS4_TOOLCHAIN=str(SDK),DOTNET_ROLL_FORWARD='Major');commands=[]
def run(c,label,cwd=None,timeout=600):
 c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True)
 if p.returncode:raise RuntimeError(str(log))
 return p.stdout+p.stderr
shutil.copytree(Path(prior['outputDirectory'])/'package',stage)
for row in prior['payloads']:
 target=stage/row['target'];expected=row['sha256']
 if row['target']=='sce_sys/param.sfo':
  manifest=json.loads((Path(prior['outputDirectory'])/'package/c1-payload-manifest.json').read_text(encoding='utf8'));expected=manifest['payloads']['sce_sys/param.sfo']['sha256']
 assert bind(target)['sha256']==expected,'Inherited stage changed: '+row['target']
for p in stage.rglob('*'):
 if p.is_file():p.chmod(0o666)
shutil.copyfile(session['observerJar']['path'],stage/'runtime/ps4-real-minecraft-launch.jar')
BASE=ROOT/'native/launcher-v231'
shutil.copyfile(BASE/'assets/font.bin',stage/'launcher/font.bin');shutil.copyfile(BASE/'assets/icon0.png',stage/'sce_sys/icon0.png')
shutil.copytree(BASE/'assets',stage/'launcher/assets',dirs_exist_ok=True)
shutil.copytree(HERE,stage/'sources/alilauncher-dev234',ignore=shutil.ignore_patterns('__pycache__'))
shutil.copytree(ROOT/'native/alpha',stage/'sources/alpha-components-dev234',ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(ROOT/'config/account-alilauncher-development.ini',stage/'launcher/account-default.ini')
shutil.copyfile(ROOT/'config/auth-registration-policy.json',stage/'launcher/registration-policy.json')
shutil.copyfile(HERE/'private-personal.ini',stage/'launcher/private-personal.ini')
for relative,target in [('config/account-alilauncher-development.ini','launcher/account-default.ini'),('config/auth-registration-policy.json','launcher/registration-policy.json'),('native/dev-v234/private-personal.ini','launcher/private-personal.ini')]:
 assert bind(stage/target)['sha256']==session['configurationInputs'][relative]['sha256'],'Staged configuration does not match build: '+target
shutil.copyfile(ROOT/'docs/alilauncher-dev-2.34.md',stage/'ALILAUNCHER-README.md')
(stage/'ALILAUNCHER-CREDITS.txt').write_text('AliLauncher\nNative PS4 launcher by AliHashemYT\nhttps://www.youtube.com/@AliHashemYT\n\nBrand icon supplied by AliHashemYT. Original built-in artwork details: launcher/assets/artwork-ledger.json.\nCurseForge screenshots were layout references only; no CurseForge logos, advertising or proprietary artwork are bundled.\n\nOpenOrbis, OpenJDK, Mesa, LWJGL, Fabric, Controlify and all upstream mods retain their original authorship and licenses. Existing upstream legal notices remain in this package.\nBarlow font: SIL Open Font License (launcher/assets/fonts/OFL.txt). stb_image: MIT/public-domain dual license embedded in its source.\nThis private development package retains inherited provenance limitations and is not declared ready for public redistribution.\n',encoding='utf8')
contract={'inputs':session['preflightInputs']}
assert bind(session['objects']['session']['path'])==session['objects']['session']
preflightInputs=validate_package(contract,stage)
# Verify linked binary contains the current digest, with no obsolete bridge pin.
elfBytes=Path(session['executable']['path']).read_bytes()
assert contract['inputs'][13]['sha256'].encode() in elfBytes
assert prior['gamePreflightInputs'][13]['sha256'].encode() not in elfBytes
key=bind(Path(prior['outputDirectory'])/'extracted/uroot/sce_sys/keystone');assert key['sha256']=='d09eb8ab5f3b700164fc8ad85c54c2acbad71244e942aeedf7e3e7eb56408aac'
assert len(list((stage/'runtime/fabric/fabulously-optimized-5.2.8/mods').glob('*.jar')))==49
validator=ROOT/'native/launcher-v227/verify_package_structure.py';spec=importlib.util.spec_from_file_location('ali_package_validator',validator);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
auth=prior['commands'][0]['command'][-1];elf=Path(session['executable']['path']);assert bind(elf)==session['executable'];oelf=out/'ali.oelf';eboot=stage/'eboot.bin'
run([SDK/'bin/windows/create-fself.exe','-in',elf,'-out',oelf,'--eboot',eboot,'--paid','0x3800000000000011','--authinfo',auth],'convert-self')
lifecycle=v.validate_lifecycle(elf);tls=v.validate_tls_layout(elf,oelf);converted=v.validate_oelf(oelf);selfResult=v.validate_self(eboot,oelf,True,bytes.fromhex(auth))
content='IV0000-PSJV00004_00-ORBISCRAFT000000';tool=SDK/'bin/windows/PkgTool.Core.exe';sfo=stage/'sce_sys/param.sfo'
for name,value,size in [('TITLE_ID','PSJV00004',12),('CONTENT_ID',content,48),('APP_VER','2.34',8),('VERSION','2.34',8),('TITLE','AliLauncher Dev by AliHashemYT',128)]:run([tool,'sfo_setentry',sfo,name,'--type','Utf8','--maxsize',str(size),'--value',value],'sfo-'+name)
sfoValues=v.parse_sfo(sfo.read_bytes());assert sfoValues['TITLE_ID']=='PSJV00004' and sfoValues['APP_VER']=='2.34'
for item in stage.rglob('*.jar'):
 with zipfile.ZipFile(item) as archive:
  names=set(archive.namelist());assert 'net/minecraft/client/main/Main.class' not in names and 'com/mojang/authlib/GameProfile.class' not in names and 'optifine/OptiFineClassTransformer.class' not in names
assert not any('/assets/objects/' in p.as_posix() for p in stage.rglob('*'))
oldPayloads={row['target']:row['sha256'] for row in prior['payloads']};unchanged=[];changed=[]
for rel,digest in oldPayloads.items():
 p=stage/rel
 if rel in {'c1-payload-manifest.json','alilauncher-build.json'}:changed.append(rel)
 elif p.is_file() and bind(p)['sha256']==digest:unchanged.append(rel)
 else:changed.append(rel)
allowed={'eboot.bin','sce_sys/param.sfo','sce_sys/icon0.png','launcher/font.bin','runtime/ps4-real-minecraft-launch.jar','c1-payload-manifest.json','alilauncher-build.json','ALILAUNCHER-README.md'}
assert set(changed)<=allowed,'Unexpected runtime change '+str(set(changed)-allowed)
metadata=dict(sourceCommit=session['sourceCommit'],rollback=session['rollback'],nativeGameDataPathsUnchanged=True,registration='Explicit personal Prism override; own registration remains permanent and pending Minecraft Services approval',prismEnabled=True,prismOverridePersonalOnly=True,prismPermissionVerified=False,distributionPermitted=False,privateAccountMemoryOnly=False,clientScopedEncryptedStorage=True,schema=1,appVersion='2.34',brand='AliLauncher by AliHashemYT',source=bind(sourcePath),reference=bind(referencePath),baseline=bind(priorPath),physicalPs4Verified=False,gameRuntimeChanged=False,launcherServiceClassesChanged=True,engineBaseline='2.30 native frontend baseline / unchanged 2.27 game engine',sameTitleIdAndKeystone=True,legacyWorldsMigrated=False,unchangedInheritedPayloads=len(unchanged),changedInheritedPayloads=changed,uiLogicalResolution=[1280,720],launcherOutputs=[[1280,720],[1920,1080]],ui1080UsesScaledLogicalCanvas=True,privateDevelopmentPackage=True,publicRedistributionReady=False)
metadata.update(nativeGamePreflightRecompiled=True,gameSessionBodyChanged=False,
    nativeGamePreflightContract=contract,gameRuntimePayloadsChanged=True,
    engineBaseline='2.31 native runtime, rebuilt frontend and preflight; source-built alpha bridge')
(stage/'alilauncher-build.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf8')
manifest=stage/'c1-payload-manifest.json';payload={p.relative_to(stage).as_posix():bind(p) for p in sorted(stage.rglob('*')) if p.is_file() and p!=manifest and p.suffix!='.gp4'};manifest.write_text(json.dumps(dict(schema=1,buildId=session['buildId'],payloads=payload),indent=2)+'\n',encoding='utf8')
targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file() and p.suffix!='.gp4')
gp4=stage/'alilauncher.gp4';run([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],'gp4-template',stage)
tree=ET.parse(gp4);node=tree.getroot().find('files');attrs=dict(node.find('file').attrib);node.clear();node.set('img_no','0')
for rel in targets:ET.SubElement(node,'file',dict(attrs,targ_path=rel,orig_path=rel))
rootdir=tree.getroot().find('rootdir');rootdir.clear();dirs={'':rootdir}
for name in targets:
 parts=name.split('/')[:-1]
 for n in range(1,len(parts)+1):
  rel='/'.join(parts[:n])
  if rel not in dirs:dirs[rel]=ET.SubElement(dirs['/'.join(parts[:n-1])],'dir',{'targ_name':parts[n-1]})
tree.write(gp4,encoding='utf-8',xml_declaration=True);run([tool,'pkg_build',gp4.name,out],'build-package',stage)
package=out/(content+'.pkg');text=run([tool,'pkg_validate',package],'validate-crypto');assert not re.search(r'\[(FAIL|ERROR|BAD)\]',text)
extract=out/'extracted';run([tool,'pkg_extract',package,extract],'extract-package')
newKey=bind(extract/'uroot/sce_sys/keystone');assert newKey['sha256']==key['sha256'],'Generated account keystone changed';key=newKey
raw,entries=v.package_metadata(package,content,sfoValues,(stage/'sce_sys/icon0.png').read_bytes());verified=[]
for rel in targets:
 expected=(stage/rel).read_bytes();p=extract/'uroot'/rel
 if p.is_file():actual=p.read_bytes()
 else:actual=entries[{'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}[rel]]
 if rel=='sce_sys/param.sfo':assert all(v.parse_sfo(actual).get(k)==value for k,value in sfoValues.items()),'SFO values changed during package serialization'
 else:assert actual==expected,'Extracted mismatch '+rel
 verified.append(dict(target=rel,bytes=len(actual),sha256=hashlib.sha256(actual).hexdigest()))
receipt=dict(schema=1,status='native_PKG_crypto_structure_and_all_extracted_payloads_verified',title='AliLauncher Dev by AliHashemYT',appVersion='2.34',package=bind(package),outputDirectory=str(out),source=bind(sourcePath),reference=bind(referencePath),baseline=bind(priorPath),metadata=metadata,keystone=key,commands=commands,payloads=verified,lifecycle=lifecycle,tls=tls,oelfStructure=converted,selfStructure=selfResult,physicalPs4Verified=False,uploaded=False)
receipt['sourceCommit']=session['sourceCommit'];receipt['sourceBranch']=session['sourceBranch'];receipt['buildId']=session['buildId'];receipt['rollback']=session['rollback'];receipt['knownLimitations']=['Private development only; inherited native archives and package tree, not clean-clone reproducible','Explicit personal Prism override only; no upstream permission or redistribution approval claimed; own Minecraft Services review pending','Private refresh credentials use client-scoped PS4 encrypted SaveData; jailbreak-privileged code is outside its protection; cold restart still requires physical verification','No new physical gameplay or download recovery pass yet','DNS remains the working development-router configuration; no system setting changed']
receipt['gamePreflightInputs']=validate_package(contract,extract/'uroot')
assert receipt['gamePreflightInputs']==preflightInputs
receipt['nativePreflightMatchesExtractedPackage']=True
for relative,target in [('config/account-alilauncher-development.ini','launcher/account-default.ini'),('config/auth-registration-policy.json','launcher/registration-policy.json'),('native/dev-v234/private-personal.ini','launcher/private-personal.ini')]:
 assert bind(extract/'uroot'/target)['sha256']==session['configurationInputs'][relative]['sha256'],'Extracted configuration does not match build: '+target
receipt['configurationHashesMatchBuild']=True
receipt['packagingSourceCommit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
target=out/'package.json';target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print('PACKAGE_RECEIPT',target)
