"""Record actual LWJGL Java core only from a retained, hash-bound 1.33 PS4 run."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('nio_recorder',ROOT/'native/libnio/record-console.py');n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
p=n.p;read=n.read;binding=n.binding;equal=n.equal
def validate(cap,log,runner,jar_runner,nio_runner,build):
    # Baseline report remains historical; check this build's actual two-module image.
    expected_build=deepcopy(build);expected_build['zeroBuild']['runtimeImage']=build['actualRuntimeImage']
    run=n.validate(cap,log,nio_runner,expected_build,version='1.33')
    jar=cap['probes']['javaJarClasspath']
    expected={'code':0,'stage':9,'exceptionStage':0,'exceptionType':'','inputVerified':True,'localFramePushed':True,
        'localFramePopped':True,'exceptionCleared':False,'readAttempted':True,'readReturned':True,'readResult':8192,
        'loadAttempted':True,'loadReturned':True,'loadResult':900,'classBytes':jar_runner['embeddedClass']['bytes'],
        'classSha256':jar_runner['embeddedClass']['sha256'],'jarBytes':jar_runner['fixtureJar']['bytes'],
        'jarSha256':jar_runner['fixtureJar']['sha256'],'javaJarClasspathVerified':True}
    for key,value in expected.items():equal(jar.get(key),value,'retained JAR '+key)
    lwjgl=cap['probes']['javaLwjglCore']
    expected={'code':0,'stage':6,'exceptionStage':0,'exceptionType':'','inputVerified':True,'localFramePushed':True,
        'localFramePopped':True,'exceptionCleared':False,'callAttempted':True,'callReturned':True,'result':255,
        'jarBytes':runner['fixtureJar']['bytes'],'jarSha256':runner['fixtureJar']['sha256'],'onLoadCalls':1,
        'onLoadEnvCode':0,'onLoadEnvValid':True,'onLoadReturned':True,'onLoadCode':65544,'onLoadUpstreamCode':65542,
        'javaLwjglCoreVerified':True,'completeLwjglRuntime':False}
    for key,value in expected.items():equal(lwjgl.get(key),value,'LWJGL '+key)
    p.require(type(lwjgl.get('onUnloadCalls')) is int and lwjgl['onUnloadCalls'] in (0,1),'Invalid OnUnload count')
    markers=['stage=LWJGL JAR fixture preflight','stage=Zero JNI_CreateJavaVM begin',
        'stage=JAR Java ZipFile read begin','stage=JAR Java ZipFile read returned',
        'stage=JAR system class loader begin','stage=JAR system class loader returned',
        'stage=LWJGL system class loader begin','stage=LWJGL actual Java core calls begin',
        'stage=LWJGL actual native OnLoad begin','stage=LWJGL actual native OnLoad returned',
        'stage=LWJGL actual Java core calls returned','stage=Zero DestroyJavaVM begin',
        'stage=Zero DestroyJavaVM returned','stage=shell-exit-request']
    positions=[]
    for marker in markers:equal(log.count(marker+'\n'),1,'marker '+marker);positions.append(log.index(marker+'\n'))
    p.require(positions==sorted(positions),'Invalid LWJGL initialization/call/destruction ordering')
    return run
def record(directory,normal_exit):
    directory=Path(directory).resolve();delivery_path=ROOT/'artifacts/diagnostic-1.33-delivery.json';delivery=read(delivery_path)
    index=Path('D:/PS4-Java-Builds/diagnostics-1.33/preserved-inputs/index.json');frozen=read(index)
    preserved=p.inspect_index(index,p.digest(index));equal(frozen['appVersion'],'1.33','index version')
    equal(frozen['packageSha256'],delivery['packageSha256'],'package/index digest');equal(frozen['deliveryReceiptSha256'],p.digest(delivery_path),'delivery/index digest')
    rows={str(Path(row['originalPath']).resolve()):row for row in frozen['files']}
    def historical(reference):
        row=rows.get(str(Path(reference['path']).resolve()));p.require(row and row['expectedSha256']==reference['sha256'],'Missing historical binding')
        return read(row['preservedPath'])
    runner=historical(delivery['runnerBuild']);jar_runner=historical(runner['baselineRunnerBuild']);nio_runner=historical(jar_runner['baselineRunnerBuild'])
    reference=historical(delivery['runnerReference']);build=historical(delivery['buildEvidence']);runtime=historical(delivery['runtimeCandidateBuild'])
    equal(runtime['staticBindings'],1818,'registry bindings');equal(runtime['baselineBindingsPreserved'],251,'baseline JNI preservation');equal(runtime['preservedVmMembers'],502,'VM member preservation')
    equal(build['actualLwjglRuntimeCandidateBuild'],runtime,'actual linked runtime');equal(build['actualRuntimeImage'],runtime['runtimeImage'],'actual source-built image')
    equal(reference['casesPassed'],12,'desktop cases');p.require(reference['checks']>=178 and reference['originalBuiltinVersionFailureReproduced'] is True,'Desktop version regression missing');equal(reference['injectedSuccessJava'],False,'injected success')
    equal(reference['productionTypedOnLoadExecutedWithRealVm'],True,'typed hook reference')
    cap_path=directory/'capabilities.json';log_path=directory/'diagnostic.log';ftp_path=directory/'ftp-report.json'
    cap=read(cap_path);log=log_path.read_text();ftp=read(ftp_path)
    equal(ftp['status'],'read_completed','FTP status');equal(ftp['capabilityIdentity']['status'],'matched','FTP identity')
    for name in ('capabilities.json','diagnostic.log'):
        file=directory/name;matches=[row for row in ftp['files'] if row.get('name')==name]
        p.require(len(matches)==1 and matches[0].get('sha256')==p.digest(file) and matches[0].get('bytes')==file.stat().st_size,'FTP bytes/hash mismatch')
    run=validate(cap,log,runner,jar_runner,nio_runner,build);equal(ftp['capabilityIdentity']['runId'],run,'FTP run identity')
    equal(ftp['remoteDirectory'],'/data/ps4java/runs/1.33-'+run,'Exact retained console run')
    return {'schema':1,'status':'passed_console_java_lwjgl_core','appVersion':'1.33','runId':run,
        'packageSha256':delivery['packageSha256'],'packageBytes':delivery['packageBytes'],'delivery':binding(delivery_path),
        'preservationIndex':binding(index),'preservedFiles':preserved['files'],'buildEvidence':delivery['buildEvidence'],
        'runnerBuild':delivery['runnerBuild'],'runnerReference':delivery['runnerReference'],'runtimeCandidateBuild':delivery['runtimeCandidateBuild'],
        'consoleFiles':[binding(cap_path),binding(log_path),binding(ftp_path)],'consoleTested':True,'actualJavaLwjglCoreExecuted':True,
        'javaLwjglCoreVerified':True,'lwjglResult':255,'javaJarClasspathVerified':True,'javaNioMetadataVerified':True,
        'observedGcVerified':True,'workerJniVerified':True,'zipCompressionVerified':True,'destroyCode':0,
        'cleanExitUserConfirmed':normal_exit,'completeLwjglRuntime':False,'javaOpenGLVerified':False,'nativePlay':False,
        'scope':'Actual system-loaded LWJGL 3.3.1 Java core, explicit Orbis platform, native OnLoad with real VM/environment, memory allocation/copy/types/downcalls/global references and JNI version. Source-built jdk.unsupported image. Full GLFW/audio/OpenGL-from-Java and Minecraft pending.'}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path);parser.add_argument('--normal-exit-confirmed',action='store_true');args=parser.parse_args()
    receipt=record(args.directory,args.normal_exit_confirmed);target=ROOT/'artifacts/console-launch-1.33-success.json'
    if target.exists():raise ValueError('Preserve previous receipt')
    target.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runId':receipt['runId'],'report':str(target)}))
if __name__=='__main__':main()
