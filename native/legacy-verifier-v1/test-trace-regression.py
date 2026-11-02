"""Parse the retained real1.30 failure without accepting it as successful."""
from datetime import datetime,timezone
import hashlib,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

def main():
    target=ROOT/'artifacts/gpu-trace-regression-reference-1.31.json';assert not target.exists()
    old_path=ROOT/'native/gpu/window-delivery-v130/record.py';new_path=ROOT/'native/gpu/window-delivery-v131/record.py'
    old=module('old_frozen_receiver_130',old_path);new=module('new_bounded_receiver_131',new_path)
    partial_path=ROOT/'artifacts/gpu-window-console-1.30-partial.json';partial=json.loads(partial_path.read_text())
    raw={Path(x['path']).name:x for x in partial['rawFiles']}
    t=next(x for k,x in raw.items() if k.endswith('trace.jsonl'));s=next(x for k,x in raw.items() if k.endswith('summary.json'))
    for x in (t,s):assert binding(x['path'])==x
    trace=Path(t['path']).read_bytes();summary=Path(s['path']).read_bytes()
    expected=new.strict_json(trace.splitlines()[0])
    try:old.trace(trace,expected)
    except ValueError as e:assert str(e)=='Trace line count'
    else:raise AssertionError('Original rejection changed')
    operations=new.trace(trace,expected)
    assert len(operations)==17426 and operations[-1]==dict(operation='shell-exit-request',stage=6,code=92)
    row=new.summary(summary,expected)
    try:new.validate_success(row,operations)
    except ValueError as e:assert str(e)=='Minecraft libraries did not complete',str(e)
    else:raise AssertionError('Real failed run accepted')
    report=dict(schema=1,status='passed_real_failed_trace_bound_regression',createdAtUtc=datetime.now(timezone.utc).isoformat(),checks=3,originalCollectorRejectionPreserved=True,newBoundParsesActualTypedFailure=True,failedRunStillRejected=True,traceLines=17427,traceByteLimitUnchanged=True,hardwarePositiveAccepted=False,consoleTested=False,nativePlay=False,inputs=[binding(p) for p in (__file__,old_path,new_path,partial_path,t['path'],s['path'])],scope='Replay of retained real failure only; does not upgrade1.30 to a full pass or establish1.31 console execution.')
    target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=str(target))))

if __name__=='__main__':main()
