"""Use the genuine 1.33 run to reject partial, forged and reordered proof fields."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('jar_recorder',Path(__file__).with_name('record-console-1.33.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
def main():
    receipt_path=ROOT/'artifacts/console-launch-1.33-success.json';receipt=r.read(receipt_path)
    files={Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap=r.read(files['capabilities.json']);log=files['diagnostic.log'].read_text()
    runner=r.read(receipt['runnerBuild']['path']);jar=r.read(runner['baselineRunnerBuild']['path']);nio=r.read(jar['baselineRunnerBuild']['path']);build=r.read(receipt['buildEvidence']['path'])
    if r.validate(cap,log,runner,jar,nio,build)!=receipt['runId']:raise ValueError('Actual archive positive fixture rejected')
    rejected=[]
    mutations={'code':1,'stage':5,'exceptionStage':5,'exceptionType':'java.lang.UnsatisfiedLinkError',
        'inputVerified':False,'localFramePushed':False,'localFramePopped':False,'exceptionCleared':True,
        'callAttempted':False,'callReturned':False,'result':254,'jarBytes':723413,'jarSha256':'0'*64,
        'onLoadCalls':0,'onLoadEnvCode':-1,'onLoadEnvValid':False,'onLoadReturned':False,
        'onLoadCode':65542,'onLoadUpstreamCode':-1,'onUnloadCalls':2,'javaLwjglCoreVerified':False,'completeLwjglRuntime':True}
    def refuse(name,changed,changed_log=log):
        try:r.validate(changed,changed_log,runner,jar,nio,build)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Malformed archive evidence accepted: '+name)
    for key,value in mutations.items():
        broken=deepcopy(cap);broken['probes']['javaLwjglCore'][key]=value;refuse(key,broken)
    for key,value in {'result':True,'code':False,'callReturned':1,'onLoadCalls':True,'onLoadUpstreamCode':True}.items():
        broken=deepcopy(cap);broken['probes']['javaLwjglCore'][key]=value;refuse('type_'+key,broken)
    broken=deepcopy(cap);broken['probes']['jvmZeroBootstrap']['destroyCode']=1;refuse('vm_destroy',broken)
    broken=deepcopy(cap);broken['probes']['nioJavaMetadata']['result']=62;refuse('nio_regression',broken)
    marker='stage=LWJGL actual native OnLoad returned\n'
    refuse('missing_loader_return',cap,log.replace(marker,''));refuse('duplicate_loader_return',cap,log+marker)
    refuse('loader_after_destroy',cap,log.replace(marker,'')+marker)
    bound=[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),receipt_path,*files.values(),
        receipt['runnerBuild']['path'],runner['baselineRunnerBuild']['path'],jar['baselineRunnerBuild']['path'],receipt['buildEvidence']['path'])]
    report={'schema':1,'status':'passed_console_lwjgl_receipt_rejections','actualPositiveRunId':receipt['runId'],
        'inputs':bound,'positiveCases':1,'rejections':rejected,'rejectionCount':len(rejected),'newConsoleExecution':False}
    target=ROOT/'artifacts/lwjgl-console-receipt-reference-1.33.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))
if __name__=='__main__':main()
