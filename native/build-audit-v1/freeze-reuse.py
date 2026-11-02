"""Read-only candidate reuse comparison; never replaces hashing or delivery gates."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/freeze-reuse-audit-v1.json';assert not target.exists()
    inputs=[binding(__file__)];p=ROOT/'artifacts/gpu-java-package-1.38.json';package=json.loads(p.read_text());inputs.append(binding(p))
    rows={str(Path(r['path']).resolve()).casefold():r for r in package['inputs']}
    assert len(rows)==len(package['inputs'])==22183
    ancestors=[]
    for version in ('1.34','1.37'):
        p=ROOT/('artifacts/gpu-window-delivery-'+version+'.json');delivery=json.loads(p.read_text());inputs.append(binding(p));assert delivery['transferVerified']
        row=delivery['preservationIndex'];assert binding(row['path'])==row;inputs.append(row);index=json.loads(Path(row['path']).read_text())
        lookup={str(Path(r['originalPath']).resolve()).casefold():r for r in index['files']};assert len(lookup)==len(index['files'])
        matched=[r for key,r in rows.items() if key in lookup and (r['sha256'],r['bytes'])==(lookup[key]['sha256'],lookup[key]['bytes'])]
        ancestors.append(dict(version=version,index=row,matchingOriginalPathAndHashCount=len(matched),
            matchingCandidateBytes=sum(r['bytes'] for r in matched),notMatchingCandidateCount=len(rows)-len(matched),
            notMatchingCandidateBytes=sum(r['bytes'] for r in rows.values())-sum(r['bytes'] for r in matched),
            frozenCopiesRehashed=False,frozenFilesExistenceChecked=False))
    assert ancestors[1]['matchingCandidateBytes']>=ancestors[0]['matchingCandidateBytes']
    result=dict(schema=1,status='compared_immutable_index_metadata_for_future_freeze_reuse',
        recordedAtUtc=datetime.now(timezone.utc).isoformat(),packageReport=binding(ROOT/'artifacts/gpu-java-package-1.38.json'),
        packageInputCount=len(rows),candidateInputBytes=sum(r['bytes'] for r in rows.values()),ancestors=ancestors,
        additionalMatchingBytes=ancestors[1]['matchingCandidateBytes']-ancestors[0]['matchingCandidateBytes'],
        inputs=inputs,currentBuilderChanged=False,currentStageInterrupted=False,hashVerificationSkipped=False,
        implementationChanged=False,consoleTested=False,
        scope='Metadata overlap audit only. It estimates copying avoided by a newer verified ancestor; it proves neither preserved file existence nor current byte hashes or measured speedup. Every reused copy must still be rehashed in a future freezer. Active1.38 remains unchanged.')
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],extraMatchingGiB=round(result['additionalMatchingBytes']/2**30,3),
        ancestors=[dict(version=r['version'],matches=r['matchingOriginalPathAndHashCount'],newGiB=round(r['notMatchingCandidateBytes']/2**30,3)) for r in ancestors],report=str(target))))
if __name__=='__main__':main()

