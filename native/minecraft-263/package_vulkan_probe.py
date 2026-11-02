"""Small standalone port-check PKG; never repack or replace the launcher."""
from common import *
import importlib.util,os,shutil,re,xml.etree.ElementTree as ET
buildPath=ROOT/'artifacts/minecraft263-vulkan-build-v1.json';build=json.loads(buildPath.read_text(encoding='utf8'))
assert bind(build['executable']['path'])==build['executable']
prior=json.loads((ROOT/'artifacts/alilauncher-package-2.31.json').read_text(encoding='utf8'))
out=output('alilauncher-263-portcheck-package');stage=out/'package';(stage/'sce_sys').mkdir(parents=True)
tool=SDK/'bin/windows/PkgTool.Core.exe';commands=[]
def checked(c,label,cwd=None,timeout=600):
    c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=dict(os.environ,OO_PS4_TOOLCHAIN=str(SDK),DOTNET_ROLL_FORWARD='Major'),
        capture_output=True,text=True,encoding='utf8',errors='replace',timeout=timeout)
    log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
    print(label,p.returncode,flush=True);assert p.returncode==0,str(log);return p.stdout+p.stderr
for name in ['param.sfo','icon0.png']:
    shutil.copyfile(Path(prior['outputDirectory'])/'package/sce_sys'/name,stage/'sce_sys'/name);(stage/'sce_sys'/name).chmod(0o666)
content='IV0000-ALIP26301_00-ALILAUNCHER26301';assert len(content)==36
for name,value,size in [('TITLE_ID','ALIP26301',12),('CONTENT_ID',content,48),('APP_VER','0.01',8),('VERSION','0.01',8),('TITLE','AliLauncher 26.3 Port Check',128)]:
    checked([tool,'sfo_setentry',stage/'sce_sys/param.sfo',name,'--type','Utf8','--maxsize',size,'--value',value],'sfo-'+name)
auth=prior['commands'][0]['command'][-1];oelf=out/'portcheck.oelf';eboot=stage/'eboot.bin'
checked([SDK/'bin/windows/create-fself.exe','-in',build['executable']['path'],'-out',oelf,'--eboot',eboot,'--paid','0x3800000000000011','--authinfo',auth],'convert-self')
spec=importlib.util.spec_from_file_location('package_structure',HERE/'verify_package_structure.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
elf=Path(build['executable']['path']);lifecycle=v.validate_lifecycle(elf);tls=v.validate_tls_layout(elf,oelf);selfResult=v.validate_self(eboot,oelf,True,bytes.fromhex(auth));oelfResult=v.validate_oelf(oelf)
(stage/'PORT-CHECK-README.txt').write_text('AliLauncher by AliHashemYT\nhttps://www.youtube.com/@AliHashemYT\n\n26.3 PORT CHECK 0.01: native Vulkan/RADV capability queries and a small SPIR-V offscreen draw/readback. No Zink, EGL, Java VM or Minecraft is linked. No visible Minecraft screen is expected. Returns home automatically within 30 seconds; run logs are in /data/ps4java/port263. Successful process exit is not a passing GPU result; inspect the actual JSON/counters.\n\nThis is not Minecraft 26.3 and does not verify Java25, SDL, HDMI presentation, sound, input, world loading or FPS. Vulkan heap sizes are not free application memory. Existing launcher, runtimes, authentication and worlds are never accessed.\n\nOpenOrbis, Mesa/RADV, LLVM and orbis-compat retain their upstream authorship and licenses. This private development candidate inherits the documented historical driver-build provenance limitations. Not declared ready for public redistribution.\n',encoding='utf8')
(stage/'build.json').write_text(json.dumps(dict(buildId=build['buildId'],titleId='ALIP26301',buildReceipt=bind(buildPath),driver=build['driver'],consoleTested=False),indent=2),encoding='utf8')
shutil.copytree(HERE,stage/'sources',ignore=shutil.ignore_patterns('__pycache__'))
for name,p in [('Mesa-COPYING.txt',Path('D:/PS4-Java-Builds/gpu-sources/mesa-ps4-1a59cc147b54e3970814b37313e2f27357672e9d/COPYING')),
               ('SDL-LICENSE.txt',Path('G:/OrbisCraft-Builds/sources/SDL-3.4.14/LICENSE.txt')),('OpenJDK-LICENSE.txt',SOURCE/'LICENSE')]:
    if p.is_file():shutil.copyfile(p,stage/name)
targets=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file())
assert not any(x.endswith('.jar') or '/assets/objects/' in x for x in targets)
gp4=stage/'portcheck.gp4';checked([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],'gp4-template',stage)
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
    if rel=='sce_sys/param.sfo':assert all(v.parse_sfo(data).get(k)==val for k,val in sfo.items())
    else:assert data==(stage/rel).read_bytes(),rel
    files.append(dict(target=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
report('minecraft263-portcheck-package-v1.json',dict(schema=1,status='standalone_native_port_check_PKG_verified_not_installed',
    titleId='ALIP26301',title='AliLauncher 26.3 Port Check',package=bind(pkg),build=bind(buildPath),
    outputDirectory=str(out),commands=commands,lifecycle=lifecycle,tls=tls,selfStructure=selfResult,oelf=oelfResult,
    payloads=files,gameContentBundled=False,launcherReplaced=False,worldsTouched=False,consoleTested=False))
