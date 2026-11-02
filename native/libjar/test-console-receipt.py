"""Use the genuine 1.31 run to reject partial, forged and reordered proof fields."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('jar_recorder',Path(__file__).with_name('record-console.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
def main():
    receipt_path=ROOT/'artifacts/console-launch-1.31-success.json';receipt=r.read(receipt_path)
    files={Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap=r.read(files['capabilities.json']);log=files['diagnostic.log'].read_text()
    runner=r.read(receipt['runnerBuild']['path']);nio=r.read(runner['baselineRunnerBuild']['path']);build=r.read(receipt['buildEvidence']['path'])
    if r.validate(cap,log,runner,nio,build)!=receipt['runId']:raise ValueError('Actual archive positive fixture rejected')
    rejected=[]
    mutations={'code':1,'stage':7,'exceptionStage':7,'exceptionType':'java.lang.AssertionError',
        'inputVerified':False,'localFramePushed':False,'localFramePopped':False,'exceptionCleared':True,
        'readAttempted':False,'readReturned':False,'readResult':8191,
        'loadAttempted':False,'loadReturned':False,'loadResult':899,'classBytes':3757,
        'classSha256':'0'*64,'jarBytes':5139,'jarSha256':'0'*64,'javaJarClasspathVerified':False}
    def refuse(name,changed,changed_log=log):
        try:r.validate(changed,changed_log,runner,nio,build)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Malformed archive evidence accepted: '+name)
    for key,value in mutations.items():
        broken=deepcopy(cap);broken['probes']['javaJarClasspath'][key]=value;refuse(key,broken)
    for key,value in {'readResult':True,'code':False,'loadReturned':1}.items():
        broken=deepcopy(cap);broken['probes']['javaJarClasspath'][key]=value;refuse('type_'+key,broken)
    broken=deepcopy(cap);broken['probes']['jvmZeroBootstrap']['destroyCode']=1;refuse('vm_destroy',broken)
    broken=deepcopy(cap);broken['probes']['nioJavaMetadata']['result']=62;refuse('nio_regression',broken)
    marker='stage=JAR system class loader returned\n'
    refuse('missing_loader_return',cap,log.replace(marker,''));refuse('duplicate_loader_return',cap,log+marker)
    refuse('loader_after_destroy',cap,log.replace(marker,'')+marker)
    bound=[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),receipt_path,*files.values(),
        receipt['runnerBuild']['path'],runner['baselineRunnerBuild']['path'],receipt['buildEvidence']['path'])]
    report={'schema':1,'status':'passed_console_archive_receipt_rejections','actualPositiveRunId':receipt['runId'],
        'inputs':bound,'positiveCases':1,'rejections':rejected,'rejectionCount':len(rejected),'newConsoleExecution':False}
    target=ROOT/'artifacts/libjar-console-receipt-reference.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))
if __name__=='__main__':main()
