"""Fix the observed keyboard load failure while preserving the 1.36 package."""
import importlib.util,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
def quote(x):return "'"+str(x).replace("'","''")+"'"
def once(text,old,new):
    if text.count(old)!=1:raise ValueError('Unexpected keyboard package anchor '+old)
    return text.replace(old,new)
def main():
    out=Path('D:/PS4-Java-Builds/diagnostics-1.37')
    if out.exists():raise ValueError('Preserve previous 1.37 output')
    inputs={}
    def bind(path,sha=None):row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__);prior_path=ROOT/'artifacts/diagnostic-1.36-candidate.json';prior=read(prior_path)
    frozen_path=Path(prior['directory'])/'preserved-inputs/index.json';frozen=read(frozen_path)
    rows={str(Path(row['originalPath']).resolve()):row for row in frozen['files']}
    for row in prior['inputs']:
        item=rows.get(str(Path(row['path']).resolve()))
        if not item or item['expectedSha256']!=row['sha256']:raise ValueError('Missing frozen baseline input')
        bind(item['preservedPath'],item['expectedSha256'])
    old_build=read(prior['buildEvidence']['path'])
    hid_path=ROOT/'artifacts/glfw-hid-reference.json';hid=read(hid_path);devices=read(ROOT/'artifacts/glfw-device-hooks-reference.json')
    if hid['callbackChecks']<37 or hid['nativeSourceChecks']<30 or hid['loaderChecks']<10 or not hid['gamepadRemainsAvailable'] or hid['controllerKeyboardEmulation']:
        raise ValueError('Real callback/loader references incomplete')
    for report in (hid,devices):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    out.mkdir();source=out/'main_usb_input.cpp'
    main=Path(prior['mainSource']['path']).read_text();main=once(main,'#define PS4JAVA_APP_VERSION "1.36"','#define PS4JAVA_APP_VERSION "1.37"')
    # Stop/close native input while the retained log is still open, then save the
    # final report and request the established clean shell exit.
    stop='''#ifndef PS4JAVA_EMULATOR_SMOKE
            stage("native USB input stop");ps4java_input_console_stop();stage("native USB input stopped");
#endif
'''
    main=once(main,stop,'')
    anchor='        if(pressed & ORBIS_PAD_BUTTON_CIRCLE) {\n'
    main=once(main,anchor,anchor+stop)
    source.write_text(main);bind(source)
    script=Path(prior['generatedBuilder']['path']).read_text();bind(prior['generatedBuilder']['path'],prior['generatedBuilder']['sha256'])
    script=script.replace(quote(prior['mainSource']['path']),quote(source))
    old_inputs=[row['path'] for row in old_build['hidReference']['objects']]+[old_build['deviceReference']['archive']['path']]
    new_inputs=[row['path'] for row in hid['objects']]+[devices['archive']['path']]
    script=once(script,'$dependencyObjects=@('+','.join(quote(x) for x in old_inputs)+')+$dependencyObjects',
                '$dependencyObjects=@('+','.join(quote(x) for x in new_inputs)+')+$dependencyObjects')
    script=once(script,"if($NioMetadataProbe) { $appVersion='1.36' }","if($NioMetadataProbe) { $appVersion='1.37' }")
    script=once(script,quote(Path(prior['directory'])/'build-commands.jsonl'),quote(out/'build-commands.jsonl'))
    old_verifier=Path(prior['directory'])/'verify-ps4-artifacts-1.36.py';bind(old_verifier)
    text=old_verifier.read_text().replace("'1.36'","'1.36','1.37'").replace("'01.36'","'01.36','01.37'")
    verifier=out/'verify-ps4-artifacts-1.37.py';verifier.write_text(text);bind(verifier);script=once(script,quote(old_verifier),quote(verifier))
    scope=next(line for line in script.splitlines() if "$report['derivativeScope']=" in line)
    script=once(script,scope,"    $report['derivativeScope']='1.37 preserves all Java/GLFW and native mouse/gamepad adapters, replacing the keyboard internal-ID loader rejected on FW11.00 with the public loader and one bounded firmware-module fallback. Close tracing precedes the final report. Hardware keyboard execution pending.'")
    builder=out/'build-console-1.37.ps1';builder.write_text(script);bind(builder)
    p=subprocess.run(['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(builder),'-NioMetadataProbe','-OutputDirectory',str(out)],capture_output=True,text=True,errors='replace',timeout=600)
    (out/'build.log').write_text(p.stdout+p.stderr)
    if p.returncode:raise ValueError('Keyboard package build failed '+str(out/'build.log'))
    evidence_path=out/'build-evidence.json';evidence=read(evidence_path)
    if evidence['appVersion']!='1.37' or evidence['packageValidation']!='passed':raise ValueError('Keyboard package validation failed')
    pkg=out/evidence['pkg'];bind(pkg,evidence['sha256']);bind(out/'build-commands.jsonl')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    result={'schema':1,'status':'built_and_structurally_validated','appVersion':'1.37','directory':str(out),'inputs':list(inputs.values()),
        'package':b.binding(pkg),'packageBytes':pkg.stat().st_size,'buildEvidence':b.binding(evidence_path),'mainSource':b.binding(source),
        'baselineCandidate':b.binding(prior_path),'baselinePreservationIndex':b.binding(frozen_path),'hidReference':b.binding(hid_path),
        'deviceReference':b.binding(ROOT/'artifacts/glfw-device-hooks-reference.json'),'generatedBuilder':b.binding(builder),
        'runnerBuild':prior['runnerBuild'],'runnerReference':prior['runnerReference'],'runtimeCandidateBuild':prior['runtimeCandidateBuild'],
        'fixtureJar':prior['fixtureJar'],'runtimeImage':prior['runtimeImage'],'consoleTested':False,'physicalKeyboardVerified':False,'physicalMouseVerified':False,'nativePlay':False}
    data=json.dumps(result,indent=2)+'\n';(out/'candidate-package-report.json').write_text(data);target=ROOT/'artifacts/diagnostic-1.37-candidate.json';target.write_text(data)
    print(json.dumps({'status':result['status'],'package':str(pkg),'sha256':evidence['sha256']}))
if __name__=='__main__':main()
