"""Reuse platform/frame emulator guards and add STB/PCM scope checks."""
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
CHECKS = 118

def driver():
    path = ROOT / 'native/lwjgl/glfw/devices/test-console-1.39.py'
    spec = importlib.util.spec_from_file_location('frame_emulator_generator', path)
    frame = importlib.util.module_from_spec(spec); spec.loader.exec_module(frame)
    text = frame.driver().replace('1.39', '1.40')
    text = text.replace('native/lwjgl/glfw/devices/test-console-1.40.py', 'native/lwjgl/stb/test-console-1.40.py')
    text = text.replace("len(results['checks'])!=106", f"len(results['checks'])!={CHECKS}")
    text = text.replace("'checksPassed':106", f"'checksPassed':{CHECKS}").replace("'checks':106", f"'checks':{CHECKS}")
    text = text.replace("    for key in ('coreJar','glJar','probeJar'):report[key]=baseline[key]",
                        "    baseline['coreJar']=report['newCoreJar']\n    for key in ('coreJar','glJar','probeJar'):report[key]=baseline[key]")
    anchor = "    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')"
    extra = '''    guards+="""
$checks['java_stb_pending']=$capabilities.probes.javaStb.status -eq 'pending' -and $capabilities.probes.javaStb.javaStbVerified -eq $false -and $capabilities.probes.javaStb.nativePlay -eq $false
$checks['java_stb_no_invocation']=!$logText.Contains('STB system class loader begin') -and !$logText.Contains('STB actual Java image calls begin')
$checks['java_stb_fixture_hash']=(Get-FileHash -LiteralPath (Join-Path $BuildDirectory 'package/runtime/ps4-java-stb-probe.jar')).Hash.ToLowerInvariant() -eq $buildEvidence.stbRunnerBuild.fixtureJar.sha256
$checks['java_stb_module_hash']=(Get-FileHash -LiteralPath (Join-Path $BuildDirectory 'package/runtime/lwjgl-orbis-stb-3.3.1.jar')).Hash.ToLowerInvariant() -eq $buildEvidence.stbJavaBuild.stbJar.sha256
$checks['java_stb_core_hash']=(Get-FileHash -LiteralPath (Join-Path $BuildDirectory 'package/runtime/lwjgl-orbis-core-3.3.1.jar')).Hash.ToLowerInvariant() -eq $buildEvidence.stbJavaBuild.coreJar.sha256 -and $buildEvidence.stbRunnerBuild.allCoreJarChecksumsUpdated -eq $true -and $buildEvidence.stbRunnerBuild.previousFrameWorkerPreserved -eq $true
$checks['java_stb_registry']=$buildEvidence.actualStbRuntimeBuild.staticBindings -eq 4276 -and $buildEvidence.actualStbRuntimeBuild.baselineBindingsPreserved -eq 4060 -and $buildEvidence.actualStbRuntimeBuild.preservedVmMembers -eq 503 -and $buildEvidence.actualStbRuntimeBuild.registryCapacity -eq 8192
$checks['java_stb_real_jni_reference']=$buildEvidence.stbRunnerReference.actualResult -eq 255 -and $buildEvidence.stbRunnerReference.actualCreateCode -eq 0 -and $buildEvidence.stbRunnerReference.actualDestroyCode -eq 0 -and $buildEvidence.stbRunnerReference.injectedSuccessJava -eq $false -and $buildEvidence.stbRunnerReference.realJniRunnerExecuted -eq $true
$checks['java_stb_java_reference']=$buildEvidence.stbJavaReference.actualResult -eq 255 -and $buildEvidence.stbJavaReference.checks -ge 648 -and $buildEvidence.stbJavaReference.actualJavaExecuted -eq $true -and $buildEvidence.stbJavaReference.actualJniExecuted -eq $true -and $buildEvidence.stbJavaReference.injectedSuccessJava -eq $false
$checks['java_stb_registry_reference']=$buildEvidence.stbRegistryReference.checks -ge 16662 -and $buildEvidence.stbRegistryReference.staticBindingsVerified -eq 4276 -and $buildEvidence.stbRegistryReference.productionRegistryExecuted -eq $true -and $buildEvidence.stbRegistryReference.actualTargetJniExecuted -eq $false
$checks['audio_pcm_pending']=$capabilities.probes.audioPcm.attempted -eq $false -and $capabilities.probes.audioPcm.hardwareSource -eq $false -and $capabilities.probes.audioPcm.audioOutPcmSubmitted -eq $false -and $capabilities.probes.audioPcm.audibleToneConfirmed -eq $false -and $capabilities.probes.audioPcm.javaOpenALVerified -eq $false -and $logText.Contains('Audio PCM requires hardware - emulator does not submit audio') -and !$logText.Contains('Audio PCM native open')
$checks['audio_pcm_actual_sdk_reference']=$buildEvidence.audioReference.checks -ge 2149 -and $buildEvidence.audioReference.productionPcmAdapterExecuted -eq $true -and $buildEvidence.audioReference.typedSdkFirmwareResponsesSupplied -eq $true -and $buildEvidence.audioReference.realThreadOwnershipTested -eq $true -and $buildEvidence.audioReference.canaryAndPendingBufferLifetimeTested -eq $true -and $buildEvidence.audioReference.audioOutPcmSubmitted -eq $false -and $buildEvidence.audioReference.javaOpenALVerified -eq $false
$checks['stb_pcm_play_locked']=$buildEvidence.javaStbVerified -eq $false -and $buildEvidence.audioOutPcmSubmitted -eq $false -and $buildEvidence.javaOpenALVerified -eq $false -and $buildEvidence.stbJavaBuild.completeLwjglRuntime -eq $false -and $buildEvidence.stbJavaReference.truetypeGlyphRenderingVerified -eq $false
"""
'''
    if text.count(anchor) != 1:
        raise ValueError('Unexpected emulator STB insertion')
    text = text.replace(anchor, extra + anchor)
    text = text.replace('106 guarded emulator checks;', '118 guarded emulator checks;')
    text = text.replace("'consoleTested':False,'nativePlay':False,", "'consoleTested':False,'nativePlay':False,'javaStbVerified':False,'audioOutPcmSubmitted':False,'javaOpenALVerified':False,")
    return text

def main():
    out = Path('D:/PS4-Java-Builds/emulator-stb-driver') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    script = out / 'test-console-generated.py'
    script.write_text(driver())
    subprocess.run(['python', str(script)], check=True)

if __name__ == '__main__':
    main()
