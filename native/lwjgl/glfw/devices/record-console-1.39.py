"""Accept frame presentation only from the exact delivered, retained 1.39 run."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('nio_receipt', ROOT/'native/libnio/record-console.py')
n = importlib.util.module_from_spec(spec)
spec.loader.exec_module(n)
p, read, binding, equal = n.p, n.read, n.binding, n.equal
VERSION = '1.39'


def validate_frame(frame, frame_runner):
    expected = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
                'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
                'callAttempted': True, 'callReturned': True, 'result': 31,
                'jarBytes': frame_runner['fixtureJar']['bytes'], 'jarSha256': frame_runner['fixtureJar']['sha256'],
                'hardwareSource': True, 'nativeOpenCode': 0, 'nativeCloseCode': 0, 'presentedFrames': 4,
                'presentationErrors': 0, 'lastPresentCode': 0, 'padErrors': 0, 'completedFrames': 4,
                'pendingFlipId': 0, 'nextFlipId': 6, 'width': 1280, 'height': 720, 'pitch': 1280,
                'videoOutPresented': True, 'controllerEventsVerified': False, 'physicalJavaInputVerified': False,
                'completeLwjglRuntime': False, 'nativePlay': False}
    for key, value in expected.items():
        equal(frame.get(key), value, 'Java frame '+key)
    p.require(type(frame.get('currentBuffer')) is int and frame['currentBuffer'] in (0, 1), 'Invalid returned VideoOut buffer')
    p.require(type(frame.get('padConnections')) is int and 0 <= frame['padConnections'] <= 4, 'Invalid native pad connection count')
    p.require(type(frame.get('elapsedMicros')) is int and frame['elapsedMicros'] > 0, 'Missing bounded frame timing')


def validate(cap, log, glfw_runner, runner, core_runner, jar_runner, nio_runner, build):
    actual = deepcopy(build)
    actual['zeroBuild']['runtimeImage'] = build['actualRuntimeImage']
    run = n.validate(cap, log, nio_runner, actual, version=VERSION)
    expected = {'code': 0, 'stage': 9, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
                'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
                'readAttempted': True, 'readReturned': True, 'readResult': 8192, 'loadAttempted': True,
                'loadReturned': True, 'loadResult': 900, 'classBytes': jar_runner['embeddedClass']['bytes'],
                'classSha256': jar_runner['embeddedClass']['sha256'], 'jarBytes': jar_runner['fixtureJar']['bytes'],
                'jarSha256': jar_runner['fixtureJar']['sha256'], 'javaJarClasspathVerified': True}
    for key, value in expected.items():
        equal(cap['probes']['javaJarClasspath'].get(key), value, 'JAR '+key)
    core = cap['probes']['javaLwjglCore']
    expected = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
                'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
                'callAttempted': True, 'callReturned': True, 'result': 255, 'jarBytes': runner['coreJar']['bytes'],
                'jarSha256': runner['coreJar']['sha256'], 'onLoadCalls': 1, 'onLoadEnvCode': 0,
                'onLoadEnvValid': True, 'onLoadReturned': True, 'onLoadCode': 65544, 'onLoadUpstreamCode': 65542,
                'javaLwjglCoreVerified': True, 'completeLwjglRuntime': False}
    for key, value in expected.items():
        equal(core.get(key), value, 'core '+key)
    p.require(type(core.get('onUnloadCalls')) is int and core['onUnloadCalls'] in (0, 1), 'Invalid core unload count')
    expected = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'fixturesVerified': True,
                'inputVerified': True, 'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
                'callAttempted': True, 'callReturned': True, 'result': 511, 'jarBytes': runner['probeJar']['bytes'],
                'jarSha256': runner['probeJar']['sha256'], 'coreJarBytes': runner['coreJar']['bytes'],
                'coreJarSha256': runner['coreJar']['sha256'], 'glJarBytes': runner['glJar']['bytes'],
                'glJarSha256': runner['glJar']['sha256'], 'javaOpenGLVerified': True, 'completeLwjglRuntime': False}
    for key, value in expected.items():
        equal(cap['probes']['javaOpenGL'].get(key), value, 'Java GL '+key)
    expected = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
                'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
                'callAttempted': True, 'callReturned': True, 'result': 511, 'jarBytes': glfw_runner['fixtureJar']['bytes'],
                'jarSha256': glfw_runner['fixtureJar']['sha256'], 'javaGlfwVerified': True,
                'controllerEventsVerified': False, 'videoOutPresented': False, 'completeLwjglRuntime': False}
    for key, value in expected.items():
        equal(cap['probes']['javaGlfw'].get(key), value, 'Java GLFW '+key)
    # The old physical test is explicitly not repeated. Its successful 1.38
    # receipt remains independent; neither absent events nor a tag prove input.
    untouched = cap['probes']['javaPhysicalInput']
    equal(untouched.get('status'), 'not_retested', 'physical input not repeated')
    equal(untouched.get('previousVerifiedVersion'), '1.38', 'physical input previous version')
    equal(untouched.get('physicalJavaInputVerified'), False, 'physical input current-run scope')
    equal(untouched.get('nativePlay'), False, 'physical input Play lock')
    p.require('Java input actual Java callback calls begin' not in log and
              'Java input native devices open' not in log, 'Unexpected repeated interactive input test')
    validate_frame(cap['probes']['javaFrame'], build['javaFrameRunnerBuild'])
    markers = ['stage=LWJGL JAR fixture preflight', 'stage=Zero JNI_CreateJavaVM begin',
               'stage=JAR Java ZipFile read begin', 'stage=JAR Java ZipFile read returned',
               'stage=JAR system class loader begin', 'stage=JAR system class loader returned',
               'stage=LWJGL system class loader begin', 'stage=LWJGL actual Java core calls begin',
               'stage=LWJGL actual native OnLoad begin', 'stage=LWJGL actual native OnLoad returned',
               'stage=LWJGL actual Java core calls returned', 'stage=GL system class loader begin',
               'stage=GL actual Java render calls begin', 'stage=GL actual Java render calls returned',
               'stage=GLFW system class loader begin', 'stage=GLFW actual Java callback calls begin',
               'stage=GLFW actual Java callback calls returned', 'stage=Java frame system class loader begin',
               'stage=Java frame actual Java render calls begin', 'stage=Java frame native consumer open',
               'stage=Java frame native consumer close', 'stage=Java frame native consumer closed',
               'stage=Java frame actual Java render calls returned', 'stage=Zero DestroyJavaVM begin',
               'stage=Zero DestroyJavaVM returned', 'stage=Java frame display ownership returned',
               'stage=Java frame finished - controller dashboard', 'stage=dashboard', 'stage=shell-exit-request']
    positions = []
    for marker in markers:
        equal(log.count(marker+'\n'), 1, 'marker '+marker)
        positions.append(log.index(marker+'\n'))
    p.require(positions == sorted(positions), 'Incorrect Java frame native/VM/display lifetime order')
    p.require('Java frame presentation requires hardware' not in log and
              'Java frame native consumer handoff blocked' not in log and
              'Java frame pending flip prevents dashboard reuse' not in log, 'Incomplete hardware frame handoff')
    return run


def record(directory, normal_exit):
    p.require(type(normal_exit) is bool, 'Invalid user exit confirmation')
    directory = Path(directory).resolve()
    delivery_path = ROOT/'artifacts/diagnostic-1.39-delivery.json'
    delivery = read(delivery_path)
    index = Path('D:/PS4-Java-Builds/diagnostics-1.39/preserved-inputs/index.json')
    frozen = read(index)
    preserved = p.inspect_index(index, p.digest(index))
    equal(frozen['appVersion'], VERSION, 'index version')
    equal(frozen['packageSha256'], delivery['packageSha256'], 'index package')
    equal(frozen['deliveryReceiptSha256'], p.digest(delivery_path), 'index delivery')
    rows = {str(Path(row['originalPath']).resolve()): row for row in frozen['files']}

    def historical(reference):
        row = rows.get(str(Path(reference['path']).resolve()))
        p.require(row and row['expectedSha256'] == reference['sha256'], 'Missing frozen input')
        return read(row['preservedPath'])

    glfw_runner = historical(delivery['runnerBuild'])
    runner = historical(glfw_runner['baselineRunnerBuild'])
    core = historical(runner['coreRunnerBuild'])
    jar = historical(core['baselineRunnerBuild'])
    nio = historical(jar['baselineRunnerBuild'])
    reference = historical(delivery['runnerReference'])
    runtime = historical(delivery['runtimeCandidateBuild'])
    build = historical(delivery['buildEvidence'])
    equal(runtime['staticBindings'], 4054, 'retained GLFW JNI registry')
    equal(runtime['baselineBindingsPreserved'], 4050, 'retained core JNI')
    equal(runtime['preservedVmMembers'], 503, 'retained baseline VM preservation')
    equal(build['actualGlfwRuntimeBuild'], runtime, 'retained GLFW runtime')
    equal(build['glfwRunnerBuild'], glfw_runner, 'compiled GLFW runner')
    equal(build['glRunnerBuild'], runner, 'retained GL runner')
    equal(build['actualCoreJar'], runner['coreJar'], 'actual core fixture')
    equal(reference['casesPassed'], 7, 'retained JNI reference cases')
    p.require(reference['checks'] >= 102, 'Insufficient retained JNI reference checks')
    equal(reference['injectedSuccessJava'], False, 'no injected Java success')
    equal(reference['productionJavaGlfwWorkerExecuted'], True, 'actual retained GLFW worker')
    input_runner = historical(delivery['javaInputRunnerBuild'])
    input_ref = historical(delivery['javaInputRunnerReference'])
    input_runtime = historical(delivery['javaInputRuntimeBuild'])
    equal(build['javaInputRunnerBuild'], input_runner, 'retained input runner')
    equal(build['javaInputRunnerReference'], input_ref, 'retained input reference')
    equal(build['actualJavaInputRuntimeBuild'], input_runtime, 'retained input runtime')
    equal(input_runtime['staticBindings'], 4057, 'retained input JNI registry')
    equal(input_runtime['hotspotArchiveUnchanged'], True, 'unchanged retained VM')
    equal(input_ref['physicalJavaInputVerified'], False, 'PC input scope')
    frame_runner = historical(delivery['javaFrameRunnerBuild'])
    frame_ref = historical(delivery['javaFrameRunnerReference'])
    frame_runtime = historical(delivery['javaFrameRuntimeBuild'])
    frame_session = historical(delivery['javaFrameSessionReference'])
    schema_reference = historical(delivery['frameReceiptSchemaReference'])
    equal(schema_reference['status'], 'passed_negative_only_frame_receipt_schema', 'negative-only schema gate')
    equal(schema_reference['checks'], 76, 'negative-only schema coverage')
    equal(schema_reference['validator'], binding(__file__), 'bound frame receipt validator')
    equal(schema_reference['frameSessionReference'], delivery['javaFrameSessionReference'], 'schema frame session identity')
    equal(schema_reference['fixtureJar'], frame_runner['fixtureJar'], 'schema frame fixture identity')
    p.require(len(schema_reference['results']) == 76 and all(row['rejected'] is True for row in schema_reference['results']),
              'Incomplete malformed frame rejection gate')
    for key in ('hardwarePositiveAccepted', 'newConsoleExecution', 'inputTestRepeated', 'consoleTested', 'videoOutPresented', 'nativePlay'):
        equal(schema_reference[key], False, 'negative-only schema '+key)
    equal(frame_runtime['staticBindings'], 4060, 'frame JNI registry')
    equal(frame_runtime['baselineBindingsPreserved'], 4057, 'preserved input JNI')
    equal(frame_runtime['preservedVmMembers'], 504, 'all frame VM members preserved')
    equal(frame_runtime['hotspotArchiveUnchanged'], True, 'unchanged frame VM archive')
    equal(frame_runtime['hotspotArchive'], input_runtime['hotspotArchive'], 'actual frame VM archive')
    equal(frame_runtime['runtimeImage'], build['actualRuntimeImage'], 'actual frame runtime image')
    equal(build['actualJavaFrameRuntimeBuild'], frame_runtime, 'actual frame runtime')
    equal(build['javaFrameRunnerBuild'], frame_runner, 'actual frame runner')
    equal(build['javaFrameRunnerReference'], frame_ref, 'actual frame JNI reference')
    equal(build['javaFrameSessionReference'], frame_session, 'actual frame session reference')
    equal(frame_session['status'], 'passed_desktop_java_frame_session_and_strict_linked_orbis', 'frame session status')
    equal(frame_session['actualResult'], 31, 'frame session actual result')
    equal(frame_session['sourceHardwareFlag'], 0, 'PC session source flag')
    equal(frame_session['fixtureJar'], frame_runner['fixtureJar'], 'frame session fixture identity')
    equal(frame_session['sourceResolution'], [640, 360], 'source rendering dimensions')
    equal(frame_session['destinationResolution'], [1280, 720], 'VideoOut dimensions')
    for key in ('actualJavaGlfwSwapExecuted', 'actualOpenGLTextureDrawExecuted', 'actualJavaFrameSessionExecuted',
                'productionVideoConsumerExecuted', 'productionPendingFlipDrainExecuted', 'suppliedKernelDriver'):
        equal(frame_session[key], True, 'frame session '+key)
    p.require(type(frame_session['checks']) is int and frame_session['checks'] >= 81, 'Insufficient frame session checks')
    equal(frame_ref['buildReport'], delivery['javaFrameRunnerBuild'], 'frame JNI reference identity')
    equal(frame_ref['status'], 'passed_desktop_jni_java_frame_runner', 'frame JNI reference status')
    equal(frame_ref['actualResult'], 31, 'frame JNI reference result')
    equal(frame_ref['realJniRunnerExecuted'], True, 'real frame JNI reference')
    equal(frame_ref['productionJavaFrameWorkerExecuted'], True, 'real frame worker reference')
    equal(frame_ref['actualJavaRenderCallsExecuted'], True, 'real frame Java rendering reference')
    equal(frame_ref['suppliedVideoOutKernel'], True, 'PC kernel reference scope')
    equal(frame_ref['formatterPositiveCaseUsesSuppliedHardwareFlag'], True, 'PC supplied formatter flag scope')
    equal(frame_ref['injectedSuccessJava'], False, 'no injected frame success')
    equal(frame_ref['actualCreateCode'], 0, 'frame reference VM creation')
    equal(frame_ref['actualDestroyCode'], 0, 'frame reference VM destruction')
    p.require(type(frame_ref['casesPassed']) is int and frame_ref['casesPassed'] >= 10 and
              type(frame_ref['checks']) is int and frame_ref['checks'] >= 275, 'Insufficient frame JNI reference')
    for report in (frame_ref, frame_session):
        equal(report['consoleTested'], False, 'PC reference hardware scope')
        equal(report['videoOutPresented'], False, 'PC reference presentation scope')
        equal(report['nativePlay'], False, 'PC reference Play lock')
    files = {name: directory/name for name in ('capabilities.json', 'diagnostic.log', 'ftp-report.json')}
    cap = read(files['capabilities.json'])
    log = files['diagnostic.log'].read_text()
    ftp = read(files['ftp-report.json'])
    equal(ftp['status'], 'read_completed', 'FTP completion')
    equal(ftp['capabilityIdentity']['status'], 'matched', 'FTP identity')
    for name in ('capabilities.json', 'diagnostic.log'):
        matches = [row for row in ftp['files'] if row.get('name') == name]
        p.require(len(matches) == 1 and matches[0]['sha256'] == p.digest(files[name]) and
                  type(matches[0]['bytes']) is int and matches[0]['bytes'] == files[name].stat().st_size, 'FTP file mismatch')
    run = validate(cap, log, glfw_runner, runner, core, jar, nio, build)
    equal(ftp['capabilityIdentity']['runId'], run, 'FTP run')
    equal(ftp['remoteDirectory'], '/data/ps4java/runs/1.39-'+run, 'exact retained run')
    return {'schema': 1, 'status': 'passed_console_java_videoout_frames', 'appVersion': VERSION, 'runId': run,
            'packageSha256': delivery['packageSha256'], 'packageBytes': delivery['packageBytes'],
            'delivery': binding(delivery_path), 'preservationIndex': binding(index), 'preservedFiles': preserved['files'],
            'buildEvidence': delivery['buildEvidence'], 'runnerBuild': delivery['runnerBuild'],
            'runnerReference': delivery['runnerReference'], 'runtimeCandidateBuild': delivery['runtimeCandidateBuild'],
            'javaFrameRunnerBuild': delivery['javaFrameRunnerBuild'], 'javaFrameRunnerReference': delivery['javaFrameRunnerReference'],
            'javaFrameRuntimeBuild': delivery['javaFrameRuntimeBuild'], 'javaFrameSessionReference': delivery['javaFrameSessionReference'],
            'frameReceiptSchemaReference': delivery['frameReceiptSchemaReference'],
            'consoleFiles': [binding(path) for path in files.values()], 'validator': binding(__file__), 'consoleTested': True,
            'actualJavaFrameExecuted': True, 'frameResult': 31, 'presentedFrames': 4, 'videoOutPresented': True,
            'physicalInputRetested': False, 'physicalJavaInputVerified': False, 'previousPhysicalInputVersion': '1.38',
            'actualJavaGlfwExecuted': True, 'javaGlfwVerified': True, 'glfwResult': 511, 'controllerEventsVerified': False,
            'actualJavaOpenGLExecuted': True, 'javaOpenGLVerified': True, 'glResult': 511,
            'javaLwjglCoreVerified': True, 'lwjglResult': 255, 'javaJarClasspathVerified': True,
            'javaNioMetadataVerified': True, 'observedGcVerified': True, 'workerJniVerified': True,
            'zipCompressionVerified': True, 'destroyCode': 0, 'cleanExitUserConfirmed': normal_exit,
            'completeLwjglRuntime': False, 'nativePlay': False,
            'scope': 'Four distinct 640x360 Java LWJGL/Mesa software frames through the real registered PS4 VideoOut consumer, '
                     'acknowledged flips, native cleanup, successful VM destruction and returned dashboard ownership. '
                     'Physical USB input not repeated; its 1.38 evidence remains separate. GPU acceleration, audio and Minecraft/Fabric gameplay unverified.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--normal-exit-confirmed', action='store_true')
    args = parser.parse_args()
    receipt = record(args.directory, args.normal_exit_confirmed)
    target = ROOT/'artifacts/console-launch-1.39-success.json'
    if target.exists():
        raise ValueError('Preserve existing hardware receipt')
    target.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'status': receipt['status'], 'runId': receipt['runId'], 'report': str(target)}))


if __name__ == '__main__':
    main()
