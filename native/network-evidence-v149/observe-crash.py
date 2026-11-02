"""Bind the actual two incomplete1.49 traces without promoting capabilities."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True);a=parser.parse_args()
    target=ROOT/'artifacts/network-prerequisites-1.49-crash-observation.json';assert not target.exists()
    capture=json.loads(a.capture.read_text());dp=ROOT/'artifacts/gpu-window-delivery-1.49.json';d=json.loads(dp.read_text());assert capture['delivery']==binding(dp)
    reader=ROOT/'native/gpu/window-delivery-v149/record.py';spec=importlib.util.spec_from_file_location('actual149_reader',reader);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    rows=[]
    for row in capture['files']:
        p=Path(row['path']);assert binding(p)==row
        if not p.name.endswith('-trace.jsonl'):continue
        run=p.name.split('-')[1];ops=r.trace(p.read_bytes(),r.expected_identity(d,run))
        marker='Native random result code 0 bytes 64 reads 1 close 0 guards 1'
        assert ops[-1]=={'javaStage':'Native SceNet initialization begin'}
        assert sum(x.get('javaStage')==marker for x in ops)==1
        assert not any(x.get('javaStage','').startswith('Native SceNet initialization code') or x.get('javaStage') in ('Java DNS invoke','Java NATIVEPRNG invoke','Zero DestroyJavaVM begin') for x in ops)
        rows.append(dict(runId=run,trace=row,lastTraceRecord=ops[-1],nativeRandomMarker=marker,netInitReturned=False,dnsInvoked=False,javaNativePrngInvoked=False,vmDestructionObserved=False))
    assert rows and not capture['runs']
    value=dict(schema=1,status='actual_scenet_init_crash_observations_preserved',appVersion='1.49',buildId=d['buildId'],packageSha256=d['package']['sha256'],userReportedCrash=True,capture=binding(a.capture),delivery=binding(dp),runs=rows,fullCombinedSuccess=False,nativePlay=False,secureEntropyVerified=False,tlsVerifiedOnPs4=False,rootCauseEstablished=False,priorAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.47-success.json'),inputs=[binding(__file__),binding(reader)],scope='Both durable actual traces stop inside imported Net initialization. The native random scalar marker returned success; there is no complete session, Java NativePRNG result or entropy-strength certification. Explicit network module loading is absent in the1.49 component and is the next repair hypothesis.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),runs=[v['runId'] for v in rows])))
if __name__=='__main__':main()
