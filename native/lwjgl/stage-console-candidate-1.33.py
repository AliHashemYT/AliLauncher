"""Validate and upload only this project's checked 1.33 package; freeze inputs."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('p',ROOT/'scripts/preserve-ps4-diagnostic.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def binding(path):return {'path':str(Path(path).resolve()),'sha256':p.digest(path)}
def verify(row):
    p.require(binding(row['path'])['sha256']==row['sha256'],'Changed input '+row['path'])
    if 'bytes' in row:p.require(Path(row['path']).stat().st_size==row['bytes'],'Changed input size')
def validate():
    candidate_path=ROOT/'artifacts/diagnostic-1.33-candidate.json';candidate=read(candidate_path)
    emulator_path=ROOT/'artifacts/diagnostic-1.33-emulator-reference.json';emulator=read(emulator_path)
    p.require(candidate['appVersion']=='1.33' and candidate['status']=='built_and_structurally_validated' and
        emulator['status']=='passed_emulator_guard_checks' and emulator['checksPassed']==86 and
        emulator['packageCandidateReport']==binding(candidate_path) and emulator['package']==candidate['package'],'Candidate/emulator mismatch')
    for report in (candidate,emulator):
        for row in report['inputs']:verify(row)
    for key in ('runnerBuild','runnerReference','buildEvidence','runtimeCandidateBuild','runtimeImage'):verify(candidate[key])
    runner=read(candidate['runnerBuild']['path']);reference=read(candidate['runnerReference']['path'])
    build=read(candidate['buildEvidence']['path']);runtime=read(candidate['runtimeCandidateBuild']['path'])
    p.require(reference['buildReport']==candidate['runnerBuild'] and reference['casesPassed']==12 and reference['checks']>=178 and reference['originalBuiltinVersionFailureReproduced'] is True and
        reference['originalProductionJavaExecuted'] is True and reference['injectedSuccessJava'] is False and
        reference['productionTypedOnLoadExecutedWithRealVm'] is True and reference['actualDestroyCode']==0,'Incomplete actual JNI desktop reference')
    p.require(build['appVersion']=='1.33' and build['lwjglJavaRunnerBuild']==runner and build['lwjglJavaReference']==reference and
        build['actualLwjglRuntimeCandidateBuild']==runtime and build['actualRuntimeImage']==runtime['runtimeImage'] and
        runtime['staticBindings']==1818 and runtime['preservedVmMembers']==502 and runtime['baselineBindingsPreserved']==251 and
        build['mainInputs']['source']==candidate['mainSource']['path'] and build['mainInputs']['sourceSha256']==candidate['mainSource']['sha256'] and
        build['zeroInputs']['source']==runner['generatedBootstrap']['path'] and build['zeroInputs']['sourceSha256']==runner['generatedBootstrap']['sha256'],
        'Actual compiled source/runtime mismatch')
    for row in (*runner['objects'],runner['fixtureJar'],runner['probeClass'],runtime['nativeCoreArchive'],runtime['hookObject']):verify(row)
    stage=Path(candidate['directory'])/'package';jar=stage/'runtime/lwjgl-orbis-core-3.3.1.jar';image=stage/'runtime/lib/modules'
    p.require(p.digest(jar)==runner['fixtureJar']['sha256'] and jar.stat().st_size==runner['fixtureJar']['bytes'] and
        p.digest(image)==runtime['runtimeImage']['sha256'] and image.stat().st_size==runtime['runtimeImage']['bytes'],'Staged fixture/image mismatch')
    p.require(not list(stage.rglob('Ps4ArchiveDependency.class')),'Archive dependency escaped JAR')
    # Confirm the package link used the new private archive/hook/table, and not the old ones.
    commands=[json.loads(line) for line in (Path(candidate['directory'])/'build-commands.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    links=[row for row in commands if str(row.get('program','')).endswith('ld.lld.exe')]
    if not links:raise ValueError('Missing actual package link recorder')
    args=links[-1]['arguments']
    for row in (runtime['hotspotArchive'],runtime['nativeCoreArchive'],runtime['hookObject'],runtime['tableObject'],runner['objects'][0]):
        p.require(args.count(row['path'])==1,'Private link input missing/duplicated: '+row['path'])
    run=read(emulator['runReport']['path']);verify(emulator['runReport'])
    p.require(run['status']=='passed' and len(run['checks'])==86 and all(value is True for value in run['checks'].values()) and
        run['naturalExit'] is True and run['exitCode']==0,'Incomplete emulator guard checks')
    for report in (candidate,runner,runtime):
        p.require(report['consoleTested'] is False and report['javaLwjglCoreVerified'] is False and report['nativePlay'] is False,'Premature hardware/gameplay claim')
    package=Path(candidate['package']['path']);verify(candidate['package']);p.require(package.stat().st_size==candidate['packageBytes'],'Package size changed')
    return candidate,emulator,package
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--host',default='192.168.1.15');parser.add_argument('--port',type=int,default=2121)
    parser.add_argument('--validate-only',action='store_true');args=parser.parse_args();candidate,emulator,package=validate()
    if args.validate_only:print('LWJGL_CONSOLE_CANDIDATE_VALID');return
    remote='/data/pkg/PS4-Java-Diagnostics-1.33.pkg';name=Path(remote).name;target=ROOT/'artifacts/diagnostic-1.33-delivery.json'
    if target.exists():raise ValueError('Delivery receipt exists')
    receipt={'schema':1,'appVersion':'1.33','endpoint':args.host+':'+str(args.port),'local':str(package),'remote':remote,
        'sha256':candidate['package']['sha256'],'bytes':candidate['packageBytes'],'scope':'Own package upload/readback only; manual install/launch','consoleStartupVerified':False}
    with FTP(timeout=20) as ftp:
        ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd('/data/pkg')
        if name in {Path(item).name for item in ftp.nlst()}:raise ValueError('Refusing to overwrite '+remote)
        try:existing=ftp.size(name)
        except error_perm as error:
            if not str(error).startswith('550'):raise
            existing=None
        if existing is not None:raise ValueError('Refusing to overwrite '+remote)
        with package.open('rb') as stream:ftp.storbinary('STOR '+name,stream,blocksize=65536)
        digest=hashlib.sha256();received=0
        def consume(chunk):
            nonlocal received
            received+=len(chunk)
            if received>receipt['bytes']:raise ValueError('Oversized readback')
            digest.update(chunk)
        ftp.retrbinary('RETR '+name,consume,blocksize=65536)
        p.require(received==receipt['bytes'] and digest.hexdigest()==receipt['sha256'],'Upload readback mismatch')
        receipt['status']='uploaded_and_readback_verified'
    upload=ROOT/'artifacts'/('ftp-package-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-1.33.json');upload.write_text(json.dumps(receipt,indent=2)+'\n')
    delivery={'schema':1,'appVersion':'1.33','package':str(package),'packageSha256':receipt['sha256'],'packageBytes':receipt['bytes'],
        'remote':remote,'transferVerified':True,'buildEvidence':candidate['buildEvidence'],'uploadReceipt':binding(upload),'emulatorReport':emulator['runReport'],
        'runnerBuild':candidate['runnerBuild'],'runnerReference':candidate['runnerReference'],'runtimeCandidateBuild':candidate['runtimeCandidateBuild'],
        'consoleStartupVerified':False,'javaExecutedOnPs4':False,'javaLwjglCoreVerified':False,'nativePlay':False}
    target.write_text(json.dumps(delivery,indent=2)+'\n');inputs,index,destination=p.prepare(target,'1.33')
    for row in (candidate['runnerBuild'],candidate['runnerReference'],candidate['runtimeCandidateBuild'],binding(ROOT/'artifacts/diagnostic-1.33-candidate.json'),
        binding(ROOT/'artifacts/diagnostic-1.33-emulator-reference.json'),binding(__file__)):
        inputs.bind(row['path'],row['sha256'],expand=Path(row['path']).suffix=='.json')
    index_path=p.freeze(inputs,index,destination)
    print(json.dumps({'status':receipt['status'],'remote':remote,'sha256':receipt['sha256'],'delivery':str(target),'preservationIndex':str(index_path)}))
if __name__=='__main__':main()
