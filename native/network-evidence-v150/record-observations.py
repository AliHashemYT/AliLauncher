"""Accept only operational subresults from the actual DNS-failed150 session."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
    target=ROOT/'artifacts/network-prerequisites-1.50-operational.json';assert not target.exists()
    partialp=ROOT/'artifacts/gpu-window-console-1.50-partial.json';partial=json.loads(partialp.read_text())
    assert partial['status']=='network_prerequisite_run_incomplete_or_rejected' and partial['cleanExitUserConfirmed'] and not partial['userReportedCrash'] and not partial['fullCombinedSuccess']
    dp=ROOT/'artifacts/gpu-window-delivery-1.50.json';delivery=json.loads(dp.read_text());assert partial['delivery']==binding(dp) and partial['buildId']==delivery['buildId']
    reader=ROOT/'native/gpu/window-delivery-v150/record.py';spec=importlib.util.spec_from_file_location('actual150_operational',reader);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    files={}
    for row in partial['rawRecords']:
        assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
    prefix='v150-'+partial['runId'];expected=r.expected_identity(delivery,partial['runId']);s=r.strict_json(files[prefix+'-summary.json']);r.identity(s,expected);ops=r.trace(files[prefix+'-trace.jsonl'],expected)
    component=r.network_summary(s['networkPrerequisites']);p=component['nativePrng'];net=component['nativeNet'];device=component['randomDevice']
    assert component['dns']['exceptionType']=='java.net.UnknownHostException' and component['dns']['returned'] and component['dns']['code']!=0
    assert p==dict(code=0,result=12,invoked=True,returned=True,exceptionType='')
    assert net['code']==net['moduleCode']==net['initCode']==0 and net['poolId']>=0 and all(net[k] for k in ('moduleLoadInvoked','moduleLoadReturned','initInvoked','initReturned','poolCreateInvoked','poolCreateReturned','poolReleaseIssued'))
    assert device['code']==device['closeCode']==0 and device['bytes']==64 and 1<=device['reads']<=8 and all(device[k] for k in ('opened','closed','guards','changed'))
    ordered=['Native SceNet module load begin','Native SceNet module load code 0','Native SceNet initialization begin','Native SceNet initialization code 0','Native SceNet pool creation begin','Native SceNet pool id '+str(net['poolId']),'Java DNS invoke','Java DNS returned','Native SceNet pool release begin','Native SceNet pool release returned','Java NATIVEPRNG invoke','Java NATIVEPRNG returned','Java NETWORK prerequisites end','Zero DestroyJavaVM begin','Zero DestroyJavaVM returned']
    positions=[]
    for name in ordered:
        found=[i for i,event in enumerate(ops) if event.get('javaStage')==name];assert len(found)==1,name;positions.append(found[0])
    assert positions==sorted(positions) and s['workerJoined'] and s['javaGpu']['destroyReturned'] and s['javaGpu']['destroyCode']==0
    assert ops[-1]==dict(operation='shell-exit-request',stage=6,code=92) and not files[prefix+'-fault.json']
    value=dict(schema=1,status='passed_native_random_and_setup_components_in_dns_failed_session',appVersion='1.50',runId=partial['runId'],buildId=delivery['buildId'],packageSha256=delivery['package']['sha256'],partialReceipt=binding(partialp),consoleReceipt=partial['consoleReceipt'],delivery=binding(dp),nativeRandomOperational=True,javaNativePrngOperational=True,javaNativePrngChecks=12,explicitAlgorithm='NativePRNGNonBlocking',explicitProvider='SUN',nativeModuleInitializationAndPoolCallsReturned=True,poolDestroySdkReturnType='void',poolDestroyStatusEstablished=False,vmDestroyed=True,cleanExitUserConfirmed=True,dnsVerified=False,fullCombinedSuccess=False,secureEntropyVerified=False,tlsVerifiedOnPs4=False,nativePlay=False,inputs=[binding(__file__),binding(reader)],scope='Exact actual run has successful module/init/pool, native64-byte nonblocking read and12 explicit SUN NativePRNG checks with VM destruction and human-confirmed exit. DNS throws UnknownHostException. These subresults neither promote the failed combined session nor certify randomness security, TLS, game startup or performance.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),nativePrngChecks=12)))
if __name__=='__main__':main()
