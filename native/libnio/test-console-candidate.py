"""Run the 1.30 derivative in shadPS4 without claiming Java provider execution."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess

spec=importlib.util.spec_from_file_location('nio_builder',Path(__file__).with_name('build.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def quote(value):return "'"+str(value).replace("'","''")+"'"
def main():
    report_path=b.ROOT/'artifacts/diagnostic-1.30-candidate.json'
    report=json.loads(report_path.read_text());inputs={}
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    bind(__file__);bind(report_path)
    for row in report['inputs']:bind(row['path'],row['sha256'])
    bind(report['package']['path'],report['package']['sha256'])
    run=Path('D:/PS4-Java-Builds/emulator-1.30')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    run.mkdir(parents=True)
    baseline=b.ROOT/'scripts/test-ps4-emulator.ps1';text=baseline.read_text();bind(baseline)
    def replace_once(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError('Unexpected emulator anchor '+old)
        text=text.replace(old,new)
    replace_once('$root = Split-Path $PSScriptRoot -Parent','$root = '+quote(b.ROOT))
    replace_once("(Join-Path $PSScriptRoot 'bootstrap-emulator.ps1')",quote(b.ROOT/'scripts/bootstrap-emulator.ps1'))
    builder=Path(report['generatedBuilder']['path']).read_text()
    capture=Path(report['directory'])/'build-commands.jsonl'
    if builder.count(quote(capture))!=1:raise ValueError('Unexpected command recorder')
    builder=builder.replace(quote(capture),quote(run/'smoke-build-commands.jsonl'))
    smoke_builder=run/'build-smoke-1.30.ps1';smoke_builder.write_text(builder);bind(smoke_builder)
    replace_once("(Join-Path $PSScriptRoot 'build-ps4.ps1')",quote(smoke_builder))
    replace_once("if($NioMetadataProbe){'1.29'}","if($NioMetadataProbe){'1.30'}")
    guards='''
$checks['nio_runner_unexecuted_after_emulator_gate']=$null -ne $capabilities -and $capabilities.probes.nioJavaMetadata.status -eq 'pending' -and $capabilities.probes.nioJavaMetadata.javaNioMetadataVerified -eq $false
$checks['nio_runner_no_jar_claim']=$null -ne $capabilities -and $capabilities.probes.nioJavaMetadata.javaJarClasspathVerified -eq $false
$checks['nio_runner_no_invocation_trace']=!$logText.Contains('NIO define verified Java metadata class')
'''
    replace_once("$report['checks'] = $checks",guards+"$report['checks'] = $checks")
    script=run/'test-emulator-1.30.ps1';script.write_text(text);bind(script)
    command=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script),'-NioMetadataProbe',
        '-BuildDirectory',report['directory'],'-RunDirectory',str(run/'session'),'-MountLayout','sandbox','-Seconds','15']
    p=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=180)
    (run/'test.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('Emulator candidate checks failed: '+str(run/'test.log'))
    results_path=run/'session/run-report.json';results=json.loads(results_path.read_text(encoding='utf-8-sig'));bind(results_path)
    if results['status']!='passed' or len(results['checks'])!=79 or not all(value is True for value in results['checks'].values()):
        raise ValueError('Incomplete 1.30 emulator checks')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    receipt={'schema':1,'status':'passed_emulator_guard_checks','appVersion':'1.30','checksPassed':79,
        'packageCandidateReport':b.binding(report_path),'package':report['package'],'inputs':list(inputs.values()),
        'runReport':b.binding(results_path),'runDirectory':str(run),'command':command,
        'actualJavaNioExecuted':False,'consoleTested':False,'nativePlay':False,
        'scope':'shadPS4 target graphics and existing native probes; incompatible signal context blocks VM creation. Three additional guards reject false NIO/JAR claims and invocation traces. Actual PS4 Java NIO still pending.'}
    target=b.ROOT/'artifacts/diagnostic-1.30-emulator-reference.json';target.write_text(json.dumps(receipt,indent=2)+'\n')
    (run/'reference-report.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'checks':79,'report':str(target),'consoleTested':False}))
if __name__=='__main__':main()
