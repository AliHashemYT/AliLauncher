"""Exercise actual metadata/source gates before packaging, without a package claim.

The explicit projected payload map is not extraction or package evidence.
Most old bindings are supplied from reports; full staging must rehash them.
"""
from datetime import datetime,timezone
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/audio-format-session-metadata-preflight-v141-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/audio-format-metadata-preflight-v141')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    old=json.loads((ROOT/'artifacts/gpu-java-package-1.40.json').read_text());s=json.loads((ROOT/'artifacts/gpu-java-window-build-1.41.json').read_text())
    package_path=ROOT/'native/gpu/window-delivery-v141/package.py';spec=importlib.util.spec_from_file_location('actual141_package_metadata_fields',package_path);pack=importlib.util.module_from_spec(spec);spec.loader.exec_module(pack)
    report=copy.deepcopy(old);embedded=json.loads(Path(old['embeddedMetadata']['path']).read_text());manifest=json.loads(Path(old['embeddedBuildManifest']['path']).read_text())
    for key in pack.MINECRAFT_FIELDS:report[key]=embedded[key]=s[key]
    for key in embedded:
        if key in s:embedded[key]=s[key]
    report.update(sourceExecutable=s['executable'],appVersion=s['appVersion'],probe=s['probe'],buildId=s['buildId'],sessionReport=binding(ROOT/'artifacts/gpu-java-window-build-1.41.json'))
    for key in ('managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit'):report[key]=s[key]
    additions={'runtime/lib/modules':s['runtimeImage'],**s['audioFormatPayloads']}
    for name,row in additions.items():
        report['runtimePayloads'][name]=dict(source=row,originalCompiledBinding=row,packaged=row)
        manifest['payloadFilesBeforeManifest'][name]=row
    e=out/'projected-metadata-not-a-package.json';e.write_text(json.dumps(embedded,indent=2)+'\n');m=out/'projected-payload-map-not-extraction.json';m.write_text(json.dumps(manifest,indent=2)+'\n')
    report['embeddedMetadata']=binding(e);report['embeddedBuildManifest']=binding(m)
    rows={}
    for row in [*old['inputs'],*s['inputs']]:
        path=Path(row['path']).resolve();assert path not in rows or rows[path]==row;rows[path]=row
    original=len(rows);cached=0;hashed=0
    def lookup(p):
        nonlocal cached,hashed
        p=Path(p).resolve()
        if p in rows:cached+=1;return rows[p]
        hashed+=1;return binding(p)
    def require(value,message):
        if not value:raise ValueError(message)
    gate_path=ROOT/'native/gpu/window-delivery-v141/stb_gates_audio_format_v6.py';spec=importlib.util.spec_from_file_location('actual141_source_metadata_preflight',gate_path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(report,rows,lookup,require)
    result=dict(schema=1,status='passed_projected_audio_format_session_source_metadata_only',sessionBuild=binding(ROOT/'artifacts/gpu-java-window-build-1.41.json'),sourceGate=binding(gate_path),source=binding(__file__),recordedBindingsSupplied=original,recordedBindingLookups=cached,uncachedFileHashes=hashed,metadataBindingsCompared=len(rows),projectedMetadata=binding(e),projectedPayloadMap=binding(m),actualPackageBuilt=False,fullRecordedFileClosureVerified=False,preflightCacheUsedForUpload=False,fullHardwareReceiptConstructed=False,consoleTested=False,nativePlay=False,scope='Actual production source/metadata gate against the actual compiled session and a clearly projected payload map before packaging. It does not verify package/extraction, full input bytes or any target run. Separate packaging and fresh full staging receive no cache.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target))))

if __name__=='__main__':main()
