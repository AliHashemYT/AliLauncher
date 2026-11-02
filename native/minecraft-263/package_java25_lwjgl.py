"""Standalone Java25/LWJGL/SDL integration package, no game content."""
from common import *
import importlib.util,shutil,xml.etree.ElementTree as ET,re
buildPath=ROOT/'artifacts/java25-lwjgl343-build-v1.json';build=json.loads(buildPath.read_text(encoding='utf8'))
assert bind(build['executable']['path'])==build['executable'] and bind(build['image']['path'])==build['image']
prior=json.loads((ROOT/'artifacts/alilauncher-package-2.31.json').read_text(encoding='utf8'))
out=output('java25-lwjgl343-package');stage=out/'package';(stage/'sce_sys').mkdir(parents=True);commands=[]
tool=SDK/'bin/windows/PkgTool.Core.exe'
def checked(c,label,cwd=None,timeout=600):
    c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=dict(os.environ,OO_PS4_TOOLCHAIN=str(SDK),DOTNET_ROLL_FORWARD='Major'),
        capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout)
    log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
    print(label,p.returncode,flush=True);assert p.returncode==0,str(log);return p.stdout+p.stderr
for name in ['param.sfo','icon0.png']:
    shutil.copyfile(Path(prior['outputDirectory'])/'package/sce_sys'/name,stage/'sce_sys'/name);(stage/'sce_sys'/name).chmod(0o666)
content='IV0000-ALIP26301_00-ALILAUNCHER26301'
for name,value,size in [('TITLE_ID','ALIP26301',12),('CONTENT_ID',content,48),('APP_VER','0.12',8),('VERSION','0.12',8),('TITLE','AliLauncher 26.3 Port Check',128)]:
    checked([tool,'sfo_setentry',stage/'sce_sys/param.sfo',name,'--type','Utf8','--maxsize',size,'--value',value],'sfo-'+name)
