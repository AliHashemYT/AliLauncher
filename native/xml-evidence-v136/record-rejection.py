"""Bind the full frozen-closure receiver rejection to the preserved partial capture."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-window-console-1.36-formal-rejection.json';assert not target.exists()
    path=Path('D:/PS4-Java-Builds/gpu-window-console-1.36/run-20261019T023123355529Z/console-receipt.json');r=json.loads(path.read_text())
    partial_path=ROOT/'artifacts/gpu-window-console-1.36-partial.json';p=json.loads(partial_path.read_text())
    assert r['status']=='java_gpu_window_result_incomplete_or_rejected' and r['reason']=='XML did not complete'
    assert r['runId']=='1770786' and r['appVersion']=='1.36' and r['buildId']==p['buildId'] and r['packageSha256']==p['packageSha256']
    assert r['cleanExitUserConfirmed'] and r['lastTraceRecord']==dict(operation='shell-exit-request',stage=6,code=92)
    for row in r['files']:assert binding(row['path'])==row
    value=dict(schema=1,status='formal_receiver_rejection_preserved',receipt=binding(path),partialEvidence=binding(partial_path),source=binding(__file__),reason=r['reason'],fullSuccess=False,nativePlay=False)
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
if __name__=='__main__':main()
