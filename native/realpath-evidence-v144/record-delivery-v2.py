"""Derive delivery scope from the actual validated/readback-verified1.44 package."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/launcher-progress-realpath-1.44-delivered.json';assert not target.exists()
 path=ROOT/'artifacts/gpu-window-delivery-1.44.json';d=json.loads(path.read_text())
 assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['appVersion']=='1.44' and d['transferVerified']
 for key in ('package','packageReport','preservedPackage','packageReadback','preservationIndex','schemaReference'):assert binding(d[key]['path'])=={k:d[key][k] for k in ('path','bytes','sha256')}
 assert all(d[k]['sha256']==d['package']['sha256'] and d[k]['bytes']==d['package']['bytes'] for k in ('preservedPackage','packageReadback'))
 p=json.loads(Path(d['packageReport']['path']).read_text());assert p['buildId']==d['buildId'] and p['package']==d['package']
 assert p['appVersion']=='1.44' and len(p['runtimePayloads'])==57
 s=json.loads(Path(p['sessionReport']['path']).read_text());assert binding(p['sessionReport']['path'])==p['sessionReport'] and s['buildId']==d['buildId']
 image=json.loads(Path(s['zipfsImageBuild']['path']).read_text());assert binding(s['zipfsImageBuild']['path'])==s['zipfsImageBuild']
 assert image['runtimeImage']==s['runtimeImage'] and image['platformModules']==['jdk.zipfs'] and image['probeChecks']==32
 assert image['imageAudit']==dict(status='passed',preservedResources=9357,changedLoaderClasses=1,jlinkMetadataClasses=2,addedZipfsResources=37,actualMappingChecks=9)
 runtime=json.loads(Path(s['mutationRuntimeBuild']['path']).read_text());assert binding(s['mutationRuntimeBuild']['path'])==s['mutationRuntimeBuild']
 assert runtime['staticBindings']==4423 and s['staticBindings']==4424 and runtime['preservedBindings']==4417 and len(runtime['addedBindings'])==6
 assert runtime['hotspotArchive']==s['activeJvmArchive'] and runtime['runtimeImage']==s['runtimeImage'] and not runtime['libcChanged'] and not runtime['compatArchiveChanged']
 assert d['mutationRuntimeBuild']==s['mutationRuntimeBuild']
 canonical=json.loads(Path(s['realpathRuntimeBuild']['path']).read_text());assert binding(s['realpathRuntimeBuild']['path'])==s['realpathRuntimeBuild']
 assert canonical['staticBindings']==4424 and canonical['preservedBindings']==4423 and len(canonical['addedBindings'])==1 and not canonical['symlinkResolutionSupported'] and not canonical['relativePathsSupported'] and canonical['hotspotArchive']==s['activeJvmArchive'] and canonical['runtimeImage']==s['runtimeImage']
 assert d['realpathRuntimeBuild']==s['realpathRuntimeBuild']
 proof=d['stageValidation'];assert proof['validator']==binding(ROOT/'native/gpu/window-delivery-v144/stage-realpath-v2.py')
 schema=json.loads(Path(d['schemaReference']['path']).read_text());assert schema['checks']==1137 and schema['zipfsNegativeChecks']==50 and schema['validator']==binding(ROOT/'native/gpu/window-delivery-v144/record.py') and not schema['hardwarePositiveAccepted']
 prior=ROOT/'artifacts/gpu-window-console-1.41-success.json';a=json.loads(prior.read_text());assert a['runId']=='2087140' and a['audioFormatMetadataVerifiedOnPs4']
 value=dict(schema=1,status='native_filesystem_repair_uploaded_zipfs_console_test_pending',recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.44',buildId=d['buildId'],delivery=binding(path),packageSha256=d['package']['sha256'],packageBytes=d['package']['bytes'],remotePackage=d['remotePackage'],previousAcceptedConsole=binding(prior),previousRejectedConsole=binding(ROOT/'artifacts/gpu-window-console-1.42-rejected.json'),sessionBuild=p['sessionReport'],imageBuild=s['zipfsImageBuild'],vmBuild=s['zipfsVmBuild'],mutationRuntimeBuild=s['mutationRuntimeBuild'],realpathRuntimeBuild=s['realpathRuntimeBuild'],symlinkResolutionSupported=False,staticBindings=4424,expectedZipfsChecks=32,priorSelectedJavaAssertions=272,managementChecks=19,runtimePayloadFiles=57,consoleTested=False,zipfsVerifiedOnPs4=False,nativePlay=False,jitEnabled=False,gamePerformanceMeasured=False,publicBinaryRedistributionReady=False,sourceProvenanceStatus=p['sourceProvenanceStatus'],inputs=[binding(__file__),binding(ROOT/'docs/native-gpu-stb-1.44.md')],scope='Full package/source-closure/freeze/readback checks completed. Six mutation natives plus checked absolute realpath added with unchanged VM/image and old workloads. ZIP-provider execution remains unverified until matching target records pass every old gate plus32 ZIP assertions and the user confirms normal exit. No physical input exercise or remote control required.')
 target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
