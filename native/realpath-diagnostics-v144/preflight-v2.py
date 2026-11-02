"""Source/metadata preflight only; no package, extraction or target claim."""
from datetime import datetime,timezone
from pathlib import Path
import copy,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/realpath-session-metadata-preflight-v144-v2.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/realpath-metadata-preflight-v144-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    old=json.loads((ROOT/'artifacts/gpu-java-package-1.43.json').read_text());session_path=ROOT/'artifacts/gpu-java-window-build-1.44.json';s=json.loads(session_path.read_text())
    path=ROOT/'native/gpu/window-delivery-v144/package-v2.py';spec=importlib.util.spec_from_file_location('actual143_packager_fields',path);pack=importlib.util.module_from_spec(spec);spec.loader.exec_module(pack)
    report=copy.deepcopy(old);embedded=json.loads(Path(old['embeddedMetadata']['path']).read_text());manifest=json.loads(Path(old['embeddedBuildManifest']['path']).read_text())
    for key in pack.MINECRAFT_FIELDS:report[key]=embedded[key]=s[key]
    for key in embedded:
        if key in s:embedded[key]=s[key]
    report.update(sourceExecutable=s['executable'],appVersion=s['appVersion'],probe=s['probe'],buildId=s['buildId'],sessionReport=binding(session_path),staticBindings=4424)
    report['runtimeLayout']['nativeLibraryResolution']='actual4424-entry statically linked built-in registry'
    for key in ('managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit'):report[key]=s[key]
    e=out/'projected-metadata-not-a-package.json';e.write_text(json.dumps(embedded,indent=2)+'\n');m=out/'projected-payload-map-not-extraction.json';m.write_text(json.dumps(manifest,indent=2)+'\n')
    report['embeddedMetadata']=binding(e);report['embeddedBuildManifest']=binding(m)
    rows={}
    for row in [*old['inputs'],*s['inputs']]:
        p=Path(row['path']).resolve();assert p not in rows or rows[p]==row;rows[p]=row
    original=len(rows);cached=hashed=0
    def lookup(p):
        nonlocal cached,hashed
        p=Path(p).resolve()
        if p in rows:cached+=1;return rows[p]
        hashed+=1;return binding(p)
    def require(yes,message):
        if not yes:raise ValueError(message)
    gate_path=ROOT/'native/gpu/window-delivery-v144/stb_gates_realpath_v2.py';spec=importlib.util.spec_from_file_location('actual143_source_metadata_preflight',gate_path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(report,rows,lookup,require)
    negatives=0
    # Malformed metadata cases, never successful hardware receipts.
    for field in gate.FIELDS:
        bad=copy.deepcopy(report);bad[field]={**bad[field],'sha256':'0'*64}
        try:gate.validate(bad,dict(rows),lookup,require)
        except ValueError:negatives+=1
        else:raise AssertionError('Changed mutation metadata accepted')
    value=dict(schema=1,status='passed_projected_native_mutation_session_source_metadata_only',sessionBuild=binding(session_path),sourceGate=binding(gate_path),source=binding(__file__),
        recordedBindingsSupplied=original,recordedBindingLookups=cached,uncachedFileHashes=hashed,metadataBindingsCompared=len(rows),negativeMetadataCases=negatives,
        projectedMetadata=binding(e),projectedPayloadMap=binding(m),actualPackageBuilt=False,fullRecordedFileClosureVerified=False,preflightCacheUsedForUpload=False,
        fullHardwareReceiptConstructed=False,consoleTested=False,nativePlay=False,scope='Actual new delta gate and original historical package gate with a clearly projected metadata/payload map. No extraction/full-input-byte/target claim. Packaging and fresh full staging receive no cache.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
