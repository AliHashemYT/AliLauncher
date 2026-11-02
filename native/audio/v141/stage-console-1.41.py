"""Validate, upload/read back and freeze 1.41; console installation stays manual."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('preserve', ROOT/'scripts/preserve-ps4-diagnostic.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
VERSION = '1.41'
CHECKS = 120


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def binding(path):
    return {'path': str(Path(path).resolve()), 'sha256': p.digest(path)}


def validate():
    candidate_path = ROOT/'artifacts/diagnostic-1.41-candidate.json'
    emulator_path = ROOT/'artifacts/diagnostic-1.41-emulator-reference.json'
    candidate, emulator = read(candidate_path), read(emulator_path)
    verified = {}

    def verify(row):
        path = Path(row['path']).resolve()
        previous = verified.get(path)
        p.require(previous is None or previous == row['sha256'], 'Conflicting binding '+str(path))
        if previous is None:
            p.require(p.digest(path) == row['sha256'], 'Changed input '+str(path))
            verified[path] = row['sha256']
        if 'bytes' in row:
            p.require(type(row['bytes']) is int and path.stat().st_size == row['bytes'], 'Changed fixture length')

    p.require(candidate['appVersion'] == VERSION and candidate['status'] == 'built_and_structurally_validated' and
              emulator['status'] == 'passed_emulator_guard_checks' and emulator['checksPassed'] == CHECKS and
              emulator['packageCandidateReport'] == binding(candidate_path) and emulator['package'] == candidate['package'],
              'Package/emulator identity mismatch')
    for report in (candidate, emulator):
        for row in report['inputs']:
            verify(row)
    keys = ('runnerBuild', 'runnerReference', 'buildEvidence', 'runtimeCandidateBuild', 'runtimeImage',
            'baselineCandidate', 'fixtureJar', 'javaInputRunnerBuild', 'javaInputRunnerReference',
            'javaInputRuntimeBuild', 'javaInputFixtureJar', 'javaFrameRunnerBuild', 'javaFrameRunnerReference',
            'javaFrameRuntimeBuild', 'javaFrameFixtureJar', 'javaFrameSessionReference', 'hidReference', 'deviceReference')
    for key in keys:
        verify(candidate[key])
    runner = read(candidate['runnerBuild']['path'])
    reference = read(candidate['runnerReference']['path'])
    build = read(candidate['buildEvidence']['path'])
    runtime = read(candidate['runtimeCandidateBuild']['path'])
    input_runner = read(candidate['javaInputRunnerBuild']['path'])
    input_ref = read(candidate['javaInputRunnerReference']['path'])
    input_runtime = read(candidate['javaInputRuntimeBuild']['path'])
    frame_runner = read(candidate['javaFrameRunnerBuild']['path'])
    frame_ref = read(candidate['javaFrameRunnerReference']['path'])
    frame_runtime = read(candidate['javaFrameRuntimeBuild']['path'])
    frame_session = read(candidate['javaFrameSessionReference']['path'])
    stb_runner = read(candidate['stbRunnerBuild']['path'])
    stb_runtime = read(candidate['stbRuntimeBuild']['path'])
    schema_path = ROOT/'artifacts/frame-receipt-schema-reference-1.39.json'
    verify(binding(schema_path))
    schema_reference = read(schema_path)
    for row in schema_reference['inputs']:
        verify(row)
    p.require(schema_reference['status'] == 'passed_negative_only_frame_receipt_schema' and
              type(schema_reference['checks']) is int and schema_reference['checks'] == 76 and
              len(schema_reference['results']) == 76 and all(row['rejected'] is True for row in schema_reference['results']) and
              schema_reference['validator'] == binding(ROOT/'native/lwjgl/glfw/devices/record-console-1.39.py') and
              schema_reference['frameSessionReference'] == candidate['javaFrameSessionReference'] and
              schema_reference['fixtureJar'] == candidate['javaFrameFixtureJar'] and
              all(schema_reference[key] is False for key in ('hardwarePositiveAccepted', 'newConsoleExecution',
                  'inputTestRepeated', 'consoleTested', 'videoOutPresented', 'nativePlay')),
              'Missing or changed negative-only receipt schema gate')
    # Input reports are historical baseline bindings. They do not describe the
    # new compiled bootstrap or establish another physical input test.
    p.require(build['javaInputRunnerBuild'] == input_runner and build['javaInputRunnerReference'] == input_ref and
              build['actualJavaInputRuntimeBuild'] == input_runtime and input_ref['actualResult'] == 255 and
              input_ref['casesPassed'] == 7 and input_ref['checks'] >= 145 and
              input_ref['physicalJavaInputVerified'] is False and input_runtime['staticBindings'] == 4057 and
              input_runtime['baselineBindingsPreserved'] == 4054 and input_runtime['hotspotArchiveUnchanged'] is True,
              'Historical input baseline mismatch')
    p.require(build['javaFrameRunnerBuild'] == frame_runner and build['javaFrameRunnerReference'] == frame_ref and
              build['actualJavaFrameRuntimeBuild'] == frame_runtime and build['javaFrameSessionReference'] == frame_session and
              frame_ref['buildReport'] == candidate['javaFrameRunnerBuild'] and
              frame_ref['status'] == 'passed_desktop_jni_java_frame_runner' and
              type(frame_ref['casesPassed']) is int and frame_ref['casesPassed'] >= 10 and
              type(frame_ref['checks']) is int and frame_ref['checks'] >= 275 and
              frame_ref['actualResult'] == 31 and frame_ref['actualCreateCode'] == 0 and frame_ref['actualDestroyCode'] == 0 and
              frame_ref['realJniRunnerExecuted'] is True and frame_ref['injectedSuccessJava'] is False and
              frame_ref['productionJavaFrameWorkerExecuted'] is True and frame_ref['actualJavaRenderCallsExecuted'] is True and
              frame_ref['suppliedVideoOutKernel'] is True and frame_ref['formatterPositiveCaseUsesSuppliedHardwareFlag'] is True and
              frame_ref['videoOutPresented'] is False and
              frame_runtime['staticBindings'] == 4060 and frame_runtime['baselineBindingsPreserved'] == 4057 and
              frame_runtime['preservedVmMembers'] == 504 and frame_runtime['hotspotArchiveUnchanged'] is True and
              frame_runtime['hotspotArchive'] == input_runtime['hotspotArchive'] and
              frame_runtime['runtimeImage'] == runtime['runtimeImage'] and
              frame_runner['fixtureJar'] == candidate['javaFrameFixtureJar'] and frame_runner['expectedResult'] == 31,
              'Actual Java frame runtime/runner identity mismatch')
    p.require(frame_session['status'] == 'passed_desktop_java_frame_session_and_strict_linked_orbis' and
              type(frame_session['checks']) is int and frame_session['checks'] >= 81 and frame_session['actualResult'] == 31 and
              frame_session['actualJavaGlfwSwapExecuted'] is True and frame_session['actualOpenGLTextureDrawExecuted'] is True and
              frame_session['actualJavaFrameSessionExecuted'] is True and frame_session['productionVideoConsumerExecuted'] is True and
              frame_session['productionPendingFlipDrainExecuted'] is True and frame_session['sourceResolution'] == [640, 360] and
              frame_session['destinationResolution'] == [1280, 720] and frame_session['suppliedKernelDriver'] is True and
              type(frame_session['sourceHardwareFlag']) is int and frame_session['sourceHardwareFlag'] == 0 and
              frame_session['fixtureJar'] == frame_runner['fixtureJar'] and
              frame_session['consoleTested'] is False and frame_session['videoOutPresented'] is False and
              frame_session['nativePlay'] is False, 'PC frame session exceeds reference scope')
    baseline = read(candidate['baselineCandidate']['path'])
    while 'coreJar' not in baseline:
        baseline = read(baseline['baselineCandidate']['path'])
    p.require(reference['buildReport'] == candidate['runnerBuild'] and reference['status'] == 'passed_desktop_jni_glfw_runner' and
              reference['casesPassed'] == 7 and reference['checks'] >= 102 and reference['actualResult'] == 511 and
              reference['productionJavaGlfwWorkerExecuted'] is True and reference['realJniRunnerExecuted'] is True and
              reference['injectedSuccessJava'] is False and reference['actualCreateCode'] == 0 and reference['actualDestroyCode'] == 0,
              'Incomplete retained real Java/JNI GLFW reference')
    p.require(build['appVersion'] == VERSION and build['glfwRunnerBuild'] == runner and build['glfwRunnerReference'] == reference and
              build['actualGlfwRuntimeBuild'] == runtime and runtime['staticBindings'] == 4054 and
              runtime['preservedVmMembers'] == 503 and runtime['baselineBindingsPreserved'] == 4050 and
              build['actualRuntimeImage'] == frame_runtime['runtimeImage'] and
              build['mainInputs']['source'] == candidate['mainSource']['path'] and
              build['mainInputs']['sourceSha256'] == candidate['mainSource']['sha256'] and
              build['zeroInputs']['source'] == stb_runner['generatedBootstrap']['path'] and
              build['zeroInputs']['sourceSha256'] == stb_runner['generatedBootstrap']['sha256'],
              'Actual linked/compiled frame input mismatch')
    stage = Path(candidate['directory'])/'package'
    p.require(candidate['fixtureJar'] == runner['fixtureJar'], 'GLFW fixture source mismatch')
    fixtures = [(candidate['fixtureJar'], 'lwjgl-orbis-glfw-3.3.1.jar'),
                (candidate['newCoreJar'], 'lwjgl-orbis-core-3.3.1.jar'),
                (baseline['glJar'], 'lwjgl-opengl-3.3.1.jar'),
                (baseline['probeJar'], 'ps4-java-opengl-probe.jar'),
                (candidate['javaInputFixtureJar'], 'ps4-java-input-probe.jar'),
                (candidate['javaFrameFixtureJar'], 'ps4-java-frame-probe.jar'),
                (frame_runtime['runtimeImage'], 'lib/modules')]
    for row, name in fixtures:
        verify(row)
        file = stage/'runtime'/name
        p.require(p.digest(file) == row['sha256'] and file.stat().st_size == row['bytes'], 'Staged fixture mismatch '+name)
    commands = [json.loads(line) for line in (Path(candidate['directory'])/'build-commands.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    link = next(row for row in reversed(commands) if row.get('program', '').endswith('ld.lld.exe'))['arguments']
    linked = (stb_runtime['hotspotArchive'], stb_runtime['tableObject'], runtime['providerObject'],
              runtime['inputObject'], runtime['nativeGlfwArchive'], *runner['objects'][:2],
              *input_runtime['objects'], *frame_runtime['objects'], *frame_runner['objects'][:2])
    for row in linked:
        verify(row)
        p.require(link.count(row['path']) == 1, 'Missing/duplicated production link input '+row['path'])
    for row in (input_runtime['tableObject'], *input_runner['objects'][:2]):
        p.require(row['path'] not in link, 'Old input runner/table still linked '+row['path'])
    p.require(not any('java_input_reference' in value or 'java_frame_reference' in value for value in link),
              'PC sample source in production link')
    verify(emulator['runReport'])
    run = read(emulator['runReport']['path'])
    p.require(run['status'] == 'passed' and len(run['checks']) == CHECKS and all(value is True for value in run['checks'].values()) and
              run['naturalExit'] is True and run['exitCode'] == 0, 'Incomplete emulator gate')
    for report in (candidate, runner, runtime, reference, frame_runner, frame_ref, frame_runtime, frame_session):
        p.require(report['consoleTested'] is False and report.get('videoOutPresented', False) is False and
                  report['nativePlay'] is False, 'Premature hardware/gameplay claim')
    p.require(build['controllerEventsVerified'] is False, 'Premature controller event claim')
    hid = read(candidate['hidReference']['path'])
    devices = read(candidate['deviceReference']['path'])
    p.require(build['hidReference'] == hid and build['deviceReference'] == devices and
              hid['status'] == 'passed_desktop_and_strict_linked_orbis_hid' and hid['callbackChecks'] >= 37 and
              hid['nativeSourceChecks'] >= 30 and hid['loaderChecks'] >= 10 and hid['realGlfwKeyCharCursorButtonScrollCallbacks'] is True and
              hid['gamepadRemainsAvailable'] is True and hid['controllerKeyboardEmulation'] is False,
              'Retained HID/coexistence reference mismatch')
    for row in (*hid['objects'], devices['archive']):
        verify(row)
        p.require(link.count(row['path']) == 1, 'Missing/duplicated retained HID link input')
    p.require('-lSceKeyboard' in link and '-lSceMouse' in link, 'Missing retained typed USB imports')
    structure = read(Path(candidate['directory'])/'artifact-structure.json')
    p.require(structure['status'] == 'passed' and set(structure['oelf']['needed_modules']) == {
        'libkernel.prx', 'libSceVideoOut.prx', 'libScePad.prx', 'libSceUserService.prx', 'libSceSysmodule.prx',
        'libSceSystemService.prx', 'libSceKeyboard.prx', 'libSceMouse.prx', 'libSceAudioOut.prx'}, 'Unexpected native module set')
    notices = (stage/'sce_sys/about/runtime-dependencies.txt').read_text(encoding='utf-8-sig').replace('\r', '')
    for path in (ROOT/'native/lwjgl/glfw/devices/ORBisGL-LICENSE.txt', ROOT/'.deps/glfw-3.4/LICENSE.md'):
        p.require(path.read_text(encoding='utf-8-sig').replace('\r', '') in notices, 'Missing dependency notice')
    p.require(candidate['physicalKeyboardVerified'] is False and candidate['physicalMouseVerified'] is False and
              candidate['physicalJavaInputVerified'] is False and candidate.get('videoOutPresented', False) is False,
              'Candidate claims unperformed hardware checks')
    validate_stb(candidate, build, stage, link, verify)
    package = Path(candidate['package']['path'])
    verify(candidate['package'])
    p.require(package.stat().st_size == candidate['packageBytes'], 'Package length mismatch')
    # Discovery can take time; check each unique binding again before any upload.
    for path, digest in verified.items():
        p.require(p.digest(path) == digest, 'Input changed during validation '+str(path))
    return candidate, emulator, package



def validate_stb(candidate, build, stage, link, verify):
    keys=('stbRunnerBuild','stbRunnerReference','stbRuntimeBuild','stbRegistryReference','stbJavaBuild','stbJavaReference','stbNativeBuild','audioReference','audioSourceReference','stbSameVmReference')
    data={}
    for key in keys:
        verify(candidate[key]);data[key]=read(candidate[key]['path'])
        p.require(build[key]==data[key],'Compiled STB/PCM report identity '+key)
        for row in data[key].get('inputs',[]):verify(row)
    runner,ref,runtime,java,java_ref,registry,audio=[data[k] for k in ('stbRunnerBuild','stbRunnerReference','stbRuntimeBuild','stbJavaBuild','stbJavaReference','stbRegistryReference','audioReference')]
    p.require(ref['status']=='passed_desktop_jni_stb_runner' and ref['buildReport']==candidate['stbRunnerBuild'] and ref['casesPassed']==10 and ref['checks']>=162 and ref['actualResult']==255 and ref['actualCreateCode']==0 and ref['actualDestroyCode']==0 and ref['realJniRunnerExecuted'] is True and ref['productionJavaStbWorkerExecuted'] is True and ref['actualJavaImageCallsExecuted'] is True and ref['injectedSuccessJava'] is False,'Missing genuine STB JNI reference')
    p.require(java_ref['status']=='passed_desktop_java_stb' and java_ref['actualResult']==255 and java_ref['checks']>=648 and java_ref['actualJavaExecuted'] is True and java_ref['actualJniExecuted'] is True and java_ref['injectedSuccessJava'] is False and java_ref['malformedAndTruncatedRejected'] is True and java_ref['nativeAllocationsReleased'] is True,'Missing STB Java image reference')
    p.require(runtime['staticBindings']==4276 and runtime['baselineBindingsPreserved']==4060 and runtime['registryCapacity']==8192 and runtime['preservedVmMembers']==503 and build['actualStbRuntimeBuild']==runtime,'Changed final STB runtime')
    p.require(registry['candidateBuildReport']==candidate['stbRuntimeBuild'] and registry['status']=='passed_pc_stb_registry_only' and registry['checks']==16662 and registry['productionRegistryExecuted'] is True and registry['actualTargetJniExecuted'] is False,'Missing production resolver boundary reference')
    p.require(runner['allCoreJarChecksumsUpdated'] is True and runner['previousFrameWorkerPreserved'] is True and java['changedCoreEntries']==['org/lwjgl/system/Library.class'] and java['baselineCoreEntriesPreserved'] is True and build['actualCoreJar']==java['coreJar'],'Core loader checksum/header preservation mismatch')
    for key in ('coreJar','stbJar'):
        p.require(all(runner[key][field]==java[key][field] for field in ('sha256','bytes')),'Runner fixture mismatch '+key)
    p.require(audio['status']=='passed_typed_sdk_pcm_reference_and_strict_linked_orbis' and audio['checks']>=2254 and all(audio[k] is True for k in ('productionPcmAdapterExecuted','typedSdkFirmwareResponsesSupplied','realThreadOwnershipTested','canaryAndPendingBufferLifetimeTested','failureAndCleanupTested')),'Missing typed native audio lifecycle reference')
    p.require(audio['adapterVersion']=='1.41' and audio['exportedInterfacesPreserved'] is True and audio['formattedReference']['selectedUserId']==255 and audio['formattedReference']['systemUserRoute'] is True and audio['formattedOpenFailureReference']['noHandles'] is True and audio['formattedOpenFailureReference']['canariesValid'] is True,'Corrected system audio route reference missing')
    same=data['stbSameVmReference']
    p.require(same['status']=='passed_desktop_same_vm_frame_and_stb' and same['stbBuild']==candidate['stbRunnerBuild'] and same['actualFrameResult']==31 and same['actualStbResult']==255 and same['actualCreateCode']==0 and same['actualDestroyCode']==0 and same['checks']>=52 and all(same[k] is True for k in ('oneVm','realJniRunnersExecuted','frameThenStbWorkersExecuted','newCoreJarExecuted','nativeCleanupVerified')) and same['injectedSuccessJava'] is False and same['coreJar']['sha256']==candidate['newCoreJar']['sha256'],'Missing actual same-VM frame/STB integration')
    for row in (runtime['nativeStbArchive'],*runner['objects'][:2],*audio['objects']):
        verify(row);p.require(link.count(row['path'])==1,'Missing or duplicated STB/audio link input '+row['path'])
    old=read(candidate['javaFrameRuntimeBuild']['path'])
    p.require(old['tableObject']['path'] not in link and old['hotspotArchive']['path'] not in link and '-lSceAudioOut' in link,'Old frame registry or missing audio import')
    p.require(not any('reference.exe' in x or '-desktop.o' in x for x in link),'PC/STB fixture accidentally linked')
    fixtures=((candidate['stbFixtureJar'],'ps4-java-stb-probe.jar'),(candidate['stbJavaJar'],'lwjgl-orbis-stb-3.3.1.jar'))
    for row,name in fixtures:
        verify(row);file=stage/'runtime'/name
        p.require(p.digest(file)==row['sha256'] and file.stat().st_size==row['bytes'],'Staged STB fixture mismatch '+name)
    for report in data.values():
        p.require(report.get('consoleTested',False) is False and report.get('nativePlay',False) is False and report.get('javaStbVerified',False) is False and report.get('audioOutPcmSubmitted',False) is False and report.get('javaOpenALVerified',False) is False,'Premature STB/audio hardware claim')
    schema_path=ROOT/'artifacts/stb-pcm-receipt-schema-reference-1.41.json'
    verify(binding(schema_path));schema=read(schema_path)
    for row in schema['inputs']:verify(row)
    p.require(schema['status']=='passed_negative_only_stb_pcm_receipt_schema' and schema['checks']>=80 and all(x['rejected'] is True for x in schema['results']) and schema['validator']==binding(Path(__file__).with_name('record-console-1.41.py')) and schema['hardwarePositiveAccepted'] is False and schema['consoleTested'] is False,'Missing STB/PCM malformed output rejection')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='192.168.1.18')
    parser.add_argument('--port', type=int, default=2121)
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    candidate, emulator, package = validate()
    if args.validate_only:
        print('STB_PCM_CONSOLE_CANDIDATE_VALID')
        return
    remote = '/data/pkg/PS4-Java-Diagnostics-1.41.pkg'
    target = ROOT/'artifacts/diagnostic-1.41-delivery.json'
    if target.exists():
        raise ValueError('Delivery already recorded')
    receipt = {'schema': 1, 'appVersion': VERSION, 'endpoint': args.host+':'+str(args.port), 'local': str(package),
               'remote': remote, 'sha256': candidate['package']['sha256'], 'bytes': candidate['packageBytes'],
               'scope': 'Own STB/PCM diagnostic upload/readback only; manual install/launch', 'consoleStartupVerified': False}
    with FTP(timeout=20) as ftp:
        ftp.connect(args.host, args.port)
        ftp.login()
        ftp.voidcmd('TYPE I')
        ftp.cwd('/data/pkg')
        name = Path(remote).name
        if name in {Path(item).name for item in ftp.nlst()}:
            raise ValueError('Refusing to overwrite '+remote)
        try:
            existing = ftp.size(name)
        except error_perm as error:
            if not str(error).startswith('550'):
                raise
            existing = None
        if existing is not None:
            raise ValueError('Refusing to overwrite '+remote)
        with package.open('rb') as stream:
            ftp.storbinary('STOR '+name, stream, blocksize=65536)
        digest = hashlib.sha256()
        received = 0

        def consume(chunk):
            nonlocal received
            received += len(chunk)
            if received > receipt['bytes']:
                raise ValueError('Oversized readback')
            digest.update(chunk)

        ftp.retrbinary('RETR '+name, consume, blocksize=65536)
        p.require(received == receipt['bytes'] and digest.hexdigest() == receipt['sha256'], 'Upload/readback mismatch')
        receipt['status'] = 'uploaded_and_readback_verified'
    upload = ROOT/'artifacts'/('ftp-package-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-1.41.json')
    upload.write_text(json.dumps(receipt, indent=2)+'\n')
    retained = ('runnerBuild', 'runnerReference', 'runtimeCandidateBuild', 'hidReference', 'deviceReference',
                'javaInputRunnerBuild', 'javaInputRunnerReference', 'javaInputRuntimeBuild', 'javaFrameRunnerBuild',
                'javaFrameRunnerReference', 'javaFrameRuntimeBuild', 'javaFrameSessionReference','stbRunnerBuild','stbRunnerReference','stbRuntimeBuild','stbRegistryReference','stbJavaBuild','stbJavaReference','stbNativeBuild','audioReference','audioSourceReference','stbSameVmReference')
    delivery = {'schema': 1, 'appVersion': VERSION, 'package': str(package), 'packageSha256': receipt['sha256'],
                'packageBytes': receipt['bytes'], 'remote': remote, 'transferVerified': True, 'buildEvidence': candidate['buildEvidence'],
                'uploadReceipt': binding(upload), 'emulatorReport': emulator['runReport'],
                **{key: candidate[key] for key in retained}, 'consoleStartupVerified': False, 'javaExecutedOnPs4': False,
                'frameReceiptSchemaReference': binding(ROOT/'artifacts/frame-receipt-schema-reference-1.39.json'),
                'stbPcmReceiptSchemaReference':binding(ROOT/'artifacts/stb-pcm-receipt-schema-reference-1.41.json'),
                'javaGlfwVerified': False, 'physicalKeyboardVerified': False, 'physicalMouseVerified': False,
                'physicalJavaInputVerified': False, 'videoOutPresented': False, 'nativePlay': False}
    target.write_text(json.dumps(delivery, indent=2)+'\n')
    inputs, index, destination = p.prepare(target, VERSION)
    rows = [candidate[key] for key in retained]
    rows += [delivery['frameReceiptSchemaReference'],delivery['stbPcmReceiptSchemaReference'],binding(Path(__file__).with_name('record-console-1.41.py')), binding(ROOT/'artifacts/diagnostic-1.41-candidate.json'),
             binding(ROOT/'artifacts/diagnostic-1.41-emulator-reference.json'), binding(__file__)]
    for row in rows:
        inputs.bind(row['path'], row['sha256'], expand=Path(row['path']).suffix == '.json')
    index_path = p.freeze(inputs, index, destination)
    print(json.dumps({'status': receipt['status'], 'remote': remote, 'sha256': receipt['sha256'],
                      'preservationIndex': str(index_path)}))


if __name__ == '__main__':
    main()
