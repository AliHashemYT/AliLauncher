"""Qualify the stale external summary count using both actual runtime inventories."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/gpu-runtime-inventory-1.52-erratum.json';assert not target.exists()
    path=ROOT/'artifacts/gpu-java-package-1.52.json';p=json.loads(path.read_text());assert p['status']=='native_java_gpu_experimental_package_structurally_validated' and p['runtimeLayout']['runtimeFileCount']==59
    assert len(p['runtimePayloads'])==60 and binding(p['package']['path'])==p['package'];out=Path(p['outputDirectory']);inventories={}
    for label in ('package','extracted'):
        directory=out/label/('uroot' if label=='extracted' else '');actual={f.relative_to(directory).as_posix():binding(f) for f in (directory/'runtime').rglob('*') if f.is_file()};assert set(actual)==set(p['runtimePayloads'])
        for name,row in actual.items():
            expected=p['runtimePayloads'][name]['originalCompiledBinding'];assert (row['bytes'],row['sha256'])==(expected['bytes'],expected['sha256']),name
        inventories[label]=actual
    value=dict(schema=1,status='qualified_external_runtime_summary_count',recordedAtUtc=datetime.now(timezone.utc).isoformat(),packageReport=binding(path),package=p['package'],buildId=p['buildId'],reportedRuntimeFileCount=59,actualRuntimeFileCount=60,authoritativePayloadCount=60,correctedRuntimeLayout=dict(p['runtimeLayout'],runtimeFileCount=60),actualInventories=inventories,packageBytesChanged=False,executableChanged=False,completedReportChanged=False,consoleTested=False,inputs=[binding(__file__),binding(path)],scope='The external package report inherited a hardcoded59 summary. Its authoritative per-file payload map and both actual staged/extracted trees contain the correct60 files, including the new EC fixture. Each file matches its compiled binding. Preserve the original report/PKG; use this bound count qualification. No binary repair or new runtime result.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],actualRuntimeFiles=60,report=str(target))))
if __name__=='__main__':main()
