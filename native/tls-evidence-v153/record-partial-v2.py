"""Preserve rejected1.53 prerequisite observations without promoting capabilities."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--receipt',type=Path,required=True);a=parser.parse_args();target=ROOT/'artifacts/gpu-window-console-1.53-partial.json';assert not target.exists()
    d=json.loads(a.receipt.read_text());assert d['status']=='java_gpu_window_result_incomplete_or_rejected' and d['appVersion']=='1.53'
    path=ROOT/'artifacts/gpu-window-delivery-1.53.json';delivery=json.loads(path.read_text());assert d['delivery']==binding(path) and d['buildId']==delivery['buildId'] and d['packageSha256']==delivery['package']['sha256']
    reader=ROOT/'native/gpu/window-delivery-v153/record.py';spec=importlib.util.spec_from_file_location('actual148_partial',reader);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r);files={}
    for row in d['files']:assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
    prefix='v153-'+d['runId'];expected=r.expected_identity(delivery,d['runId']);ops=r.trace(files[prefix+'-trace.jsonl'],expected);s=r.strict_json(files[prefix+'-summary.json']) if prefix+'-summary.json' in files else None
    if s:r.identity(s,expected)
    component=s.get('networkPrerequisites') if s else None;valid=False
    if component is not None:
        try:r.network_summary(component);valid=True
        except (ValueError,TypeError,KeyError):pass
    value=dict(schema=1,status='tls_candidate_run_incomplete_or_rejected',appVersion='1.53',runId=d['runId'],buildId=d['buildId'],packageSha256=d['packageSha256'],consoleReceipt=binding(a.receipt),delivery=binding(path),rawRecords=d['files'],rawSummary=s,networkComponentSchemaValid=valid,observedNetworkComponent=component,observedEcComponent=s.get('javaEc') if s else None,observedTlsComponent=s.get('javaTls') if s else None,lastTraceRecord=ops[-1] if ops else None,reason=d['reason'],cleanExitUserConfirmed=d['cleanExitUserConfirmed'],userReportedCrash=d['userReportedCrash'],fullCombinedSuccess=False,nativePlay=False,secureEntropyVerified=False,tlsVerifiedOnPs4=False,previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.52-success.json'),inputs=[binding(__file__),binding(reader)],scope='Preserved actual rejected package/run and optional prerequisite subresults; no failed/partial observation is promoted to full session, TLS/entropy security or game success.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
