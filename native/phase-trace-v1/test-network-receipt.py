"""Check only the new component grammar; never create a full hardware success."""
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=ROOT/'artifacts/network-prerequisites-receipt-reference-v154.json';assert not target.exists()
    p=ROOT/'native/gpu/window-delivery-v154/record.py';spec=importlib.util.spec_from_file_location('network148_receipt',p);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    refp=ROOT/'artifacts/network-prerequisites-reference-v4.json';ref=json.loads(refp.read_text());v=ref['cases'][1]['result']['networkPrerequisites'];assert ref['cases'][1]['name']=='controlled-io-1'
    names=['Java MINECRAFT ENTRY local frame end','Java NETWORK prerequisites begin','Native OS random device begin','Native OS random device returned','Java DNS invoke','Application getaddrinfo begin','Application getaddrinfo returned code 0 errno 0','Java DNS returned','Java NATIVEPRNG invoke','Java NATIVEPRNG returned','Application DNS summary code 0 active 1 override 1 real 0 gai 1 returned 1 success 1','Java NETWORK prerequisites end','Zero DestroyJavaVM begin'];events=[dict(javaStage=n) for n in names]
    names=['Java MINECRAFT ENTRY local frame end','Java NETWORK prerequisites begin','Native OS random device begin','Native OS random device returned','Native random result code 0 bytes 64 reads 1 close 0 guards 1','Application DNS configuration begin','Application DNS configuration code 0','Native SceNet module load begin','Native SceNet module load code 0','Native SceNet initialization begin','Native SceNet initialization code 0','Native SceNet pool creation begin','Native SceNet pool id 77','Java DNS invoke','Application getaddrinfo begin','Application getaddrinfo returned code 0 errno 0','Java DNS returned','Native SceNet pool release begin','Native SceNet pool release returned','Java NATIVEPRNG invoke','Java NATIVEPRNG returned','Application DNS summary code 0 active 1 override 1 real 0 gai 1 returned 1 success 1','Java NETWORK prerequisites end','Zero DestroyJavaVM begin'];events=[dict(javaStage=name) for name in names]
    r.validate_network_success({'networkPrerequisites':v},events);checks=1
    def reject(value,ops=events):
        nonlocal checks
        try:r.validate_network_success({'networkPrerequisites':value},ops)
        except (ValueError,KeyError,TypeError,IndexError):checks+=1
        else:raise AssertionError('Malformed component accepted')
    for bad in [None,[],False,0,'']:reject(bad)
    for key in v:bad=copy.deepcopy(v);bad.pop(key);reject(bad)
    for key in ('code','localFramePushed','localFramePopped'):
        for value in [None,False,1,'true',2**70]:
            if value==v[key] and type(value) is type(v[key]):continue
            bad=copy.deepcopy(v);bad[key]=value;reject(bad)
    for group in ('dns','nativePrng'):
        for key in v[group]:
            bad=copy.deepcopy(v);bad[group].pop(key);reject(bad)
            for value in [None,False,'0',2**70,'secret marker']:
                bad=copy.deepcopy(v);bad[group][key]=value;reject(bad)
        for key in ('invoked','returned'):
            bad=copy.deepcopy(v);bad[group][key]=False;reject(bad)
        bad=copy.deepcopy(v);bad[group]['exceptionType']='java.lang.UnsupportedOperationException';reject(bad)
        bad=copy.deepcopy(v);bad[group]['code']=5;reject(bad)
        bad=copy.deepcopy(v);bad[group]['result']-=1;reject(bad)
    for key in v['randomDevice']:
        bad=copy.deepcopy(v);bad['randomDevice'].pop(key);reject(bad)
        for value in [None,False,'0',2**70]:bad=copy.deepcopy(v);bad['randomDevice'][key]=value;reject(bad)
    for key in ('opened','closed','guards','changed'):
        bad=copy.deepcopy(v);bad['randomDevice'][key]=False;reject(bad)
    for key,value in [('code',5),('closeCode',-1),('bytes',63),('bytes',65),('reads',0),('reads',9)]:
        bad=copy.deepcopy(v);bad['randomDevice'][key]=value;reject(bad)
    for i in range(len(events)):
        reject(v,events[:i]+events[i+1:]);reject(v,events[:i]+[events[i]]+events[i:])
    reject(v,list(reversed(events)))
    for case in ref['cases']:
        if case['name'] not in ('controlled-io-1','native-setup-12','native-setup-14'):reject(case['result']['networkPrerequisites'])
    for key in v['nativeNet']:
        bad=copy.deepcopy(v);bad['nativeNet'].pop(key);reject(bad)
        for value in (None,'0',2**70):
            bad=copy.deepcopy(v);bad['nativeNet'][key]=value;reject(bad)
    for key in ('code','initCode','poolId','moduleCode'):
        bad=copy.deepcopy(v);bad['nativeNet'][key]=True;reject(bad)
    for key in ('initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued','moduleLoadInvoked','moduleLoadReturned'):
        for value in (False,1):
            bad=copy.deepcopy(v);bad['nativeNet'][key]=value;reject(bad)
    for key,value in [('code',5),('initCode',5),('poolId',-1),('moduleCode',1),('moduleCode',-9876)]:
        bad=copy.deepcopy(v);bad['nativeNet'][key]=value;reject(bad)
    reject(v,events+[dict(javaStage='Java DNS skipped after native network setup failure')])
    for key in v['applicationDns']:
        bad=copy.deepcopy(v);bad['applicationDns'].pop(key);reject(bad)
        for value in (None,[],2**70):
            bad=copy.deepcopy(v);bad['applicationDns'][key]=value;reject(bad)
    for key in ('code','overrideActive','wrapperCalls','overrideCalls','realCalls','gaiCalls','gaiReturned','gaiSuccesses','lastGaiCode','lastGaiErrno'):
        bad=copy.deepcopy(v);bad['applicationDns'][key]=True;reject(bad)
    for key,value in [('code',5),('configured',False),('configured',1),('overrideActive',0),('overrideActive',2),('wrapperCalls',0),('wrapperCalls',2),('overrideCalls',0),('realCalls',1),('gaiCalls',0),('gaiCalls',2),('gaiReturned',0),('gaiSuccesses',0),('gaiSuccesses',2),('lastGaiCode',-2),('lastGaiErrno',5),('primary','127.0.0.1'),('primary','8.8.8.8'),('secondary','0.0.0.0')]:
        bad=copy.deepcopy(v);bad['applicationDns'][key]=value;reject(bad)
    result=dict(schema=1,status='passed_network_prerequisite_component_receipt_failures',checks=checks,validator=binding(p),hostReference=binding(refp),controlledComponentOnly=True,completeHardwareReceiptConstructed=False,consoleTested=False,realFtpUsed=False,secureEntropyStrengthClaimed=False,inputs=[binding(__file__),binding(p),binding(refp)])
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=checks,report=str(target))))
if __name__=='__main__':main()
