"""Reject malformed EC component claims without manufacturing complete console evidence."""
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=ROOT/'artifacts/ec-receipt-reference-v154.json';assert not target.exists()
    path=ROOT/'native/gpu/window-delivery-v154/record.py';spec=importlib.util.spec_from_file_location('ec152_receiver',path);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    refp=ROOT/'artifacts/ec-java-session-reference-v1.json';ref=json.loads(refp.read_text());v=next(c['result']['javaEc'] for c in ref['cases'] if c['name']=='controlled-success')
    names=['Java NETWORK prerequisites end','Java EC local frame begin','Java EC invoke','Java EC returned','Java EC local frame end','Zero DestroyJavaVM begin'];events=[dict(javaStage=n) for n in names];checks=1
    r.validate_ec_success({'javaEc':v},events)
    def reject(value,ops=events):
        nonlocal checks
        try:r.validate_ec_success({'javaEc':value},ops)
        except (ValueError,KeyError,TypeError,IndexError):checks+=1
        else:raise AssertionError('Malformed EC component accepted')
    for bad in (None,[],False,0,''):reject(bad)
    for key in v:
        bad=copy.deepcopy(v);bad.pop(key);reject(bad)
    for key in ('code','result'):
        for bad in (None,False,'0',2**70,-1):reject(dict(v,**{key:bad}))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for bad in (None,False,1,'true'):reject(dict(v,**{key:bad}))
    for bad in (None,'secret marker','java.lang.UnsatisfiedLinkError',128*'x'):reject(dict(v,exceptionType=bad))
    reject(dict(v,extra=0));reject(dict(v,code=5));reject(dict(v,result=25));reject(dict(v,result=27))
    for i in range(len(events)):
        reject(v,events[:i]+events[i+1:]);reject(v,events[:i]+[events[i]]+events[i:])
    reject(v,list(reversed(events)))
    for case in ref['cases']:
        if case['name']!='controlled-success':reject(case['result']['javaEc'])
    result=dict(schema=1,status='passed_ec_component_receipt_failures',checks=checks,validator=binding(path),sourceReference=binding(refp),completeHardwareReceiptConstructed=False,consoleTested=False,inputs=[binding(__file__),binding(path),binding(refp)],scope='Only controlled production-JNI component data is accepted or rejected for fields/types/counts/exception and stage order. No full positive hardware receipt constructed or accepted.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=checks)))
if __name__=='__main__':main()
