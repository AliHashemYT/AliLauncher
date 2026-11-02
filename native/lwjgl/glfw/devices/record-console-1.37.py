"""Accept direct USB and retained Java GLFW only from the exact delivered, retained 1.37 hardware run."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('n',ROOT/'native/libnio/record-console.py');n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
p=n.p;read=n.read;binding=n.binding;equal=n.equal

def validate(cap,log,glfw_runner,runner,core_runner,jar_runner,nio_runner,build):
    actual=deepcopy(build);actual['zeroBuild']['runtimeImage']=build['actualRuntimeImage']
    run=n.validate(cap,log,nio_runner,actual,version='1.37')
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
    expected={'code':0,'stage':6,'exceptionStage':0,'exceptionType':'','inputVerified':True,
        'localFramePushed':True,'localFramePopped':True,'exceptionCleared':False,'callAttempted':True,'callReturned':True,
        'result':511,'jarBytes':glfw_runner['fixtureJar']['bytes'],'jarSha256':glfw_runner['fixtureJar']['sha256'],
        'javaGlfwVerified':True,'controllerEventsVerified':False,'videoOutPresented':False,'completeLwjglRuntime':False}
    for key,value in expected.items():equal(cap['probes']['javaGlfw'].get(key),value,'Java GLFW '+key)
    usb=cap['probes']['nativeInput']
    for key,value in {'keyboardModuleCode':0,'mouseModuleCode':0,'keyboardInitCode':0,'mouseInitCode':0,
        'glfwCode':0,'deviceHookCode':0,'hidHookCode':0,'keyboardReadCode':0,'mouseReadCode':0,
        'movementMask':15,'gamepadRecognized':True,'physicalWasdObserved':True,'physicalMouseObserved':True,
        'javaInputVerified':False,'nativePlay':False}.items():equal(usb.get(key),value,'native input '+key)
    public, handle, start = (usb.get(key) for key in ('keyboardPublicModuleCode','keyboardKernelHandle','keyboardKernelStartCode'))
    p.require(all(type(value) is int for value in (public,handle,start)), 'Untyped keyboard loader result')
    p.require((public == 0 and handle == -1 and start == -1) or
              (public < 0 and handle >= 0 and start == 0), 'Invalid keyboard loader success path')
    for key in ('keyboardHandle','mouseHandle'):
        p.require(type(usb.get(key)) is int and usb[key]>=0,'Invalid native USB handle '+key)
    for key in ('keyCallbacks','pointerCallbacks','buttonCallbacks','scrollCallbacks'):
        p.require(type(usb.get(key)) is int and usb[key]>0,'Missing native USB callback '+key)
    p.require(type(usb.get('charCallbacks')) is int and usb['charCallbacks']>=0,'Invalid text callback count')
    p.require(type(usb.get('mousePressMask')) is int and (usb['mousePressMask']&3)==3,'Missing left/right clicks')
    native_markers=['stage=Zero DestroyJavaVM returned','stage=direct USB input initialization',
        'stage=USB keyboard public module load','stage=USB mouse module load','stage=USB sceKeyboardInit','stage=USB sceKeyboardOpen',
        'stage=USB sceMouseInit','stage=USB sceMouseOpen','stage=native GLFW USB input window begin',
        'stage=native GLFW USB input window ready','stage=dashboard','stage=native USB input stop','stage=native USB input stopped','stage=shell-exit-request']
    native_positions=[]
    for marker in native_markers:
        equal(log.count(marker+'\n'),1,'native marker '+marker);native_positions.append(log.index(marker+'\n'))
    p.require(native_positions==sorted(native_positions),'Invalid native USB lifetime order')
    p.require('native USB input requires physical hardware' not in log,'Emulator USB bypass is not hardware proof')
    markers=['stage=LWJGL JAR fixture preflight','stage=Zero JNI_CreateJavaVM begin','stage=JAR Java ZipFile read begin','stage=JAR Java ZipFile read returned',
        'stage=JAR system class loader begin','stage=JAR system class loader returned','stage=LWJGL system class loader begin',
        'stage=LWJGL actual Java core calls begin','stage=LWJGL actual native OnLoad begin','stage=LWJGL actual native OnLoad returned',
        'stage=LWJGL actual Java core calls returned','stage=GL system class loader begin','stage=GL actual Java render calls begin',
        'stage=GL actual Java render calls returned','stage=GLFW system class loader begin',
        'stage=GLFW actual Java callback calls begin','stage=GLFW actual Java callback calls returned','stage=Zero DestroyJavaVM begin','stage=Zero DestroyJavaVM returned','stage=shell-exit-request']
    positions=[]
    for marker in markers:equal(log.count(marker+'\n'),1,'marker '+marker);positions.append(log.index(marker+'\n'))
    p.require(positions==sorted(positions),'Invalid Java GL/core/destruction ordering')
    return run

def record(directory,normal_exit):
    directory=Path(directory).resolve();delivery_path=ROOT/'artifacts/diagnostic-1.37-delivery.json';delivery=read(delivery_path)
    index=Path('D:/PS4-Java-Builds/diagnostics-1.37/preserved-inputs/index.json');frozen=read(index);preserved=p.inspect_index(index,p.digest(index))
    equal(frozen['appVersion'],'1.37','index version');equal(frozen['packageSha256'],delivery['packageSha256'],'index package')
    equal(frozen['deliveryReceiptSha256'],p.digest(delivery_path),'index delivery')
    rows={str(Path(row['originalPath']).resolve()):row for row in frozen['files']}
    def historical(reference):
        row=rows.get(str(Path(reference['path']).resolve()));p.require(row and row['expectedSha256']==reference['sha256'],'Missing frozen input')
        return read(row['preservedPath'])
    glfw_runner=historical(delivery['runnerBuild']);runner=historical(glfw_runner['baselineRunnerBuild']);core=historical(runner['coreRunnerBuild']);jar=historical(core['baselineRunnerBuild']);nio=historical(jar['baselineRunnerBuild'])
    reference=historical(delivery['runnerReference']);runtime=historical(delivery['runtimeCandidateBuild']);build=historical(delivery['buildEvidence'])
    equal(runtime['staticBindings'],4054,'actual JNI registry');equal(runtime['baselineBindingsPreserved'],4050,'preserved core JNI');equal(runtime['preservedVmMembers'],503,'VM preservation')
    equal(build['actualGlfwRuntimeBuild'],runtime,'linked GLFW runtime');equal(build['glfwRunnerBuild'],glfw_runner,'compiled GLFW runner');equal(build['glRunnerBuild'],runner,'retained GL runner');equal(build['actualCoreJar'],runner['coreJar'],'actual core fixture')
    equal(reference['casesPassed'],7,'actual JNI reference cases');p.require(reference['checks']>=102,'Insufficient JNI reference checks')
    equal(reference['injectedSuccessJava'],False,'no injected Java success');equal(reference['productionJavaGlfwWorkerExecuted'],True,'actual GL worker')
    hid=historical(delivery['hidReference']);devices=historical(delivery['deviceReference'])
    equal(build['hidReference'],hid,'compiled HID adapters');equal(build['deviceReference'],devices,'compiled gamepad adapters')
    equal(hid['controllerKeyboardEmulation'],False,'gamepad is independent');equal(hid['gamepadRemainsAvailable'],True,'reference coexistence')
    files={name:directory/name for name in ('capabilities.json','diagnostic.log','ftp-report.json')};cap=read(files['capabilities.json']);log=files['diagnostic.log'].read_text();ftp=read(files['ftp-report.json'])
    equal(ftp['status'],'read_completed','FTP completion');equal(ftp['capabilityIdentity']['status'],'matched','FTP identity')
    for name in ('capabilities.json','diagnostic.log'):
        entries=[row for row in ftp['files'] if row.get('name')==name];p.require(len(entries)==1 and entries[0]['sha256']==p.digest(files[name]) and entries[0]['bytes']==files[name].stat().st_size,'FTP file mismatch')
    run=validate(cap,log,glfw_runner,runner,core,jar,nio,build);equal(ftp['capabilityIdentity']['runId'],run,'FTP run');equal(ftp['remoteDirectory'],'/data/ps4java/runs/1.37-'+run,'exact retained run')
    return {'schema':1,'status':'passed_console_direct_usb_input','appVersion':'1.37','runId':run,'packageSha256':delivery['packageSha256'],'packageBytes':delivery['packageBytes'],
        'delivery':binding(delivery_path),'preservationIndex':binding(index),'preservedFiles':preserved['files'],'buildEvidence':delivery['buildEvidence'],
        'runnerBuild':delivery['runnerBuild'],'runnerReference':delivery['runnerReference'],'runtimeCandidateBuild':delivery['runtimeCandidateBuild'],'consoleFiles':[binding(path) for path in files.values()],
        'hidReference':delivery['hidReference'],'deviceReference':delivery['deviceReference'],'validator':binding(__file__),'consoleTested':True,'physicalKeyboardVerified':True,'physicalMouseVerified':True,'nativeGamepadRecognized':True,'javaInputVerified':False,'actualJavaGlfwExecuted':True,'javaGlfwVerified':True,'glfwResult':511,'controllerEventsVerified':False,'videoOutPresented':False,'actualJavaOpenGLExecuted':True,'javaOpenGLVerified':True,'glResult':511,'javaLwjglCoreVerified':True,'lwjglResult':255,
        'javaJarClasspathVerified':True,'javaNioMetadataVerified':True,'observedGcVerified':True,'workerJniVerified':True,'zipCompressionVerified':True,'destroyCode':0,
        'cleanExitUserConfirmed':normal_exit,'completeLwjglRuntime':False,'nativePlay':False,
        'scope':'Physical USB WASD and native text/pointer/button/scroll counters through native GLFW with simultaneous mapped gamepad recognition, preserving all successful Java GLFW/GL/core/JAR/NIO/GC/worker probes. Native input runs after JVM destruction. Java/Minecraft input, VideoOut game-frame presentation, audio and gameplay remain unverified.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path);parser.add_argument('--normal-exit-confirmed',action='store_true');args=parser.parse_args()
    receipt=record(args.directory,args.normal_exit_confirmed);target=ROOT/'artifacts/console-launch-1.37-success.json'
    if target.exists():raise ValueError('Preserve existing hardware receipt')
    target.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runId':receipt['runId'],'report':str(target)}))
if __name__=='__main__':main()
