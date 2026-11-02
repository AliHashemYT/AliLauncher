"""Check and freeze the GLFW package, upload/read back only; manual console use."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('preserve', ROOT/'scripts/preserve-ps4-diagnostic.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def binding(path): return {'path':str(Path(path).resolve()), 'sha256':p.digest(path)}
def verify(row):
    p.require(binding(row['path'])['sha256'] == row['sha256'], 'Changed input '+row['path'])
    if 'bytes' in row:
        p.require(Path(row['path']).stat().st_size == row['bytes'], 'Changed fixture length')

def validate():
    candidate_path = ROOT/'artifacts/diagnostic-1.38-candidate.json'
    emulator_path = ROOT/'artifacts/diagnostic-1.38-emulator-reference.json'
    candidate, emulator = read(candidate_path), read(emulator_path)
    p.require(candidate['appVersion'] == '1.38' and candidate['status'] == 'built_and_structurally_validated' and
              emulator['status'] == 'passed_emulator_guard_checks' and emulator['checksPassed'] == 102 and
              emulator['packageCandidateReport'] == binding(candidate_path) and emulator['package'] == candidate['package'],
              'Package/emulator identity mismatch')
    for report in (candidate, emulator):
        for row in report['inputs']: verify(row)
    for key in ('runnerBuild','runnerReference','buildEvidence','runtimeCandidateBuild','runtimeImage','baselineCandidate','fixtureJar'):
        verify(candidate[key])
    runner = read(candidate['runnerBuild']['path'])
    reference = read(candidate['runnerReference']['path'])
    build = read(candidate['buildEvidence']['path'])
    runtime = read(candidate['runtimeCandidateBuild']['path'])
    for key in ('javaInputRunnerBuild','javaInputRunnerReference','javaInputRuntimeBuild','javaInputFixtureJar'):verify(candidate[key])
    input_runner=read(candidate['javaInputRunnerBuild']['path'])
    input_ref=read(candidate['javaInputRunnerReference']['path'])
    input_runtime=read(candidate['javaInputRuntimeBuild']['path'])
    p.require(build['javaInputRunnerBuild']==input_runner and build['javaInputRunnerReference']==input_ref and build['actualJavaInputRuntimeBuild']==input_runtime and
              input_ref['buildReport']==candidate['javaInputRunnerBuild'] and input_ref['status']=='passed_desktop_jni_java_input_runner' and
              input_ref['casesPassed']==7 and input_ref['checks']>=145 and input_ref['actualResult']==255 and input_ref['actualCreateCode']==0 and input_ref['actualDestroyCode']==0 and
              input_ref['realJniRunnerExecuted'] is True and input_ref['injectedSuccessJava'] is False and input_ref['physicalJavaInputVerified'] is False and
              input_runtime['staticBindings']==4057 and input_runtime['baselineBindingsPreserved']==4054 and input_runtime['hotspotArchiveUnchanged'] is True and
              input_runtime['hotspotArchive']==runtime['hotspotArchive'] and input_runtime['runtimeImage']==runtime['runtimeImage'] and
              input_runner['fixtureJar']==candidate['javaInputFixtureJar'] and candidate['physicalJavaInputVerified'] is False,
              'Actual Java input runtime/runner identity mismatch')
    baseline = read(candidate['baselineCandidate']['path'])
    while 'coreJar' not in baseline: baseline = read(baseline['baselineCandidate']['path'])
    p.require(reference['buildReport'] == candidate['runnerBuild'] and reference['status'] == 'passed_desktop_jni_glfw_runner' and
              reference['casesPassed'] == 7 and reference['checks'] >= 102 and reference['actualResult'] == 511 and
              reference['productionJavaGlfwWorkerExecuted'] is True and reference['realJniRunnerExecuted'] is True and
              reference['injectedSuccessJava'] is False and reference['actualCreateCode'] == 0 and reference['actualDestroyCode'] == 0,
              'Incomplete real Java/JNI GLFW reference')
    p.require(build['appVersion'] == '1.38' and build['glfwRunnerBuild'] == runner and build['glfwRunnerReference'] == reference and
              build['actualGlfwRuntimeBuild'] == runtime and runtime['staticBindings'] == 4054 and
              runtime['preservedVmMembers'] == 503 and runtime['baselineBindingsPreserved'] == 4050 and
              build['actualRuntimeImage'] == runtime['runtimeImage'] and
              build['mainInputs']['source'] == candidate['mainSource']['path'] and
              build['mainInputs']['sourceSha256'] == candidate['mainSource']['sha256'] and
              build['zeroInputs']['source'] == input_runner['generatedBootstrap']['path'] and
              build['zeroInputs']['sourceSha256'] == input_runner['generatedBootstrap']['sha256'],
              'Actual linked/compiled GLFW input mismatch')
    stage = Path(candidate['directory'])/'package'
    p.require(candidate['fixtureJar'] == runner['fixtureJar'], 'GLFW fixture source mismatch')
    for row, name in [(candidate['fixtureJar'],'lwjgl-orbis-glfw-3.3.1.jar'),
                      (baseline['coreJar'],'lwjgl-orbis-core-3.3.1.jar'),
                      (baseline['glJar'],'lwjgl-opengl-3.3.1.jar'),
                      (baseline['probeJar'],'ps4-java-opengl-probe.jar'),
                      (runtime['runtimeImage'],'lib/modules')]:
        verify(row)
        file = stage/'runtime'/name
        p.require(p.digest(file) == row['sha256'] and file.stat().st_size == row['bytes'], 'Staged fixture mismatch '+name)
    commands = [json.loads(line) for line in (Path(candidate['directory'])/'build-commands.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    link = next(row for row in reversed(commands) if row.get('program','').endswith('ld.lld.exe'))['arguments']
    for row in (runtime['hotspotArchive'],input_runtime['tableObject'],runtime['providerObject'],runtime['inputObject'],
                runtime['nativeGlfwArchive'],*runner['objects'][:2]):
        p.require(link.count(row['path']) == 1, 'Actual GLFW link input missing/duplicated: '+row['path'])
        verify(row)
    file=stage/'runtime/ps4-java-input-probe.jar'
    p.require(p.digest(file)==candidate['javaInputFixtureJar']['sha256'] and file.stat().st_size==candidate['javaInputFixtureJar']['bytes'],'Packaged Java input fixture mismatch')
    for row in (*input_runtime['objects'],*input_runner['objects'][:2]):
        verify(row);p.require(link.count(row['path'])==1,'Java input link binding missing/duplicated')
    p.require(not any('java_input_reference' in value for value in link),'PC input source in production link')
    verify(emulator['runReport'])
    run = read(emulator['runReport']['path'])
    p.require(run['status'] == 'passed' and len(run['checks']) == 102 and all(v is True for v in run['checks'].values()) and
              run['naturalExit'] is True and run['exitCode'] == 0, 'Incomplete emulator gate')
    for report in (candidate, runner, runtime, reference):
        p.require(report['consoleTested'] is False and report.get('javaGlfwVerified',False) is False and report['nativePlay'] is False,
                  'Premature hardware/gameplay claim')
    p.require(build['controllerEventsVerified'] is False, 'Premature physical controller claim')
    for key in ('hidReference','deviceReference'):verify(candidate[key])
    hid = read(candidate['hidReference']['path'])
    devices = read(candidate['deviceReference']['path'])
    p.require(build['hidReference'] == hid and build['deviceReference'] == devices and
              hid['status'] == 'passed_desktop_and_strict_linked_orbis_hid' and hid['callbackChecks'] >= 37 and
              hid['nativeSourceChecks'] >= 30 and hid['loaderChecks'] >= 10 and hid['realGlfwKeyCharCursorButtonScrollCallbacks'] is True and
              hid['gamepadRemainsAvailable'] is True and hid['controllerKeyboardEmulation'] is False,
              'Actual HID/coexistence reference mismatch')
    for row in (*hid['objects'],devices['archive']):
        verify(row);p.require(link.count(row['path']) == 1,'Missing/duplicated native HID link input')
    p.require('-lSceKeyboard' in link and '-lSceMouse' in link,'Missing typed USB native imports')
    structure = read(Path(candidate['directory'])/'artifact-structure.json')
    p.require(structure['status'] == 'passed' and set(structure['oelf']['needed_modules']) == {
        'libkernel.prx','libSceVideoOut.prx','libScePad.prx','libSceUserService.prx','libSceSysmodule.prx',
        'libSceSystemService.prx','libSceKeyboard.prx','libSceMouse.prx'},'Unexpected native USB module set')
    notices = (stage/'sce_sys/about/runtime-dependencies.txt').read_text(encoding='utf-8-sig').replace('\r','')
    for path in (ROOT/'native/lwjgl/glfw/devices/ORBisGL-LICENSE.txt',ROOT/'.deps/glfw-3.4/LICENSE.md'):
        p.require(path.read_text(encoding='utf-8-sig').replace('\r','') in notices,'Missing preserved dependency notice')
    p.require(candidate['physicalKeyboardVerified'] is False and candidate['physicalMouseVerified'] is False,
              'Premature physical USB claim')
    package = Path(candidate['package']['path'])
    verify(candidate['package'])
    p.require(package.stat().st_size == candidate['packageBytes'], 'Package length mismatch')
    return candidate, emulator, package

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',default='192.168.1.18')
    parser.add_argument('--port',type=int,default=2121)
    parser.add_argument('--validate-only',action='store_true')
    args = parser.parse_args()
    candidate, emulator, package = validate()
    if args.validate_only:
        print('JAVA_GLFW_CONSOLE_CANDIDATE_VALID'); return
    remote = '/data/pkg/PS4-Java-Diagnostics-1.38.pkg'
    target = ROOT/'artifacts/diagnostic-1.38-delivery.json'
    if target.exists(): raise ValueError('Delivery already recorded')
    receipt = {'schema':1,'appVersion':'1.38','endpoint':args.host+':'+str(args.port),'local':str(package),'remote':remote,
               'sha256':candidate['package']['sha256'],'bytes':candidate['packageBytes'],
               'scope':'Own direct-USB diagnostic upload/readback only; manual install/launch','consoleStartupVerified':False}
    with FTP(timeout=20) as ftp:
        ftp.connect(args.host,args.port); ftp.login(); ftp.voidcmd('TYPE I'); ftp.cwd('/data/pkg')
        name = Path(remote).name
        if name in {Path(item).name for item in ftp.nlst()}: raise ValueError('Refusing to overwrite '+remote)
        try: existing = ftp.size(name)
        except error_perm as error:
            if not str(error).startswith('550'): raise
            existing = None
        if existing is not None: raise ValueError('Refusing to overwrite '+remote)
        with package.open('rb') as stream: ftp.storbinary('STOR '+name,stream,blocksize=65536)
        digest = hashlib.sha256(); received = 0
        def consume(chunk):
            nonlocal received
            received += len(chunk)
            if received > receipt['bytes']: raise ValueError('Oversized readback')
            digest.update(chunk)
        ftp.retrbinary('RETR '+name,consume,blocksize=65536)
        p.require(received == receipt['bytes'] and digest.hexdigest() == receipt['sha256'], 'Upload/readback mismatch')
        receipt['status'] = 'uploaded_and_readback_verified'
    upload = ROOT/'artifacts'/('ftp-package-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-1.38.json')
    upload.write_text(json.dumps(receipt,indent=2)+'\n')
    delivery = {'schema':1,'appVersion':'1.38','package':str(package),'packageSha256':receipt['sha256'],
                'packageBytes':receipt['bytes'],'remote':remote,'transferVerified':True,'buildEvidence':candidate['buildEvidence'],
                'uploadReceipt':binding(upload),'emulatorReport':emulator['runReport'],
                'runnerBuild':candidate['runnerBuild'],'runnerReference':candidate['runnerReference'],
                'runtimeCandidateBuild':candidate['runtimeCandidateBuild'],'consoleStartupVerified':False,
                'javaExecutedOnPs4':False,'javaGlfwVerified':False,'physicalKeyboardVerified':False,'physicalMouseVerified':False,
                'hidReference':candidate['hidReference'],'deviceReference':candidate['deviceReference'], 'javaInputRunnerBuild':candidate['javaInputRunnerBuild'],'javaInputRunnerReference':candidate['javaInputRunnerReference'],'javaInputRuntimeBuild':candidate['javaInputRuntimeBuild'],'physicalJavaInputVerified':False,'nativePlay':False}
    target.write_text(json.dumps(delivery,indent=2)+'\n')
    inputs, index, destination = p.prepare(target,'1.38')
    for row in (candidate['javaInputRunnerBuild'],candidate['javaInputRunnerReference'],candidate['javaInputRuntimeBuild'],candidate['hidReference'],candidate['deviceReference'],candidate['runnerBuild'],candidate['runnerReference'],candidate['runtimeCandidateBuild'],
                binding(ROOT/'artifacts/diagnostic-1.38-candidate.json'),binding(ROOT/'artifacts/diagnostic-1.38-emulator-reference.json'),binding(__file__)):
        inputs.bind(row['path'],row['sha256'],expand=Path(row['path']).suffix == '.json')
    index_path = p.freeze(inputs,index,destination)
    print(json.dumps({'status':receipt['status'],'remote':remote,'sha256':receipt['sha256'],'preservationIndex':str(index_path)}))

if __name__ == '__main__': main()
