"""Derive only the observed1.46 VM startup and unjoined deadline failure."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt',required=True,type=Path);a=parser.parse_args();target=ROOT/'artifacts/gpu-window-console-1.46-rejected.json';assert not target.exists()
    d=json.loads(a.receipt.read_text());assert d['appVersion']=='1.46' and d['runId']=='2159565' and d['status']=='java_gpu_window_result_incomplete_or_rejected' and d['cleanExitUserConfirmed'] and not d['userReportedCrash']
    p=ROOT/'artifacts/gpu-window-delivery-1.46.json';delivery=json.loads(p.read_text());assert d['delivery']==binding(p) and d['packageSha256']==delivery['package']['sha256'] and d['buildId']==delivery['buildId']
    reader=ROOT/'native/gpu/window-delivery-v146/record.py';spec=importlib.util.spec_from_file_location('actual146_timeout',reader);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    files={}
    for row in d['files']:assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
    prefix='v146-'+d['runId'];expected=r.expected_identity(delivery,d['runId']);ops=r.trace(files[prefix+'-trace.jsonl'],expected);s=r.strict_json(files[prefix+'-summary.json']);r.identity(s,expected)
    assert files[prefix+'-fault.json']==b'' and s['workerCreated'] is True and s['workerJoined'] is False and s['code']==60 and s['javaIntegrated'] is False
    assert [x['javaStage'] for x in ops if x.get('javaStage','').startswith('Zero runtime gate ')]==['Zero runtime gate '+str(n) for n in range(1,11)]
    assert sum(x.get('javaStage')=='Java MINECRAFT ENTRY invoke' for x in ops)==1 and not any(x.get('javaStage')=='Java MINECRAFT ENTRY returned' for x in ops)
    assert ops[-2:]==[dict(operation='worker-not-joined',stage=0,code=60),dict(operation='shell-exit-request',stage=0,code=60)] and ops[-1]==d['lastTraceRecord']
    value=dict(schema=1,status='vm_started_entry_invoked_worker_deadline',appVersion='1.46',runId=d['runId'],buildId=d['buildId'],packageSha256=d['packageSha256'],consoleReceipt=binding(a.receipt),delivery=binding(p),rawRecords=d['files'],rawSummary=s,workerCode=60,workerJoined=False,observedRuntimeStages=list(range(1,11)),entryInvocationObserved=True,entryReturnObserved=False,vmDestroyObserved=any(x.get('javaStage')=='Zero DestroyJavaVM returned' for x in ops),cleanExitUserConfirmed=True,crashed=False,nativePlay=False,fullCombinedSuccess=False,previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.44-success.json'),inputs=[binding(__file__),binding(reader)],scope='Actual1.46 passed startup gates and reached the entry invocation, then the120s watchdog ended the app before worker join/VM destruction. No final Java result or entry/game success. Interpreted full client hashing is a suspected cost;1.47 retains full native hashing and adds checkpoints to locate any remaining delay.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
