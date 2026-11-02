"""Record hash-bound Diagnostics 1.30 Java NIO evidence, without console control."""
import argparse
import importlib.util
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('preserve',ROOT/'scripts/preserve-ps4-diagnostic.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def binding(path):return {'path':str(Path(path).resolve()),'sha256':p.digest(path)}
def equal(actual,expected,label):
    p.require(type(actual)==type(expected) and actual==expected,'Invalid '+label)
def validate(cap,log,runner,build,version='1.30'):
    equal(cap.get('appVersion'),version,'version');equal(cap.get('target'),'ps4','target')
    equal(cap.get('firmwareTarget'),'11.00','firmware');equal(cap.get('nativePlay'),False,'Play lock')
    run=cap.get('runId');p.require(type(run)is str and re.fullmatch(r'\d+-\d+-\d+',run),'Invalid run ID')
    p.require('main-entry diagnostic '+version in log and 'run-id='+run in log,'Log/run identity mismatch')
    zero=cap['probes']['jvmZeroBootstrap'];nio=cap['probes']['nioJavaMetadata']
    expected={'code':0,'imageCode':0,'jarCode':0,'classCode':0,'builtinCode':0,'locateCode':0,'moduleCode':0,
        'configurationCode':0,'attempted':True,'createReturned':True,'createReturnCode':0,'vmPresent':True,
        'envPresent':True,'jniVmCreated':True,'javaExecuted':True,'arithmeticCode':0,'arithmeticResult':229509137,
        'callbackCode':0,'callbackCalls':1,'callbackResult':81985529216487020,'threadCode':0,'allocatedBytes':524288,
        'fileCode':0,'fileBytes':8,'destroyAttempted':True,'destroyReturned':True,'destroyCode':0,'exceptionStage':0,
        'gcAttempted':True,'gcReturned':True,'gcCode':0,'gcResult':7,'gcCollectionProven':True,
        'gcReferenceDequeued':True,'gcReferentCleared':True,'gcStrongSentinelPreserved':True,
        'stressAttempted':True,'stressReturned':True,'stressCode':0,'stressResult':1108823318528,
        'stressCallbackCalls':256,'stressCallbackThreadMask':15,'stressCallbackErrors':0,'stressSynchronizationProven':True,
        'zipAttempted':True,'zipReturned':True,'zipCode':0,'zipResult':127,'zipCompressionProven':True,
        'javaJarClasspathVerified':False,'javaNioMetadataVerified':False}
    for key,value in expected.items():equal(zero.get(key),value,'baseline '+key)
    for key,reference in (('image',build['zeroBuild']['runtimeImage']),('jar',build['probeBytecode']['archive']),
        ('class',build['probeBytecode']['classFiles'][0])):
        equal(zero.get(key+'Bytes'),reference['bytes'],key+' bytes');equal(zero.get(key+'Sha256'),reference['sha256'],key+' digest')
    expected={'code':0,'stage':7,'exceptionStage':0,'inputVerified':True,'attempted':True,'returned':True,
        'result':63,'localFramePushed':True,'localFramePopped':True,'exceptionCleared':False,
        'classBytes':runner['embeddedClassBytes'],'classSha256':runner['embeddedClass']['sha256'],
        'javaNioMetadataVerified':True,'javaJarClasspathVerified':False}
    for key,value in expected.items():equal(nio.get(key),value,'NIO '+key)
    native=cap['probes']['nioNativeMetadata']
    for key,value in {'status':'passed','code':0,'completedCases':4,'caseCodes':[0,0,0,0],
        'identityStableAndDistinct':True,'jniExecuted':False,'javaNioMetadataVerified':False,'jarClasspathVerified':False}.items():
        equal(native.get(key),value,'native '+key)
    equal(native['first']['bytes'],zero['imageBytes'],'native first length');equal(native['second']['bytes'],zero['jarBytes'],'native second length')
    p.require((native['first']['device'],native['first']['inode'])!=(native['second']['device'],native['second']['inode']),
        'Native file identities are not distinct')
    markers=['stage=Zero JNI_CreateJavaVM begin','stage=Zero JNI_CreateJavaVM returned',
        'stage=Zero Java libzip compression checks','stage=NIO define verified Java metadata class',
        'stage=NIO Java file identities begin','stage=NIO Java file identities returned',
        'stage=Zero DestroyJavaVM begin','stage=Zero DestroyJavaVM returned',
        'stage=native NIO file identity checks - no Java NIO execution','stage=shell-exit-request']
    positions=[]
    for marker in markers:
        equal(log.count(marker+'\n'),1,'marker '+marker);positions.append(log.index(marker+'\n'))
    p.require(positions==sorted(positions),'Invalid NIO invocation/destruction ordering')
    return run
def record(directory,normal_exit):
    directory=Path(directory).resolve();delivery_path=ROOT/'artifacts/diagnostic-1.30-delivery.json';delivery=read(delivery_path)
    index=Path('D:/PS4-Java-Builds/diagnostics-1.30/preserved-inputs/index.json')
    preserved=p.inspect_index(index,p.digest(index));frozen=read(index)
    rows={str(Path(row['originalPath']).resolve()):row for row in frozen['files']}
    def historical(reference):
        row=rows.get(str(Path(reference['path']).resolve()));p.require(row and row['expectedSha256']==reference['sha256'],'Missing frozen binding')
        return read(row['preservedPath'])
    equal(frozen['deliveryReceiptSha256'],p.digest(delivery_path),'delivery digest')
    runner=historical(delivery['runnerBuild']);build=historical(delivery['buildEvidence'])
    candidate=historical(delivery['nioRuntimeCandidateBuild']);reference=historical(delivery['runnerReference'])
    equal(candidate['staticBindings'],251,'native binding count');equal(candidate['preservedVmMembers'],503,'preserved VM members')
    equal(reference['casesPassed'],18,'runner cases');equal(reference['checks'],198,'runner assertions')
    cap_path=directory/'capabilities.json';log_path=directory/'diagnostic.log';ftp_path=directory/'ftp-report.json'
    cap=read(cap_path);log=log_path.read_text();ftp=read(ftp_path)
    equal(ftp['status'],'read_completed','FTP retrieval');equal(ftp['capabilityIdentity']['status'],'matched','FTP identity')
    for name in ('capabilities.json','diagnostic.log'):
        file=directory/name;matches=[row for row in ftp['files'] if row.get('name')==name]
        p.require(len(matches)==1 and matches[0].get('sha256')==p.digest(file) and matches[0].get('bytes')==file.stat().st_size,
            'FTP file binding mismatch')
    run=validate(cap,log,runner,build)
    equal(ftp['capabilityIdentity']['runId'],run,'FTP run ID')
    p.require(ftp.get('remoteDirectory')=='/data/ps4java/runs/1.30-'+run,'Exact retained run required')
    receipt={'schema':1,'status':'passed_console_java_nio_metadata','appVersion':'1.30','runId':run,
        'packageSha256':delivery['packageSha256'],'packageBytes':delivery['packageBytes'],'delivery':binding(delivery_path),
        'preservationIndex':binding(index),'preservedFiles':preserved['files'],'buildEvidence':delivery['buildEvidence'],
        'runnerBuild':delivery['runnerBuild'],'runnerReference':delivery['runnerReference'],
        'nioRuntimeCandidateBuild':delivery['nioRuntimeCandidateBuild'],'consoleFiles':[binding(cap_path),binding(log_path),binding(ftp_path)],
        'consoleTested':True,'actualJavaNioMetadataExecuted':True,'javaNioMetadataVerified':True,'javaNioResult':63,
        'observedGcVerified':True,'workerJniVerified':True,'zipCompressionVerified':True,'destroyCode':0,
        'cleanExitUserConfirmed':normal_exit,'javaJarClasspathVerified':False,'nativePlay':False,
        'scope':'Actual source-built Java Files.readAttributes through four Orbis NIO JNI methods: file types/sizes, stable non-null distinct keys, repeated times, relative resolution and missing-path exception. Exact retained run, frozen package inputs and normal VM destruction. JAR class loading and Minecraft unverified.'}
    return receipt
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--normal-exit-confirmed',action='store_true');args=parser.parse_args()
    receipt=record(args.directory,args.normal_exit_confirmed)
    path=ROOT/'artifacts/console-launch-1.30-success.json'
    if path.exists():raise ValueError('Preserve existing console receipt')
    path.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runId':receipt['runId'],'report':str(path)}))
if __name__=='__main__':main()
