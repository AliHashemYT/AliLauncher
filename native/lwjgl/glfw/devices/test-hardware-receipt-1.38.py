"""Check saved physical Java evidence; this never reruns console input."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('record', Path(__file__).with_name('record-console-1.38.py'))
r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)

def main():
    previous = ROOT/'artifacts/console-launch-1.38-success.json'
    receipt = r.read(previous)
    files = {Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap = r.read(files['capabilities.json']); log = files['diagnostic.log'].read_text()
    candidate = r.read(ROOT/'artifacts/diagnostic-1.38-candidate.json')
    glfw = r.read(candidate['runnerBuild']['path']); gl = r.read(glfw['baselineRunnerBuild']['path'])
    core = r.read(gl['coreRunnerBuild']['path']); jar = r.read(core['baselineRunnerBuild']['path'])
    nio = r.read(jar['baselineRunnerBuild']['path']); build = r.read(candidate['buildEvidence']['path'])
    args = (glfw,gl,core,jar,nio,build)
    if r.validate(cap,log,*args) != cap['runId']: raise ValueError('Actual hardware evidence rejected')
    rejected = []
    def refuse(name, broken, trace=log):
        try: r.validate(broken,trace,*args)
        except (ValueError,KeyError,TypeError): rejected.append(name)
        else: raise ValueError('Malformed evidence accepted: '+name)
    bad = {'code':1,'stage':5,'exceptionStage':5,'exceptionType':'java.lang.Error',
        'inputVerified':False,'localFramePushed':False,'localFramePopped':False,'exceptionCleared':True,
        'callAttempted':False,'callReturned':False,'result':254,'jarBytes':0,'jarSha256':'0'*64,
        'hardwareSource':False,'nativeOpenCode':1,'nativeCloseCode':1,'movementMask':14,'mousePressMask':1,
        'keyboardErrors':1,'mouseErrors':1,'characterErrors':1,'staleSamples':1,'keyboardReadCode':1,
        'mouseReadCode':1,'characterCode':1,'padErrors':1,'physicalJavaInputVerified':False,
        'javaGamepadRecognized':False,'controllerEventsVerified':True,'videoOutPresented':True,
        'completeLwjglRuntime':True,'nativePlay':True}
    for key,value in bad.items():
        broken=deepcopy(cap);broken['probes']['javaPhysicalInput'][key]=value;refuse(key,broken)
    for key in ('nativeKeyEvents','nativeCharacterEvents','nativeMouseEvents','nativeScrollEvents','padConnections'):
        for value in (0,-1,True,'1'):
            broken=deepcopy(cap);broken['probes']['javaPhysicalInput'][key]=value;refuse(key+'_'+repr(value),broken)
    for key,value in {'code':False,'stage':True,'result':True,'hardwareSource':1,'inputVerified':1,'mousePressMask':True}.items():
        broken=deepcopy(cap);broken['probes']['javaPhysicalInput'][key]=value;refuse('type_'+key,broken)
    for probe,key,value in [('jvmZeroBootstrap','destroyCode',1),('javaOpenGL','result',510),('javaGlfw','result',510),('javaLwjglCore','result',254)]:
        broken=deepcopy(cap);broken['probes'][probe][key]=value;refuse('regression_'+probe,broken)
    for marker in ('Java input native devices closed','Java input actual Java callback calls returned','Zero DestroyJavaVM returned','shell-exit-request'):
        full='stage='+marker+'\n';refuse('missing_'+marker,cap,log.replace(full,''))
        refuse('duplicate_'+marker,cap,log+full)
        if marker!='shell-exit-request':refuse('reordered_'+marker,cap,log.replace(full,'')+full)
    refuse('emulator_bypass',cap,log+'Java physical input requires hardware\n')
    broken=deepcopy(cap);broken['nativePlay']=True;refuse('premature_play',broken)
    broken=deepcopy(cap);del broken['probes']['javaPhysicalInput'];refuse('missing_probe',broken)
    broken=deepcopy(cap);broken['appVersion']='1.37';refuse('old_version',broken)
    report={'schema':1,'status':'passed_hardware_java_input_receipt_rejections',
        'actualPositiveRunId':receipt['runId'],'newConsoleExecution':False,'nativePlay':False,
        'rejectionCount':len(rejected),'rejections':rejected,
        'inputs':[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),previous,
            *files.values(),ROOT/'artifacts/diagnostic-1.38-candidate.json',candidate['runnerBuild']['path'],candidate['buildEvidence']['path'])]}
    target=ROOT/'artifacts/glfw-hardware-receipt-reference-1.38.json'
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))

if __name__=='__main__':main()
