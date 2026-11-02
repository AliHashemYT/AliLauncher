"""Record an immutable, reviewed 1.19 native preflight hardware receipt.

This script reads saved evidence only. It never installs a package, operates a
controller, accesses FTP, starts a VM, or treats emulator results as hardware.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

from ps4_console_evidence import match_capabilities

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.19'
TITLE = 'PSJV00001'
MAPPING_BYTES = 32 * 1024 * 1024
STATIC_SYMBOLS = (
    'JNI_OnLoad_java', 'Java_java_lang_System_registerNatives',
    'Java_jdk_internal_util_SystemProps_00024Raw_platformProperties',
    'Java_java_io_FileInputStream_readBytes',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),
                      object_pairs_hook=unique_object,
                      parse_constant=lambda value: require(False, 'Invalid JSON constant: ' + value))


def integer(value, label, minimum=0, maximum=0xffffffff):
    require(type(value) is int and minimum <= value <= maximum, 'Invalid integer: ' + label)


def fields(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), 'Malformed fields: ' + label)


def same_json(left, right):
    # Python equates True with 1; JSON native booleans and counters are distinct.
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def validate_embedded_result(result):
    """Validate native serialization and derive success from every observed field.

    Well-formed failing native results are retained as failures. Integer fields
    cannot be replaced by booleans, strings, floats, or omitted defaults.
    """
    codes = ('numericCode', 'mappingCode', 'signalCode', 'jumpCode', 'builtinCode')
    fields(result, (*codes, 'javaExecuted', 'jniVmCreated', 'symbolsChecked',
                    'jump', 'numeric', 'mapping', 'signals'), 'jvmEmbeddedPreflight')
    require(result['javaExecuted'] is False and result['jniVmCreated'] is False,
            'Embedded preflight cannot claim a VM or Java execution')
    for key in codes:
        integer(result[key], key, -0x80000000, 0x7fffffff)
    integer(result['symbolsChecked'], 'symbolsChecked', maximum=4)
    require(type(result['numeric']) is list and len(result['numeric']) == 3,
            'Expected three numeric query cases')
    for i, case in enumerate(result['numeric']):
        fields(case, ('mib', 'nativeReturn', 'callCode', 'validationCode', 'width',
                      'value', 'canariesIntact'), 'numeric case')
        require(type(case['mib']) is list and len(case['mib']) == 2,
                'Malformed numeric MIB')
        for number in case['mib']:
            integer(number, 'numeric MIB')
        require(case['mib'] == [6, (7, 5, 12)[i]], 'Unexpected numeric MIB')
        for key in ('nativeReturn', 'callCode', 'validationCode'):
            integer(case[key], key, -0x80000000, 0x7fffffff)
        integer(case['width'], 'numeric width')
        require(case['width'] in (0, 4, 8), 'Invalid numeric width')
        integer(case['value'], 'numeric value', maximum=0xffffffffffffffff)
        integer(case['canariesIntact'], 'numeric canaries', maximum=1)
        require(not case['validationCode'] or case['value'] == 0,
                'Failed numeric validation retained an unverified value')
    require(type(result['mapping']) is list and len(result['mapping']) == 2,
            'Expected SDK and BSD mapping cases')
    mapping_codes = ('finalCode', 'reserveCode', 'commitCode', 'protectNoneCode',
                     'resetCode', 'recommitCode', 'releaseCode')
    mapping_flags = ('readbackPassed', 'resetZeroPassed', 'released')
    byte_counts = ('reservedBytes', 'writtenBytes', 'verifiedBytes', 'resetVerifiedBytes')
    for i, case in enumerate(result['mapping']):
        fields(case, ('anonymousFlag', *mapping_codes, *mapping_flags, *byte_counts), 'mapping case')
        integer(case['anonymousFlag'], 'anonymousFlag')
        # An early getpagesize failure serializes entirely unexecuted zero cases.
        unexecuted = all(value == 0 and type(value) is int for value in case.values())
        require(case['anonymousFlag'] == (32, 4096)[i] or
                (unexecuted and result['mappingCode'] != 0), 'Unexpected anonymous mapping flag')
        for key in mapping_codes:
            integer(case[key], key, -0x80000000, 0x7fffffff)
        for key in mapping_flags:
            integer(case[key], key, maximum=1)
        for key in byte_counts:
            integer(case[key], key, maximum=MAPPING_BYTES)
    jump_codes = ('saveCode', 'changeCode', 'restoredQueryCode', 'cleanupCode')
    jump = result['jump']
    fields(jump, (*jump_codes, 'casesCompleted', 'resumedValue', 'maskRestored',
                  'canariesIntact', 'pairMaskError'), 'jump')
    for key in jump_codes:
        integer(jump[key], key, -0x80000000, 0x7fffffff)
    integer(jump['casesCompleted'], 'jump casesCompleted', maximum=2)
    integer(jump['resumedValue'], 'resumedValue')
    integer(jump['pairMaskError'], 'pairMaskError', maximum=0xffffffffffffffff)
    for key in ('maskRestored', 'canariesIntact'):
        integer(jump[key], key, maximum=1)
    signal_codes = ('maskCode', 'installCode', 'readbackCode', 'sendCode', 'contextCode',
                    'restoreActionCode', 'restoreMaskCode', 'restoredCode')
    signal_flags = ('canariesIntact', 'installed', 'handlerRetained',
                    'actionReadbackMatches', 'maskReadbackMatches')
    signals = result['signals']
    fields(signals, ('queryCodes', 'queriedSignals', 'delivered', 'deliveredSignal',
                     'infoSignal', 'savedPc', 'savedSp', 'savedFp', *signal_codes,
                     *signal_flags), 'signals')
    require(type(signals['queryCodes']) is list and len(signals['queryCodes']) == 7,
            'Expected seven signal query codes')
    for value in signals['queryCodes']:
        integer(value, 'signal query code', -0x80000000, 0x7fffffff)
    for key in (*signal_codes, 'deliveredSignal', 'infoSignal'):
        integer(signals[key], key, -0x80000000, 0x7fffffff)
    integer(signals['queriedSignals'], 'queriedSignals', maximum=7)
    integer(signals['delivered'], 'delivered')
    for key in signal_flags:
        integer(signals[key], key, maximum=1)
    for key in ('savedPc', 'savedSp', 'savedFp'):
        integer(signals[key], key, maximum=0xffffffffffffffff)

    bsd = result['mapping'][1]
    mapping_pass = (result['mappingCode'] == 0 and bsd['anonymousFlag'] == 4096 and
                    all(bsd[key] == 0 for key in mapping_codes) and
                    all(bsd[key] == 1 for key in mapping_flags) and
                    all(bsd[key] == MAPPING_BYTES for key in byte_counts) and
                    not any(case['reservedBytes'] and not case['released']
                            for case in result['mapping']))
    signal_pass = (result['signalCode'] == 0 and signals['queryCodes'] == [0] * 7 and
                   signals['queriedSignals'] == 7 and
                   all(signals[key] == 0 for key in signal_codes) and
                   all(signals[key] == 1 for key in signal_flags if key != 'handlerRetained') and
                   signals['handlerRetained'] == 0 and signals['delivered'] == 1 and
                   signals['deliveredSignal'] == signals['infoSignal'] == 31 and
                   all(signals[key] > 0 for key in ('savedPc', 'savedSp', 'savedFp')))
    jump_pass = (result['jumpCode'] == 0 and all(jump[key] == 0 for key in jump_codes) and
                 jump['casesCompleted'] == 2 and jump['resumedValue'] == 7 and
                 jump['maskRestored'] == jump['canariesIntact'] == 1 and jump['pairMaskError'] == 0)
    builtin_pass = result['builtinCode'] == 0 and result['symbolsChecked'] == 4
    page = result['numeric'][0]['value']
    numeric_pass = (result['numericCode'] == 0 and 4096 <= page <= 2 * 1024 * 1024 and
                    page & (page - 1) == 0 and
                    all(case['nativeReturn'] == case['callCode'] == case['validationCode'] == 0
                        and case['canariesIntact'] == 1 and case['width'] in (4, 8)
                        and case['value'] > 0 and case['value'] % page == 0
                        for case in result['numeric']))
    numeric_status = ('passed' if numeric_pass else
                      'unavailable' if result['numericCode'] in (2, 78) else 'failed')
    outcomes = {key: 'passed' if value else 'failed' for key, value in
                (('mapping', mapping_pass), ('signals', signal_pass),
                 ('jump', jump_pass), ('builtinSymbols', builtin_pass))}
    outcomes['numericMemory'] = numeric_status
    outcomes['physicalMemoryMeasured'] = numeric_pass
    outcomes['nativePreflight'] = 'passed' if all((mapping_pass, signal_pass, jump_pass, builtin_pass)) else 'failed'
    return outcomes


def verify_hash_tree(value, verified=None):
    """Check every source/header/object/archive hash in the frozen input tree."""
    if verified is None:
        verified = {}
    if type(value) is list:
        for child in value:
            verify_hash_tree(child, verified)
    elif type(value) is dict:
        for key, expected in value.items():
            if key.endswith('Sha256'):
                path_key = key[:-6]
            elif key == 'sha256':
                choices = [key for key in ('path', 'archive') if key in value]
                require(len(choices) == 1, 'Unbound input SHA-256')
                path_key = choices[0]
            else:
                continue
            require(type(expected) is str and re.fullmatch('[0-9a-f]{64}', expected), 'Malformed SHA-256')
            require(type(value.get(path_key)) is str and value[path_key], 'Missing hash-bound input path')
            path = Path(value[path_key]).resolve()
            if path not in verified:
                verified[path] = digest(path)
            require(verified[path] == expected, 'Frozen input changed: ' + str(path))
        for key in ('source', 'header', 'object', 'original', 'candidate'):
            if key in value and type(value[key]) is str:
                require(key + 'Sha256' in value, 'Input lacks SHA-256: ' + key)
        for child in value.values():
            if type(child) in (dict, list):
                verify_hash_tree(child, verified)
    return verified


def validate_review(review):
    require(type(review) is dict and review.get('reviewedCycle') is True and
            review.get('exitHomeScreenVisuallyVerified') is True,
            'Explicit reviewed cycle and clean home-screen exit are required')
    require(review.get('dashboardVersion') == VERSION and review.get('exactPackageSelected') ==
            'PS4-Java-Diagnostics-1.19.pkg / PSJV00001 v1.19', 'Review package/version mismatch')
    for key in ('launchVisuallyVerified', 'exportVisuallyVerified', 'retestPerformed'):
        require(review.get(key) is True, 'Missing reviewed cycle evidence: ' + key)
    for key, expected in (('crossAcknowledgement', 'pressed_and_released'),
                          ('squareAcknowledgement', 'pressed_and_released'),
                          ('circleAcknowledgement', 'pressed_and_released'),
                          ('releaseAcknowledgement', 'released'),
                          ('disconnectAcknowledgement', 'disconnected')):
        require(review.get(key) == expected, 'Missing controller acknowledgement: ' + key)
    require(type(review.get('helperExitCode')) is int and review['helperExitCode'] == 0,
            'Helper clean disconnect exit missing')
    observations = []
    for key in ('dashboardObservation', 'exportAcknowledgementObservation',
                'exportObservation', 'homeObservation'):
        value = review.get(key)
        require(type(value) is str and re.fullmatch(r'edge-review-[0-9]+', value),
                'Missing reviewed observation: ' + key)
        observations.append(int(value.rsplit('-', 1)[1]))
    require(observations == sorted(set(observations)), 'Review observations are not in cycle order')
    require(review.get('crossAcknowledgementObservation') == review['dashboardObservation'],
            'Cross acknowledgement must bind the reviewed dashboard observation')
    stamp = review.get('homeObservedAt')
    require(type(stamp) is str and stamp.endswith('Z'), 'Missing UTC home review timestamp')
    observed_ms = round(datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp() * 1000)
    require(observed_ms == observations[-1], 'Home observation timestamp mismatch')
    seconds = review.get('homeVideoSeconds')
    require(type(seconds) in (int, float) and math.isfinite(seconds) and seconds >= 0,
            'Invalid home review video time')


def build_receipts(directory, build_directory, emulator_report, upload_directory, review):
    """Verify saved hardware/build/upload/emulator/review bindings, without writing."""
    validate_review(review)
    directory, build_directory = Path(directory).resolve(), Path(build_directory).resolve()
    emulator_report = Path(emulator_report).resolve()
    ftp_path, cap_path = directory / 'ftp-report.json', directory / 'capabilities.json'
    log_path, build_path = directory / 'diagnostic.log', build_directory / 'build-evidence.json'
    ftp, cap, build = read_json(ftp_path), read_json(cap_path), read_json(build_path)
    log = log_path.read_text(encoding='utf-8')
    identity = match_capabilities(log, cap)
    require(identity.get('status') == 'matched' and identity.get('appVersion') == VERSION,
            'Console version/run identity does not match 1.19')
    require(re.findall(r'^stage=main-entry diagnostic ([^\r\n]+)$', log, re.M) == [VERSION] and
            re.findall(r'^stage=run-id=([^\r\n]+)$', log, re.M) == [identity['runId']],
            'Ambiguous or repeated hardware run identity')
    require(type(cap.get('schema')) is int and cap['schema'] == 2 and cap.get('target') == 'ps4' and
            cap.get('firmwareTarget') == '11.00' and cap.get('evidence') == 'console-diagnostic' and
            cap.get('nativePlay') is False, 'Expected PS4 hardware evidence with Native Play closed')
    require(type(build.get('schema')) is int and build['schema'] == 1 and build.get('appVersion') == VERSION and
            build.get('titleId') == TITLE and build.get('firmwareTarget') == '11.00' and
            build.get('target') == 'ps4' and build.get('probe') == 'diagnostic' and
            build.get('packageValidation') == 'passed' and build.get('embeddedPreflight') is True and
            build.get('jniExecuted') is False and build.get('javaExecuted') is False,
            'Expected exact 1.19 PSJV00001 embedded diagnostic build')
    pkg_name = build.get('pkg')
    require(pkg_name == 'IV0000-PSJV00001_00-PS4JAVAPROBE0000.pkg', 'Unexpected package filename/title')
    package_path = build_directory / pkg_name
    package_sha = digest(package_path)
    require(package_sha == build.get('sha256'), 'Frozen package changed')
    embedded, inputs = build.get('embeddedBuild'), build.get('embeddedInputs')
    require(type(embedded) is dict and embedded.get('status') == 'compiled_and_strict_linked' and
            type(embedded.get('strictLink', {}).get('exitCode')) is int and
            embedded['strictLink']['exitCode'] == 0 and
            embedded.get('jniVmCreated') is False and embedded.get('javaExecuted') is False,
            'Missing strictly linked embedded build')
    require(type(inputs) is list and len(inputs) == 8 and
            same_json(inputs[:3], embedded.get('objects')) and same_json(inputs[3], embedded.get('builtinTable')),
            'Embedded source/object table does not match the package build')
    for index, source_name in ((4, 'orbis_memory_audit.cpp'), (5, 'orbis_zero_signals.cpp'),
                               (6, 'embedded_preflight_probe.cpp')):
        require(Path(inputs[index].get('source', '')).name == source_name and
                all(inputs[index].get(key) for key in ('sourceSha256', 'headerSha256', 'objectSha256')),
                'Missing native preflight source/object binding: ' + source_name)
    require(set(inputs[7]) == {'jumpInputs', 'jumpObjects', 'zeroInputs'} and
            all(type(value) is list and value for value in inputs[7].values()), 'Missing Zero jump inputs')
    symbols = embedded['builtinTable'].get('symbols')
    require(type(symbols) is list and type(embedded['builtinTable'].get('symbolCount')) is int and
            embedded['builtinTable']['symbolCount'] == len(symbols) and
            len(set(symbols)) == len(symbols) and all(name in symbols for name in STATIC_SYMBOLS),
            'Actual STATIC_BUILD JNI symbols are not bound')
    verified_inputs = verify_hash_tree([embedded, inputs])
    require(type(ftp.get('schema')) is int and ftp['schema'] == 1 and ftp.get('evidence') == 'console-ftp-read' and
            ftp.get('status') == 'read_completed' and ftp.get('diagnosticsAppVersion') == VERSION and
            same_json(ftp.get('capabilityIdentity'), identity) and same_json(ftp.get('probes'), cap['probes']),
            'FTP report version/run/probe binding mismatch')
    file_entries = ftp.get('files')
    require(type(file_entries) is list and len(file_entries) == 4, 'Expected four retrieved hardware files')
    require([entry.get('name') for entry in file_entries] ==
            ['diagnostic.log', 'capabilities.json', 'boot-probe.log', 'mesa-probe.ppm'],
            'Hardware FTP file set is missing, duplicated, or unsafe')
    for entry in file_entries:
        fields(entry, ('name', 'bytes', 'sha256'), 'FTP file')
        integer(entry['bytes'], 'FTP file bytes', maximum=0xffffffffffffffff)
        path = directory / entry['name']
        require(path.stat().st_size == entry['bytes'] and digest(path) == entry['sha256'],
                'FTP file changed: ' + entry['name'])
    require(type(ftp.get('lastUsbExportCode')) is int and ftp['lastUsbExportCode'] == 0 and
            type(ftp.get('usbLastResults', {}).get('/usb0')) is int and ftp['usbLastResults']['/usb0'] == 0 and
            'USB export: 0' in log and 'stage=shell-exit-request' in log and
            'stage=dashboard' in log and 'retest pthread: 0' in log and 'retest clock: 0' in log,
            'Reviewed dashboard, retest, export, or exit log evidence missing')
    result = cap['probes'].get('jvmEmbeddedPreflight')
    outcomes = validate_embedded_result(result)
    for line, key in (('embedded bounded mapping', 'mappingCode'),
                      ('embedded Zero signals', 'signalCode'),
                      ('embedded static JNI symbols', 'builtinCode')):
        require(re.findall('^' + re.escape(line) + r': (-?[0-9]+)$', log, re.M) == [str(result[key])],
                'Hardware log/result code mismatch: ' + line)
    for stage in ('embedded numeric memory queries', 'embedded 32MiB mapping contract',
                  'embedded Zero signal preflight', 'embedded Zero jump pair preflight',
                  'embedded static libjava symbols'):
        require(log.count('stage=' + stage + '\n') == 1, 'Missing/repeated embedded stage: ' + stage)
    require('JNI_CreateJavaVM' not in log and 'jvmBootstrap' not in cap['probes'] and
            cap['probes'].get('java17', {}).get('status') == 'unavailable',
            'Preflight cycle must retain the VM gate')
    uploads = []
    for path in Path(upload_directory).glob('ftp-package-*.json'):
        upload = read_json(path)
        if upload.get('sha256') == package_sha:
            uploads.append((path, upload))
    require(uploads, 'Matching verified package upload missing')
    upload_path, upload = max(uploads, key=lambda item: item[0].name)
    require(type(upload.get('schema')) is int and upload['schema'] == 1 and upload.get('appVersion') == VERSION and
            upload.get('status') == 'uploaded_and_readback_verified' and
            Path(upload.get('local', '')).resolve() == package_path and
            upload.get('remote') == '/data/pkg/PS4-Java-Diagnostics-1.19.pkg' and
            upload.get('endpoint') == ftp.get('endpoint') and
            type(upload.get('bytes')) is int and upload['bytes'] == package_path.stat().st_size,
            'Package upload/readback binding mismatch')
    emu = read_json(emulator_report)
    emu_dir = emulator_report.parent
    require(type(emu.get('schema')) is int and emu['schema'] == 1 and emu.get('evidence') == 'emulator-only' and
            emu.get('consoleValidated') is False and emu.get('status') == 'passed' and
            emu.get('naturalExit') is True and type(emu.get('exitCode')) is int and emu['exitCode'] == 0 and
            emu.get('embeddedPreflight') is True and Path(emu.get('runDirectory', '')).resolve() == emu_dir and
            emu.get('productionTargetSha256') == digest(build_directory / 'package/eboot.bin') and
            emu.get('targetSha256') == digest(emu_dir / 'target/package/eboot.bin'),
            'Emulator smoke/production executable binding mismatch')
    emu_cap_path, emu_log_path = emu_dir / 'user/data/ps4java/capabilities.json', emu_dir / 'user/data/ps4java/diagnostic.log'
    emu_cap = read_json(emu_cap_path)
    emu_identity = match_capabilities(emu_log_path.read_text(encoding='utf-8'), emu_cap)
    require(emu_identity.get('status') == 'matched' and emu_identity.get('appVersion') == VERSION and
            emu_cap.get('evidence') == 'emulator-only' and emu_cap.get('nativePlay') is False,
            'Emulator saved report identity mismatch')
    validate_embedded_result(emu_cap['probes'].get('jvmEmbeddedPreflight'))
    for key in ('report_identity_matches_log', 'embedded_static_symbols_bound',
                'embedded_mapping_contract', 'embedded_numeric_stub_rejected',
                'embedded_signal_context_stub_rejected', 'embedded_owned_jump_pair',
                'embedded_java_not_claimed', 'shell_exit_requested', 'emulator_closed_successfully'):
        require(emu.get('checks', {}).get(key) is True, 'Emulator regression check missing: ' + key)
    bindings = {'schema': 1, 'appVersion': VERSION, 'titleId': TITLE, 'target': 'base PS4',
        'firmware': '11.00', 'runId': identity['runId'], 'sourceDirectory': str(directory),
        'packageSha256': package_sha, 'capabilitiesSha256': digest(cap_path),
        'diagnosticLogSha256': digest(log_path), 'ftpReportSha256': digest(ftp_path),
        'buildEvidence': str(build_path), 'buildEvidenceSha256': digest(build_path),
        'verifiedUpload': upload, 'verifiedUploadPath': str(upload_path.resolve()),
        'verifiedUploadSha256': digest(upload_path),
        'emulatorEvidence': {'evidence': 'emulator-only', 'report': str(emulator_report),
            'reportSha256': digest(emulator_report), 'runId': emu_identity['runId'],
            'capabilitiesSha256': digest(emu_cap_path), 'diagnosticLogSha256': digest(emu_log_path),
            'productionTargetSha256': emu['productionTargetSha256'], 'targetSha256': emu['targetSha256'],
            'status': emu['status'], 'consoleValidated': False},
        'jniInvocationExecuted': False, 'jniVmCreated': False, 'javaExecuted': False, 'nativePlay': False}
    receipt = {**bindings, 'files': file_entries,
        'source': 'Reviewed live Edge capture-card feed, native Chiaki acknowledgements and matching FTP logs',
        'reviewedControllerCycle': review,
        'diagnostics': {'launch': 'passed', 'dashboard': 'reached', 'probes': cap['probes'],
            'embeddedPreflight': outcomes, 'usbExport': 'passed',
            'exit': 'passed; reviewed home screen after acknowledged Circle and logged shell-exit-request'}}
    component = {**bindings, 'inputs': inputs, 'embeddedBuild': embedded, 'result': result,
        'outcomes': outcomes, 'consoleTested': True,
        'verifiedInputFiles': [{'path': str(path), 'sha256': sha} for path, sha in verified_inputs.items()],
        'reviewedCleanExit': True, 'homeObservation': review['homeObservation'],
        'scope': 'Actual 32-MiB BSD mapping, Zero signal/context/restoration, owned jump pair and static JNI address lookups; numeric memory availability is separate; no VM or Java execution'}
    return receipt, component


def write_receipts(output_directory, receipt, component):
    """Create both immutable 1.19 files exclusively; never overwrite history."""
    output_directory = Path(output_directory)
    paths = [output_directory / 'console-launch-1.19.json',
             output_directory / 'openjdk-embedded-preflight-console.json']
    output_directory.mkdir(parents=True, exist_ok=True)
    if any(path.exists() for path in paths):
        raise FileExistsError('Receipt already exists; historical evidence is immutable')
    created = []
    try:
        with ExitStack() as stack:
            streams = []
            for path in paths:
                streams.append(stack.enter_context(path.open('x', encoding='utf-8', newline='\n')))
                created.append(path)
            for stream, value in zip(streams, (receipt, component)):
                stream.write(json.dumps(value, indent=2, allow_nan=False) + '\n')
    except Exception:
        # Remove only empty/partial files exclusively created by this invocation.
        for path in created:
            path.unlink()
        raise
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--build-directory', type=Path, required=True)
    parser.add_argument('--emulator-report', type=Path, required=True)
    parser.add_argument('--reviewed-cycle', action='store_true', required=True)
    parser.add_argument('--reviewed-clean-exit', action='store_true', required=True,
                        help='Explicitly assert reviewed return to the PS4 home screen after acknowledged Circle')
    for name in ('dashboard-observation', 'export-acknowledgement-observation',
                 'export-observation', 'home-observation', 'home-observed-at'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--home-video-seconds', required=True, type=float)
    parser.add_argument('--release-acknowledgement', required=True, choices=('released',))
    parser.add_argument('--disconnect-acknowledgement', required=True, choices=('disconnected',))
    parser.add_argument('--helper-exit-code', required=True, type=int)
    args = parser.parse_args(argv)
    review = {'reviewedCycle': args.reviewed_cycle, 'exactPackageSelected':
        'PS4-Java-Diagnostics-1.19.pkg / PSJV00001 v1.19', 'dashboardVersion': VERSION,
        'launchVisuallyVerified': True, 'exportVisuallyVerified': True, 'retestPerformed': True,
        'dashboardObservation': args.dashboard_observation,
        'crossAcknowledgement': 'pressed_and_released',
        'crossAcknowledgementObservation': args.dashboard_observation,
        'squareAcknowledgement': 'pressed_and_released',
        'exportAcknowledgementObservation': args.export_acknowledgement_observation,
        'exportObservation': args.export_observation,
        'circleAcknowledgement': 'pressed_and_released',
        'exitHomeScreenVisuallyVerified': args.reviewed_clean_exit,
        'homeObservation': args.home_observation, 'homeObservedAt': args.home_observed_at,
        'homeVideoSeconds': args.home_video_seconds,
        'releaseAcknowledgement': args.release_acknowledgement,
        'disconnectAcknowledgement': args.disconnect_acknowledgement,
        'helperExitCode': args.helper_exit_code, 'imageFilesSaved': False}
    receipt, component = build_receipts(args.directory, args.build_directory, args.emulator_report,
                                        ROOT / 'artifacts', review)
    paths = write_receipts(ROOT / 'artifacts', receipt, component)
    print(json.dumps({'receipt': str(paths[0]), 'componentReceipt': str(paths[1]),
                      'runId': receipt['runId'], 'outcomes': component['outcomes'],
                      'jniVmCreated': False, 'javaExecuted': False, 'nativePlay': False}))


if __name__ == '__main__':
    main()
