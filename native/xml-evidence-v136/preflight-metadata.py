"""Fast gate compatibility check; DOES NOT verify the full recorded file closure.

Only the subsequent unmodified full stage validation may authorize delivery.
This preflight seeds expected bindings to detect metadata assumptions cheaply;
it never feeds its cache into staging, freezing, upload or console acceptance.
"""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def main():
    path=ROOT/'native/gpu/window-delivery-v136/stage-xml-v3.py';spec=importlib.util.spec_from_file_location('xml136_metadata_only',path);stage=importlib.util.module_from_spec(spec);spec.loader.exec_module(stage)
    report=json.loads(stage.REPORT.read_text());rows={Path(r['path']).resolve():r for r in report['inputs']}
    schema=stage.schema_gate(ROOT/'artifacts/gpu-window-schema-reference-1.36.json',rows)
    target=ROOT/'artifacts/xml-stage-metadata-preflight-v136.json';assert not target.exists()
    value=dict(schema=1,status='metadata_compatibility_preflight_only',source=stage.binding(__file__),stage=stage.binding(path),packageReport=stage.binding(stage.REPORT),negativeSchemaChecks=schema['checks'],fullRecordedFileClosureVerified=False,cacheSeededFromExpectedPackageBindings=True,preflightCacheUsedForUpload=False,fullStageStillRequired=True,uploaded=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
