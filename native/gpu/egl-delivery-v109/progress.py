"""Write a new capability snapshot without rewriting frozen console milestones."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]


def binding(path):
    path=Path(path).resolve()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    artifacts=ROOT/'artifacts'
    report=json.loads((artifacts/'launcher-progress-gpu-1.07.json').read_text())
    package=json.loads((artifacts/'gpu-egl-package-1.09.json').read_text())
    assert package['status']=='native_egl_experimental_package_structurally_validated' and package['consoleTested'] is False
    report['updatedUtc']=datetime.now(timezone.utc).isoformat()
    report['previousCapabilitySnapshot']=binding(artifacts/'launcher-progress-gpu-1.07.json')
    report['currentGpuPackage']=binding(artifacts/'gpu-egl-package-1.09.json')
    report['currentGpuCandidateVersion']='1.09'
    report['releaseBlockers'][0]='Native GPU OpenGL validation, presentation and Java GPU integration'
    report['gpuAccelerationScope']='Verified native offscreen Vulkan probe only; launcher/game GPU backend remains inactive'
    report['gpuInvestigation']['driverCallReachedScope']='Two GPU1.07 runs completed real GNM submission, fence wait, readback and cleanup.'
    report['gpuInvestigation']['nextCandidateVersion']='1.09 native Zink/EGL OpenGL correctness'
    report['gpuInvestigation']['historicalReceipt1_04']=report['gpuInvestigation'].pop('latestReceipt',None)
    report['nativeGpuOpenGLScenesVerified']=False
    report['openGLConformanceEstablished']=False
    report['pendingConsole']['nativeGpuOpenGL']=True
    report['pendingConsole']['javaOpenAL']=True
    report['newPcVerified'].update(nativeEglCore32CandidateStrictLinked=True,nativeEglPackageValidated=True,
        nativeEglReceiptNegativeChecks=150,realLwjglOpenALJavaProvider=True,openALJniProviderNativeStrictLinked=True)
    report['gpuInvestigation']['regression1_08']={
        'evidence':binding(artifacts/'gpu-egl-console-1.08-crashes.json'),
        'boundary':'before-vkEnumeratePhysicalDevices-count','eglCallReached':False,
        'nativeDispatchDefinitionsRestored':602,'crashCauseHardwareConfirmed':False}
    report['references']['gpu-egl-entrypoint-retention-reference-1.09.json']=binding(artifacts/'gpu-egl-entrypoint-retention-reference-1.09.json')
    report['nativeEglCandidate']={'appVersion':'1.09','buildId':package['buildId'],'package':package['package'],
        'platform':'EGL_PLATFORM_ORBIS_MESA','pbufferSize':[640,360],'framebufferSize':[640,360],
        'consoleTested':False,'hardwareOpenGLScenesVerified':False,'openGLConformanceEstablished':False,
        'videoOutPresented':False,'javaIntegrated':False,'nativePlay':False}
    for name,status in [('openal-lwjgl-java-build.json','compiled_java_orbis_openal_provider_and_probe'),
                       ('openal-lwjgl-native-build.json','compiled_and_strict_linked_orbis_openal_jni_provider'),
                       ('openal-lwjgl-java-reference.json','passed_real_java_lwjgl_openal_audioout_reference')]:
        value=json.loads((artifacts/name).read_text());assert value['status']==status and value['consoleTested'] is False
        report['references'][name]=binding(artifacts/name)
    report['javaOpenALScope']='Real LWJGL Java calls and OpenAL mixer passed PC tests with supplied typed AudioOut responses; combined embedded JVM, console execution and audibility pending.'
    delivery=artifacts/'gpu-egl-delivery-1.09.json'
    if delivery.is_file():
        value=json.loads(delivery.read_text());assert value['transferVerified'] is True and value['package']==package['package']
        report['currentGpuDelivery']=binding(delivery)
        report['nativeEglCandidate']['transferVerified']=True
        report['nativeEglCandidate']['remotePackage']=value['remotePackage']
    else:
        report['currentGpuDelivery']=None
        report['nativeEglCandidate']['transferVerified']=False
    report['scope']='Console Java/input/software-rendering and native Vulkan milestones are preserved; new EGL and OpenAL Java/native candidates have only their stated PC/build evidence. No gameplay, full conformance or performance claim.'
    target=artifacts/'launcher-progress-gpu-1.09.json'
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'capability_snapshot_written','report':str(target)}))


if __name__=='__main__':main()
