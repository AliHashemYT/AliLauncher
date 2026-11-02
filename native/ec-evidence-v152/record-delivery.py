"""Summarize an actual verified1.52 delivery without claiming console execution."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]

def binding(path):
    p=Path(path).resolve()
    with p.open('rb') as file:digest=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=digest)

def main():
    target=ROOT/'artifacts/launcher-progress-entry-1.52-delivered.json';assert not target.exists()
    source=ROOT/'artifacts/gpu-window-delivery-1.52.json';d=json.loads(source.read_text())
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified'] and d['appVersion']=='1.52' and not d['consoleTested'] and not d['nativePlay']
    assert d['remotePackage']=='/data/pkg/PS4-Java-GPU-Probe-1.52.pkg'
    for key in ('package','packageReport','preservationIndex','preservedPackage','packageReadback','schemaReference'):assert binding(d[key]['path'])=={k:d[key][k] for k in ('path','bytes','sha256')}
    assert d['packageReadback']['remote']==d['remotePackage']
    for key in ('preservedPackage','packageReadback'):assert d[key]['bytes']==d['package']['bytes'] and d[key]['sha256']==d['package']['sha256']
    package=json.loads(Path(d['packageReport']['path']).read_text());assert package['buildId']==d['buildId'] and package['package']==d['package'] and len(package['runtimePayloads'])==60
    assert binding(package['sessionReport']['path'])==package['sessionReport'];session=json.loads(Path(package['sessionReport']['path']).read_text())
    assert session['entryExpectedChecks']==8 and session['entryHeapMiB']==128 and session['staticBindings']==4424
    setup=json.loads(Path(session['networkPrerequisiteReference']['path']).read_text());assert binding(session['networkPrerequisiteReference']['path'])==session['networkPrerequisiteReference'] and setup['caseCount']==21 and setup['nativeNetworkPoolBytes']==262144 and setup['nonzeroInitPreventsDns'] and not setup['nativeNetTermCalled']
    vm=json.loads(Path(session['heapVmBuild']['path']).read_text());assert binding(session['heapVmBuild']['path'])==session['heapVmBuild'] and vm['maxHeapMiB']==128 and vm['maxRamPolicyMiB']==256 and vm['preservedTargetMembers']==508 and vm['changedTargetMembers']==2
    ec=json.loads(Path(session['ecSessionReference']['path']).read_text());assert binding(session['ecSessionReference']['path'])==session['ecSessionReference'] and ec['expectedChecks']==session['ecExpectedChecks']==26 and not ec['randomFallbackAllowed']
    ecvm=json.loads(Path(session['ecVmBuild']['path']).read_text());assert binding(session['ecVmBuild']['path'])==session['ecVmBuild'] and ecvm['changedTargetMembers']==1 and ecvm['preservedTargetMembers']==509 and ecvm['runtimeImage']==session['runtimeImage']
    proof=d['stageValidation'];assert proof['status']=='passed_native_java_gpu_package_validation' and proof['completeSessionSourceClosureReverified'] and proof['selfOelfTlsLifecycleVerified'] and proof['receiptSchemaChecks']==1203
    index=json.loads(Path(d['preservationIndex']['path']).read_text());assert index['packageSha256']==d['package']['sha256'] and index['packageReportSha256']==d['packageReport']['sha256']
    external=ROOT/'artifacts/minecraft-entry-client-delivery-v1.json';client=json.loads(external.read_text());assert client['transferVerified'] and client['sourceClient']==session['entryClient'] and client['remote']==session['entryClientTarget'] and binding(client['readback']['path'])==client['readback']
    accepted=ROOT/'artifacts/gpu-window-console-1.51-success.json';prior=json.loads(accepted.read_text());assert prior['selectedCombinedAssertions']==332 and prior['cleanExitUserConfirmed']
    value=dict(schema=1,status='source_ec_candidate_delivered_console_run_pending',recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.52',buildId=d['buildId'],packageSha256=d['package']['sha256'],packageBytes=d['package']['bytes'],delivery=binding(source),packageBuild=d['packageReport'],preservationIndex=d['preservationIndex'],sourceFileCount=len(index['files']),runtimePayloads=60,ecExpectedChecks=26,ecImageBuild=session['ecImageBuild'],ecVmBuild=session['ecVmBuild'],nativeNetworkPoolBytes=262144,nativeSetupConsoleTested=False,sourceClosureReverified=True,schemaChecks=1203,priorAcceptedConsole=binding(accepted),separateClientDelivery=binding(external),entryExpectedChecks=8,javaHeapMiB=128,consoleTested=False,actualMinecraftGameStartupTested=False,nativePlay=False,jitEnabled=False,publicBinaryRedistributionReady=False,inputs=[binding(__file__)],nextAction='Manual install and automatic run, then exact-build/run FTP receipt. No physical input exercise.',scope='Actual validated/frozen/readback-verified private candidate and separate exact client, with1.51 retained as the accepted baseline. No1.52 EC runtime, game/world, authentication, JIT or performance claim.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],report=str(target),packageSha256=d['package']['sha256'])))
if __name__=='__main__':main()
