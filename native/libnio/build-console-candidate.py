"""Derive Diagnostics 1.30 without changing the validated 1.29 build or sources."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import subprocess

spec=importlib.util.spec_from_file_location('nio_builder',Path(__file__).with_name('build.py'))
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def psquote(value):return "'"+str(value).replace("'","''")+"'"
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.30')
    if out.exists():raise ValueError('Preserve the previous candidate before rebuilding')
    out.mkdir();inputs={}
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    bind(__file__)
    paths={name:b.ROOT/'artifacts'/file for name,file in (
        ('runner','libnio-metadata-runner-build.json'),('reference','libnio-metadata-runner-reference.json'),
        ('runtime','openjdk-zero-nio-candidate.json'))}
    reports={name:json.loads(path.read_text()) for name,path in paths.items()}
    runner,reference,runtime=[reports[name] for name in ('runner','reference','runtime')]
    if reference['buildReport']!=b.binding(paths['runner']) or reference['casesPassed']!=18 or reference['checks']!=198:
        raise ValueError('Unverified runner')
    for name,path in paths.items():
        bind(path)
        for row in reports[name]['inputs']:bind(row['path'],row['sha256'])
    for key in ('generatedBootstrap','embeddedClassHeader','candidate'):bind(runner[key]['path'],runner[key]['sha256'])
    for key in ('hotspotArchive','tableObject','nioArchive','candidate'):bind(runtime[key]['path'],runtime[key]['sha256'])
    base_path=b.ROOT/'scripts/build-ps4.ps1';base=base_path.read_text();bind(base_path)
    main_path=b.ROOT/'native/ps4/main.cpp';main=main_path.read_text();bind(main_path)
    def replace_once(text,old,new):
        if text.count(old)!=1:raise ValueError('Unexpected generation anchor: '+old[:90])
        return text.replace(old,new)
    generated_main=out/'main_nio.cpp'
    main=replace_once(main,'#define PS4JAVA_APP_VERSION "1.29"','#define PS4JAVA_APP_VERSION "1.30"')
    main=replace_once(main,'#define _GNU_SOURCE 1',
        '#define _GNU_SOURCE 1\n#include "metadata_runner.h"\nextern Ps4NioJavaReport ps4jvm_nio_java_report;')
    anchor='    ps4jvm_zero_bootstrap_json(file,&zeroReport);'
    extra='''
    char nioJavaJson[1024];
    if(!ps4jvm_nio_java_format(&ps4jvm_nio_java_report,
        zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,nioJavaJson,sizeof(nioJavaJson)))
        fprintf(file,",\\\"nioJavaMetadata\\\":%s",nioJavaJson);
    else fprintf(file,",\\\"nioJavaMetadata\\\":{\\\"status\\\":\\\"pending\\\",\\\"javaNioMetadataVerified\\\":false,\\\"javaJarClasspathVerified\\\":false}");
'''
    main=replace_once(main,anchor,anchor+extra)
    old='char nioLine[112];snprintf(nioLine,sizeof(nioLine),"NATIVE FILE IDS %s %u/4 - JAVA NIO PENDING",nioMetadataCode==0?"PASS":"FAIL",nioMetadataReport.completed_cases);'
    new='char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA NIO %s - CODE %d STAGE %d RESULT %d",zeroCode==0 && ps4jvm_nio_java_report.stage==7 && ps4jvm_nio_java_report.result==63?"PASS":"FAIL",ps4jvm_nio_java_report.code,ps4jvm_nio_java_report.stage,ps4jvm_nio_java_report.result);'
    main=replace_once(main,old,new);generated_main.write_text(main);bind(generated_main)
    verifier_path=b.ROOT/'scripts/verify-ps4-artifacts.py';verifier=verifier_path.read_text();bind(verifier_path)
    if verifier.count("'1.29'")!=4:raise ValueError('Unexpected package verifier version lists')
    derived_verifier=out/'verify-ps4-artifacts-1.30.py'
    verifier=verifier.replace("'1.29'","'1.29', '1.30'")
    if verifier.count('Path(__file__).resolve().parents[1]')!=2:raise ValueError('Unexpected verifier root references')
    verifier=verifier.replace('Path(__file__).resolve().parents[1]','Path('+repr(b.ROOT.as_posix())+')')
    derived_verifier.write_text(verifier);bind(derived_verifier)
    script=replace_once(base,'$projectRoot = Split-Path $PSScriptRoot -Parent','$projectRoot = '+psquote(b.ROOT))
    script=replace_once(script,'"$projectRoot/native/ps4/$probeSource",\'-o\',$object',psquote(generated_main)+",'-I',"+psquote(b.ROOT/'native/ps4')+",'-I',"+psquote(b.ROOT/'native/libnio')+",'-I',"+psquote(b.SOURCE/'src/java.base/share/native/include')+",'-I',"+psquote(b.SOURCE/'src/java.base/unix/native/include')+",'-o',$object")
    script=replace_once(script,'$zeroSource="$projectRoot/native/openjdk/zero_bootstrap_probe.cpp"','$zeroSource='+psquote(runner['generatedBootstrap']['path']))
    script=replace_once(script,"'-c',$zeroSource,'-o',$zeroTarget", "'-I',"+psquote(b.ROOT/'native/libnio')+",'-I',"+psquote(runner['outputDirectory'])+",'-c',$zeroSource,'-o',$zeroTarget")
    replacement='''
# Only these bindings differ from the separately validated baseline dependency list.
$dependencyObjects=@($dependencyObjects | ForEach-Object {
    if($_ -eq $zeroBuild.hotspotArchive.path) { REPLACE_ARCHIVE }
    elseif($_ -eq $zeroBuild.builtinTable.object) { REPLACE_TABLE }
    else { $_ }
})
$dependencyObjects+=@(REPLACE_NIO,REPLACE_RUNNER)
'''.replace('REPLACE_ARCHIVE',psquote(runtime['hotspotArchive']['path'])).replace('REPLACE_TABLE',psquote(runtime['tableObject']['path'])).replace('REPLACE_NIO',psquote(runtime['nioArchive']['path'])).replace('REPLACE_RUNNER',psquote(runner['objects'][0]['path']))
    script=replace_once(script,"$linkFlags = @('--eh-frame-hdr')",replacement+"$linkFlags = @('--eh-frame-hdr')")
    script=replace_once(script,"if($NioMetadataProbe) { $appVersion='1.29' }","if($NioMetadataProbe) { $appVersion='1.30' }")
    script=replace_once(script,'"$projectRoot/scripts/verify-ps4-artifacts.py"',psquote(derived_verifier))
    command_capture=out/'build-commands.jsonl'
    script=replace_once(script,'    & $program @arguments',
        "    @{program=$program;arguments=$arguments} | ConvertTo-Json -Depth 4 -Compress | Add-Content -LiteralPath "+psquote(command_capture)+" -Encoding utf8\n    & $program @arguments")
    # Report the actual generated source; baseline checks above still apply only to their original inputs.
    script=replace_once(script,"    $report['mainInputs'] = $mainInputs", "    $report['mainInputs'] = $mainInputs\n    $report['baselineMainInputs']=$mainInputs.Clone()\n    $report['mainInputs']['source']="+psquote(generated_main)+"\n    $report['mainInputs']['sourceSha256']=(Get-FileHash -LiteralPath "+psquote(generated_main)+").Hash.ToLowerInvariant()\n    $report['nioJavaRunnerBuild']=Get-Content -LiteralPath "+psquote(paths['runner'])+" -Raw | ConvertFrom-Json\n    $report['nioRuntimeCandidateBuild']=Get-Content -LiteralPath "+psquote(paths['runtime'])+" -Raw | ConvertFrom-Json\n    $report['javaNioMetadataVerified']=$false\n    $report['javaJarClasspathVerified']=$false\n    $report['derivativeScope']='1.29 baseline component checks retained; generated 1.30 main/Zero runner and 251-binding candidate are experimental and require console validation.'")
    derived_script=out/'build-console-1.30.ps1';derived_script.write_text(script);bind(derived_script)
    command=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(derived_script),'-NioMetadataProbe','-OutputDirectory',str(out)]
    p=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=600)
    (out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('Console candidate build failed: '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=json.loads(evidence_path.read_text(encoding='utf-8-sig'));bind(evidence_path)
    package=out/evidence['pkg'];bind(package,evidence['sha256']);bind(command_capture)
    if evidence['appVersion']!='1.30' or evidence['packageValidation']!='passed' or evidence['consoleTested']:
        raise ValueError('Unexpected console candidate report')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.30',
        'directory':str(out),'inputs':list(inputs.values()),'package':b.binding(package),'packageBytes':package.stat().st_size,
        'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(generated_main),
        'runnerBuild':b.binding(paths['runner']),'runnerReference':b.binding(paths['reference']),
        'nioRuntimeCandidateBuild':b.binding(paths['runtime']),'generatedBuilder':b.binding(derived_script),
        'sourceBuiltJavaClass':runner['embeddedClass'],'command':command,'consoleTested':False,
        'javaNioMetadataVerified':False,'javaJarClasspathVerified':False,'nativePlay':False,
        'scope':'Separate 1.30 package using the tested desktop invocation boundary and experimental NIO candidate. Baseline source and 1.29 evidence preserved. Manual install/launch required.'}
    (out/'candidate-package-report.json').write_text(json.dumps(report,indent=2)+'\n')
    target=b.ROOT/'artifacts/diagnostic-1.30-candidate.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'package':str(package),'sha256':evidence['sha256'],'consoleTested':False}))
if __name__=='__main__':main()
