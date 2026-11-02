"""Upload the checked project package, read it back, and preserve its inputs."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('preserve',ROOT/'scripts/preserve-ps4-diagnostic.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def binding(path):return {'path':str(Path(path).resolve()),'sha256':p.digest(path)}
def verify(row):
    p.require(binding(row['path'])['sha256']==row['sha256'],'Changed input '+row['path'])
    if 'bytes' in row:p.require(Path(row['path']).stat().st_size==row['bytes'],'Changed input size')
def validate():
    candidate_path=ROOT/'artifacts/diagnostic-1.31-candidate.json';candidate=read(candidate_path)
    emulator_path=ROOT/'artifacts/diagnostic-1.31-emulator-reference.json';emulator=read(emulator_path)
    p.require(candidate['appVersion']=='1.31' and candidate['status']=='built_and_structurally_validated'
        and emulator['status']=='passed_emulator_guard_checks' and emulator['checksPassed']==82
        and emulator['packageCandidateReport']==binding(candidate_path) and emulator['package']==candidate['package'],
        'Package/emulator identity mismatch')
    for report in (candidate,emulator):
        for row in report['inputs']:verify(row)
    for row in (candidate['runnerBuild'],candidate['runnerReference'],candidate['buildEvidence'],candidate['nioRuntimeCandidateBuild']):verify(row)
    runner=read(candidate['runnerBuild']['path']);reference=read(candidate['runnerReference']['path'])
    build=read(candidate['buildEvidence']['path']);runtime=read(candidate['nioRuntimeCandidateBuild']['path'])
    p.require(reference['buildReport']==candidate['runnerBuild'] and reference['casesPassed']==12 and reference['checks']==185
        and reference['originalProductionJavaExecuted'] is True and reference['injectedSuccessJava'] is False
        and reference['actualDesktopJniExecuted'] is True and reference['actualDestroyCode']==0,'Incomplete desktop runner evidence')
    p.require(build['appVersion']=='1.31' and build['archiveRunnerBuild']==runner and build['archiveRunnerReference']==reference
        and runtime['staticBindings']==251 and runtime['preservedVmMembers']==503
        and build['mainInputs']['source']==candidate['mainSource']['path']
        and build['mainInputs']['sourceSha256']==candidate['mainSource']['sha256']
        and build['zeroInputs']['source']==runner['generatedBootstrap']['path']
        and build['zeroInputs']['sourceSha256']==runner['generatedBootstrap']['sha256'],'Actual compiled source mismatch')
    for row in (runner['embeddedClass'],runner['embeddedClassHeader'],runner['fixtureJar'],*runner['objects']):verify(row)
    jar=Path(candidate['directory'])/'package/runtime/ps4-java-archive-probe.jar'
    p.require(p.digest(jar)==runner['fixtureJar']['sha256'] and jar.stat().st_size==runner['fixtureJar']['bytes'],'Staged archive changed')
    # Never weaken the classloader proof by packaging the dependency separately.
    stage=Path(candidate['directory'])/'package'
    p.require(not list(stage.rglob('Ps4ArchiveDependency.class')),'Dependency escaped its compressed JAR')
    run=read(emulator['runReport']['path']);verify(emulator['runReport'])
    p.require(run['status']=='passed' and len(run['checks'])==82 and all(v is True for v in run['checks'].values())
        and run['naturalExit'] is True and run['exitCode']==0,'Incomplete emulator checks')
    for report in (candidate,runner):
        p.require(report['consoleTested'] is False and report['javaJarClasspathVerified'] is False
            and report['nativePlay'] is False,'Premature gameplay/classpath claim')
    package=Path(candidate['package']['path']);verify(candidate['package'])
    p.require(package.stat().st_size==candidate['packageBytes'],'Package size changed')
    return candidate,emulator,package
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--host',default='192.168.1.15')
    parser.add_argument('--port',type=int,default=2121);parser.add_argument('--validate-only',action='store_true');args=parser.parse_args()
    candidate,emulator,package=validate()
    if args.validate_only:print('ARCHIVE_CONSOLE_CANDIDATE_VALID');return
    name='PS4-Java-Diagnostics-1.31.pkg';remote='/data/pkg/'+name
    target=ROOT/'artifacts/diagnostic-1.31-delivery.json'
    if target.exists():raise ValueError('Delivery receipt exists')
    receipt={'schema':1,'appVersion':'1.31','endpoint':args.host+':'+str(args.port),'local':str(package),
        'remote':remote,'sha256':candidate['package']['sha256'],'bytes':candidate['packageBytes'],
        'scope':'Own package upload and byte/hash readback only; manual install/launch','consoleStartupVerified':False}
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
    upload=ROOT/'artifacts'/('ftp-package-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-1.31.json')
    upload.write_text(json.dumps(receipt,indent=2)+'\n')
    delivery={'schema':1,'appVersion':'1.31','package':str(package),'packageSha256':receipt['sha256'],
        'packageBytes':receipt['bytes'],'remote':remote,'transferVerified':True,'buildEvidence':candidate['buildEvidence'],
        'uploadReceipt':binding(upload),'emulatorReport':emulator['runReport'],'runnerBuild':candidate['runnerBuild'],
        'runnerReference':candidate['runnerReference'],'nioRuntimeCandidateBuild':candidate['nioRuntimeCandidateBuild'],
        'consoleStartupVerified':False,'javaExecutedOnPs4':False,'javaJarClasspathVerified':False,'nativePlay':False}
    target.write_text(json.dumps(delivery,indent=2)+'\n')
    inputs,index,destination=p.prepare(target,'1.31')
    for row in (candidate['runnerBuild'],candidate['runnerReference'],candidate['nioRuntimeCandidateBuild'],
        binding(ROOT/'artifacts/diagnostic-1.31-candidate.json'),binding(ROOT/'artifacts/diagnostic-1.31-emulator-reference.json'),binding(__file__)):
        inputs.bind(row['path'],row['sha256'],expand=Path(row['path']).suffix=='.json')
    index_path=p.freeze(inputs,index,destination)
    print(json.dumps({'status':receipt['status'],'remote':remote,'sha256':receipt['sha256'],
        'delivery':str(target),'preservationIndex':str(index_path)}))
if __name__=='__main__':main()
