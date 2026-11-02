"""Append automatic Java frame presentation; preserve the completed USB test."""
import importlib.util,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def quote(x):return "'"+str(x).replace("'","''")+"'"
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected frame package anchor '+old)
    return text.replace(old,new)

def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.39')
    if out.exists():raise ValueError('Preserve existing 1.39 output')
    inputs={}
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting package hash '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);here=Path(__file__).parent
    prior=read(ROOT/'artifacts/diagnostic-1.38-candidate.json');old_runner=read(prior['javaInputRunnerBuild']['path']);old_runtime=read(prior['javaInputRuntimeBuild']['path'])
    runner_path=ROOT/'artifacts/glfw-java-frame-runner-build.json';runner=read(runner_path)
    ref_path=ROOT/'artifacts/glfw-java-frame-runner-reference.json';ref=read(ref_path)
    runtime_path=ROOT/'artifacts/openjdk-zero-java-frame-candidate.json';runtime=read(runtime_path)
    session_path=ROOT/'artifacts/glfw-java-frame-session-reference.json';session=read(session_path)
    if (ref['buildReport']!=b.binding(runner_path) or ref['casesPassed']<7 or ref['checks']<100 or ref['actualResult']!=31
            or ref['actualCreateCode']!=0 or ref['actualDestroyCode']!=0 or ref['injectedSuccessJava'] is not False):
        raise ValueError('Actual Java frame JNI reference missing')
    if (runtime['staticBindings']!=4060 or runtime['baselineBindingsPreserved']!=4057 or runtime['hotspotArchiveUnchanged'] is not True
            or runtime['hotspotArchive']!=old_runtime['hotspotArchive'] or session['fixtureJar']!=runner['fixtureJar']):
        raise ValueError('Frame runtime/fixture identity mismatch')
    for report in (prior,runner,ref,runtime,session):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    frozen_path=Path(prior['directory'])/'preserved-inputs/index.json';frozen=read(frozen_path)
    if frozen['packageSha256']!=prior['package']['sha256']:raise ValueError('Missing baseline preservation')
    main=Path(prior['mainSource']['path']).read_text()
    main=once(main,'#define PS4JAVA_APP_VERSION "1.38"','#define PS4JAVA_APP_VERSION "1.39"')
    main=main.replace('#include "java_input_runner.h"','#include "java_frame_runner.h"').replace('#include "java_input_session.h"','#include "java_frame_session.h"')
    main=main.replace('ps4jvm_java_input_report','ps4jvm_java_frame_report')
    start=main.index('    char inputJavaJson[2300];');end=main.index('    char nativeInputJson[2048];',start)
    legacy_start=end;legacy_end=main.index('#endif',legacy_start)
    legacy_reports=main[legacy_start:legacy_end]
    main=main[:start]+'''    char frameJavaJson[2500];
    if(!ps4jvm_java_frame_format(&ps4jvm_java_frame_report,zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,frameJavaJson,sizeof(frameJavaJson)))
        fprintf(file,",\\\"javaFrame\\\":%s",frameJavaJson);
    else fprintf(file,",\\\"javaFrame\\\":{\\\"status\\\":\\\"pending\\\",\\\"videoOutPresented\\\":false,\\\"nativePlay\\\":false}");
    fprintf(file,",\\\"javaPhysicalInput\\\":{\\\"status\\\":\\\"not_retested\\\",\\\"previousVerifiedVersion\\\":\\\"1.38\\\",\\\"physicalJavaInputVerified\\\":false,\\\"nativePlay\\\":false}");
'''+main[end:]
    if legacy_reports not in main:raise ValueError('Lost retained Java/native report serializers')
    start=main.index('Display* javaInputDisplay=nullptr;');end=main.index('void row(',start)
    main=main[:start]+'''void javaFrameStage(const char* message) {stage(message);}
'''+main[end:]
    main=once(main,'    Display display;','    int64_t dashboardFirstFlip=3;\n    Display display;')
    anchor='''#ifndef PS4JAVA_EMULATOR_SMOKE
    javaInputDisplay=&display;
    log("Java input source configuration",ps4java_java_input_configure_orbis(user,pad,javaInputStage));
#else
    log("Java physical input requires hardware",ENODEV);
#endif'''
    main=once(main,anchor,'''    Ps4JavaVideoConsumer javaVideo={display.handle,width,height,width,display.current,
        {display.frames[0],display.frames[1]},(size_t)width*height,2,0,0};
#ifndef PS4JAVA_EMULATOR_SMOKE
    log("Java frame source configuration",ps4java_java_frame_configure_orbis(&javaVideo,pad,javaFrameStage));
#else
    log("Java frame presentation requires hardware",ENODEV);
#endif''')
    main=once(main,'    javaInputDisplay=nullptr;', '''#ifndef PS4JAVA_EMULATOR_SMOKE
    // Java's worker has stopped; only acknowledge a handoff after its native
    // consumer released the pending flip. Never draw over a submitted buffer.
    if(javaVideo.pending_flip_id) {
        stage("Java frame pending flip prevents dashboard reuse");
        writeReport("/data/ps4java/capabilities.json");
        for(;;) {
            OrbisPadData failedInput{};
            if(pad>=0 && scePadReadState(pad,&failedInput)>=0 && (failedInput.buttons&ORBIS_PAD_BUTTON_CIRCLE)) {
                stage("shell-exit-request");if(logfile)sceKernelFsync(fileno(logfile));closeHistoryLog();
                log("shell exit returned",applicationExit.request());
            }
            sceKernelUsleep(16000);
        }
    }
    display.current=javaVideo.current_buffer;
    dashboardFirstFlip=javaVideo.next_flip_id;
    stage("Java frame display ownership returned");
#endif''')
    main=main.replace('Java input finished - controller dashboard','Java frame finished - controller dashboard')
    main=once(main,'        3\n#else\n        1','        dashboardFirstFlip\n#else\n        1')
    start=main.index('        if(usbPage==5) {');end=main.index('        } else if(usbPage==4) {',start)
    main=main[:start]+'''        if(usbPage==5) {
            text(pixels,70,175,"AUTOMATIC JAVA FRAME PRESENTATION",0xff56dfaf,3);
            char line[120];snprintf(line,sizeof(line),"JAVA RESULT %d / 31 - CODE %d",ps4jvm_java_frame_report.result,ps4jvm_java_frame_report.code);
            text(pixels,70,225,line,0xffedf5ff,3);
            snprintf(line,sizeof(line),"FRAMES %lld - ERRORS %lld",(long long)ps4java_java_frame_metric(4),(long long)ps4java_java_frame_metric(5));
            text(pixels,70,285,line,0xffedf5ff,3);
            text(pixels,70,345,"PREVIOUS KEYBOARD AND MOUSE TEST PRESERVED",0xffa8b7ce,2);
            text(pixels,70,390,"SQUARE EXPORT - CIRCLE EXIT - TRIANGLE PAGES",0xffa8b7ce,2);
            text(pixels,70,435,"SOFTWARE RENDERER - GPU ACCELERATION PENDING",0xffffad66,2);
            text(pixels,70,480,"MINECRAFT PLAY LOCKED - AUDIO AND GAME PENDING",0xffffad66,2);
'''+main[end:]
    script=Path(prior['generatedBuilder']['path']).read_text();bind(prior['generatedBuilder']['path'],prior['generatedBuilder']['sha256'])
    source=out/'main_java_frame.cpp';script=script.replace(quote(prior['mainSource']['path']),quote(source))
    script=once(script,'$zeroSource='+quote(old_runner['generatedBootstrap']['path']),'$zeroSource='+quote(runner['generatedBootstrap']['path']))
    script=script.replace(quote(old_runner['outputDirectory']),quote(runner['outputDirectory']))
    script=once(script,quote(old_runtime['tableObject']['path']),quote(runtime['tableObject']['path']))
    for old,new in zip(old_runner['objects'][:2],runner['objects'][:2]):script=once(script,quote(old['path']),quote(new['path']))
    script=once(script,"$linkFlags = @('--eh-frame-hdr')",'$dependencyObjects=@('+','.join(quote(row['path']) for row in runtime['objects'])+')+$dependencyObjects\n'+"$linkFlags = @('--eh-frame-hdr')")
    script=once(script,"if($NioMetadataProbe) { $appVersion='1.38' }","if($NioMetadataProbe) { $appVersion='1.39' }")
    anchor=" -Destination (Join-Path $stage 'runtime/ps4-java-input-probe.jar')"
    script=once(script,anchor,anchor+'\n    Copy-Item -LiteralPath '+quote(runner['fixtureJar']['path'])+" -Destination (Join-Path $stage 'runtime/ps4-java-frame-probe.jar')")
    script=once(script,"runtime/lwjgl-orbis-glfw-3.3.1.jar runtime/ps4-java-input-probe.jar'","runtime/lwjgl-orbis-glfw-3.3.1.jar runtime/ps4-java-input-probe.jar runtime/ps4-java-frame-probe.jar'")
    old_verifier=Path(prior['directory'])/'verify-ps4-artifacts-1.38.py';bind(old_verifier)
    text=old_verifier.read_text().replace("'1.38'","'1.38','1.39'").replace("'01.38'","'01.38','01.39'")
    # Correct the required-file condition expanded above, preserving the1.38 gate.
    text=text.replace("if sfo['APP_VER'] == '01.38','01.39':", "if sfo['APP_VER'] in ('01.38','01.39'):")
    line=next(line for line in text.splitlines() if "required.add('runtime/ps4-java-input-probe.jar')" in line)
    text=once(text,line,line+"\n    if sfo['APP_VER'] == '01.39': required.add('runtime/ps4-java-frame-probe.jar')")
    verifier=out/'verify-ps4-artifacts-1.39.py';script=once(script,quote(old_verifier),quote(verifier))
    script=once(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    anchor="    $report['physicalJavaInputVerified']=$false"
    script=once(script,anchor,anchor+"\n    $report['javaFrameRunnerBuild']=Get-Content -LiteralPath "+quote(runner_path)+" -Raw | ConvertFrom-Json\n    $report['javaFrameRunnerReference']=Get-Content -LiteralPath "+quote(ref_path)+" -Raw | ConvertFrom-Json\n    $report['actualJavaFrameRuntimeBuild']=Get-Content -LiteralPath "+quote(runtime_path)+" -Raw | ConvertFrom-Json\n    $report['javaFrameSessionReference']=Get-Content -LiteralPath "+quote(session_path)+" -Raw | ConvertFrom-Json\n    $report['videoOutPresented']=$false")
    scope=next(line for line in script.splitlines() if "$report['derivativeScope']=" in line)
    script=once(script,scope,"    $report['derivativeScope']='1.39 retains previous Java/core/OpenGL/GLFW and platform gates. The automatic same-VM frame worker adds texture rendering and real GLFW swaps into borrowed VideoOut buffers. Prior physical USB proof stays in1.38; this package does not repeat it. Hardware frame presentation, audio and gameplay await verification; software rendering only.'")
    builder=out/'build-console-1.39.ps1'
    # Generation and syntax checks finish before the output checkout is created.
    compile(text,str(verifier),'exec')
    out.mkdir();source.write_text(main);verifier.write_text(text);builder.write_text(script)
    for path in (source,verifier,builder):bind(path)
    proc=subprocess.run(['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(builder),'-NioMetadataProbe','-OutputDirectory',str(out)],capture_output=True,text=True,errors='replace',timeout=600)
    (out/'build.log').write_text(proc.stdout+proc.stderr)
    if proc.returncode:raise ValueError('1.39 build failed '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.39' or evidence['packageValidation']!='passed':raise ValueError('Frame package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={**prior,'appVersion':'1.39','directory':str(out),'inputs':list(inputs.values()),'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,
        'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(source),'generatedBuilder':b.binding(builder),
        'baselineCandidate':b.binding(ROOT/'artifacts/diagnostic-1.38-candidate.json'),'baselinePreservationIndex':b.binding(frozen_path),
        'javaFrameRunnerBuild':b.binding(runner_path),'javaFrameRunnerReference':b.binding(ref_path),'javaFrameRuntimeBuild':b.binding(runtime_path),
        'javaFrameFixtureJar':runner['fixtureJar'],'javaFrameSessionReference':b.binding(session_path),'videoOutPresented':False,'physicalInputRetested':False}
    data=json.dumps(report,indent=2)+'\n';(out/'candidate-package-report.json').write_text(data);target=ROOT/'artifacts/diagnostic-1.39-candidate.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'package':str(pkg),'sha256':evidence['sha256']}))

if __name__=='__main__':main()
