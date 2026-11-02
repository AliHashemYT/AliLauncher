"""Guarded emulator checks; direct USB input requires the physical PS4."""
from datetime import datetime,timezone
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[4]
def main():
    outer=(ROOT/'native/lwjgl/glfw/test-console-1.35.py').read_text()
    start=outer.index('    original=ROOT/');end=outer.index("    out=Path('D:/PS4-Java-Builds/emulator-glfw-driver')")
    namespace={'ROOT':ROOT};exec('\n'.join(line[4:] if line.startswith('    ') else line for line in outer[start:end].splitlines()),namespace)
    text=namespace['text'].replace('1.35','1.38').replace("len(results['checks'])!=95","len(results['checks'])!=102").replace("'checksPassed':95","'checksPassed':102").replace("'checks':95","'checks':102")
    text=text.replace('native/lwjgl/glfw/test-console-1.38.py','native/lwjgl/glfw/test-console-1.35.py')
    anchor="    baseline=json.loads(Path(report['baselineCandidate']['path']).read_text())"
    if text.count(anchor)!=1:raise ValueError('Unexpected fixture baseline anchor')
    text=text.replace(anchor,anchor+"\n    while 'coreJar' not in baseline:baseline=json.loads(Path(baseline['baselineCandidate']['path']).read_text())")
    anchor="    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')"
    extra='''    guards+="""
$checks['native_usb_callbacks_pending']=$null -ne $capabilities -and $capabilities.probes.nativeInput.physicalWasdObserved -eq $false -and $capabilities.probes.nativeInput.physicalMouseObserved -eq $false -and $capabilities.probes.nativeInput.keyCallbacks -eq 0 -and $capabilities.probes.nativeInput.pointerCallbacks -eq 0
$checks['native_usb_java_input_pending']=$capabilities.probes.nativeInput.javaInputVerified -eq $false -and $capabilities.probes.nativeInput.nativePlay -eq $false
$checks['native_usb_requires_hardware']=$logText.Contains('native USB input requires physical hardware') -and !$logText.Contains('USB sceKeyboardOpen') -and !$logText.Contains('USB sceMouseOpen')
$checks['native_usb_actual_callback_reference']=$buildEvidence.hidReference.callbackChecks -ge 37 -and $buildEvidence.hidReference.nativeSourceChecks -ge 30 -and $buildEvidence.hidReference.gamepadRemainsAvailable -eq $true -and $buildEvidence.hidReference.controllerKeyboardEmulation -eq $false
$checks['keyboard_loader_reference']=$buildEvidence.hidReference.loaderChecks -ge 10
$checks['java_physical_input_pending']=$capabilities.probes.javaPhysicalInput.status -eq 'pending' -and $capabilities.probes.javaPhysicalInput.physicalJavaInputVerified -eq $false -and !$logText.Contains('Java input actual Java callback calls begin') -and !$logText.Contains('Java input native devices open') -and $logText.Contains('Java physical input requires hardware')
$checks['java_input_actual_registry_and_fixture']=$buildEvidence.actualJavaInputRuntimeBuild.staticBindings -eq 4057 -and $buildEvidence.actualJavaInputRuntimeBuild.baselineBindingsPreserved -eq 4054 -and $buildEvidence.actualJavaInputRuntimeBuild.hotspotArchiveUnchanged -eq $true -and $buildEvidence.javaInputRunnerReference.actualResult -eq 255 -and $buildEvidence.javaInputRunnerReference.casesPassed -eq 7 -and (Get-FileHash -LiteralPath (Join-Path $BuildDirectory 'package/runtime/ps4-java-input-probe.jar')).Hash.ToLowerInvariant() -eq $buildEvidence.javaInputRunnerBuild.fixtureJar.sha256

"""
'''
    if text.count(anchor)!=1:raise ValueError('Unexpected guard insertion')
    text=text.replace(anchor,extra+anchor)
    text=text.replace('    bind(__file__);bind(path);','    bind(__file__);bind(path);bind(ROOT/"native/lwjgl/glfw/devices/test-console-1.38.py");')
    text=text.replace("'actualJavaGlfwExecuted':False","'actualJavaGlfwExecuted':False,'physicalKeyboardVerified':False,'physicalMouseVerified':False")
    text=text.replace('95 guarded emulator checks.', '102 guarded emulator checks; USB native service calls bypassed only in the emulator smoke derivative.')
    out=Path('D:/PS4-Java-Builds/emulator-hid-driver')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    script=out/'test-console-generated.py';script.write_text(text);subprocess.run(['python',str(script)],check=True)
if __name__=='__main__':main()
