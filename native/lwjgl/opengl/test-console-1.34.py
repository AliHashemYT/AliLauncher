"""Extend the preserved emulator gate with explicit unexecuted Java GL checks."""
from datetime import datetime,timezone
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]

def main():
    original=ROOT/'native/lwjgl/test-console-candidate-1.33.py'
    text=original.read_text().replace("ROOT=Path(__file__).resolve().parents[2]","ROOT=Path("+repr(str(ROOT))+")")
    text=text.replace('1.33','1.34').replace("report['fixtureJar']","report['coreJar']")
    text=text.replace('len(results[\'checks\'])!=86','len(results[\'checks\'])!=91').replace("'checksPassed':86","'checksPassed':91").replace("'checks':86","'checks':91")
    anchor="    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')"
    if text.count(anchor)!=1:raise ValueError('Unexpected emulator guard anchor')
    guards='''    guards+="""
$checks['java_gl_pending_after_emulator_gate']=$null -ne $capabilities -and $capabilities.probes.javaOpenGL.status -eq 'pending' -and $capabilities.probes.javaOpenGL.javaOpenGLVerified -eq $false
$checks['java_gl_no_invocation_trace']=!$logText.Contains('GL system class loader begin') -and !$logText.Contains('GL actual Java render calls begin')
$checks['java_gl_module_hash_bound']=(Get-FileHash -LiteralPath GL_JAR).Hash.ToLowerInvariant() -eq GL_SHA
$checks['java_gl_probe_hash_bound']=(Get-FileHash -LiteralPath GL_PROBE).Hash.ToLowerInvariant() -eq PROBE_SHA
$checks['java_gl_actual_registry_bound']=$buildEvidence.actualOpenGLRuntimeBuild.staticBindings -eq 4050 -and $buildEvidence.actualOpenGLRuntimeBuild.preservedVmMembers -eq 503 -and $buildEvidence.glRunnerBuild.expectedResult -eq 511
""".replace('GL_JAR',quote(Path(report['directory'])/'package/runtime/lwjgl-opengl-3.3.1.jar')).replace('GL_SHA',quote(report['glJar']['sha256'])).replace('GL_PROBE',quote(Path(report['directory'])/'package/runtime/ps4-java-opengl-probe.jar')).replace('PROBE_SHA',quote(report['probeJar']['sha256']))
'''
    text=text.replace(anchor,guards+anchor)
    text=text.replace('    bind(__file__);bind(path)','    bind(__file__);bind(path);bind(ROOT/"native/lwjgl/test-console-candidate-1.33.py");bind(ROOT/"native/lwjgl/opengl/test-console-1.34.py")')
    text=text.replace("'actualJavaLwjglCoreExecuted':False","'actualJavaLwjglCoreExecuted':False,'actualJavaOpenGLExecuted':False")
    text=text.replace("'scope':'Native target/emulator checks plus ten guards for pending NIO/JAR results and immutable fixture. Emulator signal context prevents VM creation; actual PS4 JAR test still required.'",
        "'scope':'91 emulator guard checks, including pending Java GL and all three GL fixture hashes. Emulator signal context prevents VM creation. Actual PS4 Java OpenGL execution remains pending.'")
    out=Path('D:/PS4-Java-Builds/emulator-gl-driver')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    script=out/'test-console-generated.py';script.write_text(text)
    subprocess.run(['python',str(script)],check=True)

if __name__=='__main__':main()
