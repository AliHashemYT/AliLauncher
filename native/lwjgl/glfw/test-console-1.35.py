"""95 emulator guards; never substitute them for hardware GLFW/callback execution."""
from datetime import datetime,timezone
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]
def main():
    # Reproduce the 1.34 generator, retaining every prior guarded probe.
    original=ROOT/'native/lwjgl/opengl/test-console-1.34.py';outer=original.read_text()
    start=outer.index('    original=ROOT/');end=outer.index("    out=Path('D:/PS4-Java-Builds/emulator-gl-driver')")
    namespace={'ROOT':ROOT};exec(outer[start:end].replace('    ','',1) if False else '\n'.join(line[4:] if line.startswith('    ') else line for line in outer[start:end].splitlines()),namespace)
    text=namespace['text'].replace('1.34','1.35').replace("len(results['checks'])!=91","len(results['checks'])!=95").replace("'checksPassed':91","'checksPassed':95").replace("'checks':91","'checks':95")
    text=text.replace('native/lwjgl/opengl/test-console-1.35.py','native/lwjgl/opengl/test-console-1.34.py')
    anchor="report=json.loads(path.read_text());inputs={}"
    if text.count(anchor)!=1:raise ValueError('Unexpected candidate read anchor')
    text=text.replace(anchor,anchor+"\n    baseline=json.loads(Path(report['baselineCandidate']['path']).read_text())\n    for key in ('coreJar','glJar','probeJar'):report[key]=baseline[key]")
    anchor="    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')"
    if text.count(anchor)!=1:raise ValueError('Unexpected GLFW emulator anchor')
    extra='''    guards+="""
$checks['java_glfw_pending']=$null -ne $capabilities -and $capabilities.probes.javaGlfw.status -eq 'pending' -and $capabilities.probes.javaGlfw.javaGlfwVerified -eq $false
$checks['java_glfw_no_invocation']=!$logText.Contains('GLFW system class loader begin') -and !$logText.Contains('GLFW actual Java callback calls begin')
$checks['java_glfw_fixture_hash_bound']=(Get-FileHash -LiteralPath GLFW_JAR).Hash.ToLowerInvariant() -eq GLFW_SHA
$checks['java_glfw_actual_registry']=$buildEvidence.actualGlfwRuntimeBuild.staticBindings -eq 4054 -and $buildEvidence.actualGlfwRuntimeBuild.preservedVmMembers -eq 503 -and $buildEvidence.glfwRunnerBuild.expectedResult -eq 511
""".replace('GLFW_JAR',quote(Path(report['directory'])/'package/runtime/lwjgl-orbis-glfw-3.3.1.jar')).replace('GLFW_SHA',quote(report['fixtureJar']['sha256']))
'''
    text=text.replace(anchor,extra+anchor)
    text=text.replace('    bind(__file__);bind(path);','    bind(__file__);bind(path);bind(ROOT/"native/lwjgl/glfw/test-console-1.35.py");')
    text=text.replace("'actualJavaOpenGLExecuted':False","'actualJavaOpenGLExecuted':False,'actualJavaGlfwExecuted':False")
    text=text.replace("'scope':'91 emulator guard checks, including pending Java GL and all three GL fixture hashes. Emulator signal context prevents VM creation. Actual PS4 Java OpenGL execution remains pending.'",
        "'scope':'95 guarded emulator checks. Java core/GL/GLFW remain unexecuted behind the signal-context gate; actual PS4 GLFW/libffi callbacks still require hardware evidence.'")
    out=Path('D:/PS4-Java-Builds/emulator-glfw-driver')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);script=out/'test-console-generated.py';script.write_text(text)
    subprocess.run(['python',str(script)],check=True)
if __name__=='__main__':main()
