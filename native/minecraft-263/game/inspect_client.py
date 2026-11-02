"""Inspect the authentic client before selecting Orbis compatibility work.

AliLauncher — created and maintained by AliHashemYT. No client code is copied
into this repository. The --help invocation is not an authenticated game boot.
"""
import json, os, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT,JDK,bind,output,run,report

def main():
    out=output('minecraft263-client-inspection')
    content=Path('G:/OrbisCraft-Builds/minecraft263-content')
    target=json.loads((ROOT/'artifacts/minecraft263-target-v1.json').read_text(encoding='utf8'))
    metadata=json.loads(Path(target['rawMetadata']['path']).read_text(encoding='utf8'))
    client=content/'versions/26.3/client.jar'
    assert client.stat().st_size==metadata['downloads']['client']['size']
    import hashlib
    assert hashlib.sha1(client.read_bytes()).hexdigest()==metadata['downloads']['client']['sha1']
    libraries=[]
    for row in metadata['libraries']:
        if len(row['name'].split(':'))>3 or row['name'].startswith('ca.weblite:'):continue
        a=row.get('downloads',{}).get('artifact')
        if not a:continue
        p=content/'libraries'/a['path']
        assert p.stat().st_size==a['size'] and hashlib.sha1(p.read_bytes()).hexdigest()==a['sha1'],p
        libraries.append(p)
    cp=os.pathsep.join(map(str,[client,*libraries]))
    commands=[]
    for label,args in [
        ('real-entry-signatures',[JDK/'javap.exe','-classpath',cp,'-p',metadata['mainClass']]),
        ('real-entry-bytecode',[JDK/'javap.exe','-classpath',cp,'-p','-c',metadata['mainClass']]),
        ('required-java-modules',[JDK/'jdeps.exe','--multi-release','25','--ignore-missing-deps','--print-module-deps','--class-path',os.pathsep.join(map(str,libraries)),client]),
        ('real-entry-help',[JDK/'java.exe','--enable-native-access=ALL-UNNAMED','--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','-Xmx512m','-cp',cp,metadata['mainClass'],'--help'])
    ]:
        r=run(args,out,label,240);commands.append(r)
    with zipfile.ZipFile(client) as z:
        entry=z.read(metadata['mainClass'].replace('.','/')+'.class')
        major=int.from_bytes(entry[6:8],'big');assert major==69
        native_references=sorted({n for n in z.namelist() if n.startswith(('com/mojang/blaze3d/vulkan/','com/mojang/blaze3d/platform/')) and n.endswith('.class')})
    result=dict(schema=1,status='authentic_client_inspected',client=bind(client),libraries=len(libraries),entryPoint=metadata['mainClass'],classMajor=major,commands=commands,graphicsClasses=native_references,authenticatedGameBoot=False,ps4Executed=False,worldsTouched=False)
    report('minecraft263-client-inspection-v1.json',result)
    print(json.dumps(dict(directory=str(out),commands=[dict(name=Path(r['log']['path']).stem,exit=r['exitCode']) for r in commands])),flush=True)
if __name__=='__main__':main()
