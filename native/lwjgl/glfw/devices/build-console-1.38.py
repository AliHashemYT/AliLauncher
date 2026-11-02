"""Preserve 1.37 and append the same-VM physical USB Java callback test."""
import importlib.util,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def quote(x):return "'"+str(x).replace("'","''")+"'"
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected 1.38 anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.38')
    if out.exists():raise ValueError('Preserve existing 1.38 build')
    inputs={}
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting package binding')
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);here=Path(__file__).parent
    prior=read(ROOT/'artifacts/diagnostic-1.37-candidate.json');old_runner=read(prior['runnerBuild']['path']);old_runtime=read(prior['runtimeCandidateBuild']['path'])
    runner_path=ROOT/'artifacts/glfw-java-input-runner-build.json';runner=read(runner_path)
    ref_path=ROOT/'artifacts/glfw-java-input-runner-reference.json';ref=read(ref_path)
    runtime_path=ROOT/'artifacts/openjdk-zero-java-input-candidate.json';runtime=read(runtime_path)
    if ref['buildReport']!=b.binding(runner_path) or ref['casesPassed']!=7 or ref['checks']<110 or ref['actualResult']!=255 or ref['actualDestroyCode']!=0 or ref['injectedSuccessJava']:
        raise ValueError('Actual Java input JNI reference missing')
    for report in (prior,runner,ref,runtime):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    frozen_path=Path(prior['directory'])/'preserved-inputs/index.json';frozen=read(frozen_path)
    if frozen['packageSha256']!=prior['package']['sha256']:raise ValueError('Baseline package preservation mismatch')
    out.mkdir();main=Path(prior['mainSource']['path']).read_text()
    main=once(main,'#define PS4JAVA_APP_VERSION "1.37"','#define PS4JAVA_APP_VERSION "1.38"')
    main=once(main,'#include "input_console.h"','#include "input_console.h"\n#include "java_input_runner.h"\n#include "java_input_session.h"\nextern Ps4LwjglJavaReport ps4jvm_java_input_report;')
    anchor='    ps4jvm_zero_bootstrap_json(file,&zeroReport);'
    main=once(main,anchor,anchor+'''
    char inputJavaJson[2300];
    if(!ps4jvm_java_physical_input_format(&ps4jvm_java_input_report,zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,inputJavaJson,sizeof(inputJavaJson)))
        fprintf(file,",\\\"javaPhysicalInput\\\":%s",inputJavaJson);
    else fprintf(file,",\\\"javaPhysicalInput\\\":{\\\"status\\\":\\\"pending\\\",\\\"physicalJavaInputVerified\\\":false,\\\"nativePlay\\\":false}");
''')
    anchor='void row(uint32_t* pixels,int y,const char* label,int result) {'
    main=once(main,anchor,'''Display* javaInputDisplay=nullptr;
void javaInputStage(const char* message) {
    if(!strncmp(message,"USB ",4)){char scoped[160];snprintf(scoped,sizeof(scoped),"Java input %s",message);stage(scoped);}else stage(message);
    if(!strcmp(message,"Java input native devices open") && javaInputDisplay && javaInputDisplay->frames[0]) {
        uint32_t* pixels=javaInputDisplay->frames[javaInputDisplay->current];
        rect(pixels,0,0,width,height,0xff0c1425);
        text(pixels,70,80,"JAVA USB INPUT TEST - 30 SECONDS",0xff56dfaf,4);
        text(pixels,70,190,"PRESS W A S D AND TYPE A FEW LETTERS",0xffedf5ff,3);
        text(pixels,70,260,"MOVE MOUSE - LEFT AND RIGHT CLICK - SCROLL",0xffedf5ff,2);
        text(pixels,70,340,"WAIT FOR DASHBOARD - THEN SQUARE EXPORT - CIRCLE EXIT",0xffa8b7ce,2);
        text(pixels,70,410,"NATIVE PLAY REMAINS LOCKED",0xffa8b7ce,2);
        log("Java input instruction frame",javaInputDisplay->present(2));
    }
}
'''+anchor)
    anchor='    zeroCode=ps4jvm_zero_bootstrap_probe(&zeroReport,mesaStage);'
    main=once(main,anchor,'''#ifndef PS4JAVA_EMULATOR_SMOKE
    javaInputDisplay=&display;
    log("Java input source configuration",ps4java_java_input_configure_orbis(user,pad,javaInputStage));
#else
    log("Java physical input requires hardware",ENODEV);
#endif
'''+anchor+'\n    javaInputDisplay=nullptr;')
    main=once(main,'        2\n#else\n        1','        3\n#else\n        1')
    start=main.index('        if(usbPage==5) {');end=main.index('        } else if(usbPage==4) {',start)
    main=main[:start]+'''        if(usbPage==5) {
            text(pixels,70,175,"JAVA USB INPUT - LWJGL CALLBACKS",0xff56dfaf,3);
            char line[120];snprintf(line,sizeof(line),"JAVA RESULT %d / 255 - CODE %d",ps4jvm_java_input_report.result,ps4jvm_java_input_report.code);
            text(pixels,70,225,line,0xffedf5ff,3);
            text(pixels,70,275,(ps4jvm_java_input_report.result&2)?"JAVA WASD OBSERVED":"JAVA WASD PENDING",0xffedf5ff,2);
            text(pixels,70,310,(ps4jvm_java_input_report.result&4)?"JAVA TEXT CALLBACK OBSERVED":"JAVA TEXT PENDING",0xffedf5ff,2);
            text(pixels,70,345,(ps4jvm_java_input_report.result&56)==56?"JAVA MOUSE / CLICKS / SCROLL OBSERVED":"JAVA MOUSE GROUPS PENDING",0xffedf5ff,2);
            text(pixels,70,380,(ps4jvm_java_input_report.result&64)?"JAVA GAMEPAD RECOGNIZED":"JAVA GAMEPAD PENDING",0xffa8b7ce,2);
            text(pixels,70,435,"SQUARE EXPORT - CIRCLE EXIT - TRIANGLE PAGES",0xffa8b7ce,2);
            text(pixels,70,480,"MINECRAFT PLAY LOCKED - GAME FRAMES AND AUDIO PENDING",0xffffad66,2);
'''+main[end:]
    # The Java worker owns and closes these devices. Avoid a second native
    # initialization/window after JVM destruction; use the established Pad UI.
    anchor='''    stage("direct USB input initialization");
    int nativeInputCode=ps4java_input_console_start(user,pad,stage);
    log("native GLFW USB input code",nativeInputCode);
    writeReport("/data/ps4java/capabilities.json");'''
    main=once(main,anchor,'''    stage("Java input finished - controller dashboard");
    writeReport("/data/ps4java/capabilities.json");''')
    start=main.index('        double pointerX=640,pointerY=360;');end=main.index('        results.display=display.present(frame);',start)
    main=main[:start]+main[end:]
    source=out/'main_java_input.cpp';source.write_text(main);bind(source)
    script=Path(prior['generatedBuilder']['path']).read_text();bind(prior['generatedBuilder']['path'],prior['generatedBuilder']['sha256'])
    script=script.replace(quote(prior['mainSource']['path']),quote(source))
    script=once(script,'$zeroSource='+quote(old_runner['generatedBootstrap']['path']),'$zeroSource='+quote(runner['generatedBootstrap']['path']))
    script=once(script,"'-c',$zeroSource,'-o',$zeroTarget","'-I',"+quote(here)+",'-I',"+quote(runner['outputDirectory'])+",'-c',$zeroSource,'-o',$zeroTarget")
    script=once(script,quote(old_runtime['tableObject']['path']),quote(runtime['tableObject']['path']))
    additions=[row['path'] for row in runtime['objects']]+[row['path'] for row in runner['objects'][:2]]
    script=once(script,"$linkFlags = @('--eh-frame-hdr')",'$dependencyObjects=@('+','.join(quote(path) for path in additions)+')+$dependencyObjects\n'+"$linkFlags = @('--eh-frame-hdr')")
    script=once(script,"if($NioMetadataProbe) { $appVersion='1.37' }","if($NioMetadataProbe) { $appVersion='1.38' }")
    anchor=" -Destination (Join-Path $stage 'runtime/lwjgl-orbis-glfw-3.3.1.jar')"
    script=once(script,anchor,anchor+'\n    Copy-Item -LiteralPath '+quote(runner['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/ps4-java-input-probe.jar')")
    script=once(script,"runtime/ps4-java-opengl-probe.jar runtime/lwjgl-orbis-glfw-3.3.1.jar'","runtime/ps4-java-opengl-probe.jar runtime/lwjgl-orbis-glfw-3.3.1.jar runtime/ps4-java-input-probe.jar'")
    old_verifier=Path(prior['directory'])/'verify-ps4-artifacts-1.37.py';bind(old_verifier)
    text=old_verifier.read_text().replace("'1.37'","'1.37','1.38'").replace("'01.37'","'01.37','01.38'")
    anchor="    required = {'eboot.bin'"
    # Extend the existing runtime-file gate without weakening it.
    line=next(line for line in text.splitlines() if "required.add('runtime/lwjgl-orbis-glfw-3.3.1.jar')" in line)
    text=once(text,line,line+"\n    if sfo['APP_VER'] == '01.38': required.add('runtime/ps4-java-input-probe.jar')")
    verifier=out/'verify-ps4-artifacts-1.38.py';verifier.write_text(text);bind(verifier);script=once(script,quote(old_verifier),quote(verifier))
    script=once(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    anchor="    $report['controllerEventsVerified']=$false"
    script=once(script,anchor,anchor+"\n    $report['javaInputRunnerBuild']=Get-Content -LiteralPath "+quote(runner_path)+" -Raw | ConvertFrom-Json\n    $report['javaInputRunnerReference']=Get-Content -LiteralPath "+quote(ref_path)+" -Raw | ConvertFrom-Json\n    $report['actualJavaInputRuntimeBuild']=Get-Content -LiteralPath "+quote(runtime_path)+" -Raw | ConvertFrom-Json\n    $report['physicalJavaInputVerified']=$false")
    scope=next(line for line in script.splitlines() if "$report['derivativeScope']=" in line)
    script=once(script,scope,"    $report['derivativeScope']='1.38 preserves prior VM/GLFW/native USB gates and appends real LWJGL Java USB callback polling. actualJavaInputRuntimeBuild records the three additional JNI entries; prior runtime fields identify preserved baselines. Hardware Java input, game frames/audio and gameplay remain unverified.'")
    builder=out/'build-console-1.38.ps1';builder.write_text(script);bind(builder)
    p=subprocess.run(['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(builder),'-NioMetadataProbe','-OutputDirectory',str(out)],capture_output=True,text=True,errors='replace',timeout=600)
    (out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('1.38 build failed '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.38' or evidence['packageValidation']!='passed':raise ValueError('Java input package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={**prior,'appVersion':'1.38','directory':str(out),'inputs':list(inputs.values()),'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,
        'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(source),'generatedBuilder':b.binding(builder),'baselineCandidate':b.binding(ROOT/'artifacts/diagnostic-1.37-candidate.json'),
        'baselinePreservationIndex':b.binding(frozen_path),'javaInputRunnerBuild':b.binding(runner_path),'javaInputRunnerReference':b.binding(ref_path),
        'javaInputRuntimeBuild':b.binding(runtime_path),'javaInputFixtureJar':runner['fixtureJar'],'physicalJavaInputVerified':False}
    data=json.dumps(report,indent=2)+'\n';(out/'candidate-package-report.json').write_text(data);target=ROOT/'artifacts/diagnostic-1.38-candidate.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'package':str(pkg),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
