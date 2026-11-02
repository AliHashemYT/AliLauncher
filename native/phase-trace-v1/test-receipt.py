"""Validate only TLS component grammar and ordered checkpoints; no full fake console pass."""
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=ROOT/'artifacts/tls-receipt-reference-v154.json';assert not target.exists()
    path=ROOT/'native/gpu/window-delivery-v154/record.py';spec=importlib.util.spec_from_file_location('tls153_component_receiver',path);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    rp=ROOT/'artifacts/tls-jni-session-reference-v1.json';ref=json.loads(rp.read_text());case=next(c for c in ref['cases'] if c['name']=='controlled-success');v=case['result']['javaTls'];events=[dict(javaStage='Java EC local frame end')]+[dict(javaStage=n) for n in case['stages']]+[dict(javaStage='Zero DestroyJavaVM begin')]
    r.validate_tls_success({'javaTls':v},events);checks=1
    def reject(value,ops=events):
        nonlocal checks
        try:r.validate_tls_success({'javaTls':value},ops)
        except (ValueError,KeyError,IndexError,TypeError):checks+=1
        else:raise AssertionError('Malformed TLS component accepted')
    for bad in (None,[],False,0,''):reject(bad)
    for key in v:
        bad=copy.deepcopy(v);bad.pop(key);reject(bad)
    for key in ('code','result','checks','checkpoints'):
        for bad in (None,False,True,'0',2**70,-1):reject(dict(v,**{key:bad}))
    for key in ('invoked','returned','localFramePushed','localFramePopped','checkpointRegistered','checkpointUnregistered'):
        for bad in (None,False,1,'true',[]):reject(dict(v,**{key:bad}))
    for bad in (None,True,0,'false'):reject(dict(v,checkpointError=bad))
    for bad in (None,'secret marker','java.lang.UnsatisfiedLinkError',128*'x',False):reject(dict(v,exceptionType=bad))
    for key,bad in [('code',5),('result',0),('checks',52),('checks',54),('checkpoints',0),('checkpoints',14),('checkpoints',16)]:reject(dict(v,**{key:bad}))
    for bit in range(7):reject(dict(v,result=127^(1<<bit)))
    reject(dict(v,extra=0))
    for i in range(len(events)):
        reject(v,events[:i]+events[i+1:]);reject(v,events[:i]+[events[i]]+events[i:])
    reject(v,list(reversed(events)))
    for stage in ('Java TLS checkpoint 0','Java TLS checkpoint 16','Java TLS checkpoint invalid','Java TLS checkpoint 01'):
        reject(v,events[:-1]+[dict(javaStage=stage)]+events[-1:])
    for row in ref['cases']:
        if row['name']!='controlled-success':reject(row['result']['javaTls'])
    value=dict(schema=1,status='passed_tls_component_fields_and_checkpoint_failures',checks=checks,validator=binding(path),sourceReference=binding(rp),checkpointOrderVerified=True,missingOrRepeatedCheckpointRejected=True,allScenarioBitsRequired=True,frameAndCallbackCleanupRequired=True,completeHardwareReceiptConstructed=False,consoleTested=False,inputs=[binding(__file__),binding(path),binding(rp)],scope='Uses only the production-JNI controlled component and stage list. No full positive hardware receipt is constructed or accepted.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],checks=checks)))
if __name__=='__main__':main()
