"""PC-only synthetic GL receipt cases; never record them as console execution."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('record-console-1.34.py'));r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def main():
    base=r.read(ROOT/'artifacts/console-launch-1.33-success.json');files={Path(row['path']).name:Path(row['path']) for row in base['consoleFiles']}
    cap=r.read(files['capabilities.json']);log=files['diagnostic.log'].read_text().replace('main-entry diagnostic 1.33','main-entry diagnostic 1.34')
    cap['appVersion']='1.34';runner=r.read(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json');core=r.read(runner['coreRunnerBuild']['path']);jar=r.read(core['baselineRunnerBuild']['path']);nio=r.read(jar['baselineRunnerBuild']['path'])
    build=r.read('D:/PS4-Java-Builds/diagnostics-1.34/build-evidence.json')
    cap['probes']['javaLwjglCore'].update(jarBytes=runner['coreJar']['bytes'],jarSha256=runner['coreJar']['sha256'])
    gl={'code':0,'stage':6,'exceptionStage':0,'exceptionType':'','fixturesVerified':True,'inputVerified':True,'localFramePushed':True,'localFramePopped':True,
        'exceptionCleared':False,'callAttempted':True,'callReturned':True,'result':511,'jarBytes':runner['probeJar']['bytes'],'jarSha256':runner['probeJar']['sha256'],
        'coreJarBytes':runner['coreJar']['bytes'],'coreJarSha256':runner['coreJar']['sha256'],'glJarBytes':runner['glJar']['bytes'],'glJarSha256':runner['glJar']['sha256'],
        'javaOpenGLVerified':True,'completeLwjglRuntime':False}
    cap['probes']['javaOpenGL']=gl
    marker='stage=Zero DestroyJavaVM begin\n';insert='stage=GL system class loader begin\nstage=GL actual Java render calls begin\nstage=GL actual Java render calls returned\n'
    if log.count(marker)!=1:raise ValueError('Unexpected baseline destroy marker')
    log=log.replace(marker,insert+marker)
    if r.validate(cap,log,runner,core,jar,nio,build)!=base['runId']:raise ValueError('Synthetic positive fixture rejected')
    rejected=[]
    def refuse(name,broken,trace=log):
        try:r.validate(broken,trace,runner,core,jar,nio,build)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Malformed GL receipt accepted '+name)
    mutations={'code':1,'stage':5,'exceptionStage':5,'exceptionType':'java.lang.Error','fixturesVerified':False,'inputVerified':False,
        'localFramePushed':False,'localFramePopped':False,'exceptionCleared':True,'callAttempted':False,'callReturned':False,'result':510,
        'jarBytes':0,'jarSha256':'0'*64,'coreJarBytes':0,'coreJarSha256':'0'*64,'glJarBytes':0,'glJarSha256':'0'*64,
        'javaOpenGLVerified':False,'completeLwjglRuntime':True}
    for key,value in mutations.items():
        broken=deepcopy(cap);broken['probes']['javaOpenGL'][key]=value;refuse(key,broken)
    for key,value in {'code':False,'stage':True,'result':True,'fixturesVerified':1,'callReturned':1}.items():
        broken=deepcopy(cap);broken['probes']['javaOpenGL'][key]=value;refuse('type_'+key,broken)
    broken=deepcopy(cap);broken['probes']['jvmZeroBootstrap']['destroyCode']=1;refuse('failed_vm_destroy',broken)
    broken=deepcopy(cap);broken['probes']['javaLwjglCore']['result']=254;refuse('core_regression',broken)
    end='stage=GL actual Java render calls returned\n';refuse('missing_gl_return',cap,log.replace(end,''));refuse('duplicate_gl_return',cap,log+end);refuse('gl_return_after_destroy',cap,log.replace(end,'')+end)
    broken=deepcopy(cap);broken['nativePlay']=True;refuse('premature_play',broken)
    report={'schema':1,'status':'passed_pc_graphics_receipt_rejections','syntheticPositiveFixtures':True,'newConsoleExecution':False,'consoleTested':False,
        'positiveCases':1,'rejectionCount':len(rejected),'rejections':rejected,'inputs':[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),ROOT/'artifacts/console-launch-1.33-success.json',*files.values(),ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json',Path('D:/PS4-Java-Builds/diagnostics-1.34/build-evidence.json'))]}
    target=ROOT/'artifacts/lwjgl-opengl-receipt-reference-1.34.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))
if __name__=='__main__':main()
