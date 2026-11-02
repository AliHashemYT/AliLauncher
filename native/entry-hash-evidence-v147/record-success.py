"""Derive entry compatibility only from an actual complete1.47 console receipt."""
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
    target=ROOT/'artifacts/gpu-window-console-1.47-success.json';progress=ROOT/'artifacts/launcher-progress-entry-1.47-success.json';assert not target.exists() and not progress.exists()
    d=json.loads(a.receipt.read_text());assert d['status']=='passed_java_gpu_window_correctness' and d['appVersion']=='1.47' and d['cleanExitUserConfirmed'] and not d['userReportedCrash']
    path=ROOT/'artifacts/gpu-window-delivery-1.47.json';delivery=json.loads(path.read_text());assert d['delivery']==binding(path) and delivery['transferVerified'] and d['buildId']==delivery['buildId'] and d['packageSha256']==delivery['package']['sha256']
    module=ROOT/'native/gpu/window-delivery-v147/record.py';spec=importlib.util.spec_from_file_location('actual145_entry_receipt',module);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    assert json.loads(Path(delivery['schemaReference']['path']).read_text())['validator']==binding(module)
    files={}
    for row in d['files']:
        assert binding(row['path'])==row;files[Path(row['path']).name]=Path(row['path']).read_bytes()
    prefix='v147-'+d['runId'];expected=r.expected_identity(delivery,d['runId']);ops=r.trace(files[prefix+'-trace.jsonl'],expected);s=r.summary(files[prefix+'-summary.json'],expected)
    assert s==d['summary'] and files[prefix+'-fault.json']==b'';r.identity(r.strict_json(files[prefix+'-driver.log'].splitlines()[0]),expected);r.validate_success(s,ops)
    assert s['javaMinecraftEntry']==dict(code=0,result=8,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')
    assert d['lastTraceRecord']==ops[-1]==dict(operation='shell-exit-request',stage=6,code=0)
    assert [x['javaStage'] for x in ops if x.get('javaStage','').startswith('Zero runtime gate ')]==['Zero runtime gate '+str(n) for n in range(1,11)]
    pp=Path(delivery['packageReport']['path']);assert binding(pp)==delivery['packageReport'];package=json.loads(pp.read_text());assert binding(package['sessionReport']['path'])==package['sessionReport']
    session=json.loads(Path(package['sessionReport']['path']).read_text());assert session['staticBindings']==4424 and session['entryExpectedChecks']==8 and session['entryHeapMiB']==128
    vm=json.loads(Path(session['heapVmBuild']['path']).read_text());assert binding(session['heapVmBuild']['path'])==session['heapVmBuild'] and vm['maxHeapMiB']==128 and vm['maxRamPolicyMiB']==256 and vm['preservedTargetMembers']==508 and vm['changedTargetMembers']==2 and vm['hotspotArchive']==session['activeJvmArchive']
    reference=json.loads(Path(session['entryProbeReference']['path']).read_text());assert binding(session['entryProbeReference']['path'])==session['entryProbeReference'] and reference['expectedMissingOptions']==['accessToken','version'] and reference['officialClient']==session['entryClient']
    external=ROOT/'artifacts/minecraft-entry-client-delivery-v1.json';client=json.loads(external.read_text());assert client['transferVerified'] and client['sourceClient']==session['entryClient'] and client['remote']==session['entryClientTarget'] and binding(client['readback']['path'])==client['readback']
    assert all(row['originalCompiledBinding']!=session['entryClient'] for row in package['runtimePayloads'].values())
    prior=ROOT/'artifacts/gpu-window-console-1.44-success.json';old=json.loads(prior.read_text());assert old['selectedCombinedAssertions']==304 and old['zipfsProviderVerifiedOnPs4']
    value=dict(schema=1,status='passed_native_official_client_entry_argument_rejection_and_preserved_session',recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.47',runId=d['runId'],buildId=d['buildId'],packageSha256=d['packageSha256'],consoleReceipt=binding(a.receipt),delivery=binding(path),packageBuild=binding(pp),nativeBuild=package['sessionReport'],externalClientDelivery=binding(external),previousAcceptedConsole=binding(prior),rawRecords=d['files'],summary=s,selectedCombinedAssertions=312,previousSelectedAssertions=304,entryAssertions=8,javaManagementChecks=19,officialClientEntryValidationVerifiedOnPs4=True,expectedMissingOptions=['accessToken','version'],clientPackaged=False,credentialsUsed=False,cleanExitUserConfirmed=True,consoleTested=True,actualMinecraftGameStartupTested=False,worldStarted=False,fabricTested=False,nativePlay=False,jitEnabled=False,gamePerformanceMeasured=False,dnsLookupVerifiedOnPs4=False,tlsVerifiedOnPs4=False,secureEntropyVerified=False,reproducibleSourceBuildEstablished=False,publicBinaryRedistributionReady=False,sourceProvenanceStatus=package['sourceProvenanceStatus'],inputs=[binding(__file__),binding(module),binding(ROOT/'docs/native-gpu-stb-1.47.md')],scope='The exact isolated official client reached its required-option rejection under native Zero and the prior304 selected Java assertions plus GPU/input/PCM/VM cleanup passed. This is not successful game startup or authentication and supplies no credentials or world arguments.')
    value.update(nativeEntryHashRecomputedDuringJavaInvocation=True,entryCheckpointCount=8,previousIncompleteConsole=binding(ROOT/'artifacts/gpu-window-console-1.46-rejected.json'))
    value.update(nativeHeap128StartupVerifiedOnPs4=True,nativeBoundedMapping128VerifiedOnPs4=True,heapVmBuild=session['heapVmBuild'],previousRejectedConsole=binding(ROOT/'artifacts/gpu-window-console-1.45-rejected.json'))
    target.write_text(json.dumps(value,indent=2)+'\n')
    state=dict(schema=1,status='official_client_entry_argument_validation_verified_on_ps4',appVersion='1.47',runId=d['runId'],buildId=d['buildId'],consoleEvidence=binding(target),consoleReceipt=binding(a.receipt),selectedCombinedAssertions=312,javaManagementChecks=19,entryAssertions=8,cleanExitUserConfirmed=True,nativePlay=False,jitEnabled=False,remaining=['Authenticated client launch configuration and remaining Java/native dependencies','DNS/TLS and secure entropy','Native launcher official installation, profiles and account UI','Minecraft world/save/reload and Fabric','JIT, performance, stability and source/license release completion'])
    progress.write_text(json.dumps(state,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),progress=str(progress))))
if __name__=='__main__':main()
