"""Validate saved hardware presentation and reject altered evidence, without reruns."""
from copy import deepcopy
import importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('frame_receipt',Path(__file__).with_name('record-console-1.39.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

def main():
    receipt_path=ROOT/'artifacts/console-launch-1.39-success.json';receipt=r.read(receipt_path)
    files={Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap=r.read(files['capabilities.json']);log=files['diagnostic.log'].read_text()
    candidate_path=ROOT/'artifacts/diagnostic-1.39-candidate.json';candidate=r.read(candidate_path)
    glfw=r.read(candidate['runnerBuild']['path']);gl=r.read(glfw['baselineRunnerBuild']['path'])
    core=r.read(gl['coreRunnerBuild']['path']);jar=r.read(core['baselineRunnerBuild']['path'])
    nio=r.read(jar['baselineRunnerBuild']['path']);build=r.read(candidate['buildEvidence']['path'])
    args=(glfw,gl,core,jar,nio,build)
    if r.validate(cap,log,*args)!=receipt['runId']:raise ValueError('Actual hardware run rejected')
    rejected=[]
    def refuse(name,broken,trace=log):
        try:r.validate(broken,trace,*args)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Altered evidence accepted: '+name)
    for key,value in {'code':1,'stage':5,'exceptionStage':5,'exceptionType':'java.lang.Error',
        'inputVerified':False,'localFramePushed':False,'localFramePopped':False,'exceptionCleared':True,
        'callAttempted':False,'callReturned':False,'result':19,'jarBytes':0,'jarSha256':'0'*64,
        'hardwareSource':False,'nativeOpenCode':1,'nativeCloseCode':1,'presentedFrames':3,'presentationErrors':1,
        'lastPresentCode':1,'padErrors':1,'completedFrames':3,'pendingFlipId':5,'nextFlipId':5,
        'currentBuffer':2,'width':640,'height':360,'pitch':640,'elapsedMicros':0,
        'videoOutPresented':False,'controllerEventsVerified':True,'physicalJavaInputVerified':True,
        'completeLwjglRuntime':True,'nativePlay':True}.items():
        broken=deepcopy(cap);broken['probes']['javaFrame'][key]=value;refuse(key,broken)
    for key,value in {'code':False,'result':True,'presentedFrames':True,'pendingFlipId':False,
        'hardwareSource':1,'videoOutPresented':1,'elapsedMicros':'1','padConnections':True}.items():
        broken=deepcopy(cap);broken['probes']['javaFrame'][key]=value;refuse('type_'+key,broken)
    for probe,key,value in [('jvmZeroBootstrap','destroyCode',1),('javaOpenGL','result',510),
        ('javaGlfw','result',510),('javaLwjglCore','result',254),('javaPhysicalInput','status','passed')]:
        broken=deepcopy(cap);broken['probes'][probe][key]=value;refuse('regression_'+probe,broken)
    for name in ('Java frame native consumer closed','Java frame actual Java render calls returned',
        'Zero DestroyJavaVM returned','Java frame display ownership returned','shell-exit-request'):
        marker='stage='+name+'\n';refuse('missing_'+name,cap,log.replace(marker,''))
        refuse('duplicate_'+name,cap,log+marker)
        if name!='shell-exit-request':refuse('reordered_'+name,cap,log.replace(marker,'')+marker)
    refuse('emulator_bypass',cap,log+'Java frame presentation requires hardware\n')
    refuse('repeated_input',cap,log+'Java input actual Java callback calls begin\n')
    broken=deepcopy(cap);broken['nativePlay']=True;refuse('premature_play',broken)
    broken=deepcopy(cap);broken['appVersion']='1.38';refuse('wrong_version',broken)
    broken=deepcopy(cap);del broken['probes']['javaFrame'];refuse('missing_frame',broken)
    report={'schema':1,'status':'passed_hardware_frame_receipt_rejections','actualPositiveRunId':receipt['runId'],
        'newConsoleExecution':False,'inputTestRepeated':False,'gpuAccelerated':False,'nativePlay':False,
        'rejectionCount':len(rejected),'rejections':rejected,
        'inputs':[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),receipt_path,
            *files.values(),candidate_path,candidate['runnerBuild']['path'],candidate['buildEvidence']['path'])]}
    target=ROOT/'artifacts/frame-hardware-receipt-reference-1.39.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))

if __name__=='__main__':main()
