"""Record successful STB/frame execution with the exact observed audio-open failure."""
import argparse
from copy import deepcopy
import importlib.util
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('retained_frame_receipt', ROOT / 'native/lwjgl/glfw/devices/record-console-1.39.py')
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
p, read, binding, equal = f.p, f.read, f.binding, f.equal
VERSION = '1.40'

def validate_stb(stb, runner):
    p.require(type(stb) is dict, 'Missing STB report')
    expected = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
                'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
                'callAttempted': True, 'callReturned': True, 'result': 255,
                'jarBytes': runner['fixtureJar']['bytes'], 'jarSha256': runner['fixtureJar']['sha256'],
                'javaStbVerified': True, 'truetypeGlyphRenderingVerified': False,
                'controllerEventsVerified': False, 'videoOutPresented': False,
                'completeLwjglRuntime': False, 'nativePlay': False}
    for key, value in expected.items():
        equal(stb.get(key), value, 'STB '+key)

def validate_audio(audio):
    p.require(type(audio) is dict, 'Missing PCM report')
    expected = {'attempted': True, 'hardwareSource': True, 'code': 0, 'openCode': 0, 'toneCode': 0,
                'muteCode': 0, 'closeCode': 0, 'moduleCode': 0, 'completed': True,
                'handleReleased': True, 'canariesValid': True, 'sampleRate': 48000, 'channels': 2,
                'bitsPerSample': 16, 'blockFrames': 256, 'toneFrequencyHz': 440, 'toneBlocks': 96,
                'toneFrames': 24576, 'peakSample': 2048, 'submittedBlocks': 98, 'submittedFrames': 25088,
                'silenceBlocks': 2, 'drainCalls': 98, 'outputErrors': 0, 'audioOutPcmSubmitted': True,
                'audibleToneConfirmed': False, 'javaOpenALVerified': False, 'completeLwjglRuntime': False, 'nativePlay': False}
    for key, value in expected.items():
        equal(audio.get(key), value, 'PCM '+key)
    p.require(type(audio.get('initCode')) is int and audio['initCode'] in (0, 0x8026000E - 0x100000000), 'Invalid native AudioOut init result')
    p.require(type(audio.get('nativeHandleCode')) is int and audio['nativeHandleCode'] > 0, 'Invalid native AudioOut handle')
    for key in ('writeCode', 'drainCode', 'nativeCloseCode'):
        p.require(type(audio.get(key)) is int and audio[key] >= 0, 'Failed native AudioOut '+key)


def validate_audio_open_failure(audio):
    p.require(type(audio) is dict,'Missing failed AudioOut observation')
    expected={'attempted':True,'hardwareSource':True,'code':-2137325567,'openCode':-2137325567,
        'toneCode':0,'muteCode':0,'closeCode':0,'moduleCode':0,'initCode':0,'nativeHandleCode':-2137325567,
        'writeCode':0,'drainCode':0,'nativeCloseCode':-1,'completed':False,'handleReleased':False,'canariesValid':False,
        'sampleRate':48000,'channels':2,'bitsPerSample':16,'blockFrames':256,'toneFrequencyHz':440,
        'toneBlocks':0,'toneFrames':0,'peakSample':0,'submittedBlocks':0,'submittedFrames':0,'silenceBlocks':0,
        'drainCalls':0,'outputErrors':0,'audioOutPcmSubmitted':False,'audibleToneConfirmed':False,
        'javaOpenALVerified':False,'completeLwjglRuntime':False,'nativePlay':False}
    for key,value in expected.items():equal(audio.get(key),value,'observed AudioOut-open failure '+key)
    # Early return left these report flags unset. They do not attest guard
    # corruption or an unreleased firmware handle; the negative open result
    # and zero submission counts are the actual observations.


