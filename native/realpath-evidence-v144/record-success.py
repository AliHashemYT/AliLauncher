"""Derive ZIP capabilities only from a complete actual1.44 hardware receipt."""
from datetime import datetime,timezone
from pathlib import Path
import argparse,hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--receipt',required=True,type=Path);a=parser.parse_args()
 target=ROOT/'artifacts/gpu-window-console-1.44-success.json';progress=ROOT/'artifacts/launcher-progress-zipfs-1.44-success.json';assert not target.exists() and not progress.exists()
 d=json.loads(a.receipt.read_text());assert d['status']=='passed_java_gpu_window_correctness' and d['appVersion']=='1.44' and d['cleanExitUserConfirmed'] and not d['userReportedCrash']
 path=ROOT/'artifacts/gpu-window-delivery-1.44.json';delivery=json.loads(path.read_text());assert d['delivery']==binding(path) and delivery['transferVerified'] and d['buildId']==delivery['buildId'] and d['packageSha256']==delivery['package']['sha256']
 module=ROOT/'native/gpu/window-delivery-v144/record.py';spec=importlib.util.spec_from_file_location('actual142_success_reader',module);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
 assert json.loads(Path(delivery['schemaReference']['path']).read_text())['validator']==binding(module)
 files={}
 for row in d['files']:
  assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
 prefix='v144-'+d['runId'];expected=r.expected_identity(delivery,d['runId']);ops=r.trace(files[prefix+'-trace.jsonl'],expected);s=r.summary(files[prefix+'-summary.json'],expected)
 assert s==d['summary'] and files[prefix+'-fault.json']==b'';r.identity(r.strict_json(files[prefix+'-driver.log'].splitlines()[0]),expected);r.validate_success(s,ops)
 assert s['javaZipfs']==dict(code=0,result=32,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
 assert d['lastTraceRecord']==ops[-1]==dict(operation='shell-exit-request',stage=6,code=0)
 pp=Path(delivery['packageReport']['path']);assert binding(pp)==delivery['packageReport'];package=json.loads(pp.read_text());assert binding(package['sessionReport']['path'])==package['sessionReport']
 session=json.loads(Path(package['sessionReport']['path']).read_text());assert session['staticBindings']==4424 and delivery['mutationRuntimeBuild']==session['mutationRuntimeBuild']
 assert binding(session['mutationRuntimeBuild']['path'])==session['mutationRuntimeBuild']
 runtime=json.loads(Path(session['mutationRuntimeBuild']['path']).read_text());assert runtime['preservedBindings']==4417 and len(runtime['addedBindings'])==6 and runtime['hotspotArchive']==session['activeJvmArchive'] and runtime['runtimeImage']==session['runtimeImage'] and not runtime['libcChanged'] and not runtime['compatArchiveChanged']
 assert binding(session['realpathRuntimeBuild']['path'])==session['realpathRuntimeBuild']
 canonical=json.loads(Path(session['realpathRuntimeBuild']['path']).read_text());assert canonical['staticBindings']==4424 and canonical['preservedBindings']==4423 and len(canonical['addedBindings'])==1 and not canonical['symlinkResolutionSupported'] and delivery['realpathRuntimeBuild']==session['realpathRuntimeBuild']
 if d['classLoadDiagnostic']:assert binding(d['classLoadDiagnostic']['path'])==d['classLoadDiagnostic']
 prior=ROOT/'artifacts/gpu-window-console-1.41-success.json';old=json.loads(prior.read_text());assert old['runId']=='2087140' and old['audioFormatMetadataVerifiedOnPs4']
 value=dict(schema=1,status='passed_native_zipfs_provider_and_preserved_combined_session',recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.44',runId=d['runId'],buildId=d['buildId'],packageSha256=d['packageSha256'],consoleReceipt=binding(a.receipt),delivery=binding(path),packageBuild=binding(pp),nativeBuild=package['sessionReport'],rawRecords=d['files'],summary=s,previousAcceptedConsole=binding(prior),libraryAssertions=76,nioAssertions=35,xmlAssertions=16,selectorAssertions=40,tcpAssertions=32,optionsAssertions=41,audioFormatAssertions=32,zipfsAssertions=32,selectedCombinedAssertions=304,javaManagementChecks=19,zipfsProviderVerifiedOnPs4=True,zipfsPlatformLoaderVerifiedOnPs4=True,audioFormatMetadataVerifiedOnPs4=True,bsdSelectorAndPipeVerifiedOnPs4=True,tcpTransportVerifiedOnPs4=True,socketOptionsVerifiedOnPs4=True,cleanExitUserConfirmed=True,consoleTested=True,audibleToneConfirmed=False,loggingStabilityEstablished=False,dnsLookupVerifiedOnPs4=False,tlsVerifiedOnPs4=False,secureEntropyVerified=False,actualMinecraftStartupTested=False,nativePlay=False,jitEnabled=False,gamePerformanceMeasured=False,openGLConformanceEstablished=False,sourceProvenanceStatus=package['sourceProvenanceStatus'],reproducibleSourceBuildEstablished=False,publicBinaryRedistributionReady=False,inputs=[binding(__file__),binding(module),binding(ROOT/'docs/native-gpu-stb-1.44.md')],scope='Actual exact-package/build/run records satisfy all previous gates plus32 ZIP-provider/platform-loader/archive lifecycle assertions. GPU/input/PCM, worker and VM shutdown pass, and the user confirms normal home return. No actual Minecraft startup/world/Fabric, JIT, full ZIP conformance, repeated stability, external network, entropy or performance claim.')
 value.update(realpathRuntimeBuild=session['realpathRuntimeBuild'],symlinkResolutionSupported=False,mutationRuntimeBuild=session['mutationRuntimeBuild'],previousRejectedConsole=binding(ROOT/'artifacts/gpu-window-console-1.42-rejected.json'),staticBindings=4424)
 target.write_text(json.dumps(value,indent=2)+'\n')
 state=dict(schema=1,status='zipfs_provider_and_combined_native_session_verified_on_ps4',appVersion='1.44',runId=d['runId'],buildId=d['buildId'],consoleEvidence=binding(target),consoleReceipt=binding(a.receipt),packageSha256=d['packageSha256'],selectedCombinedAssertions=304,javaManagementChecks=19,zipfsAssertions=32,javaGLResult=s['javaGpu']['glResult'],acknowledgedFlips=s['window']['acknowledged']+s['javaWindow']['acknowledged']+s['javaStb']['acknowledged'],workerJoined=s['workerJoined'],vmDestroyCode=s['javaGpu']['destroyCode'],cleanExitUserConfirmed=True,zipfsVerifiedOnPs4=True,nativePlay=False,jitEnabled=False,publicBinaryRedistributionReady=False,remaining=['Actual Minecraft entry-point integration and remaining Java/native dependencies','DNS/TLS and secure entropy','Native launcher authentication, official installation and profile UI','Minecraft world/save/reload and Fabric','JIT, performance, stability and source/license release completion'])
 progress.write_text(json.dumps(state,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),progress=str(progress),checks=304)))
if __name__=='__main__':main()
