"""Retain the verified 1.35 VM; append direct USB input through native GLFW."""
import importlib.util,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def quote(x):return "'"+str(x).replace("'","''")+"'"
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected USB package anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.36')
    if out.exists():raise ValueError('Preserve previous 1.36 output')
    inputs={}
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);prior=read(ROOT/'artifacts/diagnostic-1.35-candidate.json')
    hid_path=ROOT/'artifacts/glfw-hid-reference.json';hid=read(hid_path)
    device_path=ROOT/'artifacts/glfw-device-hooks-reference.json';devices=read(device_path)
    if hid['status']!='passed_desktop_and_strict_linked_orbis_hid' or hid['callbackChecks']<37 or hid['nativeSourceChecks']<30 or not hid['gamepadRemainsAvailable'] or hid['controllerKeyboardEmulation']:
        raise ValueError('Genuine HID/gamepad coexistence reference missing')
    for report in (prior,hid,devices):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    out.mkdir();main=Path(prior['mainSource']['path']).read_text()
    main=once(main,'#define PS4JAVA_APP_VERSION "1.35"','#define PS4JAVA_APP_VERSION "1.36"')
    main=once(main,'#include "glfw_runner.h"','#include "glfw_runner.h"\n#include "input_console.h"')
    anchor='    char glfwJson[1500];'
    main=once(main,anchor,'''    char nativeInputJson[2048];
    if(!ps4java_input_console_json(nativeInputJson,sizeof(nativeInputJson)))
        fprintf(file,",\\\"nativeInput\\\":%s",nativeInputJson);
'''+anchor)
    main=once(main,'    stage("dashboard");', '''#ifndef PS4JAVA_EMULATOR_SMOKE
    stage("direct USB input initialization");
    int nativeInputCode=ps4java_input_console_start(user,pad,stage);
    log("native GLFW USB input code",nativeInputCode);
    writeReport("/data/ps4java/capabilities.json");
#else
    // USB services are outside the guarded emulator smoke path. No invented
    // keyboard/mouse samples, successful callbacks or hardware proof.
    log("native USB input requires physical hardware",ENODEV);
#endif
    stage("dashboard");''')
    main=once(main,'        uint32_t pressed=input.buttons & ~previous; previous=input.buttons;', '''        uint32_t pressed=input.buttons & ~previous; previous=input.buttons;
        unsigned nativeActions=ps4java_input_console_poll();
        if(nativeActions&PS4JAVA_INPUT_EXIT)pressed|=ORBIS_PAD_BUTTON_CIRCLE;
        if(nativeActions&PS4JAVA_INPUT_EXPORT)pressed|=ORBIS_PAD_BUTTON_SQUARE;
        if(nativeActions&PS4JAVA_INPUT_PAGE)pressed|=ORBIS_PAD_BUTTON_TRIANGLE;''')
    main=once(main,'            const int exitCode=applicationExit.request();', '''#ifndef PS4JAVA_EMULATOR_SMOKE
            stage("native USB input stop");ps4java_input_console_stop();stage("native USB input stopped");
#endif
            const int exitCode=applicationExit.request();''')
    main=once(main,'uint32_t previous=0; int usbPage=0;','uint32_t previous=0; int usbPage=5;')
    main=once(main,'                5\n#elif defined(PS4JAVA_MESA_PROBE)','                6\n#elif defined(PS4JAVA_MESA_PROBE)')
    anchor='        if(usbPage==4) {'
    main=once(main,anchor,'''        if(usbPage==5) {
            text(pixels,70,175,"DIRECT USB MOUSE AND KEYBOARD - GLFW",0xff56dfaf,3);
            text(pixels,70,225,"PRESS W A S D - MOVE AND CLICK LEFT / RIGHT - SCROLL",0xffedf5ff,2);
            text(pixels,70,270,"F1 PAGES   F5 EXPORT   ESC EXIT",0xffa8b7ce,2);
            char inputSummary[2048];
            if(!ps4java_input_console_json(inputSummary,sizeof(inputSummary))) {
                text(pixels,70,320,strstr(inputSummary,"\\\"physicalWasdObserved\\\":true")?"WASD CALLBACKS OBSERVED":"WASD CALLBACKS PENDING",0xffedf5ff,2);
                text(pixels,70,355,strstr(inputSummary,"\\\"physicalMouseObserved\\\":true")?"MOUSE MOVE / BUTTONS / SCROLL OBSERVED":"MOUSE CALLBACKS PENDING",0xffedf5ff,2);
                text(pixels,70,390,strstr(inputSummary,"\\\"gamepadRecognized\\\":true")?"GAMEPAD RECOGNIZED - FABRIC MOD INPUT API":"GAMEPAD NOT DETECTED",0xffa8b7ce,2);
            }
            text(pixels,70,450,"MINECRAFT PLAY LOCKED - JAVA GAME INPUT NOT YET VERIFIED",0xffffad66,2);
        } else if(usbPage==4) {''')
    main=once(main,'        results.display=display.present(frame);', '''        double pointerX=640,pointerY=360;ps4java_input_console_pointer(&pointerX,&pointerY);
        if(pointerX>=0 && pointerX<width && pointerY>=0 && pointerY<height) {
            rect(pixels,(int)pointerX,(int)pointerY,12,3,0xffffe060);
            rect(pixels,(int)pointerX,(int)pointerY,3,12,0xffffe060);
        }
        results.display=display.present(frame);''')
    source=out/'main_usb_input.cpp';source.write_text(main);bind(source)
    script=Path(prior['generatedBuilder']['path']).read_text()
    if script.count(quote(prior['mainSource']['path']))!=3:raise ValueError('Main source binding count')
    script=script.replace(quote(prior['mainSource']['path']),quote(source))
    script=once(script,quote(source)+",'-I',",quote(source)+",'-I',"+quote(Path(__file__).parent)+",'-I',")
    additions=[*([row['path'] for row in hid['objects']]),devices['archive']['path']]
    script=once(script,"$linkFlags = @('--eh-frame-hdr')",'$dependencyObjects=@('+','.join(quote(x) for x in additions)+')+$dependencyObjects\n'+"$linkFlags = @('--eh-frame-hdr')")
    script=once(script,"'-lSceVideoOut'","'-lSceKeyboard','-lSceMouse','-lSceVideoOut'")
    script=once(script,"if($NioMetadataProbe) { $appVersion='1.35' }","if($NioMetadataProbe) { $appVersion='1.36' }")
    script=once(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    old_verifier=Path(prior['directory'])/'verify-ps4-artifacts-1.35.py';bind(old_verifier)
    text=old_verifier.read_text().replace("'1.35'","'1.35','1.36'").replace("'01.35'","'01.35','01.36'")
    text=text.replace("if sfo['APP_VER'] == '01.35','01.36':","if sfo['APP_VER'] in ('01.35','01.36'):")
    text=once(text,"    require(set(needed) in (expected, shell_exit_modules), 'Unexpected/missing diagnostic native import module')",
        "    hid_modules=shell_exit_modules | {'libSceKeyboard.prx','libSceMouse.prx'}\n    require(set(needed) in (expected, shell_exit_modules, hid_modules), 'Unexpected/missing diagnostic native import module')")
    verifier=out/'verify-ps4-artifacts-1.36.py';verifier.write_text(text);bind(verifier);script=once(script,quote(old_verifier),quote(verifier))
    anchor="    $report['controllerEventsVerified']=$false"
    script=once(script,anchor,anchor+"\n    $report['hidReference']=Get-Content -LiteralPath "+quote(hid_path)+" -Raw | ConvertFrom-Json\n    $report['deviceReference']=Get-Content -LiteralPath "+quote(device_path)+" -Raw | ConvertFrom-Json\n    $report['physicalKeyboardVerified']=$false\n    $report['physicalMouseVerified']=$false")
    anchor="    $report['derivativeScope']='1.35 appends genuine Java GLFW/libffi error, resize and supplied cursor callbacks. actualGlfwRuntimeBuild records the 4054-binding derivative. Prior GL/core fields describe preserved dependencies. Physical controller and VideoOut integration remain unverified.'"
    script=once(script,anchor,"    $report['derivativeScope']='1.36 preserves the 1.35 Java runtime and adds native direct USB keyboard/mouse GLFW input with gamepad coexistence. Native input callbacks are separate from Java/gameplay verification. No controller keyboard emulation.'")
    license_path=Path(__file__).parent/'ORBisGL-LICENSE.txt';bind(license_path)
    glfw_license=ROOT/'.deps/glfw-3.4/LICENSE.md';bind(glfw_license)
    mark='        [IO.File]::WriteAllText($noticePath,$notice,[Text.UTF8Encoding]::new($false))'
    script=once(script,mark,"        $notice += \"`n`nOrbisGL MIT public mouse ABI reference; source https://github.com/marcussacana/OrbisGL/tree/3f871971ffdc4c32d9b6739269d780f62830ce44 ; license follows.`n\"\n        $notice += Get-Content -LiteralPath "+quote(license_path)+" -Raw\n        $notice += \"`n`nGLFW 3.4; original portable/null/OSMesa sources with project device hooks; license follows.`n\"\n        $notice += Get-Content -LiteralPath "+quote(glfw_license)+" -Raw\n"+mark)
    builder=out/'build-console-1.36.ps1';builder.write_text(script);bind(builder)
    p=subprocess.run(['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(builder),'-NioMetadataProbe','-OutputDirectory',str(out)],capture_output=True,text=True,errors='replace',timeout=600)
    (out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('USB package build failed '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.36' or evidence['packageValidation']!='passed':raise ValueError('USB package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.36','directory':str(out),'inputs':list(inputs.values()),
        'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(source),
        'baselineCandidate':b.binding(ROOT/'artifacts/diagnostic-1.35-candidate.json'),'hidReference':b.binding(hid_path),'deviceReference':b.binding(device_path),
        'generatedBuilder':b.binding(builder),'runnerBuild':prior['runnerBuild'],'runnerReference':prior['runnerReference'],
        'runtimeCandidateBuild':prior['runtimeCandidateBuild'],'fixtureJar':prior['fixtureJar'],'runtimeImage':prior['runtimeImage'],
        'consoleTested':False,'physicalKeyboardVerified':False,'physicalMouseVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'candidate-package-report.json').write_text(data);target=ROOT/'artifacts/diagnostic-1.36-candidate.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'package':str(pkg),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
