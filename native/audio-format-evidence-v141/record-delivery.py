"""Derive pending1.41 capabilities only after full package upload/readback."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def main():
    target=ROOT/'artifacts/launcher-progress-audio-format-1.41-delivered.json';assert not target.exists()
    inputs=[binding(__file__)]
    def read(name):p=ROOT/'artifacts'/name;inputs.append(binding(p));return json.loads(p.read_text())
    d=read('gpu-window-delivery-1.41.json');p=read('gpu-java-package-1.41.json');s=read('gpu-java-window-build-1.41.json');image=read('java-audio-format-image-v2.json');vm=read('hotspot-audio-format-vm-v1.json')
    subset=read('java-audio-format-subset-v2.json');jni=read('audio-format-java-session-reference-v1.json');link=read('gpu-stb-session-link-reference-1.41-v3.json');schema=read('gpu-window-schema-reference-1.41.json');prior=read('gpu-window-console-1.40-success.json')
    assert d['status']=='uploaded_native_java_gpu_probe_frozen_and_readback_verified' and d['transferVerified'] and d['appVersion']=='1.41'
    assert d['package']==p['package'] and d['packageReport']==binding(ROOT/'artifacts/gpu-java-package-1.41.json') and d['buildId']==p['buildId']==s['buildId']
    assert p['status']=='native_java_gpu_experimental_package_structurally_validated' and p['sourceExecutable']==s['executable']==link['sourceExecutable']
    assert len(p['runtimePayloads'])==56 and s['staticBindings']==link['actualJniMappingsVerified']==4417 and link['actualJniPointerRelocationsVerified']==8834 and link['checks']==72451
    assert image['runtimeImage']==s['runtimeImage']==vm['runtimeImage'] and image['probeChecks']==subset['fixtureChecks']==jni['expectedChecks']==32
    assert image['imageAudit']==dict(status='passed',preservedResources=9357,jlinkMetadataClasses=2,changedDesktopDescriptors=1,addedSourceClasses=2)
    assert image['independentlyLinkedImagesIdentical'] and image['negativeImageCases']==2 and not image['hostClassesCopied'] and not image['loaderMapChanged'] and image['newNativeBindings']==0
    assert vm['preservedTargetMembers']==509 and vm['changedTargetMembers']==1 and s['activeJvmArchive']==vm['hotspotArchive']
    assert len(jni['cases'])==4 and jni['localFramesClosed'] and jni['duplicateInvocationRejected'] and jni['exceptionMessagesExcluded']
    assert schema['checks']==1087 and schema['audioFormatNegativeChecks']==50 and schema['optionNegativeChecks']==50 and not schema['hardwarePositiveAccepted']
    assert prior['runId']=='1692973' and prior['socketOptionsVerifiedOnPs4'] and prior['selectedCombinedAssertions']==240
    stage=ROOT/'native/gpu/window-delivery-v141/stage-audio-format-v8.py';assert d['stageValidation']['validator']==binding(stage)
    for key in ('preservedPackage','packageReadback'):assert d[key]['sha256']==d['package']['sha256'] and d[key]['bytes']==d['package']['bytes']
    assert binding(d['preservationIndex']['path'])==d['preservationIndex'];index=json.loads(Path(d['preservationIndex']['path']).read_text())
    assert index['packageSha256']==d['package']['sha256'] and index['preservedFileCount']==len(index['files'])>=len(p['inputs'])
    result=dict(schema=1,status='audio_format_image_candidate_delivered_console_pending',recordedAtUtc=datetime.now(timezone.utc).isoformat(),appVersion='1.41',buildId=d['buildId'],
        package=d['package'],remotePackage=d['remotePackage'],transferVerified=True,delivery=binding(ROOT/'artifacts/gpu-window-delivery-1.41.json'),preservationIndex=d['preservationIndex'],
        selectedStageValidator=binding(stage),selectedStageGate=binding(ROOT/'native/gpu/window-delivery-v141/stb_gates_audio_format_v7.py'),imageBuild=s['audioFormatImageBuild'],vmBuild=s['audioFormatVmBuild'],
        newSourceClasses=2,preservedImageResources=9357,preservedVmMembers=509,vmMembersChanged=1,newNativeBindings=0,totalJniMappings=4417,totalPointerRelocations=8834,javaFixtureChecks=32,wrapperReferenceCases=4,negativeSchemaChecks=1087,
        packageInputCount=len(p['inputs']),runtimePayloadCount=56,totalPayloadEntries=len(p['packageValidation']['files']),frozenInputCount=index['preservedFileCount'],previousAcceptedConsole=binding(ROOT/'artifacts/gpu-window-console-1.40-success.json'),
        consoleTested=False,audioFormatVerifiedOnPs4=False,fullJavaDesktopImplemented=False,actualMinecraftStartupTested=False,nativePlay=False,jitEnabled=False,gamePerformanceMeasured=False,
        sourceProvenanceStatus=p['sourceProvenanceStatus'],publicBinaryRedistributionReady=False,reproducibleWholeStackSourceBuildEstablished=False,inputs=inputs,
        next='One manual automatic launch; no keyboard/mouse exercise or console control. Preserve actual build/run logs and require all old gates plus audio-format32 before accepting target success.',
        scope='Compiled/source/host fixture and package delivery evidence only. No PS4 AudioFormat, game Ogg decoding, sampled-audio device backend, full desktop, game/JIT/performance result. Existing official library fixture remains private.')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(target),remote=d['remotePackage'])))

if __name__=='__main__':main()
