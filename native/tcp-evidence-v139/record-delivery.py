"""Derive TCP candidate progress only from a completed full-readback delivery."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/launcher-progress-tcp-1.39-delivered.json';assert not target.exists()
    inputs=[]
    def read(n):
        p=ROOT/'artifacts'/n;inputs.append(binding(p));return json.loads(p.read_text())
    d=read('gpu-window-delivery-1.39.json');p=read('gpu-java-package-1.39.json');s=read('gpu-java-window-build-1.39.json')
    native=read('nio-tcp-build-v1.json');ref=read('nio-tcp-reference-v1.json');probe=read('nio-tcp-java-probe-v1.json')
    wrapper=read('nio-tcp-java-session-reference-v1.json');link=read('gpu-stb-session-link-reference-1.39-v3.json');schema=read('gpu-window-schema-reference-1.39.json')
    prior=read('gpu-window-console-1.38-success.json')
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified']
    assert d['appVersion']=='1.39' and d['package']==p['package'] and d['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.39.json')
    assert d['buildId']==p['buildId']==s['buildId'] and p['status']=='native_java_gpu_experimental_package_structurally_validated'
    assert len(p['runtimePayloads'])==54 and p['sourceExecutable']==s['executable']==link['sourceExecutable']
    assert s['staticBindings']==4415 and link['actualJniMappingsVerified']==4415 and link['actualJniPointerRelocationsVerified']==8830 and link['checks']==72441
    assert native['addedBindingCount']==17 and native['bindingCount']==37 and ref['checks']==280 and ref['actualDesktopJniExecuted'] and ref['osBoundaryInjected']
    assert probe['expectedChecks']==wrapper['expectedChecks']==32 and len(wrapper['cases'])==4
    assert schema['checks']==987 and schema['tcpNegativeChecks']==50 and schema['selectorNegativeChecks']==50 and not schema['hardwarePositiveAccepted']
    assert prior['bsdSelectorAndPipeVerifiedOnPs4'] and prior['runId']=='1882680'
    stage=ROOT/'native/gpu/window-delivery-v139/stage-tcp-v5.py'
    assert d['stageValidation']['validator']==binding(stage)
    for key in ('preservedPackage','packageReadback'):
        assert d[key]['sha256']==d['package']['sha256'] and d[key]['bytes']==d['package']['bytes']
    assert binding(d['preservationIndex']['path'])==d['preservationIndex']
    index=json.loads(Path(d['preservationIndex']['path']).read_text())
    assert index['preservedFileCount']==len(index['files'])>=len(p['inputs']) and index['packageSha256']==d['package']['sha256']
    result=dict(schema=1,status='ipv4_tcp_channel_candidate_delivered_console_pending',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        appVersion='1.39',buildId=d['buildId'],package=d['package'],remotePackage=d['remotePackage'],transferVerified=True,
        delivery=binding(ROOT/'artifacts/gpu-window-delivery-1.39.json'),preservationIndex=d['preservationIndex'],
        selectedStageValidator=binding(stage),selectedStageGate=binding(ROOT/'native/gpu/window-delivery-v139/stb_gates_tcp_v4.py'),
        nativeBindingsAdded=17,existingBindingsPreserved=4398,actualJniMappings=4415,actualPointerRelocations=8830,
        nativeReferenceAssertions=280,javaFixtureChecks=32,wrapperReferenceCases=4,negativeSchemaCases=987,
        packageInputCount=len(p['inputs']),runtimePayloadCount=54,totalPayloadEntries=len(p['packageValidation']['files']),frozenInputCount=index['preservedFileCount'],
        previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.38-success.json'),previousAcceptedRun='1882680',
        consoleTested=False,targetTcpVerified=False,targetDnsVerified=False,targetTlsVerified=False,secureEntropyVerified=False,actualMinecraftStartupTested=False,nativePlay=False,
        sourceProvenanceStatus=p['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,reproducibleWholeStackSourceBuildEstablished=False,
        next='One manual launch with existing devices connected; no physical input exercise. Preserve raw logs immediately and validate exact run/exit evidence. No remote console control.',
        remaining=['PS4 Java IPv4 TCP/channel validation','DNS/TLS and secure entropy','Remaining game/platform dependencies',
                   'Native launcher, authenticated official installation','Actual Minecraft entry point, world/save/reload and Fabric','JIT/measured performance and complete source/license/release provenance'],
        inputs=[binding(__file__),*inputs],
        scope='Exact private candidate was fully validated, frozen and read back over FTP. PC source/JNI/compiled-ELF and host-loopback fixture evidence only. PS4 TCP success requires new raw evidence passing every old gate plus TCP32. Prior failures remain unchanged.')
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],report=str(target),remote=result['remotePackage'])))
if __name__=='__main__':main()
