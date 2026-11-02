"""Derive socket-option candidate progress only from a completed full-readback delivery."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/launcher-progress-options-1.40-delivered.json';assert not target.exists()
    inputs=[]
    def read(n):
        p=ROOT/'artifacts'/n;inputs.append(binding(p));return json.loads(p.read_text())
    d=read('gpu-window-delivery-1.40.json');p=read('gpu-java-package-1.40.json');s=read('gpu-java-window-build-1.40.json')
    native=read('nio-socket-options-build-v1.json');ref=read('nio-socket-options-reference-v1.json');probe=read('nio-options-java-probe-v2.json')
    wrapper=read('nio-options-java-session-reference-v2.json');link=read('gpu-stb-session-link-reference-1.40-v3.json');schema=read('gpu-window-schema-reference-1.40.json')
    prior=read('gpu-window-console-1.39-success.json')
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified']
    assert d['appVersion']=='1.40' and d['package']==p['package'] and d['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.40.json')
    assert d['buildId']==p['buildId']==s['buildId'] and p['status']=='native_java_gpu_experimental_package_structurally_validated'
    assert len(p['runtimePayloads'])==55 and p['sourceExecutable']==s['executable']==link['sourceExecutable']
    assert s['staticBindings']==4417 and link['actualJniMappingsVerified']==4417 and link['actualJniPointerRelocationsVerified']==8834 and link['checks']==72449
    assert native['bindingCount']==2 and ref['checks']==255 and ref['actualDesktopJniExecuted'] and ref['osBoundaryInjected']
    assert probe['expectedChecks']==wrapper['expectedChecks']==41 and len(wrapper['cases'])==4
    assert probe['hostSocketsUsed'] and not probe['hostLoopbackUsed'] and not probe['externalNetworkUsed']
    assert wrapper['probeBuild']==s['optionsProbeBuild']==binding(ROOT/'artifacts/nio-options-java-probe-v2.json')
    assert s['optionsSessionReference']==binding(ROOT/'artifacts/nio-options-java-session-reference-v2.json')
    assert schema['checks']==1037 and schema['optionNegativeChecks']==50 and schema['selectorNegativeChecks']==50 and not schema['hardwarePositiveAccepted']
    assert prior['bsdSelectorAndPipeVerifiedOnPs4'] and prior['tcpTransportVerifiedOnPs4'] and prior['runId']=='2039454'
    stage=ROOT/'native/gpu/window-delivery-v140/stage-options-v6.py'
    assert d['stageValidation']['validator']==binding(stage)
    for key in ('preservedPackage','packageReadback'):
        assert d[key]['sha256']==d['package']['sha256'] and d[key]['bytes']==d['package']['bytes']
    assert binding(d['preservationIndex']['path'])==d['preservationIndex']
    index=json.loads(Path(d['preservationIndex']['path']).read_text())
    assert index['preservedFileCount']==len(index['files'])>=len(p['inputs']) and index['packageSha256']==d['package']['sha256']
    result=dict(schema=1,status='socket_option_candidate_delivered_console_pending',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        appVersion='1.40',buildId=d['buildId'],package=d['package'],remotePackage=d['remotePackage'],transferVerified=True,
        delivery=binding(ROOT/'artifacts/gpu-window-delivery-1.40.json'),preservationIndex=d['preservationIndex'],
        selectedStageValidator=binding(stage),selectedStageGate=binding(ROOT/'native/gpu/window-delivery-v140/stb_gates_options_v5.py'),
        nativeBindingsAdded=2,existingBindingsPreserved=4415,actualJniMappings=4417,actualPointerRelocations=8834,
        nativeReferenceAssertions=255,javaFixtureChecks=41,wrapperReferenceCases=4,negativeSchemaCases=1037,
        packageInputCount=len(p['inputs']),runtimePayloadCount=55,totalPayloadEntries=len(p['packageValidation']['files']),frozenInputCount=index['preservedFileCount'],
        previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.39-success.json'),previousAcceptedRun='2039454',
        consoleTested=False,targetSocketOptionsVerified=False,targetTcpVerifiedInThisCandidate=False,targetDnsVerified=False,targetTlsVerified=False,secureEntropyVerified=False,actualMinecraftStartupTested=False,nativePlay=False,
        sourceProvenanceStatus=p['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,reproducibleWholeStackSourceBuildEstablished=False,
        next='One manual launch with existing devices connected; no physical input exercise. Preserve raw logs immediately and validate exact run/exit evidence. No remote console control.',
        remaining=['PS4 Java socket-option validation','DNS/TLS and secure entropy','Remaining game/platform dependencies',
                   'Native launcher, authenticated official installation','Actual Minecraft entry point, world/save/reload and Fabric','JIT/measured performance and complete source/license/release provenance'],
        inputs=[binding(__file__),*inputs],
        scope='Exact private candidate was fully validated, frozen and read back over FTP. PC source/JNI/compiled-ELF and host-socket fixture evidence only. PS4 socket-option success requires new raw evidence passing every old gate plus option41. Prior failures remain unchanged.')
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],report=str(target),remote=result['remotePackage'])))
if __name__=='__main__':main()
