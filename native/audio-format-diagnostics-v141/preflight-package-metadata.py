"""Early outer-gate check using recorded bindings; fresh upload gets no cache."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]

def actual_binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/audio-format-package-metadata-preflight-v141-v1.json';assert not target.exists()
    packagepath=ROOT/'artifacts/gpu-java-package-1.41.json';report=json.loads(packagepath.read_text())
    assert report['status']=='native_java_gpu_experimental_package_structurally_validated' and report['appVersion']=='1.41'
    session=json.loads(Path(report['sessionReport']['path']).read_text());rows={}
    for row in [*report['inputs'],*session['inputs']]:
        path=Path(row['path']).resolve()
        if path in rows:assert rows[path]==row
        rows[path]=row
    original_count=len(rows);cached=0;hashed=0
    def binding(p):
        nonlocal cached,hashed
        path=Path(p).resolve()
        if path in rows:cached+=1;return rows[path]
        hashed+=1;return actual_binding(path)
    def require(value,message):
        if not value:raise ValueError(message)
    path=ROOT/'native/gpu/window-delivery-v141/stb_gates_audio_format_v7.py'
    spec=importlib.util.spec_from_file_location('options_outer_preflight_only',path);g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.validate(report,rows,binding,require)
    result=dict(schema=1,status='passed_actual_audio_format_outer_package_metadata_preflight_only',packageBuild=actual_binding(packagepath),sourceGate=actual_binding(path),preflightSource=actual_binding(__file__),
        recordedBindingsSupplied=original_count,recordedBindingLookups=cached,uncachedFileHashes=hashed,metadataBindingsCompared=len(rows),
        fullRecordedFileClosureVerified=False,preflightCacheUsedForUpload=False,packageValidated=False,fullHardwareReceiptConstructed=False,consoleTested=False,nativePlay=False,
        scope='Actual production outer metadata/source gate runs against the real completed package and session. Most input bindings are supplied from those reports instead of being rehashed. This is an early metadata compatibility check only; the separate fresh full stage receives no cache and must hash every recorded file before upload.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target),metadataRows=len(rows))))
if __name__=='__main__':main()
