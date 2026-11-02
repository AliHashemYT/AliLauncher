"""Use the genuine saved hardware run to test malformed graphics evidence."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('record-console-1.34.py'));r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def main():
    receipt_path=ROOT/'artifacts/console-launch-1.34-success.json';receipt=r.read(receipt_path)
    files={Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap=r.read(files['capabilities.json']);log=files['diagnostic.log'].read_text();runner=r.read(receipt['runnerBuild']['path']);core=r.read(runner['coreRunnerBuild']['path']);jar=r.read(core['baselineRunnerBuild']['path']);nio=r.read(jar['baselineRunnerBuild']['path']);build=r.read(receipt['buildEvidence']['path'])
    if r.validate(cap,log,runner,core,jar,nio,build)!=receipt['runId']:raise ValueError('Actual positive run rejected')
    rejected=[]
    def refuse(name,broken,trace=log):
        try:r.validate(broken,trace,runner,core,jar,nio,build)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Malformed hardware GL receipt accepted '+name)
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
    report={'schema':1,'status':'passed_hardware_graphics_receipt_rejections','actualPositiveRunId':receipt['runId'],'newConsoleExecution':False,
        'positiveCases':1,'rejectionCount':len(rejected),'rejections':rejected,'inputs':[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),receipt_path,*files.values(),receipt['runnerBuild']['path'],receipt['buildEvidence']['path'])]}
    target=ROOT/'artifacts/lwjgl-opengl-hardware-receipt-reference-1.34.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))
if __name__=='__main__':main()
