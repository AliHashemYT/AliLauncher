"""Preserve the actual1.42 failure without turning normal exit into success."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-window-console-1.42-rejected.json';assert not target.exists()
    path=Path('D:/PS4-Java-Builds/gpu-window-console-1.42/run-20261019T162658180202Z/console-receipt.json');receipt=json.loads(path.read_text())
    delivery_path=ROOT/'artifacts/gpu-window-delivery-1.42.json';delivery=json.loads(delivery_path.read_text())
    assert receipt['status']=='java_gpu_window_result_incomplete_or_rejected' and receipt['appVersion']=='1.42' and receipt['runId']=='2063488' and receipt['cleanExitUserConfirmed'] and not receipt['userReportedCrash']
    assert receipt['delivery']==binding(delivery_path) and receipt['buildId']==delivery['buildId'] and receipt['packageSha256']==delivery['package']['sha256']
    for row in receipt['files']:assert binding(row['path'])==row
    diagnostic=receipt['classLoadDiagnostic'];assert diagnostic in receipt['files']
    text=Path(diagnostic['path']).read_text();method='void sun.nio.fs.UnixNativeDispatcher.mkdir0(long, int)'
    assert method in text and 'ZipfsRuntimeProbe' in text
    summary=receipt['summary'];zipfs=summary['javaZipfs']
    assert zipfs['code']==92 and zipfs['result']==0 and zipfs['exceptionType']=='java.lang.UnsatisfiedLinkError'
    assert summary['workerJoined'] and receipt['lastTraceRecord']==dict(operation='shell-exit-request',stage=6,code=92)
    value=dict(schema=1,status='rejected_zipfs_missing_native_with_user_confirmed_clean_exit',appVersion='1.42',buildId=receipt['buildId'],runId=receipt['runId'],packageSha256=receipt['packageSha256'],
        consoleReceipt=binding(path),delivery=binding(delivery_path),source=binding(__file__),rawRecords=receipt['files'],javaZipfs=zipfs,missingNative=method,
        cleanExitUserConfirmed=True,userReportedCrash=False,combinedWorkloadPassed=False,zipfsHardwareVerified=False,nativePlay=False,
        acceptedBaseline=binding(ROOT/'artifacts/gpu-window-console-1.41-success.json'),scope='Actual package/run-bound negative evidence. Normal process/VM exit does not establish ZIP compatibility; all full-workload success flags remain false.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
