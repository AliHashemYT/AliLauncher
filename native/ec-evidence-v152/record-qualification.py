"""Bind a genuine verified delivery to its preserved count/checker qualifications."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-delivery-1.52-qualification.json';assert not target.exists()
    dp=ROOT/'artifacts/gpu-window-delivery-1.52.json';d=json.loads(dp.read_text());assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified'] and d['appVersion']=='1.52'
    assert binding(d['preservationIndex']['path'])==d['preservationIndex'];idx=json.loads(Path(d['preservationIndex']['path']).read_text());assert idx['packageSha256']==d['package']['sha256'];lookup={row['originalPath']:row for row in idx['files']};assert len(lookup)==len(idx['files'])
    def frozen(p):
        row=binding(p);copy=lookup[row['path']];assert (copy['bytes'],copy['sha256'])==(row['bytes'],row['sha256']);assert binding(copy['preservedPath'])==dict(path=copy['preservedPath'],bytes=row['bytes'],sha256=row['sha256']);return row
    ep=ROOT/'artifacts/gpu-runtime-inventory-1.52-erratum.json';e=json.loads(ep.read_text());assert e['package']==d['package'] and e['packageReport']==d['packageReport'] and e['actualRuntimeFileCount']==60 and e['reportedRuntimeFileCount']==59 and not e['packageBytesChanged']
    qualifications=[frozen(ep),frozen(ROOT/'artifacts/ec-runtime-count-stage-correction-v1.json'),frozen(ROOT/'native/gpu/window-delivery-v152/stage-v3.py'),frozen(ROOT/'native/gpu/window-delivery-v152/ec_gates-v2.py')]
    regression=ROOT/'artifacts/ec-payload-guard-reference-v152.json';r=json.loads(regression.read_text());assert r['checks']==188 and r['newGuardRequiresExactSixty'] and not r['completeHardwareReceiptConstructed']
    for row in r['inputs']:assert binding(row['path'])==row
    mutable=[ROOT/'README.md',ROOT/'docs/agent-handoff.md'];assert all(str(p.resolve()) not in lookup for p in mutable)
    value=dict(schema=1,status='qualified_verified_ec_candidate_delivery',recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.52',buildId=d['buildId'],package=d['package'],delivery=binding(dp),preservationIndex=d['preservationIndex'],preservedQualifications=qualifications,additionalGuardRegression=binding(regression),actualRuntimeFileCount=60,staleExternalSummaryCount=59,selectedStage='native/gpu/window-delivery-v152/stage-v3.py',packageChangedByQualifications=False,readmeAndHandoffAbsentFromPreservationIndex=True,consoleTested=False,nativePlay=False,tlsVerified=False,inputs=[binding(__file__),binding(dp),binding(ep),binding(regression)],scope='Actual verified upload/readback bound to independently rehashed preserved checker/count qualifications. External count typo is retained and qualified; no PKG mutation or console claim. Both mutable status documents are confirmed outside the preservation index.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),preservedFiles=len(idx['files']),reusedFiles=idx['reusedPreviouslyFrozenFiles'])))
if __name__=='__main__':main()
