"""Record complete 1.31 Java JAR execution only from exact, hash-bound hardware logs."""
import argparse
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('nio_recorder',ROOT/'native/libnio/record-console.py')
n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
p=n.p;read=n.read;binding=n.binding;equal=n.equal
def validate(cap,log,runner,nio_runner,build):
    run=n.validate(cap,log,nio_runner,build,version='1.31')
    jar=cap['probes']['javaJarClasspath']
    expected={'code':0,'stage':9,'exceptionStage':0,'exceptionType':'','inputVerified':True,
        'localFramePushed':True,'localFramePopped':True,'exceptionCleared':False,
        'readAttempted':True,'readReturned':True,'readResult':8192,
        'loadAttempted':True,'loadReturned':True,'loadResult':900,
        'classBytes':runner['embeddedClass']['bytes'],'classSha256':runner['embeddedClass']['sha256'],
        'jarBytes':runner['fixtureJar']['bytes'],'jarSha256':runner['fixtureJar']['sha256'],
        'javaJarClasspathVerified':True}
    for key,value in expected.items():equal(jar.get(key),value,'archive '+key)
    markers=['stage=JAR fixture preflight','stage=Zero JNI_CreateJavaVM begin',
        'stage=NIO Java file identities returned','stage=JAR define verified Java archive probe',
        'stage=JAR Java ZipFile read begin','stage=JAR Java ZipFile read returned',
        'stage=JAR system class loader begin','stage=JAR system class loader returned',
        'stage=Zero DestroyJavaVM begin','stage=Zero DestroyJavaVM returned','stage=shell-exit-request']
    positions=[]
    for marker in markers:
        equal(log.count(marker+'\n'),1,'archive marker '+marker);positions.append(log.index(marker+'\n'))
    p.require(positions==sorted(positions),'Invalid archive/preflight/destruction ordering')
    return run
def record(directory,normal_exit):
    directory=Path(directory).resolve();delivery_path=ROOT/'artifacts/diagnostic-1.31-delivery.json';delivery=read(delivery_path)
    index=Path('D:/PS4-Java-Builds/diagnostics-1.31/preserved-inputs/index.json');frozen=read(index)
    preserved=p.inspect_index(index,p.digest(index))
    equal(frozen['appVersion'],'1.31','index version');equal(frozen['packageSha256'],delivery['packageSha256'],'index package')
    equal(frozen['deliveryReceiptSha256'],p.digest(delivery_path),'delivery binding')
    rows={str(Path(row['originalPath']).resolve()):row for row in frozen['files']}
    def historical(reference):
        row=rows.get(str(Path(reference['path']).resolve()))
        p.require(row and row['expectedSha256']==reference['sha256'],'Missing historical binding')
        return read(row['preservedPath'])
    runner=historical(delivery['runnerBuild']);nio_runner=historical(runner['baselineRunnerBuild'])
    reference=historical(delivery['runnerReference']);build=historical(delivery['buildEvidence'])
    runtime=historical(delivery['nioRuntimeCandidateBuild'])
    equal(runtime['staticBindings'],251,'registry count');equal(runtime['preservedVmMembers'],503,'VM members')
    equal(reference['casesPassed'],12,'archive runner cases');equal(reference['checks'],185,'archive runner assertions')
    equal(reference['originalProductionJavaExecuted'],True,'production desktop Java');equal(reference['injectedSuccessJava'],False,'injected return')
    cap_path=directory/'capabilities.json';log_path=directory/'diagnostic.log';ftp_path=directory/'ftp-report.json'
    cap=read(cap_path);log=log_path.read_text();ftp=read(ftp_path)
    equal(ftp['status'],'read_completed','FTP status');equal(ftp['capabilityIdentity']['status'],'matched','FTP identity')
    for name in ('capabilities.json','diagnostic.log'):
        file=directory/name;matches=[row for row in ftp['files'] if row.get('name')==name]
        p.require(len(matches)==1 and matches[0].get('sha256')==p.digest(file) and matches[0].get('bytes')==file.stat().st_size,'FTP bytes/hash mismatch')
    run=validate(cap,log,runner,nio_runner,build)
    equal(ftp['capabilityIdentity']['runId'],run,'FTP run');equal(ftp['remoteDirectory'],'/data/ps4java/runs/1.31-'+run,'Exact retained run')
    return {'schema':1,'status':'passed_console_java_jar_classpath','appVersion':'1.31','runId':run,
        'packageSha256':delivery['packageSha256'],'packageBytes':delivery['packageBytes'],'delivery':binding(delivery_path),
        'preservationIndex':binding(index),'preservedFiles':preserved['files'],'buildEvidence':delivery['buildEvidence'],
        'runnerBuild':delivery['runnerBuild'],'runnerReference':delivery['runnerReference'],
        'nioRuntimeCandidateBuild':delivery['nioRuntimeCandidateBuild'],
        'consoleFiles':[binding(cap_path),binding(log_path),binding(ftp_path)],'consoleTested':True,
        'actualJavaJarClasspathExecuted':True,'javaJarClasspathVerified':True,'archiveReadResult':8192,'classpathResult':900,
        'javaNioMetadataVerified':True,'observedGcVerified':True,'workerJniVerified':True,'zipCompressionVerified':True,
        'destroyCode':0,'cleanExitUserConfirmed':normal_exit,'nativePlay':False,
        'scope':'Actual Java ZipFile stored/deflated reads, every byte and CRC checked; system classloader loads and executes dependency only inside compressed hash-bound JAR, verifies loader and code-source URI. Exact hardware run, immutable inputs and successful VM destruction. Minecraft/LWJGL integration remains unverified.'}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--normal-exit-confirmed',action='store_true');args=parser.parse_args()
    receipt=record(args.directory,args.normal_exit_confirmed);target=ROOT/'artifacts/console-launch-1.31-success.json'
    if target.exists():raise ValueError('Preserve prior console receipt')
    target.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runId':receipt['runId'],'report':str(target)}))
if __name__=='__main__':main()
