"""Synthetic GLFW receipt rejection tests; no new console execution or receipt."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('record', Path(__file__).with_name('record-console-1.35.py'))
r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)

def main():
    previous = ROOT/'artifacts/console-launch-1.34-success.json'
    receipt = r.read(previous)
    files = {Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap = r.read(files['capabilities.json'])
    cap['appVersion'] = '1.35'
    log = files['diagnostic.log'].read_text().replace('main-entry diagnostic 1.34', 'main-entry diagnostic 1.35')
    log = log.replace('stage=Zero DestroyJavaVM begin\n',
        'stage=GLFW system class loader begin\n' +
        'stage=GLFW actual Java callback calls begin\n' +
        'stage=GLFW actual Java callback calls returned\n' +
        'stage=Zero DestroyJavaVM begin\n')
    candidate = r.read(ROOT/'artifacts/diagnostic-1.35-candidate.json')
    glfw = r.read(candidate['runnerBuild']['path'])
    gl = r.read(glfw['baselineRunnerBuild']['path'])
    core = r.read(gl['coreRunnerBuild']['path'])
    jar = r.read(core['baselineRunnerBuild']['path'])
    nio = r.read(jar['baselineRunnerBuild']['path'])
    build = r.read(candidate['buildEvidence']['path'])
    cap['probes']['javaGlfw'] = {
        'code':0,'stage':6,'exceptionStage':0,'exceptionType':'','inputVerified':True,
        'localFramePushed':True,'localFramePopped':True,'exceptionCleared':False,
        'callAttempted':True,'callReturned':True,'result':511,
        'jarBytes':glfw['fixtureJar']['bytes'],'jarSha256':glfw['fixtureJar']['sha256'],
        'javaGlfwVerified':True,'controllerEventsVerified':False,'videoOutPresented':False,'completeLwjglRuntime':False}
    args = (glfw,gl,core,jar,nio,build)
    if r.validate(cap,log,*args) != cap['runId']: raise ValueError('Synthetic complete proof rejected')
    rejected = []
    def refuse(name, broken, trace=log):
        try: r.validate(broken,trace,*args)
        except (ValueError,KeyError,TypeError): rejected.append(name)
        else: raise ValueError('Malformed receipt accepted: '+name)
    for key, value in {
        'code':1,'stage':5,'exceptionStage':5,'exceptionType':'java.lang.Error','inputVerified':False,
        'localFramePushed':False,'localFramePopped':False,'exceptionCleared':True,'callAttempted':False,
        'callReturned':False,'result':510,'jarBytes':0,'jarSha256':'0'*64,'javaGlfwVerified':False,
        'controllerEventsVerified':True,'videoOutPresented':True,'completeLwjglRuntime':True}.items():
        broken=deepcopy(cap); broken['probes']['javaGlfw'][key]=value; refuse(key,broken)
    for key, value in {'code':False,'stage':True,'result':True,'inputVerified':1,'callReturned':1}.items():
        broken=deepcopy(cap); broken['probes']['javaGlfw'][key]=value; refuse('type_'+key,broken)
    for probe, key, value in [('jvmZeroBootstrap','destroyCode',1),('javaOpenGL','result',510),('javaLwjglCore','result',254)]:
        broken=deepcopy(cap); broken['probes'][probe][key]=value; refuse('regression_'+probe,broken)
    marker='stage=GLFW actual Java callback calls returned\n'
    refuse('missing_return',cap,log.replace(marker,''))
    refuse('duplicate_return',cap,log+marker)
    refuse('return_after_destroy',cap,log.replace(marker,'')+marker)
    broken=deepcopy(cap); broken['nativePlay']=True; refuse('premature_play',broken)
    broken=deepcopy(cap); del broken['probes']['javaGlfw']; refuse('missing_probe',broken)
    broken=deepcopy(cap); broken['appVersion']='1.34'; refuse('old_version',broken)
    report={'schema':1,'status':'passed_synthetic_glfw_receipt_rejections','syntheticPositive':True,
            'newConsoleExecution':False,'javaGlfwVerified':False,'nativePlay':False,
            'rejectionCount':len(rejected),'rejections':rejected,
            'inputs':[r.binding(path) for path in (Path(__file__),Path(r.__file__),Path(r.n.__file__),previous,
                *files.values(),ROOT/'artifacts/diagnostic-1.35-candidate.json',candidate['runnerBuild']['path'],candidate['buildEvidence']['path'])]}
    target=ROOT/'artifacts/glfw-receipt-reference-1.35.json'
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))

if __name__ == '__main__': main()
