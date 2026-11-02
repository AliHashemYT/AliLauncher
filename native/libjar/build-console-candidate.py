"""Build a separate 1.31 package from the hash-bound, working 1.30 foundation."""
import importlib.util
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('builder',ROOT/'native/libnio/build.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def quote(value):return "'"+str(value).replace("'","''")+"'"
def replace_once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected derivation anchor: '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.31')
    if out.exists():raise ValueError('Preserve the previous candidate before rebuilding')
    out.mkdir();inputs={}
    def bind(path,sha=None):
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__)
    prior_path=ROOT/'artifacts/diagnostic-1.30-candidate.json';prior=read(prior_path)
    runner_path=ROOT/'artifacts/libjar-runner-build.json';runner=read(runner_path)
    reference_path=ROOT/'artifacts/libjar-runner-reference.json';reference=read(reference_path)
    if reference['buildReport']!=b.binding(runner_path) or reference['casesPassed']!=12 or reference['checks']!=185 or reference['injectedSuccessJava']:
        raise ValueError('Unverified archive runner')
    for report in (prior,runner,reference):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    old_main=prior['mainSource'];bind(old_main['path'],old_main['sha256']);main=Path(old_main['path']).read_text()
    main=replace_once(main,'#define PS4JAVA_APP_VERSION "1.30"','#define PS4JAVA_APP_VERSION "1.31"')
    main=replace_once(main,'#define _GNU_SOURCE 1','#define _GNU_SOURCE 1\n#include "archive_runner.h"\nextern Ps4ArchiveJavaReport ps4jvm_archive_java_report;')
    anchor='    ps4jvm_zero_bootstrap_json(file,&zeroReport);'
    extra='''
    char archiveJavaJson[1400];
    if(!ps4jvm_archive_java_format(&ps4jvm_archive_java_report,
        zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,archiveJavaJson,sizeof(archiveJavaJson)))
        fprintf(file,",\\\"javaJarClasspath\\\":%s",archiveJavaJson);
    else fprintf(file,",\\\"javaJarClasspath\\\":{\\\"status\\\":\\\"pending\\\",\\\"javaJarClasspathVerified\\\":false}");
'''
    main=replace_once(main,anchor,anchor+extra)
    old='char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA NIO %s - CODE %d STAGE %d RESULT %d",zeroCode==0 && ps4jvm_nio_java_report.stage==7 && ps4jvm_nio_java_report.result==63?"PASS":"FAIL",ps4jvm_nio_java_report.code,ps4jvm_nio_java_report.stage,ps4jvm_nio_java_report.result);'
    new='char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA NIO %s - JAR %s - READ %d CLASS %d STAGE %d",ps4jvm_nio_java_report.code==0 && ps4jvm_nio_java_report.stage==7?"PASS":"FAIL",zeroCode==0 && ps4jvm_archive_java_report.stage==9?"PASS":"FAIL",ps4jvm_archive_java_report.read_result,ps4jvm_archive_java_report.load_result,ps4jvm_archive_java_report.stage);'
    main=replace_once(main,old,new)
    generated_main=out/'main_archive.cpp';generated_main.write_text(main);bind(generated_main)
    old_script=prior['generatedBuilder'];bind(old_script['path'],old_script['sha256']);script=Path(old_script['path']).read_text()
    script=replace_once(script,quote(old_main['path'])+",'-I',",quote(generated_main)+",'-I',"+quote(ROOT/'native/libjar')+",'-I',")
    script=replace_once(script,'$zeroSource='+quote(read(runner['baselineRunnerBuild']['path'])['generatedBootstrap']['path']),
        '$zeroSource='+quote(runner['generatedBootstrap']['path']))
    script=replace_once(script,"'-c',$zeroSource,'-o',$zeroTarget","'-I',"+quote(ROOT/'native/libjar')+",'-I',"+quote(runner['outputDirectory'])+",'-c',$zeroSource,'-o',$zeroTarget")
    script=replace_once(script,"$linkFlags = @('--eh-frame-hdr')",'$dependencyObjects+=@('+quote(runner['objects'][0]['path'])+")\n$linkFlags = @('--eh-frame-hdr')")
    script=replace_once(script,"if($NioMetadataProbe) { $appVersion='1.30' }","if($NioMetadataProbe) { $appVersion='1.31' }")
    stage_anchor="    Copy-Item -LiteralPath $jarReceipt.archive.path -Destination (Join-Path $stage 'runtime/ps4-java-bootstrap-probe.jar')"
    script=replace_once(script,stage_anchor,stage_anchor+'\n    Copy-Item -LiteralPath '+quote(runner['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/ps4-java-archive-probe.jar')")
    script=replace_once(script,"runtime/ps4-java-bootstrap-probe.jar runtime/Ps4JavaBootstrapProbe.class'", "runtime/ps4-java-bootstrap-probe.jar runtime/Ps4JavaBootstrapProbe.class runtime/ps4-java-archive-probe.jar'")
    old_verifier=Path(prior['directory'])/'verify-ps4-artifacts-1.30.py';bind(old_verifier)
    verifier=old_verifier.read_text()
    if verifier.count("'1.30'")!=4:raise ValueError('Unexpected verifier version lists')
    verifier=verifier.replace("'1.30'","'1.30', '1.31'")
    # The additional archive must be present in both GP4 and extracted package.
    verifier=replace_once(verifier,"required |= {'runtime/lib/modules', 'runtime/ps4-java-bootstrap-probe.jar', 'runtime/Ps4JavaBootstrapProbe.class'}",
        "required |= {'runtime/lib/modules', 'runtime/ps4-java-bootstrap-probe.jar', 'runtime/Ps4JavaBootstrapProbe.class'}\n    if sfo['APP_VER'] == '01.31': required.add('runtime/ps4-java-archive-probe.jar')")
    new_verifier=out/'verify-ps4-artifacts-1.31.py';new_verifier.write_text(verifier);bind(new_verifier)
    script=replace_once(script,quote(old_verifier),quote(new_verifier))
    script=replace_once(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    # Correct the actual compiled source binding, separately retaining the historical report.
    script=replace_once(script,"$report['mainInputs']['source']="+quote(old_main['path']),"$report['mainInputs']['source']="+quote(generated_main))
    script=replace_once(script,'Get-FileHash -LiteralPath '+quote(old_main['path']), 'Get-FileHash -LiteralPath '+quote(generated_main))
    script=replace_once(script,"    $report['javaJarClasspathVerified']=$false","    $report['archiveRunnerBuild']=Get-Content -LiteralPath "+quote(runner_path)+" -Raw | ConvertFrom-Json\n    $report['archiveRunnerReference']=Get-Content -LiteralPath "+quote(reference_path)+" -Raw | ConvertFrom-Json\n    $report['archiveFixture']=$report.archiveRunnerBuild.fixtureJar\n    $report['javaJarClasspathVerified']=$false")
    script=replace_once(script,"    $report['baselineMainInputs']=$mainInputs.Clone()",'')
    script=replace_once(script,"    $report['derivativeScope']='1.29 baseline component checks retained; generated 1.30 main/Zero runner and 251-binding candidate are experimental and require console validation.'",
        "    $report['derivativeScope']='1.31 adds source-built Java ZipFile and system class-loader checks to the working 1.30 runtime. Console result pending; original 1.30 inputs remain preserved.'")
    derived=out/'build-console-1.31.ps1';derived.write_text(script);bind(derived)
    command=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(derived),'-NioMetadataProbe','-OutputDirectory',str(out)]
    result=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=600)
    (out/'build.log').write_text(result.stdout+result.stderr)
    if result.returncode:raise ValueError('Package build failed: '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.31' or evidence['packageValidation']!='passed':raise ValueError('Package validation failed')
    package=out/evidence['pkg'];bind(package,evidence['sha256']);bind(out/'build-commands.jsonl')
    staged=out/'package/runtime/ps4-java-archive-probe.jar';bind(staged,runner['fixtureJar']['sha256'])
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.31','directory':str(out),
        'inputs':list(inputs.values()),'package':b.binding(package),'packageBytes':package.stat().st_size,
        'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(generated_main),
        'runnerBuild':b.binding(runner_path),'runnerReference':b.binding(reference_path),'fixtureJar':runner['fixtureJar'],
        'nioRuntimeCandidateBuild':prior['nioRuntimeCandidateBuild'],'baselineCandidate':b.binding(prior_path),
        'generatedBuilder':b.binding(derived),'command':command,'consoleTested':False,'javaJarClasspathVerified':False,'nativePlay':False}
    target=ROOT/'artifacts/diagnostic-1.31-candidate.json';target.write_text(json.dumps(report,indent=2)+'\n')
    (out/'candidate-package-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'package':str(package),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
