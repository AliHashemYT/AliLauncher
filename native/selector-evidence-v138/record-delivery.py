"""Derive a console-pending progress record only after complete verified delivery."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/launcher-progress-selector-1.38-delivered.json';assert not target.exists()
    inputs=[]
    def read(n):
        p=ROOT/'artifacts'/n;inputs.append(binding(p));return json.loads(p.read_text())
    d=read('gpu-window-delivery-1.38.json');p=read('gpu-java-package-1.38.json');s=read('gpu-java-window-build-1.38.json')
    native=read('nio-selector-build-v1.json');ref=read('nio-selector-reference-v1.json');probe=read('nio-selector-java-probe-v2.json')
    wrapper=read('nio-selector-java-session-reference-v2.json');wake=read('nio-selector-wakeup-deadlines-v2.json')
    link=read('gpu-stb-session-link-reference-1.38-v3.json');schema=read('gpu-window-schema-reference-1.38.json')
    prior=read('gpu-window-console-1.37-success.json');failed=read('gpu-window-console-1.36-partial.json')
    correction=read('selector-stage-preflight-rejection-v138.json');preflight=read('selector-stage-metadata-preflight-v138-v2.json')
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified']
    assert d['appVersion']=='1.38' and d['package']==p['package'] and d['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.38.json')
    assert d['buildId']==p['buildId']==s['buildId']=='1e578b23-0740-405d-9176-ccfe0ed32a33'
    assert d['package']['bytes']==540147712 and d['package']['sha256']=='cc5142c2de39b71be8da6a0f8e2bc87ef6e6944c7ae414dabee47d539de3fb9f'
    assert p['status']=='native_java_gpu_experimental_package_structurally_validated' and len(p['inputs'])==22183
    assert len(p['runtimePayloads'])==53 and len(p['packageValidation']['files'])==475
    assert p['sourceExecutable']==s['executable']==link['sourceExecutable']
    assert s['staticBindings']==4398 and link['actualJniMappingsVerified']==4398 and link['actualJniPointerRelocationsVerified']==8796 and link['checks']==72389
    assert native['bindingCount']==20 and ref['checks']==273 and ref['actualDesktopJniExecuted'] and ref['osBoundaryInjected']
    assert probe['expectedChecks']==wrapper['expectedChecks']==40 and len(wrapper['cases'])==4 and len(wake['cases'])==2 and wake['productionSourceUnchanged']
    assert schema['checks']==937 and schema['selectorNegativeChecks']==50 and not schema['hardwarePositiveAccepted']
    assert not preflight['fullRecordedFileClosureVerified'] and preflight['preflightCacheUsedForUpload'] is False and correction['packageChanged'] is False
    assert prior['xmlVerifiedOnPs4'] and prior['runId']=='2013879' and not failed['fullSuccess']
    stage=ROOT/'native/gpu/window-delivery-v138/stage-selector-v4.py'
    assert d['stageValidation']['validator']==binding(stage)
    for key in ('preservedPackage','packageReadback'):
        assert d[key]['sha256']==d['package']['sha256'] and d[key]['bytes']==d['package']['bytes']
    index=json.loads(Path(d['preservationIndex']['path']).read_text())
    assert binding(d['preservationIndex']['path'])==d['preservationIndex']
    assert index['preservedFileCount']==len(index['files'])>=22183 and index['packageSha256']==d['package']['sha256']
    result=dict(schema=1,status='bsd_selector_pipe_candidate_delivered_console_pending',recordedAtUtc=datetime.now(timezone.utc).isoformat(),
        appVersion='1.38',buildId=d['buildId'],package=d['package'],remotePackage=d['remotePackage'],transferVerified=True,
        delivery=binding(ROOT/'artifacts/gpu-window-delivery-1.38.json'),preservationIndex=d['preservationIndex'],
        selectedStageValidator=binding(stage),selectedStageGate=binding(ROOT/'native/gpu/window-delivery-v138/stb_gates_selector_v3.py'),
        nativeBindingsAdded=20,existingBindingsPreserved=4378,actualJniMappings=4398,actualPointerRelocations=8796,
        nativeReferenceAssertions=273,javaFixtureChecks=40,wrapperReferenceCases=4,lostWakeupMutationsRejected=2,negativeSchemaCases=937,
        packageInputCount=22183,runtimePayloadCount=53,totalPayloadEntries=475,frozenInputCount=index['preservedFileCount'],
        previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.37-success.json'),previousAcceptedRun='2013879',
        oldFailedRunsPreserved=[r['runId'] for r in failed['runs']],consoleTested=False,selectorVerifiedOnPs4=False,
        targetTcpVerified=False,targetDnsVerified=False,targetTlsVerified=False,secureEntropyVerified=False,actualMinecraftStartupTested=False,nativePlay=False,
        sourceProvenanceStatus=p['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,reproducibleWholeStackSourceBuildEstablished=False,
        next='One manual launch with existing devices connected; no physical input exercise. Preserve raw logs immediately and validate exact run/exit evidence. No remote console control.',
        remaining=['PS4 selector/pipe/wakeup validation','Real Java TCP/DNS/TLS and secure entropy','Remaining game/platform dependencies',
                   'Native launcher, authenticated official installation','Actual Minecraft entry point, world/save/reload and Fabric','JIT/measured performance and complete source/license/release provenance'],
        inputs=[binding(__file__),*inputs],
        scope='Exact private candidate was fully validated, frozen and read back over FTP. PC source/JNI/compiled-ELF and fixture-logic evidence only; genuine BSD selector success requires a new console receipt satisfying every unchanged GPU/input/audio/XML/shutdown gate plus selector40. Old failures remain unchanged.')
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],report=str(target),remote=result['remotePackage'])))
if __name__=='__main__':main()

