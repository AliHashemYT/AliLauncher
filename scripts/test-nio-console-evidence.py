"""Reject malformed metadata hardware proof without touching retained receipts."""
import copy
import json
from pathlib import Path
from nio_console_evidence import validate_result

ROOT = Path(__file__).resolve().parents[1]
def main():
    saved = json.loads((ROOT/'artifacts/openjdk-zero-bootstrap-console-1.29.json').read_text())
    native = saved['nioNativeMetadataEvidence']['result']
    zero = saved['result']
    log = (Path(saved['sourceDirectory'])/'diagnostic.log').read_text()
    validate_result(native, zero, log); checks = 1
    mutations = [lambda x,k=k,v=v:x.update({k:v}) for k,v in (
        ('status','pending'), ('code',False), ('completedCases',True), ('completedCases',3),
        ('caseCodes',[0,0,0]), ('caseCodes',[0,0,0,False]), ('caseCodes',[0,0,0,78]),
        ('identityStableAndDistinct',False), ('jniExecuted',True),
        ('javaNioMetadataVerified',True), ('jarClasspathVerified',True))]
    mutations += [lambda x:x['second'].update(device=x['first']['device'],inode=x['first']['inode']),
                  lambda x:x['first'].pop('uid'), lambda x:x['first'].update(fake=0),
                  lambda x:x['first'].update(inode=-1), lambda x:x['first'].update(rdevice=1<<32),
                  lambda x:x['first'].update(uid=False), lambda x:x['first'].update(links=1<<16),
                  lambda x:x['first'].update(mode=0o40755), lambda x:x['first'].update(bytes=8),
                  lambda x:x['first'].update(mtimeNsec=1000000000),
                  lambda x:x['first'].update(ctimeSec=1<<63)]
    for mutate in mutations:
        altered=copy.deepcopy(native);mutate(altered)
        try:validate_result(altered,zero,log)
        except ValueError:checks+=1
        else:raise AssertionError('Accepted malformed native metadata evidence')
    for altered in (log.replace('native NIO case: 0','native NIO case: 78',1),
                    log.replace('stage=native NIO file identity checks - no Java NIO execution','stage=unobserved'),
                    log+'\nnative NIO case: 0\n'):
        try:validate_result(native,zero,altered)
        except ValueError:checks+=1
        else:raise AssertionError('Accepted missing/duplicate native evidence log')
    print(f'NIO hardware evidence gates passed: {checks}; no new hardware execution.')
if __name__=='__main__':main()
