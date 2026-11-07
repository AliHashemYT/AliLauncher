"""AliLauncher by AliHashemYT. Complete read-only verification of an existing PKG.

PkgTool adds PUBTOOLINFO/PUBTOOLVER to SFO. Preserve every staged identity
entry and accept only those documented tool-generated additions. Never rebuild
or overwrite a package to work around an overly strict comparison.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'native/launcher-v251'))
from common import bind,run,SDK

def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);args=parser.parse_args();out=args.directory.resolve()
    assert out.is_relative_to(Path('G:/OrbisCraft-Builds/alilauncher-dev252-package').resolve())
    stage=out/'package';extract=out/'extracted/uroot';pkgs=list(out.glob('*.pkg'));assert len(pkgs)==1;pkg=pkgs[0]
    tool=SDK/'bin/windows/PkgTool.Core.exe';commands=[];commands.append(run([tool,'pkg_validate',pkg],out,'recheck-existing-complete-package'))
    text=Path(commands[-1]['log']['path']).read_text();assert not any(t in text for t in ['[FAIL]','[ERROR]','[BAD]'])
    source=ROOT/'native/launcher-v231/verify_package_structure.py';spec=importlib.util.spec_from_file_location('package_validator',source);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    sfo=v.parse_sfo(stage/'sce_sys/param.sfo');assert sfo['APP_VER']=='2.52' and sfo['TITLE_ID']=='PSJV00004'
    _,entries=v.package_metadata(pkg,'IV0000-PSJV00004_00-ORBISCRAFT000000',sfo,(stage/'sce_sys/icon0.png').read_bytes());actual=v.parse_sfo(entries[0x1000])
    assert all(actual.get(k)==value for k,value in sfo.items());assert set(actual)-set(sfo)<={'PUBTOOLINFO','PUBTOOLVER'}
    prior=json.loads((ROOT/'artifacts/alilauncher-dev251-package-v1.json').read_text());bench=json.loads((ROOT/'artifacts/alilauncher-c2-benchmark252.json').read_text());regressionPath=ROOT/'artifacts/alilauncher-c2-regression252.json';regression=json.loads(regressionPath.read_text())
    assert regression['changedMembers']==['os_cpu-orbis_x86-os_orbis_x86.o']
    targets=sorted(p.relative_to(stage).as_posix()for p in stage.rglob('*')if p.is_file()and p.suffix!='.gp4');verified=[]
    for rel in targets:
        p=extract/rel;data=p.read_bytes()if p.is_file()else entries[{'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}[rel]]
        if rel!='sce_sys/param.sfo':assert data==(stage/rel).read_bytes(),rel
        verified.append(dict(target=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    mutable={'sce_sys/param.sfo','c2bench.bin','runtime-c2/bench.jar','runtime-c2/jdk17/lib/server/libjvm.prx','runtime-c2/integration-provenance.json','alilauncher-build.json','c1-payload-manifest.json'}
    now={r['target']:r for r in verified};changed=[r['target']for r in prior['payloads']if now[r['target']]['sha256']!=r['sha256']];assert set(changed)<=mutable
    for row in bench['runtimeFiles']:assert now[row['target'][6:]]['sha256']==row['file']['sha256']
    assert now['c2bench.bin']['sha256']==bench['binary']['sha256']
    assert bind(extract/'sce_sys/keystone')['sha256']==prior['keystone']['sha256']
    front=json.loads((ROOT/'artifacts/alilauncher-dev251-build-v1.json').read_text());assert len(front['preflightInputs'])==15
    for row in front['preflightInputs']:assert now[row['path'][6:]]['sha256']==row['sha256']
    commands.append(run(['python',ROOT/'native/runtime-next251/verify_game.py','--stage',extract],out,'verify70-inputs-existing-package'))
    metadata=json.loads((stage/'alilauncher-build.json').read_text());validationCommit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    result=dict(schema=1,appVersion='2.52',titleId='PSJV00004',sourceCommit=metadata['sourceCommit'],validationCommit=validationCommit,buildId=metadata['buildId'],isolatedC2Build='c2-252',outputDirectory=str(out),package=bind(pkg),payloads=verified,commands=commands,keystone=prior['keystone'],changedInheritedPayloads=changed,all15Java17PreflightMatchesExtractedPackage=True,all70Java25PreflightMatchesExtractedPackage=True,c2RuntimeFilesVerified=len(bench['runtimeFiles']),physicalPS4Tested=False,privateOnly=True,frontendUnchanged=True,accountsAndWorldsUntouched=True,regression=bind(regressionPath),generatedSfoAdditions=sorted(set(actual)-set(sfo)),verifier=bind(__file__))
    target=ROOT/'artifacts/alilauncher-dev252-package-v1.json';target.write_bytes((json.dumps(result,indent=2)+'\n').encode('utf8'));print(target)
if __name__=='__main__':main()
