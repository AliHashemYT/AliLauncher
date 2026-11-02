"""Emulator guard checks for 1.32; never substitute these for hardware Java evidence."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('builder',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def quote(value):return "'"+str(value).replace("'","''")+"'"
def main():
    path=ROOT/'artifacts/diagnostic-1.32-candidate.json';report=json.loads(path.read_text());inputs={}
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    bind(__file__);bind(path)
    for row in report['inputs']:bind(row['path'],row['sha256'])
    run=Path('D:/PS4-Java-Builds/emulator-1.32')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    run.mkdir(parents=True)
    base=ROOT/'scripts/test-ps4-emulator.ps1';text=base.read_text();bind(base)
    def replace(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Unexpected emulator anchor '+old)
        text=text.replace(old,new)
    replace('$root = Split-Path $PSScriptRoot -Parent','$root = '+quote(ROOT))
    replace("(Join-Path $PSScriptRoot 'bootstrap-emulator.ps1')",quote(ROOT/'scripts/bootstrap-emulator.ps1'))
    builder=Path(report['generatedBuilder']['path']).read_text();old=quote(Path(report['directory'])/'build-commands.jsonl')
    if builder.count(old)!=1:raise ValueError('Unexpected command recorder')
    builder=builder.replace(old,quote(run/'smoke-build-commands.jsonl'))
    smoke=run/'smoke-build.ps1';smoke.write_text(builder);bind(smoke)
    replace("(Join-Path $PSScriptRoot 'build-ps4.ps1')",quote(smoke))
    replace("if($NioMetadataProbe){'1.29'}","if($NioMetadataProbe){'1.32'}")
    guards='''
$checks['nio_runner_unexecuted_after_emulator_gate']=$null -ne $capabilities -and $capabilities.probes.nioJavaMetadata.status -eq 'pending' -and $capabilities.probes.nioJavaMetadata.javaNioMetadataVerified -eq $false
$checks['nio_runner_no_jar_claim']=$null -ne $capabilities -and $capabilities.probes.nioJavaMetadata.javaJarClasspathVerified -eq $false
$checks['nio_runner_no_invocation_trace']=!$logText.Contains('NIO define verified Java metadata class')
$checks['archive_runner_unexecuted_after_emulator_gate']=$null -ne $capabilities -and $capabilities.probes.javaJarClasspath.status -eq 'pending' -and $capabilities.probes.javaJarClasspath.javaJarClasspathVerified -eq $false
$checks['archive_runner_no_invocation_trace']=!$logText.Contains('JAR define verified Java archive probe') -and !$logText.Contains('JAR system class loader begin')
$checks['archive_fixture_packaged_and_hash_bound']=(Get-FileHash -LiteralPath FIXTURE_PATH).Hash.ToLowerInvariant() -eq FIXTURE_HASH
'''.replace('FIXTURE_PATH',quote(Path(report['directory'])/'package/runtime/ps4-java-archive-probe.jar')).replace('FIXTURE_HASH',quote(json.loads((ROOT/'artifacts/libjar-runner-build.json').read_text())['fixtureJar']['sha256']))
    guards+="""
$checks['lwjgl_runner_unexecuted_after_emulator_gate']=$null -ne $capabilities -and $capabilities.probes.javaLwjglCore.status -eq 'pending' -and $capabilities.probes.javaLwjglCore.javaLwjglCoreVerified -eq $false
$checks['lwjgl_runner_no_invocation_trace']=!$logText.Contains('LWJGL system class loader begin') -and !$logText.Contains('LWJGL actual Java core calls begin') -and !$logText.Contains('LWJGL actual native OnLoad begin')
$checks['lwjgl_fixture_packaged_and_hash_bound']=(Get-FileHash -LiteralPath LWJGL_PATH).Hash.ToLowerInvariant() -eq LWJGL_SHA
$checks['lwjgl_private_runtime_recorded']=$buildEvidence.actualLwjglRuntimeCandidateBuild.staticBindings -eq 1818 -and $buildEvidence.actualLwjglRuntimeCandidateBuild.preservedVmMembers -eq 502 -and $buildEvidence.actualRuntimeImage.bytes -eq 22087482
""".replace('LWJGL_PATH',quote(Path(report['directory'])/'package/runtime/lwjgl-orbis-core-3.3.1.jar')).replace('LWJGL_SHA',quote(report['fixtureJar']['sha256']))
    replace('$buildEvidence.zeroBuild.runtimeImage.bytes','$buildEvidence.actualRuntimeImage.bytes')
    replace('$buildEvidence.zeroBuild.runtimeImage.sha256','$buildEvidence.actualRuntimeImage.sha256')
    replace("$report['checks'] = $checks",guards+"$report['checks'] = $checks")
    script=run/'test-emulator.ps1';script.write_text(text);bind(script)
    command=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script),'-NioMetadataProbe',
        '-BuildDirectory',report['directory'],'-RunDirectory',str(run/'session'),'-MountLayout','sandbox','-Seconds','15']
    result=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=180)
    (run/'test.log').write_text(result.stdout+result.stderr)
    if result.returncode:raise ValueError('Emulator tests failed: '+str(run/'test.log'))
    result_path=run/'session/run-report.json';results=json.loads(result_path.read_text(encoding='utf-8-sig'));bind(result_path)
    if results['status']!='passed' or len(results['checks'])!=86 or not all(v is True for v in results['checks'].values()):
        raise ValueError('Incomplete emulator checks')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    receipt={'schema':1,'status':'passed_emulator_guard_checks','appVersion':'1.32','checksPassed':86,
        'packageCandidateReport':b.binding(path),'package':report['package'],'inputs':list(inputs.values()),
        'runReport':b.binding(result_path),'runDirectory':str(run),'command':command,
        'actualJavaJarExecuted':False,'actualJavaLwjglCoreExecuted':False,'consoleTested':False,'nativePlay':False,
        'scope':'Native target/emulator checks plus ten guards for pending NIO/JAR results and immutable fixture. Emulator signal context prevents VM creation; actual PS4 JAR test still required.'}
    target=ROOT/'artifacts/diagnostic-1.32-emulator-reference.json';target.write_text(json.dumps(receipt,indent=2)+'\n')
    (run/'reference-report.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'checks':86,'report':str(target)}))
if __name__=='__main__':main()
