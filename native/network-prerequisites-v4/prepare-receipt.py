"""Retain prior component failure tests and add application-DNS observations."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
text=(ROOT/'native/network-prerequisites-v3/test-receipt.py').read_text().replace('v150','v151').replace('network-prerequisites-reference-v3','network-prerequisites-reference-v4')
text=once(text,"'Native random result code 0 bytes 64 reads 1 close 0 guards 1','Native SceNet module load begin'","'Native random result code 0 bytes 64 reads 1 close 0 guards 1','Application DNS configuration begin','Application DNS configuration code 0','Native SceNet module load begin'")
text=text.replace("'Java DNS invoke','Java DNS returned'","'Java DNS invoke','Application getaddrinfo begin','Application getaddrinfo returned code 0 errno 0','Java DNS returned'")
text=text.replace("'Java NETWORK prerequisites end'","'Application DNS summary code 0 active 1 override 1 real 0 gai 1 returned 1 success 1','Java NETWORK prerequisites end'")
extra='''    for key in v['applicationDns']:
        bad=copy.deepcopy(v);bad['applicationDns'].pop(key);reject(bad)
        for value in (None,[],2**70):
            bad=copy.deepcopy(v);bad['applicationDns'][key]=value;reject(bad)
    for key in ('code','overrideActive','wrapperCalls','overrideCalls','realCalls','gaiCalls','gaiReturned','gaiSuccesses','lastGaiCode','lastGaiErrno'):
        bad=copy.deepcopy(v);bad['applicationDns'][key]=True;reject(bad)
    for key,value in [('code',5),('configured',False),('configured',1),('overrideActive',0),('overrideActive',2),('wrapperCalls',0),('wrapperCalls',2),('overrideCalls',0),('realCalls',1),('gaiCalls',0),('gaiCalls',2),('gaiReturned',0),('gaiSuccesses',0),('gaiSuccesses',2),('lastGaiCode',-2),('lastGaiErrno',5),('primary','127.0.0.1'),('primary','8.8.8.8'),('secondary','0.0.0.0')]:
        bad=copy.deepcopy(v);bad['applicationDns'][key]=value;reject(bad)
'''
text=once(text,'    result=dict(schema=1,',extra+'    result=dict(schema=1,')
target=HERE/'test-receipt.py';assert not target.exists();target.write_text(text)
print('Prepared component grammar tests for application-only DNS.')