def validate(cap, log, build, lineage=None):
    # Historical reports retain their own hashes. Only the expected core fixture
    # of the old GL validator changes, because this package uses the STB loader.
    actual = deepcopy(build)
    runner = deepcopy(build['glRunnerBuild'])
    runner['coreJar'] = build['stbJavaBuild']['coreJar']
    equal(build['actualCoreJar'], runner['coreJar'], 'compiled extended core fixture')
    f.VERSION = VERSION
    loader = lineage if lineage is not None else lambda row: read(row['path'])
    core = loader(runner['coreRunnerBuild'])
    jar = loader(core['baselineRunnerBuild'])
    nio = loader(jar['baselineRunnerBuild'])
    run = f.validate(cap, log, build['glfwRunnerBuild'], runner, core, jar, nio, actual)
    validate_stb(cap['probes'].get('javaStb'), build['stbRunnerBuild'])
    validate_audio_open_failure(cap['probes'].get('audioPcm'))
    markers = ['stage=automatic native PCM probe', 'stage=Audio PCM native open', 'stage=Zero JNI_CreateJavaVM begin', 'stage=Java frame actual Java render calls returned',
               'stage=STB system class loader begin', 'stage=STB actual Java image calls begin',
               'stage=STB actual Java image calls returned', 'stage=Zero DestroyJavaVM begin',
               'stage=Zero DestroyJavaVM returned', 'stage=dashboard', 'stage=shell-exit-request']
    positions = []
    for marker in markers:
        equal(log.count(marker+'\n'), 1, 'STB/PCM lifecycle '+marker)
        positions.append(log.index(marker+'\n'))
    p.require(positions == sorted(positions), 'Incorrect STB/PCM native and JVM lifetime order')
    p.require('Audio PCM tone begin' not in log and 'Audio PCM native close' not in log,'Audio failure trace claims submissions or close')
    p.require('Audio PCM requires hardware' not in log, 'Emulator audio trace cannot establish console output')
    return run

