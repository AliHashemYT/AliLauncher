"""Publish a new capability snapshot, leaving historical milestones unchanged."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha}


def main():
    directory = ROOT/'artifacts'
    prior = directory/'launcher-progress-gpu-1.09.json'
    report = json.loads(prior.read_text())
    package_path = directory/'gpu-java-package-1.10.json'
    stage_path = directory/'gpu-java-delivery-1.10.json'
    package, delivery = [json.loads(p.read_text()) for p in (package_path, stage_path)]
    assert package['status'] == 'native_java_gpu_experimental_package_structurally_validated'
    assert package['consoleTested'] is False and delivery['transferVerified'] is True
    assert delivery['package'] == package['package'] and delivery['buildId'] == package['buildId']
    report.update(updatedUtc=datetime.now(timezone.utc).isoformat(), previousCapabilitySnapshot=binding(prior),
                  currentGpuPackage=binding(package_path), currentGpuDelivery=binding(stage_path),
                  currentGpuCandidateVersion='1.10', javaGpuIntegrationVerified=False,
                  gpuUserOutcome='GPU1.09 returned home; two retrieved real native OpenGL scene successes',
                  scope='Prior console Java/input/software-frame/native-GPU milestones retained. Java GPU1.10 is built, checked and delivered, pending actual console execution. Minecraft, performance, presentation and full GL conformance remain unverified.')
    report['newPcVerified'].update(javaGpuCombinedVmStrictLinked=True, javaGpuPackageValidated=True,
                                    javaGpuAdapterOwnershipChecks=102, javaGpuReceiptNegativeChecks=182,
                                    javaGpuNativeDispatchEntries=602, javaGpuJniEntries=4050)
    report['pendingConsole'].update(javaGpuOpenGL=True, gpuVideoOutPresentation=True)
    report['releaseBlockers'][0] = 'Actual Java/LWJGL GPU execution and VideoOut presentation'
    report['javaGpuCandidate'] = {'appVersion': '1.10', 'buildId': package['buildId'], 'package': package['package'],
                                 'remotePackage': delivery['remotePackage'], 'transferVerified': True,
                                 'nativeWorkerStackBytes': 8388608, 'javaThreadStackBytes': 8388608,
                                 'workerDeadlineSeconds': 120, 'jvmOwnsSignalSetup': True,
                                 'consoleTested': False, 'javaGpuIntegrationVerified': False,
                                 'videoOutPresented': False, 'nativePlay': False}
    for name in ('gpu-java-session-build-1.10.json', 'gpu-java-opengl-bridge-build.json',
                 'gpu-java-bridge-reference.json', 'gpu-java-schema-reference-1.10.json'):
        report['references'][name] = binding(directory/name)
    report['currentNativeGpuEvidence'] = binding(directory/'gpu-egl-console-1.09-success.json')
    report['nativePlay'] = False
    report['nativeMinecraftGameplayVerified'] = False
    report['minecraftGpuRendererVerified'] = False
    report['launcherGpuBackendActive'] = False
    target = directory/'launcher-progress-java-gpu-1.10.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': 'capability_snapshot_written', 'report': str(target)}))


if __name__ == '__main__':
    main()
