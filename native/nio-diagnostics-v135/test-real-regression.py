"""The real rejected1.34 evidence must remain rejected by1.35 validators."""
from pathlib import Path
import hashlib,json,importlib.util
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/nio-real-regression-reference-v135.json';assert not target.exists()
    partial_path=ROOT/'artifacts/gpu-window-console-1.34-partial.json';partial=json.loads(partial_path.read_text())
    row=partial['rejectedReceipt'];assert binding(row['path'])==row;receipt=json.loads(Path(row['path']).read_text())
    for row in receipt['files']:assert binding(row['path'])==row
    raw=next(row for row in receipt['files'] if row['path'].endswith('-summary.json'))
    summary=json.loads(Path(raw['path']).read_text());assert summary==receipt['summary']
    trace=next(row for row in receipt['files'] if row['path'].endswith('-trace.jsonl'))
    events=[json.loads(line) for line in Path(trace['path']).read_text().splitlines()]
    path=ROOT/'native/gpu/window-delivery-v135/record.py';spec=importlib.util.spec_from_file_location('nio135_real_rejection',path);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    checks=[]
    for name in ('validate_minecraft_success','validate_support_success','validate_nio_success','validate_java_audio_success','validate_success'):
        try:getattr(r,name)(summary,events)
        except (ValueError,KeyError,TypeError) as error:checks.append(dict(validator=name,rejection=str(error)))
        else:raise AssertionError('Real failed run accepted by '+name)
    assert binding(raw['path'])==raw and binding(trace['path'])==trace
    report=dict(schema=1,status='passed_real_134_failed_run_remains_rejected_by_135',checks=len(checks),rejections=checks,
                validator=binding(path),testSource=binding(__file__),partialReport=binding(partial_path),
                originalRejectedReceipt=partial['rejectedReceipt'],rawSummary=raw,rawTrace=trace,
                summaryOrIdentityModified=False,fullHardwareReceiptConstructed=False,hardwarePositiveAccepted=False)
    target.write_text(json.dumps(report,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
