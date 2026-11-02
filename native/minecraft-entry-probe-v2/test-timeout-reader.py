"""The new receiver must retain an actual unjoined result and reject success."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=ROOT/'artifacts/entry-timeout-reader-reference-v147.json';assert not target.exists()
    p=ROOT/'native/gpu/window-delivery-v147/record.py';spec=importlib.util.spec_from_file_location('new_timeout_reader',p);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    raw=Path('D:/PS4-Java-Builds/gpu-window-console-1.46-preflight/run-20261019T212405990412Z/v146-2159565-summary.json');actual=json.loads(raw.read_text());expected={k:actual[k] for k in r.IDENTITY_KEYS};s=r.summary(raw.read_bytes(),expected);assert s==actual and s['code']==60 and s['workerJoined'] is False
    count=1
    def rejected(f):
        nonlocal count
        try:f()
        except (ValueError,KeyError,TypeError):count+=1
        else:raise AssertionError('Timeout or malformed record accepted')
    rejected(lambda:r.validate_success(s,[]))
    for key,value in [('workerJoined',True),('workerJoined',1),('workerJoined',None),('javaIntegrated',True),('videoOutPresented',True),('javaGpu',{}),('javaWindow',{}),('audioPcm',{})]:
        rejected(lambda key=key,value=value:r.summary(json.dumps({**actual,key:value}).encode(),expected))
    result=dict(schema=1,status='actual_unjoined_record_preserved_and_success_rejected',checks=count,reader=binding(p),actualNegative=binding(raw),rawIdentityUnchanged=True,hardwarePositiveConstructed=False,realFtpUsed=False,console147Tested=False,inputs=[binding(__file__),binding(p),binding(raw)])
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=count,report=str(target))))
if __name__=='__main__':main()