auth=prior['commands'][0]['command'][-1];oelf=out/'java25.oelf';eboot=stage/'eboot.bin'
checked([SDK/'bin/windows/create-fself.exe','-in',build['executable']['path'],'-out',oelf,'--eboot',eboot,'--paid','0x3800000000000011','--authinfo',auth],'convert-self')
spec=importlib.util.spec_from_file_location('validator',HERE/'verify_package_structure.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
elf=Path(build['executable']['path']);lifecycle=v.validate_lifecycle(elf);tls=v.validate_tls_layout(elf,oelf)
selfResult=v.validate_self(eboot,oelf,True,bytes.fromhex(auth))
oelfResult=v.validate_oelf(oelf,{'libkernel.prx','libSceGnmDriver.prx','libSceVideoOut.prx','libSceSystemService.prx','libSceSysmodule.prx','libSceUserService.prx','libScePad.prx','libSceKeyboard.prx','libSceMouse.prx'})
# Source-built BSD image, not host Java25 runtime binaries/classes.
image=Path(build['imageDirectory']);shutil.copytree(image,stage/'jre25')
assert bind(stage/'jre25/lib/modules')['sha256']==build['image']['sha256']
shutil.copyfile(build['jar']['path'],stage/'native25-smoke.jar')
assert bind(stage/'native25-smoke.jar')['sha256']==build['jar']['sha256']
for row in build['jars']:
    assert bind(row['file']['path'])==row['file']
    shutil.copyfile(row['file']['path'],stage/row['target'])
    assert bind(stage/row['target'])['sha256']==row['file']['sha256']
shutil.copytree(HERE,stage/'port-source',ignore=shutil.ignore_patterns('__pycache__'))
for name in ['LICENSE','ADDITIONAL_LICENSE_INFO','ASSEMBLY_EXCEPTION']:
    if (SOURCE/name).is_file():shutil.copyfile(SOURCE/name,stage/('OpenJDK-'+name+'.txt'))
shutil.copytree(SOURCE/'src/java.base/share/legal',stage/'legal/java.base')
for name,p in [('Mesa-license.rst',Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/docs/license.rst')),
               ('SDL-LICENSE.txt',Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14/LICENSE.txt')),
               ('YUV-LICENSE.txt',Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14/src/video/yuv2rgb/LICENSE')),
               ('LWJGL-LICENSE.txt',Path('G:/OrbisCraft-Builds/sources/lwjgl3-3.4.3/LICENSE.md')),
               ('LIBFFI-LICENSE.txt',Path('G:/OrbisCraft-Builds/sources/libffi-3.8.0/LICENSE'))]:
    assert p.is_file(),str(p)
    shutil.copyfile(p,stage/name)
# Publish the exact derivative sources and pin/patch scripts alongside notices.
java=json.loads((ROOT/'artifacts/lwjgl343-java-port-v1.json').read_text(encoding='utf8'))
for row in java['sources']:
    p=Path(row['path']);assert bind(p)==row
    dest=stage/'derived-lwjgl-source'/p.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(p,dest)

(stage/'PORT-CHECK.txt').write_text((HERE/'PORT-CHECK-0.12.txt').read_text(encoding='utf8'),encoding='utf8')
(stage/'build.json').write_text(json.dumps(dict(buildId=build['buildId'],buildReceipt=bind(buildPath),image=build['image'],jar=build['jar'],consoleTested=False),indent=2),encoding='utf8')
targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file())
expectedJars={'native25-smoke.jar'}|{x['target'] for x in build['jars']}
assert {x for x in targets if x.endswith('.jar')}==expectedJars
assert not any('natives-windows' in x or x.endswith(('.dll','.so','.dylib')) for x in targets)

assert not any(p.endswith(('.dll','.exe')) or '/assets/objects/' in p or 'minecraft-' in Path(p).name and p.endswith('.jar') for p in targets)
gp4=stage/'java25.gp4';checked([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],'gp4-template',stage)
tree=ET.parse(gp4);node=tree.getroot().find('files');attrs=dict(node.find('file').attrib);node.clear();node.set('img_no','0')
for rel in targets:ET.SubElement(node,'file',dict(attrs,targ_path=rel,orig_path=rel))
rootdir=tree.getroot().find('rootdir');rootdir.clear();dirs={'':rootdir}
for name in targets:
    parts=name.split('/')[:-1]
    for n in range(1,len(parts)+1):
        rel='/'.join(parts[:n])
        if rel not in dirs:dirs[rel]=ET.SubElement(dirs['/'.join(parts[:n-1])],'dir',{'targ_name':parts[n-1]})
tree.write(gp4,encoding='utf-8',xml_declaration=True)
checked([tool,'pkg_build',gp4.name,out],'build-package',stage)
pkg=out/(content+'.pkg');text=checked([tool,'pkg_validate',pkg],'validate-package');assert not re.search(r'\[(FAIL|ERROR|BAD)\]',text)
extract=out/'extracted';checked([tool,'pkg_extract',pkg,extract],'extract-package')
sfo=v.parse_sfo((stage/'sce_sys/param.sfo').read_bytes());_,entries=v.package_metadata(pkg,content,sfo,(stage/'sce_sys/icon0.png').read_bytes());files=[]
for rel in targets:
    p=extract/'uroot'/rel
    data=p.read_bytes() if p.is_file() else entries[{'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}[rel]]
    if rel=='sce_sys/param.sfo':assert all(v.parse_sfo(data).get(k)==value for k,value in sfo.items())
    else:assert data==(stage/rel).read_bytes(),rel
    files.append(dict(target=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
report('java25-lwjgl343-package-v1.json',dict(schema=1,status='separate_Java25_native_PKG_verified_not_installed',titleId='ALIP26301',
    package=bind(pkg),outputDirectory=str(out),commands=commands,build=bind(buildPath),lifecycle=lifecycle,tls=tls,selfStructure=selfResult,oelf=oelfResult,
    payloads=files,freshProcessSingleC1=True,jvmReinitializedInSameProcess=False,
    java25ExecutedOnPs4=False,gameContentBundled=False,launcherReplaced=False,worldsTouched=False))
