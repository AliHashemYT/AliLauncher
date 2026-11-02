"""Early native boundary compatibility only, before the package report exists.

Expected bindings are deliberately seeded. This is not full file verification,
package validation, staging or upload authorization and creates no delivery cache.
"""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    session_path=ROOT/'artifacts/gpu-java-window-build-1.38.json';session=json.loads(session_path.read_text())
    old=json.loads((ROOT/'artifacts/gpu-java-package-1.37.json').read_text())
    fields=('selectorRuntimeBuild','selectorProbeBuild','selectorWakeupReference','selectorSessionReference','selectorSessionSource','selectorSessionObject','selectorPayloads','selectorExpectedChecks','selectorPreviousSession','selectorPatch')
    report={k:session[k] for k in fields};report['runtimePayloads']=old['runtimePayloads']
    embedded={k:session[k] for k in fields};manifest=json.loads(Path(old['embeddedBuildManifest']['path']).read_text())
    for name,row in session['selectorPayloads'].items():
        report['runtimePayloads'][name]={'originalCompiledBinding':row}
        manifest['payloadFilesBeforeManifest'][name]=row
    rows={r['path']:r for r in [*session['inputs'],*old['inputs']]}
    def require(ok,detail):
        if not ok:raise ValueError(detail)
    def verify(row):
        key=str(Path(row['path']).resolve())
        if key in rows:require(rows[key]==row,'Conflicting expected metadata: '+key)
        else:require(binding(key)==row,'Changed unseeded boundary input: '+key)
    path=ROOT/'native/selector-diagnostics-v138/delivery-gate.py';spec=importlib.util.spec_from_file_location('selector138_boundary_only',path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(report,embedded,session,verify,require,manifest)
    target=ROOT/'artifacts/selector-boundary-preflight-v138.json';assert not target.exists()
    result=dict(schema=1,status='compiled_boundary_metadata_compatibility_only',source=binding(__file__),gate=binding(path),session=binding(session_path),usesPriorPackagePayloadDescriptions=True,fullRecordedFileClosureVerified=False,cacheSeededFromExpectedBindings=True,preflightCacheUsedForUpload=False,fullStageStillRequired=True,uploaded=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target))))
if __name__=='__main__':main()
