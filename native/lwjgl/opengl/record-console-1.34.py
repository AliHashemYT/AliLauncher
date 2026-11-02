"""Accept Java graphics only from the exact delivered, retained 1.34 hardware run."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('n',ROOT/'native/libnio/record-console.py');n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
p=n.p;read=n.read;binding=n.binding;equal=n.equal

def validate(cap,log,runner,core_runner,jar_runner,nio_runner,build):
    actual=deepcopy(build);actual['zeroBuild']['runtimeImage']=build['actualRuntimeImage']
    run=n.validate(cap,log,nio_runner,actual,version='1.34')
    expected={'code':0,'stage':9,'exceptionStage':0,'exceptionType':'','inputVerified':True,'localFramePushed':True,'localFramePopped':True,
        'exceptionCleared':False,'readAttempted':True,'readReturned':True,'readResult':8192,'loadAttempted':True,'loadReturned':True,'loadResult':900,
        'classBytes':jar_runner['embeddedClass']['bytes'],'classSha256':jar_runner['embeddedClass']['sha256'],
        'jarBytes':jar_runner['fixtureJar']['bytes'],'jarSha256':jar_runner['fixtureJar']['sha256'],'javaJarClasspathVerified':True}
    for key,value in expected.items():equal(cap['probes']['javaJarClasspath'].get(key),value,'JAR '+key)
    expected={'code':0,'stage':6,'exceptionStage':0,'exceptionType':'','inputVerified':True,'localFramePushed':True,'localFramePopped':True,
        'exceptionCleared':False,'callAttempted':True,'callReturned':True,'result':255,'jarBytes':runner['coreJar']['bytes'],
        'jarSha256':runner['coreJar']['sha256'],'onLoadCalls':1,'onLoadEnvCode':0,'onLoadEnvValid':True,'onLoadReturned':True,
        'onLoadCode':65544,'onLoadUpstreamCode':65542,'javaLwjglCoreVerified':True,'completeLwjglRuntime':False}
    core=cap['probes']['javaLwjglCore']
    for key,value in expected.items():equal(core.get(key),value,'core '+key)
    p.require(type(core.get('onUnloadCalls')) is int and core['onUnloadCalls'] in (0,1),'Invalid core unload count')
    gl=cap['probes']['javaOpenGL']
    expected={'code':0,'stage':6,'exceptionStage':0,'exceptionType':'','fixturesVerified':True,'inputVerified':True,
        'localFramePushed':True,'localFramePopped':True,'exceptionCleared':False,'callAttempted':True,'callReturned':True,'result':511,
        'jarBytes':runner['probeJar']['bytes'],'jarSha256':runner['probeJar']['sha256'],'coreJarBytes':runner['coreJar']['bytes'],
        'coreJarSha256':runner['coreJar']['sha256'],'glJarBytes':runner['glJar']['bytes'],'glJarSha256':runner['glJar']['sha256'],
        'javaOpenGLVerified':True,'completeLwjglRuntime':False}
    for key,value in expected.items():equal(gl.get(key),value,'Java GL '+key)
    markers=['stage=LWJGL JAR fixture preflight','stage=Zero JNI_CreateJavaVM begin','stage=JAR Java ZipFile read begin','stage=JAR Java ZipFile read returned',
        'stage=JAR system class loader begin','stage=JAR system class loader returned','stage=LWJGL system class loader begin',
        'stage=LWJGL actual Java core calls begin','stage=LWJGL actual native OnLoad begin','stage=LWJGL actual native OnLoad returned',
        'stage=LWJGL actual Java core calls returned','stage=GL system class loader begin','stage=GL actual Java render calls begin',
        'stage=GL actual Java render calls returned','stage=Zero DestroyJavaVM begin','stage=Zero DestroyJavaVM returned','stage=shell-exit-request']
    positions=[]
    for marker in markers:equal(log.count(marker+'\n'),1,'marker '+marker);positions.append(log.index(marker+'\n'))
    p.require(positions==sorted(positions),'Invalid Java GL/core/destruction ordering')
    return run

def record(directory,normal_exit):
    directory=Path(directory).resolve();delivery_path=ROOT/'artifacts/diagnostic-1.34-delivery.json';delivery=read(delivery_path)
    index=Path('D:/PS4-Java-Builds/diagnostics-1.34/preserved-inputs/index.json');frozen=read(index);preserved=p.inspect_index(index,p.digest(index))
    equal(frozen['appVersion'],'1.34','index version');equal(frozen['packageSha256'],delivery['packageSha256'],'index package')
    equal(frozen['deliveryReceiptSha256'],p.digest(delivery_path),'index delivery')
    rows={str(Path(row['originalPath']).resolve()):row for row in frozen['files']}
    def historical(reference):
        row=rows.get(str(Path(reference['path']).resolve()));p.require(row and row['expectedSha256']==reference['sha256'],'Missing frozen input')
        return read(row['preservedPath'])
    runner=historical(delivery['runnerBuild']);core=historical(runner['coreRunnerBuild']);jar=historical(core['baselineRunnerBuild']);nio=historical(jar['baselineRunnerBuild'])
    reference=historical(delivery['runnerReference']);runtime=historical(delivery['runtimeCandidateBuild']);build=historical(delivery['buildEvidence'])
    equal(runtime['staticBindings'],4050,'actual JNI registry');equal(runtime['baselineBindingsPreserved'],1818,'preserved core JNI');equal(runtime['preservedVmMembers'],503,'VM preservation')
    equal(build['actualOpenGLRuntimeBuild'],runtime,'linked GL runtime');equal(build['glRunnerBuild'],runner,'compiled GL runner');equal(build['actualCoreJar'],runner['coreJar'],'actual core fixture')
    equal(reference['casesPassed'],7,'actual JNI reference cases');p.require(reference['checks']>=138,'Insufficient JNI reference checks')
    equal(reference['injectedSuccessJava'],False,'no injected Java success');equal(reference['productionJavaGLWorkerExecuted'],True,'actual GL worker')
    files={name:directory/name for name in ('capabilities.json','diagnostic.log','ftp-report.json')};cap=read(files['capabilities.json']);log=files['diagnostic.log'].read_text();ftp=read(files['ftp-report.json'])
    equal(ftp['status'],'read_completed','FTP completion');equal(ftp['capabilityIdentity']['status'],'matched','FTP identity')
    for name in ('capabilities.json','diagnostic.log'):
        entries=[row for row in ftp['files'] if row.get('name')==name];p.require(len(entries)==1 and entries[0]['sha256']==p.digest(files[name]) and entries[0]['bytes']==files[name].stat().st_size,'FTP file mismatch')
    run=validate(cap,log,runner,core,jar,nio,build);equal(ftp['capabilityIdentity']['runId'],run,'FTP run');equal(ftp['remoteDirectory'],'/data/ps4java/runs/1.34-'+run,'exact retained run')
    return {'schema':1,'status':'passed_console_java_opengl','appVersion':'1.34','runId':run,'packageSha256':delivery['packageSha256'],'packageBytes':delivery['packageBytes'],
        'delivery':binding(delivery_path),'preservationIndex':binding(index),'preservedFiles':preserved['files'],'buildEvidence':delivery['buildEvidence'],
        'runnerBuild':delivery['runnerBuild'],'runnerReference':delivery['runnerReference'],'runtimeCandidateBuild':delivery['runtimeCandidateBuild'],'consoleFiles':[binding(path) for path in files.values()],
        'validator':binding(__file__),'consoleTested':True,'actualJavaOpenGLExecuted':True,'javaOpenGLVerified':True,'glResult':511,'javaLwjglCoreVerified':True,'lwjglResult':255,
        'javaJarClasspathVerified':True,'javaNioMetadataVerified':True,'observedGcVerified':True,'workerJniVerified':True,'zipCompressionVerified':True,'destroyCode':0,
        'cleanExitUserConfirmed':normal_exit,'completeLwjglRuntime':False,'nativePlay':False,
        'scope':'Real Java LWJGL GL32/Mesa core context, JNI capability table, GLSL, texture/depth/FBO/blit/readback and joined worker cleanup. GLFW/audio/Minecraft/Fabric and gameplay performance remain unverified.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path);parser.add_argument('--normal-exit-confirmed',action='store_true');args=parser.parse_args()
    receipt=record(args.directory,args.normal_exit_confirmed);target=ROOT/'artifacts/console-launch-1.34-success.json'
    if target.exists():raise ValueError('Preserve existing hardware receipt')
    target.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runId':receipt['runId'],'report':str(target)}))
if __name__=='__main__':main()
