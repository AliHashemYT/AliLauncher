"""Preserve the actual1.45 early VM refusal; normal exit is not Java success."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--receipt',required=True,type=Path);a=parser.parse_args();target=ROOT/'artifacts/gpu-window-console-1.45-rejected.json';assert not target.exists()
    d=json.loads(a.receipt.read_text());assert d['appVersion']=='1.45' and d['runId']=='1782971' and d['status']=='java_gpu_window_result_incomplete_or_rejected' and d['cleanExitUserConfirmed'] and not d['userReportedCrash']
    p=ROOT/'artifacts/gpu-window-delivery-1.45.json';delivery=json.loads(p.read_text());assert d['delivery']==binding(p) and d['packageSha256']==delivery['package']['sha256'] and d['buildId']==delivery['buildId']
    validator=ROOT/'native/gpu/window-delivery-v145/record.py';spec=importlib.util.spec_from_file_location('actual145_refusal_reader',validator);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    files={}
    for row in d['files']:assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
    prefix='v145-'+d['runId'];expected=r.expected_identity(delivery,d['runId']);s=r.summary(files[prefix+'-summary.json'],expected);ops=r.trace(files[prefix+'-trace.jsonl'],expected)
    assert s==d['summary'] and files[prefix+'-fault.json']==b'' and s['workerJoined'] and s['code']==-1
    assert s['javaGpu']['vmCreateReturned'] and s['javaGpu']['vmCreateCode']==-1 and not s['javaGpu']['vmPresent'] and not s['javaGpu']['javaExecuted'] and not s['javaGpu']['destroyAttempted']
    assert [x['javaStage'] for x in ops if x.get('javaStage','').startswith('Zero runtime gate ')]==['Zero runtime gate 1','Zero runtime gate 2']
    assert ops[-1]==d['lastTraceRecord']==dict(operation='shell-exit-request',stage=6,code=-1)
    assert s['window']['framesPresented']==4 and s['window']['code']==0 and s['javaMinecraftEntry']['invoked'] is False
    report=dict(schema=1,status='native_gpu_passed_but_vm_refused_heap_configuration',appVersion='1.45',runId=d['runId'],buildId=d['buildId'],packageSha256=d['packageSha256'],consoleReceipt=binding(a.receipt),delivery=binding(p),rawRecords=d['files'],summary=s,observedRuntimeStages=[1,2],vmCreateCode=-1,nativePatternFrames=4,javaExecuted=False,minecraftEntryInvoked=False,cleanExitUserConfirmed=True,crashed=False,nativePlay=False,previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.44-success.json'),configurationDiagnosis=binding(ROOT/'artifacts/heap128-session-policy-reference-v1.json'),inputs=[binding(__file__),binding(validator)],scope='Actual1.45 package/run declined VM creation at runtime gate2 after native patterns and returned home with failure code. Exact old/new gate tests and bootstrap/VM source bindings identify a128MiB Xmx request against the32MiB VM policy. No Java result or game success is promoted.')
    target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str(target))))
if __name__=='__main__':main()
