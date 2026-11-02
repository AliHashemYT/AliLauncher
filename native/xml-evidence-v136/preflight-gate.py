"""Check the packaged XML extension gate without claiming full delivery."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    reportpath=ROOT/'artifacts/gpu-java-package-1.36.json';report=json.loads(reportpath.read_text());inputs={}
    def require(ok,detail):
        if not ok:raise ValueError(detail)
    def verify(row):
        path=str(Path(row['path']).resolve())
        if path not in inputs:inputs[path]=binding(path)
        require(inputs[path]==row,'Changed gate input: '+path)
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    session=read(report['sessionReport']);embedded=read(report['embeddedMetadata']);manifest=read(report['embeddedBuildManifest'])
    source=ROOT/'native/xml-diagnostics-v136/delivery-gate.py';verify(binding(source));spec=importlib.util.spec_from_file_location('actual_packaged_xml_gate',source);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(report,embedded,session,verify,require,manifest)
    target=ROOT/'artifacts/xml-package-gate-preflight-v136.json';require(not target.exists(),'Refuse to overwrite preflight')
    result=dict(schema=1,status='passed_actual_packaged_xml_source_and_native_boundary_gate',packageReport=binding(reportpath),source=binding(source),testSource=binding(__file__),verifiedInputs=list(inputs.values()),fullStageValidated=False,uploaded=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target))))
if __name__=='__main__':main()
