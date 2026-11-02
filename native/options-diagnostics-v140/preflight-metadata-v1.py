"""Check exact delta metadata early; never seed full delivery file verification."""
from pathlib import Path
import hashlib,importlib.util,json,re
ROOT=Path(__file__).resolve().parents[2]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    s=json.loads((ROOT/'artifacts/gpu-java-window-build-1.40.json').read_text())
    old=json.loads((ROOT/'artifacts/gpu-java-package-1.39.json').read_text())
    inventory=dict(old['runtimePayloads'])
    for name,row in s['optionsPayloads'].items():inventory[name]=dict(originalCompiledBinding=row)
    report={**s,'runtimePayloads':inventory}
    manifest=dict(payloadFilesBeforeManifest={name:dict(sha256=row['originalCompiledBinding']['sha256']) for name,row in inventory.items()})
    rows={}
    def verify(row):
        assert type(row) is dict and type(row.get('bytes')) is int and row['bytes']>=0 and re.fullmatch('[a-f0-9]{64}',row['sha256'])
        key=str(Path(row['path']).resolve())
        if key in rows:assert rows[key]==row,key
        else:rows[key]=row
    def require(value,message):
        if not value:raise ValueError(message)
    path=Path(__file__).with_name('delivery-gate.py')
    spec=importlib.util.spec_from_file_location('actual_options_delta_preflight_only',path);g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.validate(report,report,s,verify,require,manifest)
    result=dict(schema=1,status='passed_actual_options_delta_metadata_preflight_only',sessionBuild=binding(ROOT/'artifacts/gpu-java-window-build-1.40.json'),sourceGate=binding(path),preflightSource=binding(__file__),
        metadataBindingsCompared=len(rows),sourceAndTableDeltasChecked=True,fullRecordedFileClosureVerified=False,preflightCacheUsedForUpload=False,packageValidated=False,fullHardwareReceiptConstructed=False,consoleTested=False,nativePlay=False,
        scope='Supplies actual current session metadata and the preserved package payload bindings to the production exact-delta gate. Recorded bindings are compared, not independently rehashed here; actual source/table/link differences are checked. A fresh full package/stage must hash every source and payload. No cache or positive console result is produced.')
    target=ROOT/'artifacts/options-stage-metadata-preflight-v140-v1.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target),metadataRows=len(rows))))
if __name__=='__main__':main()
