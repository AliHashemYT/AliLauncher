"""Reject malformed/incomplete new subrecords; never invent a console receipt."""
from datetime import datetime,timezone
import copy,hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/nio-receipt-reference-v1.json';assert not target.exists()
    path=ROOT/'native/gpu/window-delivery-v134/record.py'
    spec=importlib.util.spec_from_file_location('nio134_receiver_negative',path);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    checks=0
    def reject(fn):
        nonlocal checks
        try:fn()
        except (ValueError,TypeError,KeyError):checks+=1
        else:raise AssertionError('Malformed NIO subrecord accepted')
    value=dict(code=0,mask=7,directoryChecks=7,streamChecks=20,cryptoChecks=8,invoked=True,returned=True,
               localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['','',''])
    events=[dict(operation='java-audio-returned'),*[dict(javaStage=s) for s in ('Java NIO filesystem local frame begin',
        'Java NIO filesystem invoke','Java NIO filesystem returned','Java NIO filesystem local frame end')],dict(javaStage='Zero DestroyJavaVM begin')]
    for key in value:
        wrong=dict(value);wrong.pop(key);reject(lambda wrong=wrong:r.nio_summary(wrong))
    for wrong in (None,[],0,True,''):reject(lambda wrong=wrong:r.nio_summary(wrong))
    for key in ('code','mask','directoryChecks','streamChecks','cryptoChecks'):
        for wrong in (None,True,'0',0.0,2**80):reject(lambda key=key,wrong=wrong:r.nio_summary({**value,key:wrong}))
        for wrong in (1,6,19):
            if wrong!=value[key]:reject(lambda key=key,wrong=wrong:r.validate_nio_success({'nioFilesystem':{**value,key:wrong}},events))
    for key in ('invoked','returned','localFramePushed','localFramePopped'):
        for wrong in (None,0,1,'true'):reject(lambda key=key,wrong=wrong:r.nio_summary({**value,key:wrong}))
        reject(lambda key=key:r.validate_nio_success({'nioFilesystem':{**value,key:False}},events))
    for wrong in (None,1,'a'*128,'with space','bad"name','nonascii\u00e9','bad\\name'):
        reject(lambda wrong=wrong:r.nio_summary({**value,'exceptionType':wrong}))
    for wrong in (None,{},['']*2,['']*4,['','',None],['','','secret marker'],['','','a'*128]):
        reject(lambda wrong=wrong:r.nio_summary({**value,'failureTypes':wrong}))
    reject(lambda:r.validate_nio_success({'nioFilesystem':{**value,'failureTypes':['java.io.IOException','','']}},events))
    reject(lambda:r.validate_nio_success({'nioFilesystem':{**value,'exceptionType':'java.lang.Error'}},events))
    for i in range(6):
        missing=events[:i]+events[i+1:];reject(lambda missing=missing:r.validate_nio_success({'nioFilesystem':value},missing))
        duplicate=events[:i]+[events[i]]+events[i:];reject(lambda duplicate=duplicate:r.validate_nio_success({'nioFilesystem':value},duplicate))
    for i in range(5):
        wrong=copy.deepcopy(events);wrong[i],wrong[i+1]=wrong[i+1],wrong[i]
        reject(lambda wrong=wrong:r.validate_nio_success({'nioFilesystem':value},wrong))
    report=dict(schema=1,status='passed_negative_only_nio_receipt_subrecord_reference',createdAtUtc=datetime.now(timezone.utc).isoformat(),
                validator=binding(path),testSource=binding(__file__),negativeChecks=checks,
                fullHardwareReceiptConstructed=False,fullHardwareReceiptAccepted=False,consoleTested=False)
    target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],negativeChecks=checks,report=str(target))))
if __name__=='__main__':main()
