"""Derive Diagnostics 1.35 without altering the successful 1.34 build."""
import importlib.util
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def quote(x):return "'"+str(x).replace("'","''")+"'"
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected GLFW package anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.35')
    if out.exists():raise ValueError('Preserve previous 1.35 output')
    inputs={}
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);prior=read(ROOT/'artifacts/diagnostic-1.34-candidate.json');old_runner=read(ROOT/'artifacts/lwjgl-opengl-runner-build-1.34.json');old_runtime=read(ROOT/'artifacts/openjdk-zero-opengl-candidate.json')
    runner_path=ROOT/'artifacts/glfw-java-runner-build.json';runner=read(runner_path);reference_path=ROOT/'artifacts/glfw-java-runner-reference.json';reference=read(reference_path);runtime_path=ROOT/'artifacts/openjdk-zero-glfw-candidate.json';runtime=read(runtime_path)
    if reference['buildReport']!=b.binding(runner_path) or reference['casesPassed']!=7 or reference['actualResult']!=511 or reference['actualDestroyCode']!=0 or reference['injectedSuccessJava']:
        raise ValueError('Real GLFW JNI reference missing')
    for report in (prior,runner,reference,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    out.mkdir()
    main=Path(prior['mainSource']['path']).read_text();main=once(main,'#define PS4JAVA_APP_VERSION "1.34"','#define PS4JAVA_APP_VERSION "1.35"')
    main=once(main,'extern Ps4JavaGLReport ps4jvm_java_gl_report;','extern Ps4JavaGLReport ps4jvm_java_gl_report;\n#include "glfw_runner.h"\nextern Ps4LwjglJavaReport ps4jvm_java_glfw_report;')
    anchor='    ps4jvm_zero_bootstrap_json(file,&zeroReport);'
    main=once(main,anchor,anchor+'''
    char glfwJson[1500];
    if(!ps4jvm_java_glfw_format(&ps4jvm_java_glfw_report,zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,glfwJson,sizeof(glfwJson)))
        fprintf(file,",\\\"javaGlfw\\\":%s",glfwJson);
    else fprintf(file,",\\\"javaGlfw\\\":{\\\"status\\\":\\\"pending\\\",\\\"javaGlfwVerified\\\":false}");
''')
    old=next(line for line in main.splitlines() if line.startswith('        char nioLine[112];snprintf'))
    main=once(main,old,'        char nioLine[112];snprintf(nioLine,sizeof(nioLine),"JAVA GL %s - GLFW %s RESULT %d STAGE %d",ps4jvm_java_gl_report.invocation.result==511?"PASS":"FAIL",zeroCode==0 && ps4jvm_java_glfw_report.stage==6 && ps4jvm_java_glfw_report.result==511?"PASS":"FAIL",ps4jvm_java_glfw_report.result,ps4jvm_java_glfw_report.stage);')
    source=out/'main_glfw.cpp';source.write_text(main);bind(source)
    script=Path(prior['generatedBuilder']['path']).read_text()
    if script.count(quote(prior['mainSource']['path']))!=3:raise ValueError('Unexpected main source bindings')
    script=script.replace(quote(prior['mainSource']['path']),quote(source));script=once(script,quote(source)+",'-I',",quote(source)+",'-I',"+quote(ROOT/'native/lwjgl/glfw')+",'-I',")
    script=once(script,'$zeroSource='+quote(old_runner['generatedBootstrap']['path']),'$zeroSource='+quote(runner['generatedBootstrap']['path']))
    script=once(script,"'-c',$zeroSource,'-o',$zeroTarget","'-I',"+quote(ROOT/'native/lwjgl/glfw')+",'-I',"+quote(runner['outputDirectory'])+",'-c',$zeroSource,'-o',$zeroTarget")
    for key in ('hotspotArchive','tableObject'):script=once(script,quote(old_runtime[key]['path']),quote(runtime[key]['path']))
    additions=[runtime['providerObject']['path'],runtime['inputObject']['path'],runtime['nativeGlfwArchive']['path'],runner['objects'][0]['path'],runner['objects'][1]['path']]
    script=once(script,"$linkFlags = @('--eh-frame-hdr')",'$dependencyObjects=@('+','.join(quote(path) for path in additions)+')+$dependencyObjects\n' +"$linkFlags = @('--eh-frame-hdr')")
    script=once(script,"if($NioMetadataProbe) { $appVersion='1.34' }","if($NioMetadataProbe) { $appVersion='1.35' }")
    anchor='    Copy-Item -LiteralPath '+quote(old_runner['probeJar']['path'])+" -Destination (Join-Path $stage 'runtime/ps4-java-opengl-probe.jar')"
    script=once(script,anchor,anchor+'\n    Copy-Item -LiteralPath '+quote(runner['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/lwjgl-orbis-glfw-3.3.1.jar')")
    script=once(script,"runtime/lwjgl-opengl-3.3.1.jar runtime/ps4-java-opengl-probe.jar'","runtime/lwjgl-opengl-3.3.1.jar runtime/ps4-java-opengl-probe.jar runtime/lwjgl-orbis-glfw-3.3.1.jar'")
    old_verifier=Path(prior['directory'])/'verify-ps4-artifacts-1.34.py';bind(old_verifier);text=old_verifier.read_text();text=text.replace("'1.34'","'1.34','1.35'").replace("'01.34'","'01.34','01.35'")
    # The standalone equality from 1.34 becomes membership for both derivatives.
    text=text.replace("if sfo['APP_VER'] == '01.34','01.35':","if sfo['APP_VER'] in ('01.34','01.35'):")
    anchor="if sfo['APP_VER'] in ('01.34','01.35'): required.update(('runtime/lwjgl-opengl-3.3.1.jar','runtime/ps4-java-opengl-probe.jar'))"
    text=once(text,anchor,anchor+"\n    if sfo['APP_VER'] == '01.35': required.add('runtime/lwjgl-orbis-glfw-3.3.1.jar')")
    verifier=out/'verify-ps4-artifacts-1.35.py';verifier.write_text(text);bind(verifier);script=once(script,quote(old_verifier),quote(verifier))
    script=once(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    anchor="    $report['javaOpenGLVerified']=$false"
    extra="\n    $report['glfwRunnerBuild']=Get-Content -LiteralPath "+quote(runner_path)+" -Raw | ConvertFrom-Json\n    $report['glfwRunnerReference']=Get-Content -LiteralPath "+quote(reference_path)+" -Raw | ConvertFrom-Json\n    $report['actualGlfwRuntimeBuild']=Get-Content -LiteralPath "+quote(runtime_path)+" -Raw | ConvertFrom-Json\n    $report['javaGlfwVerified']=$false\n    $report['controllerEventsVerified']=$false"
    script=once(script,anchor,anchor+extra)
    lines=script.splitlines();index=next(i for i,line in enumerate(lines) if "$report['derivativeScope']=" in line);lines[index]="    $report['derivativeScope']='1.35 appends genuine Java GLFW/libffi error, resize and supplied cursor callbacks. actualGlfwRuntimeBuild records the 4054-binding derivative. Prior GL/core fields describe preserved dependencies. Physical controller and VideoOut integration remain unverified.'";script='\n'.join(lines)+'\n'
    builder=out/'build-console-1.35.ps1';builder.write_text(script);bind(builder)
    cmd=['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(builder),'-NioMetadataProbe','-OutputDirectory',str(out)]
    p=subprocess.run(cmd,capture_output=True,text=True,errors='replace',timeout=600);(out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('GLFW package build failed '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.35' or evidence['packageValidation']!='passed':raise ValueError('GLFW package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.35','directory':str(out),'inputs':list(inputs.values()),'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,
        'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(source),'runnerBuild':b.binding(runner_path),'runnerReference':b.binding(reference_path),'runtimeCandidateBuild':b.binding(runtime_path),
        'fixtureJar':runner['fixtureJar'],'runtimeImage':runtime['runtimeImage'],'baselineCandidate':b.binding(ROOT/'artifacts/diagnostic-1.34-candidate.json'),'generatedBuilder':b.binding(builder),
        'consoleTested':False,'javaGlfwVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'candidate-package-report.json').write_text(data);target=ROOT/'artifacts/diagnostic-1.35-candidate.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'package':str(pkg),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
