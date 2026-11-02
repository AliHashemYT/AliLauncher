"""Negative receipt tests for the real Java GLFW extension; no fake hardware pass."""
import copy,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
s=importlib.util.spec_from_file_location('receiver118',HERE/'record.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
checks=0
def reject(call,reason=None):
    global checks
    try:call()
    except (ValueError,TypeError,KeyError,IndexError) as e:
        if reason:assert str(e).startswith(reason),str(e)
        checks+=1;return
    raise AssertionError('Invalid evidence accepted')
def main():
    global checks
    prior=ROOT/'artifacts/gpu-window-schema-reference-1.17.json';old=json.loads(prior.read_text());assert old['checks']==332
    for row in [old['validator'],*old['inputs']]:assert r.binding(row['path'])==row
    w={**{k:True for k in r.JW_BOOLS},**{k:0 for k in r.JW_INTS},'phase':6,'result':511,'frames':4,'submitted':5,'acknowledged':5,'opened':1,'closed':1,'handle':-1,'pixels':[[c for p in f for c in p] for f in r.WINDOW_PATTERNS]}
    # This narrow type/value fixture cannot be accepted as a hardware receipt.
    for k in r.JW_BOOLS:
        reject(lambda k=k:r.java_window_summary({'workerJoined':True,'javaWindow':{**w,k:1}}),'Java window boolean')
        assert not r.java_window_verified({**w,k:False});checks+=1
    for k in r.JW_INTS:
        for v in [False,'0',None,2**31]:reject(lambda k=k,v=v:r.java_window_summary({'workerJoined':True,'javaWindow':{**w,k:v}}),'Java window integer')
    for k,v in [('code',1),('phase',5),('result',255),('frames',3),('submitted',4),('acknowledged',4),('closed',0),('opened',0),('handle',0),('errors',1),('lastPending',1)]:
        assert not r.java_window_verified({**w,k:v});checks+=1
    for pixels in [[],[[]],[[False]*16]*4,[[256]*16]*4,[[0]*15]*4]:reject(lambda pixels=pixels:r.java_window_summary({'workerJoined':True,'javaWindow':{**w,'pixels':pixels}}),'Java window pixel')
    for value in [None,[],{},dict(w,extra=1)]:reject(lambda value=value:r.java_window_summary({'workerJoined':True,'javaWindow':value}),'Java window fields')
    reject(lambda:r.java_window_summary({'workerJoined':False,'javaWindow':w}),'Unjoined Java window')
    stale=copy.deepcopy(w);stale['pixels'][3]=stale['pixels'][0];assert not r.java_window_verified(stale);checks+=1
    op=lambda n,stage=0:dict(operation=n,stage=stage,code=0)
    operations=[op('window-probe-returned'),op('java-glfw-window-invoke'),op('java-glfw-window-phase',0),op('window-video-open'),op('window-video-submit'),op('window-video-acknowledged'),op('java-glfw-window-phase',1)]
    for phase in range(2,6):operations.extend([op('after-sceGnmFlushGarlic'),op('after-sceGnmSubmitCommandBuffers'),op('window-video-submit'),op('window-video-acknowledged'),op('java-glfw-window-phase',phase)])
    operations.extend([op('window-video-close'),op('java-glfw-window-phase',6),op('java-glfw-window-returned',6),{'javaStage':'Zero DestroyJavaVM begin'}])
    row={'workerJoined':True,'javaWindow':w}
    for phase in range(7):
        changed=[x for x in operations if not(x.get('operation')=='java-glfw-window-phase' and x.get('stage')==phase)]
        reject(lambda changed=changed:r.validate_java_window_success(row,changed),'Java GLFW phase sequence')
    for name in ['java-glfw-window-invoke','java-glfw-window-returned']:
        reject(lambda name=name:r.validate_java_window_success(row,[x for x in operations if x.get('operation')!=name]),'Java GLFW lifecycle')
    for frame in range(4):
        start=next(i for i,x in enumerate(operations) if x.get('operation')=='java-glfw-window-phase' and x.get('stage')==frame+1)
        end=next(i for i,x in enumerate(operations) if x.get('operation')=='java-glfw-window-phase' and x.get('stage')==frame+2)
        for name in ['after-sceGnmFlushGarlic','after-sceGnmSubmitCommandBuffers','window-video-submit','window-video-acknowledged']:
            changed=operations[:start]+[x for x in operations[start:end] if x.get('operation')!=name]+operations[end:]
            reject(lambda changed=changed:r.validate_java_window_success(row,changed))
    # Full receiver rejects the previous real run: Java window evidence is absent.
    raw=Path('D:/PS4-Java-Builds/gpu-window-console-1.17/run-20261015T184621477646Z/v117-2179223-summary.json')
    old_row=json.loads(raw.read_text());old_row.update(appVersion='1.18',probe=r.PROBE,faultRecordAppVersion='1.18')
    reject(lambda:r.summary(json.dumps(old_row).encode(),{k:old_row[k] for k in r.IDENTITY_KEYS}),'Java window fields')
    inputs=[r.binding(p) for p in [__file__,HERE/'record.py',prior,raw,ROOT/'native/gpu/egl-delivery-v109/record.py',ROOT/'native/gpu/v107/record.py',ROOT/'native/gpu/record-console.py']]
    inputs.extend(old['inputs']);inputs.append(old['validator'])
    report=dict(schema=1,status='passed_negative_only_java_gpu_window_receipt_schema',checks=checks,priorNativeSchemaChecks=332,validator=r.binding(HERE/'record.py'),inputs=inputs,consoleTested=False,hardwarePositiveAccepted=False,realFtpUsed=False,scope='Actual Java GLFW receipt extension rejects malformed types, stale pixels, missing native flips, missing per-frame GNM evidence, phase reorder and missing lifecycle. Prior332 checks remain bound to the unchanged native validator baseline. No full synthetic hardware success accepted.')
    target=ROOT/'artifacts/gpu-window-schema-reference-1.18.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],checks=checks,report=str(target))))
if __name__=='__main__':main()
