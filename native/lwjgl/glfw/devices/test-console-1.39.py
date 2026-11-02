"""Emulator guards for 1.39; hardware presentation is never inferred here."""
from datetime import datetime, timezone
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
CHECKS = 106


def driver():
    # Preserve the original 95 platform, VM and Java GLFW guards. Reuse the
    # original generator as source, without executing its emulator process.
    outer = (ROOT/'native/lwjgl/glfw/test-console-1.35.py').read_text()
    start = outer.index('    original=ROOT/')
    end = outer.index("    out=Path('D:/PS4-Java-Builds/emulator-glfw-driver')")
    namespace = {'ROOT': ROOT}
    exec('\n'.join(line[4:] if line.startswith('    ') else line
                   for line in outer[start:end].splitlines()), namespace)
    text = namespace['text'].replace('1.35', '1.39')
    text = text.replace("len(results['checks'])!=95", f"len(results['checks'])!={CHECKS}")
    text = text.replace("'checksPassed':95", f"'checksPassed':{CHECKS}")
    text = text.replace("'checks':95", f"'checks':{CHECKS}")
    text = text.replace('native/lwjgl/glfw/test-console-1.39.py',
                        'native/lwjgl/glfw/test-console-1.35.py')
    anchor = "    baseline=json.loads(Path(report['baselineCandidate']['path']).read_text())"
    if text.count(anchor) != 1:
        raise ValueError('Unexpected fixture baseline anchor')
    text = text.replace(anchor, anchor+"\n    while 'coreJar' not in baseline:baseline=json.loads(Path(baseline['baselineCandidate']['path']).read_text())")
    anchor = "    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')"
    extra = '''    guards+="""
$checks['native_usb_callbacks_pending']=$null -ne $capabilities -and $capabilities.probes.nativeInput.physicalWasdObserved -eq $false -and $capabilities.probes.nativeInput.physicalMouseObserved -eq $false -and $capabilities.probes.nativeInput.keyCallbacks -eq 0 -and $capabilities.probes.nativeInput.pointerCallbacks -eq 0
$checks['native_usb_java_input_pending']=$capabilities.probes.nativeInput.javaInputVerified -eq $false -and $capabilities.probes.nativeInput.nativePlay -eq $false
$checks['native_usb_requires_hardware']=$logText.Contains('native USB input requires physical hardware') -and !$logText.Contains('USB sceKeyboardOpen') -and !$logText.Contains('USB sceMouseOpen')
$checks['native_usb_actual_callback_reference']=$buildEvidence.hidReference.callbackChecks -ge 37 -and $buildEvidence.hidReference.nativeSourceChecks -ge 30 -and $buildEvidence.hidReference.gamepadRemainsAvailable -eq $true -and $buildEvidence.hidReference.controllerKeyboardEmulation -eq $false
$checks['keyboard_loader_reference']=$buildEvidence.hidReference.loaderChecks -ge 10
$checks['java_frame_pending']=$capabilities.probes.javaFrame.status -eq 'pending' -and $capabilities.probes.javaFrame.videoOutPresented -eq $false -and !$logText.Contains('Java frame actual Java render calls begin') -and !$logText.Contains('Java frame native consumer open') -and $logText.Contains('Java frame presentation requires hardware')
$checks['java_frame_actual_registry']=$buildEvidence.actualJavaFrameRuntimeBuild.staticBindings -eq 4060 -and $buildEvidence.actualJavaFrameRuntimeBuild.baselineBindingsPreserved -eq 4057 -and $buildEvidence.actualJavaFrameRuntimeBuild.hotspotArchiveUnchanged -eq $true
$checks['java_frame_fixture_hash_bound']=(Get-FileHash -LiteralPath (Join-Path $BuildDirectory 'package/runtime/ps4-java-frame-probe.jar')).Hash.ToLowerInvariant() -eq $buildEvidence.javaFrameRunnerBuild.fixtureJar.sha256
$checks['java_frame_real_jni_reference']=$buildEvidence.javaFrameRunnerReference.actualResult -eq 31 -and $buildEvidence.javaFrameRunnerReference.casesPassed -ge 10 -and $buildEvidence.javaFrameRunnerReference.checks -ge 275 -and $buildEvidence.javaFrameRunnerReference.productionJavaFrameWorkerExecuted -eq $true -and $buildEvidence.javaFrameRunnerReference.actualJavaRenderCallsExecuted -eq $true -and $buildEvidence.javaFrameRunnerReference.realJniRunnerExecuted -eq $true -and $buildEvidence.javaFrameRunnerReference.injectedSuccessJava -eq $false -and $buildEvidence.javaFrameRunnerReference.videoOutPresented -eq $false -and $buildEvidence.javaFrameRunnerReference.actualCreateCode -eq 0 -and $buildEvidence.javaFrameRunnerReference.actualDestroyCode -eq 0
$checks['java_frame_session_reference']=$buildEvidence.javaFrameSessionReference.status -eq 'passed_desktop_java_frame_session_and_strict_linked_orbis' -and $buildEvidence.javaFrameSessionReference.checks -ge 81 -and $buildEvidence.javaFrameSessionReference.actualResult -eq 31 -and $buildEvidence.javaFrameSessionReference.actualJavaGlfwSwapExecuted -eq $true -and $buildEvidence.javaFrameSessionReference.actualOpenGLTextureDrawExecuted -eq $true -and $buildEvidence.javaFrameSessionReference.productionVideoConsumerExecuted -eq $true -and $buildEvidence.javaFrameSessionReference.sourceHardwareFlag -eq 0 -and $buildEvidence.javaFrameSessionReference.consoleTested -eq $false -and $buildEvidence.javaFrameSessionReference.videoOutPresented -eq $false -and $buildEvidence.javaFrameSessionReference.nativePlay -eq $false
$checks['physical_input_not_repeated']=$capabilities.probes.javaPhysicalInput.status -eq 'not_retested' -and $capabilities.probes.javaPhysicalInput.physicalJavaInputVerified -eq $false -and !$logText.Contains('Java input actual Java callback calls begin') -and !$logText.Contains('Java input native devices open')
"""
'''
    if text.count(anchor) != 1:
        raise ValueError('Unexpected guard insertion')
    text = text.replace(anchor, extra+anchor)
    text = text.replace('    bind(__file__);bind(path);',
                        '    bind(__file__);bind(path);bind(ROOT/"native/lwjgl/glfw/devices/test-console-1.39.py");')
    text = text.replace("'actualJavaGlfwExecuted':False",
                        "'actualJavaGlfwExecuted':False,'videoOutPresented':False,'physicalJavaInputVerified':False")
    text = text.replace('95 guarded emulator checks.',
                        '106 guarded emulator checks; hardware frame presentation bypassed only in the emulator derivative.')
    return text


def main():
    out = Path('D:/PS4-Java-Builds/emulator-frame-driver')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    script = out/'test-console-generated.py'
    script.write_text(driver())
    subprocess.run(['python', str(script)], check=True)


if __name__ == '__main__':
    main()
