"""Preserve the real 1.32 initialization failure without converting it to success."""
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('r',ROOT/'native/lwjgl/record-console.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def main():
    directory=ROOT/'artifacts/console-ftp-20261009-214345-237352'
    cap=r.read(directory/'capabilities.json');log=(directory/'diagnostic.log').read_text();ftp=r.read(directory/'ftp-report.json')
    delivery_path=ROOT/'artifacts/diagnostic-1.32-delivery.json';delivery=r.read(delivery_path);build=r.read(delivery['buildEvidence']['path']);runner=r.read(delivery['runnerBuild']['path'])
    index=Path('D:/PS4-Java-Builds/diagnostics-1.32/preserved-inputs/index.json');frozen=r.read(index);preserved=r.p.inspect_index(index,r.p.digest(index))
    r.equal(frozen['deliveryReceiptSha256'],r.p.digest(delivery_path),'frozen delivery');r.equal(frozen['packageSha256'],delivery['packageSha256'],'frozen package')
    r.equal(cap['appVersion'],'1.32','version');r.equal(cap['nativePlay'],False,'Play lock');run=cap['runId']
    r.equal(ftp['status'],'read_completed','FTP read');r.equal(ftp['capabilityIdentity']['status'],'matched','FTP identity')
    r.equal(ftp['capabilityIdentity']['runId'],run,'FTP run');r.equal(ftp['remoteDirectory'],'/data/ps4java/runs/1.32-'+run,'retained run')
    for name in ('capabilities.json','diagnostic.log'):
        file=directory/name;matches=[row for row in ftp['files'] if row.get('name')==name]
        r.p.require(len(matches)==1 and matches[0].get('sha256')==r.p.digest(file) and matches[0].get('bytes')==file.stat().st_size,'FTP file mismatch')
    zero=cap['probes']['jvmZeroBootstrap'];lwjgl=cap['probes']['javaLwjglCore']
    for key,value in {'code':92,'createReturnCode':0,'jniVmCreated':True,'destroyAttempted':True,'destroyReturned':True,'destroyCode':0,
        'imageBytes':build['actualRuntimeImage']['bytes'],'imageSha256':build['actualRuntimeImage']['sha256']}.items():r.equal(zero.get(key),value,'VM '+key)
    for key,value in {'code':92,'stage':5,'exceptionStage':5,'exceptionType':'java.lang.UnsatisfiedLinkError','inputVerified':True,
        'localFramePushed':True,'localFramePopped':True,'exceptionCleared':True,'callAttempted':True,'callReturned':True,'result':0,
        'jarBytes':runner['fixtureJar']['bytes'],'jarSha256':runner['fixtureJar']['sha256'],'onLoadCalls':1,'onLoadEnvCode':0,
        'onLoadEnvValid':True,'onLoadReturned':True,'onLoadCode':65542,'javaLwjglCoreVerified':False,'completeLwjglRuntime':False}.items():r.equal(lwjgl.get(key),value,'LWJGL '+key)
    for name,value in (('nioJavaMetadata',63),('javaJarClasspath',900)):
        probe=cap['probes'][name];r.equal(probe['code'],0,'previous '+name);r.equal(probe['result'] if name=='nioJavaMetadata' else probe['loadResult'],value,'previous result')
    markers=['stage=LWJGL actual Java core calls begin','stage=LWJGL actual native OnLoad begin','stage=LWJGL actual native OnLoad returned',
        'stage=LWJGL actual Java core calls returned','stage=Zero DestroyJavaVM begin','stage=Zero DestroyJavaVM returned','stage=shell-exit-request']
    positions=[]
    for marker in markers:r.equal(log.count(marker+'\n'),1,'trace '+marker);positions.append(log.index(marker+'\n'))
    r.p.require(positions==sorted(positions),'Invalid failure/shutdown ordering')
    source=ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/libjava/NativeLibraries.c'
    r.p.require('(isBuiltin && jniVersion < JNI_VERSION_1_8)' in source.read_text(),'Pinned built-in minimum check changed')
    report={'schema':1,'status':'failed_console_java_lwjgl_core','appVersion':'1.32','runId':run,'consoleTested':True,
        'delivery':r.binding(delivery_path),'packageSha256':delivery['packageSha256'],'packageBytes':delivery['packageBytes'],
        'preservationIndex':r.binding(index),'preservedFiles':preserved['files'],'consoleFiles':[r.binding(directory/name) for name in ('capabilities.json','diagnostic.log','ftp-report.json')],
        'buildEvidence':delivery['buildEvidence'],'runnerBuild':delivery['runnerBuild'],'builtinLoaderSource':r.binding(source),
        'observedNativeOnLoadCode':65542,'observedExceptionType':'java.lang.UnsatisfiedLinkError','destroyCode':0,'cleanExitUserConfirmed':True,
        'javaLwjglCoreVerified':False,'nativePlay':False,
        'diagnosis':'Inferred from pinned loader: actual LWJGL initializer returns JNI 1.6; built-in libraries require JNI 1.8. Native initialization completed but Java library load failed before memory calls.',
        'scope':'Actual retained hardware failure and clean recovery. No full core, graphics or gameplay success claimed.'}
    target=ROOT/'artifacts/console-launch-1.32-failure.json'
    if target.exists():raise ValueError('Preserve earlier failure receipt')
    target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'runId':run,'preservedFiles':preserved['files']}))
if __name__=='__main__':main()
