"""AliLauncher by AliHashemYT. Consolidated251 payload plus precise C2 repair.

The frontend, all15 game contract inputs, Java25 and gameplay components stay
byte-identical to the complete verified251 package. Only the isolated C2
driver/workload/VM and its source/provenance change. No console files are edited.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
sys.path.insert(0,str(ROOT/'native/launcher-v251'))
from common import SDK,bind,output,run

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--resume-stage',type=Path);args=parser.parse_args()
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    prior=json.loads((ROOT/'artifacts/alilauncher-dev251-package-v1.json').read_text());benchPath=ROOT/'artifacts/alilauncher-c2-benchmark252.json';bench=json.loads(benchPath.read_text())
    regressionPath=ROOT/'artifacts/alilauncher-c2-regression252.json';regression=json.loads(regressionPath.read_text())
    assert regression['status']=='native_patch_host_correctness_and_archive_regressions_passed_not_PS4'
    assert bind(benchPath)==regression['benchmarkReceipt']
    for row in regression['sources']:assert bind(row['path'])==row
    assert bind(prior['package']['path'])==prior['package']
    for row in [bench['binary'],*bench['sources']]:assert bind(row['path'])==row
    for row in bench['runtimeFiles']:assert bind(row['file']['path'])==row['file']
    out=args.resume_stage.resolve()if args.resume_stage else output('alilauncher-dev252-package');stage=out/'package';commands=[]
    if args.resume_stage:
        assert out.is_relative_to(Path('G:/OrbisCraft-Builds/alilauncher-dev252-package').resolve())and stage.is_dir()and not list(out.glob('*.pkg'))
    else:shutil.copytree(Path(prior['outputDirectory'])/'package',stage)
    mutable={'sce_sys/param.sfo','c2bench.bin','runtime-c2/bench.jar','runtime-c2/jdk17/lib/server/libjvm.prx','runtime-c2/integration-provenance.json','alilauncher-build.json','c1-payload-manifest.json'}
    for row in prior['payloads']:
        # PkgTool normalizes SFO storage when building; its semantic entries
        # are checked below and version is deliberately changed for252.
        if row['target']=='sce_sys/param.sfo':continue
        if args.resume_stage and row['target']in mutable:continue
        assert bind(stage/row['target'])['sha256']==row['sha256'],row['target']
    for p in stage.rglob('*'):
        if p.is_file():p.chmod(0o666)
    for row in bench['runtimeFiles']:
        dest=stage/row['target'][6:];dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.is_file()or bind(dest)['sha256']!=row['file']['sha256']:shutil.copyfile(row['file']['path'],dest)
    if not (stage/'c2bench.bin').is_file()or bind(stage/'c2bench.bin')['sha256']!=bench['binary']['sha256']:shutil.copyfile(bench['binary']['path'],stage/'c2bench.bin')
    shutil.copytree(HERE,stage/'sources/runtime-next252',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
    shutil.copyfile(ROOT/'docs/alilauncher-mega252.md',stage/'ALILAUNCHER-MEGA-DEV-2.52.md')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();metadata=json.loads((stage/'alilauncher-build.json').read_text())
    metadata.update(version='2.52',sourceCommit=commit,frontendSourceCommit=prior['sourceCommit'],frontendVersion='2.51',isolatedC2Revision='2.52',physicalPS4Tested=False,failed251SignalCode=2,c2GameActivationEnabled=False)
    (stage/'alilauncher-build.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf8')
    tool=SDK/'bin/windows/PkgTool.Core.exe'
    for name,value,size in [('APP_VER','2.52',8),('VERSION','2.52',8),('TITLE','AliLauncher Mega Dev by AliHashemYT',128)]:commands.append(run([tool,'sfo_setentry',stage/'sce_sys/param.sfo',name,'--type','Utf8','--maxsize',size,'--value',value],out,'sfo-'+name))
    changes=[row['target']for row in prior['payloads']if bind(stage/row['target'])['sha256']!=row['sha256']];assert set(changes)<=mutable,changes
    for row in bench['runtimeFiles']:assert bind(stage/row['target'][6:])['sha256']==row['file']['sha256']
    # Every inherited file outside the explicit C2 repair allowlist is exact.
    front=json.loads((ROOT/'artifacts/alilauncher-dev251-build-v1.json').read_text());game=json.loads((ROOT/'artifacts/minecraft263-game-build-v251.json').read_text())
    for row in front['preflightInputs']:assert bind(stage/row['path'][6:])['sha256']==row['sha256']
    for row in game['preflight']:
        if row['target'].startswith('/app0/'):assert bind(stage/row['target'][6:])['sha256']==row['file']['sha256']
    manifest=stage/'c1-payload-manifest.json';payload={p.relative_to(stage).as_posix():bind(p)for p in sorted(stage.rglob('*'))if p.is_file()and p!=manifest and p.suffix!='.gp4'};manifest.write_text(json.dumps(dict(schema=1,buildId=metadata['buildId'],version='2.52',payloads=payload),indent=2)+'\n')
    content='IV0000-PSJV00004_00-ORBISCRAFT000000';targets=sorted(p.relative_to(stage).as_posix()for p in stage.rglob('*')if p.is_file()and p.suffix!='.gp4');gp4=stage/'dev252.gp4'
    commands.append(run([SDK/'bin/windows/create-gp4.exe','-out',gp4.name,'--content-id='+content,'--files','sce_sys/param.sfo'],out,'gp4-template',cwd=stage))
    tree=ET.parse(gp4);files=tree.getroot().find('files');attrs=dict(files.find('file').attrib);files.clear();files.set('img_no','0')
    for rel in targets:ET.SubElement(files,'file',dict(attrs,targ_path=rel,orig_path=rel))
    root=tree.getroot().find('rootdir');root.clear();dirs={'':root}
    for rel in targets:
        parts=rel.split('/')[:-1]
        for n in range(1,len(parts)+1):
            name='/'.join(parts[:n])
            if name not in dirs:dirs[name]=ET.SubElement(dirs['/'.join(parts[:n-1])],'dir',{'targ_name':parts[n-1]})
    tree.write(gp4,encoding='utf-8',xml_declaration=True)
    commands.append(run([tool,'pkg_build',gp4.name,out],out,'build-consolidated-C2-repair-package',cwd=stage))
    pkg=out/(content+'.pkg');commands.append(run([tool,'pkg_validate',pkg],out,'validate-full-package'))
    assert not re.search(r'\[(FAIL|ERROR|BAD)\]',Path(commands[-1]['log']['path']).read_text())
    extract=out/'extracted';commands.append(run([tool,'pkg_extract',pkg,extract],out,'extract-complete-package'))
    spec=importlib.util.spec_from_file_location('package_validator',ROOT/'native/launcher-v231/verify_package_structure.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    sfo=v.parse_sfo(stage/'sce_sys/param.sfo');_,entries=v.package_metadata(pkg,content,sfo,(stage/'sce_sys/icon0.png').read_bytes());verified=[]
    for rel in targets:
        p=extract/'uroot'/rel;data=p.read_bytes()if p.is_file()else entries[{'sce_sys/param.sfo':0x1000,'sce_sys/icon0.png':0x1200}[rel]]
        if rel=='sce_sys/param.sfo':
            actual=v.parse_sfo(data)
            assert all(actual.get(k)==value for k,value in sfo.items())
            assert set(actual)-set(sfo)<={'PUBTOOLINFO','PUBTOOLVER'},'Unexpected generated package metadata'
        else:assert data==(stage/rel).read_bytes(),rel
        verified.append(dict(target=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    assert bind(extract/'uroot/sce_sys/keystone')['sha256']==prior['keystone']['sha256']
    commands.append(run(['python',ROOT/'native/runtime-next251/verify_game.py','--stage',extract/'uroot'],out,'verify-all70-extracted-Java25-inputs'))
    report=dict(schema=1,appVersion='2.52',titleId=prior['titleId'],sourceCommit=commit,buildId=metadata['buildId'],isolatedC2Build='c2-252',outputDirectory=str(out),package=bind(pkg),payloads=verified,commands=commands,keystone=prior['keystone'],changedInheritedPayloads=changes,all15Java17PreflightMatchesExtractedPackage=True,all70Java25PreflightMatchesExtractedPackage=True,c2RuntimeFilesVerified=len(bench['runtimeFiles']),physicalPS4Tested=False,privateOnly=True,frontendUnchanged=True,accountsAndWorldsUntouched=True,regression=bind(regressionPath))
    target=ROOT/'artifacts/alilauncher-dev252-package-v1.json';target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(target)
if __name__=='__main__':main()
