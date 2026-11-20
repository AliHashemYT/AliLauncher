"""Build the real frontend, USB bridge and matching fifteen-input C1 preflight."""
import json
from pathlib import Path
import shutil
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, JDK, bind, output, report, run, xz_jar
from frontend import prepare
from c2_embed import once


def main():
    out=output('alilauncher-frontend253')
    print(out,flush=True)
    front=json.loads((ROOT/'artifacts/alilauncher-dev251-build-v1.json').read_text())
    tests=json.loads((ROOT/'artifacts/runtime253-tests.json').read_text())
    for row in tests['sources']+tests['inventories']:
        assert bind(row['path'])==row
    assert all(r['checks']>=28 for r in tests['versions'])
    base=Path(front['outputDirectory'])
    tree=out/'frontend-source'
    shutil.copytree(base/'frontend-source',tree)
    prepare(tree)
    jar=out/'ps4-real-minecraft-launch.jar'
    assert bind(front['observerJar']['path'])==front['observerJar']
    additions={}
    classes=out/'service-classes'
    image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
    source_files=[HERE/'services/NativeRuntimeInstaller.java',HERE/'services/RuntimeCatalog.java']
    service_step=run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods',
        '-XDstringConcat=inline','-proc:none','-encoding','UTF-8','-cp',front['observerJar']['path']+';'+str(xz_jar()),
        '-d',classes,*source_files],out,'compile-native-Java17-image-services')
    for row in tests['inventories']:
        src=Path(row['path'])
        shutil.copyfile(src,classes/'org/ps4java/services'/src.name)
    for p in (classes/'org/ps4java/services').iterdir():
        if p.name in ('NativeRuntimeInstaller.class','RuntimeCatalog.class') or p.name.endswith('-files.json'):
            additions[p.relative_to(classes).as_posix()]=p.read_bytes()
    assert len(additions)==4
    with zipfile.ZipFile(front['observerJar']['path']) as old,zipfile.ZipFile(jar,'w') as new:
        for info in old.infolist():
            if info.filename not in additions:
                new.writestr(info,old.read(info))
        for name,data in sorted(additions.items()):
            new.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),data)
    snapshot=bind(jar)
    inputs=[r.copy() for r in front['preflightInputs']]
    leaf=next(r for r in inputs if r['path'].endswith('/'+jar.name))
    header=(base/'minecraft_inputs.h').read_text()
    import re
    pattern=re.escape('"'+leaf['path']+'"')+r',\s*'+str(leaf['bytes'])+r'ULL,\s*"'+leaf['sha256']+'"'
    header,count=re.subn(pattern,'"'+leaf['path']+'",'+str(snapshot['bytes'])+'ULL,"'+snapshot['sha256']+'"',header)
    assert count==1 and len(inputs)==15
    leaf.update(bytes=snapshot['bytes'],sha256=snapshot['sha256'])
    (out/'minecraft_inputs.h').write_text(header)
    for name in ['launch_profile.h','session.cpp']:
        shutil.copyfile(base/name,out/name)
    (out/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "alilauncher-mega-dev253-'+snapshot['sha256'][:16]+'"\n')
    usb_src=HERE.parent/'launcher-v251/native/usb_probe.cpp'
    (out/'usb_probe.cpp').write_text(once(usb_src.read_text(),'../../runtime-next251/usb_mount_policy.h','usb_mount_policy.h'))
    shutil.copyfile(HERE/'usb/usb_probe.h',out/'usb_probe.h')
    shutil.copyfile(HERE.parent/'runtime-next251/usb_mount_policy.h',out/'usb_mount_policy.h')
    commands=[service_step]
    replacements={}
    for row in front['commands']:
        command=list(row['command'])
        if '-c' not in command:continue
        orig=Path(command[command.index('-c')+1])
        dest=Path(command[command.index('-o')+1])
        if orig.name=='usb_probe.cpp':
            command[command.index('-c')+1]=str(out/'usb_probe.cpp')
        command=[t.replace(str(base),str(out)) for t in command]
        commands.append(run(command,out,'native-'+dest.stem))
        replacements[str(dest)]=str(out/dest.name)
    link=[replacements.get(t,t) for t in front['commands'][-1]['command'] if not t.startswith('--Map=')]
    elf=out/'launcher253.elf';link[link.index('-o')+1]=str(elf)
    commands.append(run(link,out,'link-C1'))
    for row in inputs:
        assert row['sha256'].encode() in elf.read_bytes()
    report('frontend253.json',dict(executable=bind(elf),jar=snapshot,inputs=inputs,commands=commands,replacements=replacements,sourceRecipes=[bind(HERE/n) for n in ("frontend.py","build_front.py","usb/usb_probe.h")],outputDirectory=str(out)))


if __name__=='__main__':
    main()
