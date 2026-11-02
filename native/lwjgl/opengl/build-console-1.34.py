"""Package the actual Java/Mesa graphics probe in isolated Diagnostics 1.34."""
import importlib.util
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def quote(x):return "'"+str(x).replace("'","''")+"'"
def replace(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected package anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.34')
    if out.exists():raise ValueError('Preserve previous 1.34 package before rebuilding')
    inputs={}
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);prior=read(ROOT/'artifacts/diagnostic-1.33-candidate.json');core=read(ROOT/'artifacts/lwjgl-java-runner-build-1.33.json')
    runner_path=ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json';runner=read(runner_path)
    reference_path=ROOT/'artifacts/lwjgl-opengl-runner-reference-1.34.json';reference=read(reference_path)
    runtime_path=ROOT/'artifacts/openjdk-zero-opengl-candidate.json';runtime=read(runtime_path)
    if reference['buildReport']!=b.binding(runner_path) or reference['casesPassed']!=7 or not reference['productionJavaGLWorkerExecuted'] or reference['injectedSuccessJava'] or reference['actualDestroyCode']!=0:
        raise ValueError('Missing actual GL runner reference')
    for report in (prior,runner,reference,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    out.mkdir()
    main=Path(prior['mainSource']['path']).read_text();main=replace(main,'#define PS4JAVA_APP_VERSION "1.33"','#define PS4JAVA_APP_VERSION "1.34"')
    main=replace(main,'extern Ps4LwjglJavaReport ps4jvm_lwjgl_java_report;','extern Ps4LwjglJavaReport ps4jvm_lwjgl_java_report;\n#include "gl_runner.h"\nextern Ps4JavaGLReport ps4jvm_java_gl_report;')
    anchor='    ps4jvm_zero_bootstrap_json(file,&zeroReport);'
    main=replace(main,anchor,anchor+'''
    char javaGLJson[1800];
    if(!ps4jvm_java_gl_format(&ps4jvm_java_gl_report,zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,javaGLJson,sizeof(javaGLJson)))
        fprintf(file,",\\\"javaOpenGL\\\":%s",javaGLJson);
    else fprintf(file,",\\\"javaOpenGL\\\":{\\\"status\\\":\\\"pending\\\",\\\"javaOpenGLVerified\\\":false}");
''')
    start='        char nioLine[112];snprintf(nioLine,sizeof(nioLine),'
    old=next(line for line in main.splitlines() if line.startswith(start))
    new='        char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA CORE %s - JAVA GL %s RESULT %d STAGE %d",ps4jvm_lwjgl_java_report.result==255?"PASS":"FAIL",zeroCode==0 && ps4jvm_java_gl_report.invocation.stage==6 && ps4jvm_java_gl_report.invocation.result==511?"PASS":"FAIL",ps4jvm_java_gl_report.invocation.result,ps4jvm_java_gl_report.invocation.stage);'
    main=replace(main,old,new);generated=out/'main_gl.cpp';generated.write_text(main);bind(generated)
    script=Path(prior['generatedBuilder']['path']).read_text()
    if script.count(quote(prior['mainSource']['path']))!=3:raise ValueError('Unexpected main bindings')
    script=script.replace(quote(prior['mainSource']['path']),quote(generated))
    script=replace(script,quote(generated)+",'-I',",quote(generated)+",'-I',"+quote(ROOT/'native/lwjgl/opengl')+",'-I',")
    script=replace(script,'$zeroSource='+quote(core['generatedBootstrap']['path']),'$zeroSource='+quote(runner['generatedBootstrap']['path']))
    script=replace(script,"'-c',$zeroSource,'-o',$zeroTarget","'-I',"+quote(ROOT/'native/lwjgl/opengl')+",'-I',"+quote(runner['outputDirectory'])+",'-c',$zeroSource,'-o',$zeroTarget")
    # Header search must resolve new core-JAR bytes before the prior runner headers.
    script=replace(script,"'-I',"+quote(core['outputDirectory'])+",'-I',"+quote(ROOT/'native/lwjgl/opengl'),"'-I',"+quote(runner['outputDirectory'])+",'-I',"+quote(ROOT/'native/lwjgl/opengl'))
    previous_runtime=read(ROOT/'artifacts/openjdk-zero-lwjgl-candidate-1.33.json')
    for key in ('hotspotArchive','tableObject'):script=replace(script,quote(previous_runtime[key]['path']),quote(runtime[key]['path']))
    anchor="$linkFlags = @('--eh-frame-hdr')"
    additions=[runtime['bridgeObject']['path'],runtime['nativeOpenGLArchive']['path'],runner['objects'][0]['path'],runner['objects'][1]['path']]
    script=replace(script,anchor,'$dependencyObjects=@('+','.join(quote(p) for p in additions)+')+$dependencyObjects\n'+anchor)
    script=replace(script,"if($NioMetadataProbe) { $appVersion='1.33' }","if($NioMetadataProbe) { $appVersion='1.34' }")
    script=replace(script,quote(core['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/lwjgl-orbis-core-3.3.1.jar')",quote(runner['coreJar']['path'])+" -Destination (Join-Path $stage 'runtime/lwjgl-orbis-core-3.3.1.jar')\n    Copy-Item -LiteralPath "+quote(runner['glJar']['path'])+" -Destination (Join-Path $stage 'runtime/lwjgl-opengl-3.3.1.jar')\n    Copy-Item -LiteralPath "+quote(runner['probeJar']['path'])+" -Destination (Join-Path $stage 'runtime/ps4-java-opengl-probe.jar')")
    script=replace(script,"runtime/Ps4JavaBootstrapProbe.class runtime/ps4-java-archive-probe.jar runtime/lwjgl-orbis-core-3.3.1.jar'","runtime/Ps4JavaBootstrapProbe.class runtime/ps4-java-archive-probe.jar runtime/lwjgl-orbis-core-3.3.1.jar runtime/lwjgl-opengl-3.3.1.jar runtime/ps4-java-opengl-probe.jar'")
    oldverifier=Path(prior['directory'])/'verify-ps4-artifacts-1.33.py';bind(oldverifier);text=oldverifier.read_text()
    text=text.replace("'1.33'","'1.33','1.34'").replace("('01.31','01.33')","('01.31','01.33','01.34')")
    text=replace(text,"if sfo['APP_VER'] == '01.33': required.add('runtime/lwjgl-orbis-core-3.3.1.jar')","if sfo['APP_VER'] in ('01.33','01.34'): required.add('runtime/lwjgl-orbis-core-3.3.1.jar')\n    if sfo['APP_VER'] == '01.34': required.update(('runtime/lwjgl-opengl-3.3.1.jar','runtime/ps4-java-opengl-probe.jar'))")
    verifier=out/'verify-ps4-artifacts-1.34.py';verifier.write_text(text);bind(verifier)
    script=replace(script,quote(oldverifier),quote(verifier));script=replace(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    anchor="    $report['javaLwjglCoreVerified']=$false"
    fields="\n    $report['glRunnerBuild']=Get-Content -LiteralPath "+quote(runner_path)+" -Raw | ConvertFrom-Json\n    $report['glRunnerReference']=Get-Content -LiteralPath "+quote(reference_path)+" -Raw | ConvertFrom-Json\n    $report['actualOpenGLRuntimeBuild']=Get-Content -LiteralPath "+quote(runtime_path)+" -Raw | ConvertFrom-Json\n    $report['actualCoreJar']=$report.glRunnerBuild.coreJar\n    $report['javaOpenGLVerified']=$false"
    script=replace(script,anchor,anchor+fields)
    script=replace(script,"    $report['derivativeScope']='1.33 adds actual LWJGL Java core JNI and source-built jdk.unsupported. zeroBuild and NIO reports describe preserved baseline checks; actualLwjglRuntimeCandidateBuild records the linked 1818-binding derivative and new image. Hardware result pending.'",
        "    $report['derivativeScope']='1.34 adds actual Java OpenGL/Mesa calls in a joined worker to the 1.33 foundation. actualOpenGLRuntimeBuild records 4050 bindings and actualCoreJar records the bounded GL-loading derivative. Original baseline fields retain historical scope. Hardware GL result pending.'")
    builder=out/'build-console-1.34.ps1';builder.write_text(script);bind(builder)
    command=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(builder),'-NioMetadataProbe','-OutputDirectory',str(out)]
    p=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=600);(out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('Package build failed: '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.34' or evidence['packageValidation']!='passed':raise ValueError('Package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.34','directory':str(out),'inputs':list(inputs.values()),
        'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(generated),
        'runnerBuild':b.binding(runner_path),'runnerReference':b.binding(reference_path),'runtimeCandidateBuild':b.binding(runtime_path),
        'coreJar':runner['coreJar'],'glJar':runner['glJar'],'probeJar':runner['probeJar'],'runtimeImage':runtime['runtimeImage'],
        'baselineCandidate':b.binding(ROOT/'artifacts/diagnostic-1.33-candidate.json'),'generatedBuilder':b.binding(builder),
        'consoleTested':False,'javaOpenGLVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'candidate-package-report.json').write_text(data);target=ROOT/'artifacts/diagnostic-1.34-candidate.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'package':str(pkg),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
