"""Derive an explicitly partial capability report from the rejected real run."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-window-console-1.34-partial.json';assert not target.exists()
    path=Path('D:/PS4-Java-Builds/gpu-window-console-1.34/run-20261018T162102445549Z/console-receipt.json')
    receipt=json.loads(path.read_text());delivery=json.loads((ROOT/'artifacts/gpu-window-delivery-1.34.json').read_text())
    assert receipt['status']=='java_gpu_window_result_incomplete_or_rejected' and receipt['reason']=='Minecraft libraries did not complete'
    assert receipt['packageSha256']==delivery['package']['sha256'] and receipt['buildId']==delivery['buildId']
    for row in receipt['files']:assert binding(row['path'])==row
    summary=json.loads(Path(next(row['path'] for row in receipt['files'] if row['path'].endswith('-summary.json'))).read_text())
    assert summary==receipt['summary'] and summary['code']==92 and summary['workerJoined']
    assert summary['minecraftLibraries']['result']==127 and summary['minecraftLibraries']['checks']==37
    assert summary['minecraftLibraries']['failureTypes']==['']*7+['java.lang.NoClassDefFoundError']
    assert summary['javaGpu']['destroyReturned'] and summary['javaGpu']['destroyCode']==0
    assert not summary['nioFilesystem']['invoked'] and summary['nioFilesystem']['mask']==0
    report=dict(schema=1,status='partial_native_gpu_and_management_pass_logging_regression_nio_not_invoked',
        appVersion='1.34',runId=receipt['runId'],buildId=receipt['buildId'],packageSha256=receipt['packageSha256'],
        rejectedReceipt=binding(path),source=binding(__file__),files=receipt['files'],
        acceptedCombinedBaseline=binding(ROOT/'artifacts/gpu-window-console-1.33-success.json'),
        managementChecks=19,libraryMask=127,libraryChecks=37,loggingFailureType='java.lang.NoClassDefFoundError',
        rootLoggingFailureKnown=False,nativeGpuVerified=True,javaOffscreenGlResult=511,
        nioFilesystemInvoked=False,filesystemCryptoVerified=False,javaWindowStbAudioSkipped=True,
        vmDestroyCode=0,workerJoined=True,userReportedReturnHome=True,consoleTested=True,fullCombinedPass=False,nativePlay=False)
    target.write_text(json.dumps(report,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
