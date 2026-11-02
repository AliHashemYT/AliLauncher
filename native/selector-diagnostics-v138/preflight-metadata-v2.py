"""Metadata compatibility only; never supplies a cache to real staging/upload."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def main():
    source=ROOT/'native/gpu/window-delivery-v138/stage-selector-v4.py'
    spec=importlib.util.spec_from_file_location('inet137_metadata_only',source);stage=importlib.util.module_from_spec(spec);spec.loader.exec_module(stage)
    report=json.loads(stage.REPORT.read_text());session=json.loads(Path(report['sessionReport']['path']).read_text())
    rows={Path(r['path']).resolve():r for r in [*report['inputs'],*session['inputs']]}
    schema=stage.schema_gate(ROOT/'artifacts/gpu-window-schema-reference-1.38.json',rows)
    target=ROOT/'artifacts/selector-stage-metadata-preflight-v138-v2.json';assert not target.exists()
    result=dict(schema=1,status='metadata_compatibility_preflight_only',source=stage.binding(__file__),stage=stage.binding(source),packageReport=stage.binding(stage.REPORT),negativeSchemaChecks=schema['checks'],fullRecordedFileClosureVerified=False,cacheSeededFromExpectedBindings=True,preflightCacheUsedForUpload=False,fullStageStillRequired=True,uploaded=False,consoleTested=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target))))
if __name__=='__main__':main()
