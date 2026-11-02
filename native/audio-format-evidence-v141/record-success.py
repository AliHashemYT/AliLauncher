"""Derive current capabilities from the original full1.41 console receipt."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
RECEIPT=None
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 import argparse
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--receipt',type=Path,required=True);args=parser.parse_args();RECEIPT=args.receipt.resolve()
 target=ROOT/'artifacts/gpu-window-console-1.41-success.json';progress=ROOT/'artifacts/launcher-progress-audio-format-1.41-success.json'
 assert not target.exists() and not progress.exists()
 d=json.loads(RECEIPT.read_text());assert d['status']=='passed_java_gpu_window_correctness' and d['appVersion']=='1.41' and d['runId']=='2087140'
 assert d['cleanExitUserConfirmed'] and not d['userReportedCrash']
 dp=ROOT/'artifacts/gpu-window-delivery-1.41.json';delivery=json.loads(dp.read_text());assert delivery['transferVerified'] and d['delivery']==binding(dp)
 assert d['buildId']==delivery['buildId'] and d['packageSha256']==delivery['package']['sha256']
 module=ROOT/'native/gpu/window-delivery-v141/record.py';spec=importlib.util.spec_from_file_location('actual138_success_reader',module);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 assert json.loads(Path(delivery['schemaReference']['path']).read_text())['validator']==binding(module)
 files={}
 for row in d['files']:
  assert binding(row['path'])==row
  files[Path(row['path']).name]=Path(row['path']).read_bytes()
 expected=reader.expected_identity(delivery,d['runId']);ops=reader.trace(files['v141-2087140-trace.jsonl'],expected);s=reader.summary(files['v141-2087140-summary.json'],expected)
 assert s==d['summary'] and files['v141-2087140-fault.json']==b''
 reader.identity(reader.strict_json(files['v141-2087140-driver.log'].splitlines()[0]),expected);reader.validate_success(s,ops)
 assert s['javaSelector']==dict(code=0,result=40,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
 assert s['javaTcp']==dict(code=0,result=32,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
 assert s['javaOptions']==dict(code=0,result=41,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
 assert s['javaXml']['result']==16 and s['minecraftLibraries']['checks']+s['minecraftSupport']['checks']==76
 assert [s['nioFilesystem'][k] for k in ('directoryChecks','streamChecks','cryptoChecks')]==[7,20,8]
 assert d['lastTraceRecord']==ops[-1]==dict(operation='shell-exit-request',stage=6,code=0)
 pp=Path(delivery['packageReport']['path']);assert binding(pp)==delivery['packageReport'];package=json.loads(pp.read_text())
 assert binding(package['sessionReport']['path'])==package['sessionReport']
 if d['classLoadDiagnostic']:assert binding(d['classLoadDiagnostic']['path'])==d['classLoadDiagnostic']
 prior=ROOT/'artifacts/gpu-window-console-1.40-success.json';old=json.loads(prior.read_text());assert old['runId']=='1692973' and old['bsdSelectorAndPipeVerifiedOnPs4'] and old['tcpTransportVerifiedOnPs4']
 p=ROOT/'artifacts/audio-format-java-session-reference-v1.json';probe=json.loads(p.read_text());assert probe['expectedChecks']==32 and len(probe['cases'])==4
 assert s['javaAudioFormat']==dict(code=0,result=32,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
 value=dict(schema=1,status='passed_native_audio_format_metadata_and_preserved_combined_session',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
  appVersion='1.41',runId=d['runId'],buildId=d['buildId'],packageSha256=d['packageSha256'],consoleReceipt=binding(RECEIPT),
  delivery=binding(dp),packageBuild=binding(pp),nativeBuild=package['sessionReport'],audioFormatProbe=binding(p),rawRecords=d['files'],summary=s,
  previousAcceptedConsole=binding(prior),oldFailureEvidence=binding(ROOT/'artifacts/gpu-window-console-1.36-partial.json'),
  libraryAssertions=76,nioAssertions=35,xmlAssertions=16,selectorAssertions=40,tcpAssertions=32,optionsAssertions=41,audioFormatAssertions=32,selectedCombinedAssertions=272,javaManagementChecks=19,
  bsdSelectorAndPipeVerifiedOnPs4=True,targetProvider='sun.nio.ch.KQueueSelectorProvider',selectorWakeupCleanupVerifiedInThisRun=True,
  cleanExitUserConfirmed=True,audibleToneConfirmed=False,consoleTested=True,loggingStabilityEstablished=False,
  dnsLookupVerifiedOnPs4=False,tcpTransportVerifiedOnPs4=True,socketOptionsVerifiedOnPs4=True,audioFormatMetadataVerifiedOnPs4=True,tlsVerifiedOnPs4=False,secureEntropyVerified=False,
  actualMinecraftStartupTested=False,nativePlay=False,openGLConformanceEstablished=False,gamePerformanceMeasured=False,
  sourceProvenanceStatus=package['sourceProvenanceStatus'],reproducibleSourceBuildEstablished=False,publicBinaryRedistributionReady=False,
  inputs=[binding(__file__),binding(module),binding(Path(delivery['schemaReference']['path']))],
  scope='Actual package/build/run-associated bytes satisfy every old gate plus32 source AudioFormat/Encoding metadata checks. The previous240 selected assertions, management19, GPU/input/PCM and clean VM shutdown pass in this run. This is sound metadata compatibility, not Java Sound device/mixer/decoder support. DNS/TLS/entropy, complete error races, repeated stability, game startup/JIT/performance and whole-stack reproducibility remain unverified.')
 target.write_text(json.dumps(value,indent=2)+'\n')
 pvalue=dict(schema=1,status='audio_format_and_combined_native_session_verified_on_ps4',appVersion='1.41',runId=d['runId'],buildId=d['buildId'],
  consoleEvidence=binding(target),consoleReceipt=binding(RECEIPT),packageSha256=d['packageSha256'],
  libraryAssertions=76,nioAssertions=35,xmlAssertions=16,selectorAssertions=40,tcpAssertions=32,optionsAssertions=41,audioFormatAssertions=32,selectedCombinedAssertions=272,javaManagementChecks=19,
  javaGLResult=s['javaGpu']['glResult'],acknowledgedFlips=s['window']['acknowledged']+s['javaWindow']['acknowledged']+s['javaStb']['acknowledged'],
  workerJoined=s['workerJoined'],vmDestroyCode=s['javaGpu']['destroyCode'],cleanExitUserConfirmed=True,
  bsdSelectorAndPipeVerifiedOnPs4=True,tcpTransportVerifiedOnPs4=True,socketOptionsVerifiedOnPs4=True,audioFormatMetadataVerifiedOnPs4=True,dnsLookupVerifiedOnPs4=False,tlsVerifiedOnPs4=False,secureEntropyVerified=False,nativePlay=False,
  sourceProvenanceStatus=package['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,
  remaining=['Remaining game-required Java classes and runtime error paths','DNS/TLS, secure entropy and remaining runtime dependencies','Native launcher integration and authenticated official installation','Actual Minecraft startup, world/save/reload and Fabric','JIT/performance and complete source/license/release provenance'],
  handoff=[binding(ROOT/'docs/java-audio-format-image-1.41.md'),binding(ROOT/'docs/native-audio-format-1.41-delivery.md')])
 progress.write_text(json.dumps(pvalue,indent=2)+'\n')
 print(json.dumps(dict(status=value['status'],report=str(target),progress=str(progress),checks=272)))
if __name__=='__main__':main()

