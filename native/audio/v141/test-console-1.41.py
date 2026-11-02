"""Retain all 1.40 emulator guards and check the corrected audio route."""
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import subprocess
ROOT = Path(__file__).resolve().parents[3]
CHECKS = 120
def driver():
    spec = importlib.util.spec_from_file_location('stb_guard_generator', ROOT / 'native/lwjgl/stb/test-console-1.40.py')
    previous = importlib.util.module_from_spec(spec); spec.loader.exec_module(previous)
    text = previous.driver().replace('1.40', '1.41').replace('native/lwjgl/stb/test-console-1.41.py', 'native/audio/v141/test-console-1.41.py')
    text = text.replace("len(results['checks'])!=118", "len(results['checks'])!=120").replace("'checksPassed':118", "'checksPassed':120").replace("'checks':118", "'checks':120").replace('118 guarded emulator checks;', '120 guarded emulator checks;')
    text = text.replace('$buildEvidence.audioReference.checks -ge 2149', '$buildEvidence.audioReference.checks -ge 2254')
    anchor = "    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')"
    extra = '''    guards+="""
$checks['audio_system_route_recorded']=$buildEvidence.audioReference.adapterVersion -eq '1.41' -and $buildEvidence.audioReference.exportedInterfacesPreserved -eq $true -and $buildEvidence.audioReference.formattedReference.selectedUserId -eq 255 -and $buildEvidence.audioReference.formattedReference.audioUserRoute -eq 'system-main' -and $buildEvidence.audioReference.formattedReference.systemUserRoute -eq $true
$checks['audio_open_failure_cleanup_reference']=$buildEvidence.audioReference.formattedOpenFailureReference.openCode -eq -2137325567 -and $buildEvidence.audioReference.formattedOpenFailureReference.didOpen -eq $false -and $buildEvidence.audioReference.formattedOpenFailureReference.noHandles -eq $true -and $buildEvidence.audioReference.formattedOpenFailureReference.handleReleased -eq $true -and $buildEvidence.audioReference.formattedOpenFailureReference.canariesValid -eq $true -and $buildEvidence.audioReference.formattedOpenFailureReference.audioOutPcmSubmitted -eq $false
"""
'''
    if text.count(anchor) != 1: raise ValueError('Unexpected audio guard insertion')
    return text.replace(anchor, extra+anchor)
def main():
    out = Path('D:/PS4-Java-Builds/emulator-audio-driver') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); script = out / 'test-console-generated.py'; script.write_text(driver())
    subprocess.run(['python', str(script)], check=True)
if __name__ == '__main__': main()
