"""Build isolated Diagnostics 1.33 from the working 1.31 foundation."""
import importlib.util
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def quote(value):return "'"+str(value).replace("'","''")+"'"
def replace(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected derivation anchor: '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.33')
    if out.exists():raise ValueError('Preserve earlier 1.33 build before rebuilding')
    out.mkdir();inputs={}
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);prior_path=ROOT/'artifacts/diagnostic-1.31-candidate.json';prior=read(prior_path)
    runner_path=ROOT/'artifacts/lwjgl-java-runner-build-1.33.json';runner=read(runner_path)
    reference_path=ROOT/'artifacts/lwjgl-java-runner-reference-1.33.json';reference=read(reference_path)
    runtime_path=ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json';runtime=read(runtime_path)
    oldruntime=read(ROOT/'artifacts/openjdk-zero-nio-candidate.json');oldrunner=read(ROOT/'artifacts/libjar-runner-build.json')
    if reference['buildReport']!=b.binding(runner_path) or reference['casesPassed']!=12 or reference['injectedSuccessJava'] or not reference['productionTypedOnLoadExecutedWithRealVm']:
        raise ValueError('LWJGL real JNI reference missing')
    if runtime['staticBindings']!=1818 or runtime['preservedVmMembers']!=502:raise ValueError('Unexpected runtime derivative')
    for report in (prior,runner,reference,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    old_main=prior['mainSource'];bind(old_main['path'],old_main['sha256']);main=Path(old_main['path']).read_text()
    main=replace(main,'#define PS4JAVA_APP_VERSION "1.31"','#define PS4JAVA_APP_VERSION "1.33"')
    main=replace(main,'#define _GNU_SOURCE 1','#define _GNU_SOURCE 1\n#include "java_runner.h"\nextern Ps4LwjglJavaReport ps4jvm_lwjgl_java_report;')
    anchor='    ps4jvm_zero_bootstrap_json(file,&zeroReport);'
    extra='''
    char lwjglJavaJson[1500];
    if(!ps4jvm_lwjgl_java_format(&ps4jvm_lwjgl_java_report,&ps4jvm_lwjgl_hook_report,
        zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,lwjglJavaJson,sizeof(lwjglJavaJson)))
        fprintf(file,",\\\"javaLwjglCore\\\":%s",lwjglJavaJson);
    else fprintf(file,",\\\"javaLwjglCore\\\":{\\\"status\\\":\\\"pending\\\",\\\"javaLwjglCoreVerified\\\":false}");
'''
    main=replace(main,anchor,anchor+extra)
    old='char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA NIO %s - JAR %s - READ %d CLASS %d STAGE %d",ps4jvm_nio_java_report.code==0 && ps4jvm_nio_java_report.stage==7?"PASS":"FAIL",zeroCode==0 && ps4jvm_archive_java_report.stage==9?"PASS":"FAIL",ps4jvm_archive_java_report.read_result,ps4jvm_archive_java_report.load_result,ps4jvm_archive_java_report.stage);'
    new='char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA NIO %s - JAR %s - LWJGL %s RESULT %d",ps4jvm_nio_java_report.code==0 && ps4jvm_nio_java_report.stage==7?"PASS":"FAIL",ps4jvm_archive_java_report.stage==9?"PASS":"FAIL",zeroCode==0 && ps4jvm_lwjgl_java_report.stage==6 && ps4jvm_lwjgl_java_report.result==255?"PASS":"FAIL",ps4jvm_lwjgl_java_report.result);'
    main=replace(main,old,new)
    generated_main=out/'main_lwjgl.cpp';generated_main.write_text(main);bind(generated_main)
    oldscript=prior['generatedBuilder'];bind(oldscript['path'],oldscript['sha256']);script=Path(oldscript['path']).read_text()
    script=replace(script,quote(old_main['path'])+",'-I',",quote(generated_main)+",'-I',"+quote(ROOT/'native/lwjgl/v133')+",'-I',")
    script=replace(script,'$zeroSource='+quote(oldrunner['generatedBootstrap']['path']),'$zeroSource='+quote(runner['generatedBootstrap']['path']))
    script=replace(script,"'-c',$zeroSource,'-o',$zeroTarget","'-I',"+quote(ROOT/'native/lwjgl/v133')+",'-I',"+quote(runner['outputDirectory'])+",'-c',$zeroSource,'-o',$zeroTarget")
    script=replace(script,'$($zeroBuild.runtimeImage.bytes)ULL','$('+str(runtime['runtimeImage']['bytes'])+')ULL')
    script=replace(script,'$($zeroBuild.runtimeImage.sha256)',runtime['runtimeImage']['sha256'])
    script=replace(script,"Copy-Item -LiteralPath $zeroBuild.runtimeImage.path -Destination (Join-Path $stage 'runtime/lib/modules')",
        'Copy-Item -LiteralPath '+quote(runtime['runtimeImage']['path'])+" -Destination (Join-Path $stage 'runtime/lib/modules')")
    script=replace(script,quote(oldruntime['hotspotArchive']['path']),quote(runtime['hotspotArchive']['path']))
    script=replace(script,quote(oldruntime['tableObject']['path']),quote(runtime['tableObject']['path']))
    # Preserve baseline input checks, then choose the private archive at final link.
    script=replace(script,"$linkFlags = @('--eh-frame-hdr')",'''$dependencyObjects=@($dependencyObjects | ForEach-Object {
    if($_ -eq $lwjglBuild.archive) { '''+quote(runtime['nativeCoreArchive']['path'])+''' } else { $_ }
})
$dependencyObjects+=@('''+quote(runtime['hookObject']['path'])+','+quote(runner['objects'][0]['path'])+''')
$linkFlags = @('--eh-frame-hdr')''')
    script=replace(script,"if($NioMetadataProbe) { $appVersion='1.31' }","if($NioMetadataProbe) { $appVersion='1.33' }")
    anchor='    Copy-Item -LiteralPath '+quote(oldrunner['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/ps4-java-archive-probe.jar')"
    script=replace(script,anchor,anchor+'\n    Copy-Item -LiteralPath '+quote(runner['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/lwjgl-orbis-core-3.3.1.jar')")
    script=replace(script,"runtime/Ps4JavaBootstrapProbe.class runtime/ps4-java-archive-probe.jar'","runtime/Ps4JavaBootstrapProbe.class runtime/ps4-java-archive-probe.jar runtime/lwjgl-orbis-core-3.3.1.jar'")
    oldverifier=Path(prior['directory'])/'verify-ps4-artifacts-1.31.py';bind(oldverifier);verifier=oldverifier.read_text()
    if verifier.count("'1.31'")!=4:raise ValueError('Unexpected verifier version lists')
    verifier=verifier.replace("'1.31'","'1.31', '1.33'")
    verifier=replace(verifier,"if sfo['APP_VER'] == '01.31': required.add('runtime/ps4-java-archive-probe.jar')",
        "if sfo['APP_VER'] in ('01.31','01.33'): required.add('runtime/ps4-java-archive-probe.jar')\n    if sfo['APP_VER'] == '01.33': required.add('runtime/lwjgl-orbis-core-3.3.1.jar')")
    newverifier=out/'verify-ps4-artifacts-1.33.py';newverifier.write_text(verifier);bind(newverifier)
    script=replace(script,quote(oldverifier),quote(newverifier))
    script=replace(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    script=replace(script,"$report['mainInputs']['source']="+quote(old_main['path']),"$report['mainInputs']['source']="+quote(generated_main))
    script=replace(script,'Get-FileHash -LiteralPath '+quote(old_main['path']), 'Get-FileHash -LiteralPath '+quote(generated_main))
    scope="    $report['derivativeScope']='1.31 adds source-built Java ZipFile and system class-loader checks to the working 1.30 runtime. Console result pending; original 1.30 inputs remain preserved.'"
    fields="    $report['lwjglJavaRunnerBuild']=Get-Content -LiteralPath "+quote(runner_path)+" -Raw | ConvertFrom-Json\n"
    fields+="    $report['lwjglJavaReference']=Get-Content -LiteralPath "+quote(reference_path)+" -Raw | ConvertFrom-Json\n"
    fields+="    $report['actualLwjglRuntimeCandidateBuild']=Get-Content -LiteralPath "+quote(runtime_path)+" -Raw | ConvertFrom-Json\n"
    fields+="    $report['actualRuntimeImage']=$report.actualLwjglRuntimeCandidateBuild.runtimeImage\n"
    fields+="    $report['javaLwjglCoreVerified']=$false\n    $report['derivativeScope']='1.33 adds actual LWJGL Java core JNI and source-built jdk.unsupported. zeroBuild and NIO reports describe preserved baseline checks; actualLwjglRuntimeCandidateBuild records the linked 1818-binding derivative and new image. Hardware result pending.'"
    script=replace(script,scope,fields)
    derived=out/'build-console-1.33.ps1';derived.write_text(script);bind(derived)
    command=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(derived),'-NioMetadataProbe','-OutputDirectory',str(out)]
    p=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=600);(out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('Package build failed: '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.33' or evidence['packageValidation']!='passed':raise ValueError('Package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    bind(out/'package/runtime/lwjgl-orbis-core-3.3.1.jar',runner['fixtureJar']['sha256']);bind(out/'package/runtime/lib/modules',runtime['runtimeImage']['sha256'])
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.33','directory':str(out),'inputs':list(inputs.values()),
        'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(generated_main),
        'runnerBuild':b.binding(runner_path),'runnerReference':b.binding(reference_path),'fixtureJar':runner['fixtureJar'],
        'runtimeCandidateBuild':b.binding(runtime_path),'runtimeImage':runtime['runtimeImage'],'baselineCandidate':b.binding(prior_path),
        'generatedBuilder':b.binding(derived),'command':command,'consoleTested':False,'javaLwjglCoreVerified':False,'nativePlay':False}
    target=ROOT/'artifacts/diagnostic-1.33-candidate.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'candidate-package-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'package':str(pkg),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