def record(directory, normal_exit, audible_tone=False):
    p.require(type(normal_exit) is bool and type(audible_tone) is bool, 'Invalid manual result confirmation')
    directory = Path(directory).resolve()
    delivery_path = ROOT / 'artifacts/diagnostic-1.40-delivery.json'
    delivery = read(delivery_path)
    index = Path('D:/PS4-Java-Builds/diagnostics-1.40/preserved-inputs/index.json')
    frozen = read(index)
    preserved = p.inspect_index(index, p.digest(index))
    equal(frozen['appVersion'], VERSION, 'frozen package version')
    equal(frozen['packageSha256'], delivery['packageSha256'], 'frozen package hash')
    equal(frozen['deliveryReceiptSha256'], p.digest(delivery_path), 'frozen delivery hash')
    equal(delivery['transferVerified'], True, 'FTP package readback')
    rows = {str(Path(row['originalPath']).resolve()): row for row in frozen['files']}
    def historical(reference):
        row = rows.get(str(Path(reference['path']).resolve()))
        p.require(row and row['expectedSha256'] == reference['sha256'], 'Missing frozen STB/PCM input')
        return read(row['preservedPath'])
    build = historical(delivery['buildEvidence'])
    stb_runner = historical(delivery['stbRunnerBuild'])
    runtime = historical(delivery['stbRuntimeBuild'])
    reference = historical(delivery['stbRunnerReference'])
    equal(build['appVersion'], VERSION, 'compiled version')
    equal(build['stbRunnerBuild'], stb_runner, 'compiled STB runner')
    equal(build['actualStbRuntimeBuild'], runtime, 'linked STB runtime')
    equal(runtime['staticBindings'], 4276, 'linked JNI count')
    equal(runtime['baselineBindingsPreserved'], 4060, 'retained JNI count')
    equal(runtime['preservedVmMembers'], 503, 'retained VM members')
    equal(runtime['registryCapacity'], 8192, 'expanded resolver capacity')
    equal(reference['buildReport'], delivery['stbRunnerBuild'], 'STB JNI reference identity')
    equal(reference['actualResult'], 255, 'STB JNI PC result')
    equal(reference['injectedSuccessJava'], False, 'no injected Java success')
    for key in ('stbRunnerReference', 'stbRegistryReference', 'stbJavaBuild', 'stbJavaReference', 'stbNativeBuild', 'audioReference', 'audioSourceReference'):
        equal(build[key], historical(delivery[key]), 'bound build '+key)
    schema = historical(delivery['stbPcmReceiptSchemaReference'])
    equal(schema['validator'], binding(ROOT/'native/lwjgl/stb/record-console-1.40.py'), 'receipt validator source')
    equal(schema['status'], 'passed_negative_only_stb_pcm_receipt_schema', 'receipt rejection gate')
    p.require(schema['checks'] >= 80 and all(row['rejected'] is True for row in schema['results']), 'Incomplete malformed output checks')
    equal(schema['hardwarePositiveAccepted'], False, 'negative-only schema scope')
    files = {name: directory/name for name in ('capabilities.json', 'diagnostic.log', 'ftp-report.json')}
    cap, log, ftp = read(files['capabilities.json']), files['diagnostic.log'].read_text(), read(files['ftp-report.json'])
    equal(ftp['status'], 'read_completed', 'FTP read completion')
    equal(ftp['capabilityIdentity']['status'], 'matched', 'FTP capability/log identity')
    for name in ('capabilities.json', 'diagnostic.log'):
        matches = [row for row in ftp['files'] if row.get('name') == name]
        p.require(len(matches) == 1 and matches[0]['sha256'] == p.digest(files[name]) and
                  type(matches[0]['bytes']) is int and matches[0]['bytes'] == files[name].stat().st_size, 'FTP file binding mismatch')
    run = validate(cap, log, build, historical)
    equal(ftp['capabilityIdentity']['runId'], run, 'FTP run ID')
    equal(ftp['remoteDirectory'], '/data/ps4java/runs/1.40-'+run, 'exact retained run directory')
    return {'schema': 1, 'status': 'passed_console_java_stb_audio_open_failed', 'appVersion': VERSION, 'runId': run,
            'packageSha256': delivery['packageSha256'], 'packageBytes': delivery['packageBytes'], 'delivery': binding(delivery_path),
            'preservationIndex': binding(index), 'preservedFiles': preserved['files'], 'buildEvidence': delivery['buildEvidence'],
            'stbRunnerBuild': delivery['stbRunnerBuild'], 'stbRuntimeBuild': delivery['stbRuntimeBuild'],
            'audioReference': delivery['audioReference'], 'consoleFiles': [binding(path) for path in files.values()],
            'validator': binding(__file__), 'consoleTested': True, 'actualJavaStbExecuted': True, 'stbResult': 255,
            'javaStbVerified': True, 'audioOutPcmSubmitted': False, 'audioOpenCode': -2137325567, 'audioOpenHex': '0x809B0001', 'audioGuardStateAttested': False, 'audibleToneUserConfirmed': audible_tone,
            'javaOpenALVerified': False, 'truetypeGlyphRenderingVerified': False, 'videoOutPresented': True,
            'presentedFrames': 4, 'gpuAccelerated': False, 'physicalInputRetested': False,
            'previousPhysicalInputVersion': '1.38', 'destroyCode': 0, 'cleanExitUserConfirmed': normal_exit,
            'completeLwjglRuntime': False, 'nativePlay': False,
            'scope': 'Real Java STB PNG/resize/packing/cleanup and retained software frames passed with clean JVM shutdown and manual normal exit. '
                     'AudioOut module/init succeeded but opening the port failed with0x809B0001; zero PCM samples were submitted. '
                     'Early-return guard/handle flags were unset and do not prove corruption or a leaked open port. '
                     'Audio output, OpenAL Java, glyph rendering, GPU acceleration and Minecraft/Fabric gameplay remain unverified.'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--normal-exit-confirmed', action='store_true')
    parser.add_argument('--audible-tone-confirmed', action='store_true')
    args = parser.parse_args()
    receipt = record(args.directory, args.normal_exit_confirmed, args.audible_tone_confirmed)
    target = ROOT / 'artifacts/console-launch-1.40-stb-pass-audio-failed.json'
    if target.exists():
        raise ValueError('Preserve existing console receipt')
    target.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'status': receipt['status'], 'runId': receipt['runId'], 'report': str(target)}))

if __name__ == '__main__':
    main()
