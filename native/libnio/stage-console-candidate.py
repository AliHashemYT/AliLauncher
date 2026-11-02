"""Upload only the checked 1.30 package; verify readback and freeze its inputs."""
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
import argparse

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('preservation',ROOT/'scripts/preserve-ps4-diagnostic.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def binding(path):return {'path':str(Path(path).resolve()),'sha256':p.digest(path)}
def validate():
    candidate_path=ROOT/'artifacts/diagnostic-1.30-candidate.json';candidate=read(candidate_path)
    emulator_path=ROOT/'artifacts/diagnostic-1.30-emulator-reference.json';emulator=read(emulator_path)
    p.require(candidate['appVersion']=='1.30' and candidate['status']=='built_and_structurally_validated'
        and emulator['status']=='passed_emulator_guard_checks' and emulator['checksPassed']==79
        and emulator['packageCandidateReport']==binding(candidate_path) and emulator['package']==candidate['package'],
        'Candidate/emulator package identity mismatch')
    for report in (candidate,emulator):
        for row in report['inputs']:p.require(binding(row['path'])==row,'Candidate test input changed: '+row['path'])
    build=read(candidate['buildEvidence']['path']);runner=read(candidate['runnerBuild']['path'])
    reference=read(candidate['runnerReference']['path']);runtime=read(candidate['nioRuntimeCandidateBuild']['path'])
    p.require(reference['buildReport']==candidate['runnerBuild'] and reference['casesPassed']==18 and reference['checks']==198
        and reference['actualDesktopJniExecuted'] is True and reference['successJavaBodyInjected'] is True,
        'Runner must have actual desktop JNI and explicit fixture scope')
    p.require(build['appVersion']=='1.30' and build['nioJavaRunnerBuild']==runner and build['nioRuntimeCandidateBuild']==runtime
        and runtime['staticBindings']==251 and runtime['preservedVmMembers']==503
        and build['mainInputs']['source']==candidate['mainSource']['path']
        and build['mainInputs']['sourceSha256']==candidate['mainSource']['sha256']
        and build['zeroInputs']['source']==runner['generatedBootstrap']['path']
        and build['zeroInputs']['sourceSha256']==runner['generatedBootstrap']['sha256'],
        'Actual compiled derivative sources/candidate do not match')
    for row in (candidate['buildEvidence'],candidate['runnerBuild'],candidate['runnerReference'],
        candidate['nioRuntimeCandidateBuild'],candidate['sourceBuiltJavaClass'],runner['embeddedClassHeader']):
        p.require(binding(row['path'])==row,'Candidate binding changed')
    run=read(emulator['runReport']['path'])
    p.require(run['status']=='passed' and len(run['checks'])==79 and all(value is True for value in run['checks'].values())
        and run['naturalExit'] is True and run['exitCode']==0,'Incomplete emulator run')
    for report in (candidate,runner,runtime):
        p.require(report['consoleTested'] is False and report['javaNioMetadataVerified'] is False
            and report['javaJarClasspathVerified'] is False and report['nativePlay'] is False,'Premature console claims')
    package=Path(candidate['package']['path'])
    p.require(binding(package)==candidate['package'] and package.stat().st_size==candidate['packageBytes'],
        'Package changed after validation')
    return candidate,emulator,package
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--host',default='192.168.1.15')
    parser.add_argument('--port',type=int,default=2121);parser.add_argument('--validate-only',action='store_true');args=parser.parse_args()
    candidate,emulator,package=validate()
    if args.validate_only:print('NIO_CONSOLE_CANDIDATE_VALID');return
    name='PS4-Java-Diagnostics-1.30.pkg';remote='/data/pkg/'+name
    receipt={'schema':1,'appVersion':'1.30','endpoint':args.host+':'+str(args.port),'local':str(package),
        'remote':remote,'sha256':candidate['package']['sha256'],'bytes':candidate['packageBytes'],
        'scope':'Own package upload and byte/hash readback only; no console control','consoleStartupVerified':False}
    with FTP(timeout=20) as ftp:
        ftp.connect(args.host,args.port);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd('/data/pkg')
        names=ftp.nlst()
        if name in {Path(item).name for item in names}:raise ValueError('Refusing to overwrite existing package '+remote)
        try:existing=ftp.size(name)
        except error_perm as error:
            if not str(error).startswith('550'):raise
            existing=None
        if existing is not None:raise ValueError('Refusing to overwrite existing package '+remote)
        with package.open('rb') as stream:ftp.storbinary('STOR '+name,stream,blocksize=65536)
        digest=hashlib.sha256();received=0
        def consume(chunk):
            nonlocal received
            received+=len(chunk)
            if received>receipt['bytes']:raise ValueError('Readback oversized')
            digest.update(chunk)
        ftp.retrbinary('RETR '+name,consume,blocksize=65536)
        p.require(received==receipt['bytes'] and digest.hexdigest()==receipt['sha256'],'Upload readback mismatch')
        receipt['status']='uploaded_and_readback_verified'
    upload=ROOT/'artifacts'/('ftp-package-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-1.30.json')
    upload.write_text(json.dumps(receipt,indent=2)+'\n')
    delivery={'schema':1,'appVersion':'1.30','package':str(package),'packageSha256':receipt['sha256'],
        'packageBytes':receipt['bytes'],'remote':remote,'transferVerified':True,
        'buildEvidence':candidate['buildEvidence'],'uploadReceipt':binding(upload),'emulatorReport':emulator['runReport'],
        'runnerBuild':candidate['runnerBuild'],'runnerReference':candidate['runnerReference'],
        'nioRuntimeCandidateBuild':candidate['nioRuntimeCandidateBuild'],
        'consoleStartupVerified':False,'javaExecutedOnPs4':False,'nativePlay':False}
    target=ROOT/'artifacts/diagnostic-1.30-delivery.json'
    if target.exists():raise ValueError('Delivery receipt already exists')
    target.write_text(json.dumps(delivery,indent=2)+'\n')
    inputs,index,destination=p.prepare(target,'1.30')
    # Include the new test and generator boundaries in the immutable closure.
    for row in (candidate['runnerBuild'],candidate['runnerReference'],candidate['nioRuntimeCandidateBuild'],
        binding(ROOT/'artifacts/diagnostic-1.30-candidate.json'),binding(ROOT/'artifacts/diagnostic-1.30-emulator-reference.json'),
        binding(__file__)):
        inputs.bind(row['path'],row['sha256'],expand=Path(row['path']).suffix=='.json')
    index_path=p.freeze(inputs,index,destination)
    print(json.dumps({'status':receipt['status'],'remote':remote,'sha256':receipt['sha256'],
        'delivery':str(target),'preservationIndex':str(index_path),'consoleTested':False}))
if __name__=='__main__':main()
