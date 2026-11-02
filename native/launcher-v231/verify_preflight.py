"""Reproduce error 92 and verify the actual native checker, including tampering."""
from pathlib import Path
import json,shutil,subprocess
from common import ROOT,HERE,LLVM,bind
from launch_contract import prepare,validate_package

def verify(base,out,run):
    work=out/'game-preflight';work.mkdir()
    contract=prepare(base,work)
    root=work/'package-inputs'
    for row in contract['inputs']:
        rel=row['path'].removeprefix('/app0/');p=root/rel;p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(base['minecraftLaunchPayloads'][rel]['path'],p)
    validate_package(contract,root)
    common=[LLVM/'clang++.exe','-std=c++17','-O2','-static',
        '-I',ROOT/'native/minecraft-entry-probe-v2','-I',ROOT/'native/openjdk']
    old=Path(contract['baselineHeader']['path']).parent
    run([*common,'-I',old,HERE/'reference_preflight.cpp','-o',work/'old.exe'],'compile-old-preflight')
    run([*common,'-I',work,HERE/'reference_preflight.cpp','-o',work/'fixed.exe'],'compile-fixed-preflight')
    negative=[]
    def reject(exe,label,index):
        p=subprocess.run([str(exe),str(root)],capture_output=True,text=True,encoding='utf8',timeout=30)
        log=work/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8')
        assert p.returncode==1 and f'input={index} code=0 ' not in p.stdout,p.stdout
        assert 'failures=1 ' in p.stdout,p.stdout
        negative.append(dict(case=label,expectedRejection=True,exitCode=p.returncode,log=bind(log)))
    reject(work/'old.exe','reproduce-stale-bridge-contract',13)
    run([work/'fixed.exe',root],'all-15-fixed-preflight-inputs-pass')
    jar=root/'runtime/ps4-real-minecraft-launch.jar';original=jar.read_bytes()
    corrupt=bytearray(original);corrupt[len(corrupt)//2]^=1;jar.write_bytes(corrupt)
    reject(work/'fixed.exe','same-size-bridge-tampering-rejected',13)
    jar.write_bytes(original[:-1]);reject(work/'fixed.exe','truncated-bridge-rejected',13)
    jar.write_bytes(original+b'x');reject(work/'fixed.exe','oversized-bridge-rejected',13)
    jar.unlink();reject(work/'fixed.exe','missing-bridge-rejected',13)
    jar.write_bytes(original)
    other=root/'runtime/minecraft/game-log4j2.xml';data=other.read_bytes()
    altered=bytearray(data);altered[0]^=1;other.write_bytes(altered)
    reject(work/'fixed.exe','unrelated-input-tampering-rejected',14)
    other.write_bytes(data)
    run([work/'fixed.exe',root],'restored-preflight-inputs-pass')
    result=dict(contract=contract,negativeCases=negative,allInputs=validate_package(contract,root),
        actualNativeHashFunctionTested=True,physicalPS4Verified=False)
    (out/'preflight-reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    return result
