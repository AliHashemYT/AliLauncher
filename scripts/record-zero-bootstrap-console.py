"""Record saved 1.20\u20131.25 JNI crashes and strict 1.26\u20131.29 PS4 Java success, without console control.

The 1.20 serializer exposes its pending ENOSYS sentinel; 1.21 uses nullable
create/destroy codes and explicit return flags. A saved gate-10 trace is an
os::init_2 result, not a successful VM or a JNI return code.
Historical source copies validate this package only, never current source.
"""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from ps4_console_evidence import match_capabilities
from nio_console_evidence import bind_native_metadata

ROOT = Path(__file__).resolve().parents[1]
VERSION, TITLE, ENOSYS = '1.20', 'PSJV00001', 78
VERSIONS = ('1.20', '1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29')
SUCCESS_VERSIONS = ('1.26', '1.27', '1.28', '1.29')
PACKAGE_NAME = 'IV0000-PSJV00001_00-PS4JAVAPROBE0000.pkg'
STAGES = ('configuration_and_priority', 'explicit_limits_and_properties',
          'actual_bsd_32mib_mapping', 'runtime_image_and_module_files',
          'seven_signal_queries_and_controlled_restoration', 'owned_jump_two_cases',
          'pinned_Posix_init_2', 'pinned_PosixSignals_init',
          'pinned_minimum_stack_sizes', 'JNI_OK')
BOOL_FIELDS = ('attempted', 'vmPresent', 'envPresent', 'jniVmCreated', 'javaExecuted',
               'gcCollectionProven')
CODE_FIELDS = ('code', 'imageCode', 'jarCode', 'classCode', 'builtinCode', 'locateCode',
               'moduleCode', 'configurationCode', 'createReturnCode', 'arithmeticCode',
               'callbackCode', 'threadCode', 'fileCode', 'destroyCode', 'mappingCode',
               'signalCode', 'jumpCode', 'posixSignalsCode', 'minimumStackCode',
               'imageMapCode', 'imageUnmapCode')
COUNT_FIELDS = ('callbackCalls', 'allocatedBytes', 'fileBytes', 'exceptionStage',
                'imageBytes', 'jarBytes', 'classBytes', 'runtimeStage', 'imageMappedBytes')
HASH_FIELDS = ('imageSha256', 'jarSha256', 'classSha256')
RETURN_FLAGS = ('createReturned', 'destroyAttempted', 'destroyReturned')
VM_COUNTS = ('vmPhase', 'vmPageBytes', 'pollingAllocationBytes', 'pollingReservedAddress')
VM_CODES = ('pollingBadProtectCode', 'pollingGoodProtectCode')
PHASES_121 = (100, *range(300, 308), *range(101, 107), *range(200, 216),
              *range(107, 121), *range(122, 129), *range(400, 407))
PHASES_122 = (*PHASES_121, 600, 604, 605, 601, 602, 606, 607, 608,
              610, 611, 612, 613, 614, 616, 620, *(626, 627) * 4,
              622, 617, 618, 624, 625, 619, 609, 603, *range(407, 416), 460)
PHASES_123 = (*PHASES_122, 700, *range(702, 717), *range(770, 775), 810, 811, 812,
              840, *range(790, 796), 841, 842, 843, *range(813, 839),
              775, 717, 718, *range(780, 784), 719, 720)
# These are the observed 1.24 branches, not the build's unordered marker inventory.
# Debug-only logging, fallback reservation, and failed-commit markers were absent.
CHUNK_PREFIX_124 = (980, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991)
CHUNK_SPLIT_124 = (992, 993, 994, 995, 996, 1020, 1021, 1022, 1023, 997)
CHUNK_RESULT_124 = (1004, 1005, 1006, 1007, 1008, 1009)
PHASES_124 = (*PHASES_123, 900, 902, 903, 904, 905, 906, 908, 909, 910, 911,
              914, 915, 920, 921, 922, 942, 974, 966, 967, 968, 969, 970, 971,
              975, 943, 923, 924, 925, 926, 976, 960, 961, 962, 963, 964, 965,
              977, 927, 928, 929, 930, *CHUNK_PREFIX_124, *CHUNK_SPLIT_124,
              *CHUNK_RESULT_124, 931, 936, 721, 722, 723, 724, 726, 728, 729,
              *range(730, 744), 746, 747, 748, 461, *range(416, 431),
              *CHUNK_PREFIX_124, 998, 1000, *CHUNK_RESULT_124,
              *CHUNK_PREFIX_124, *CHUNK_SPLIT_124, 998, 1000, *CHUNK_RESULT_124,
              *range(431, 450), 462, 464, 450, 451, 452, 453,
              129, 130, 131, 132, 133, 134, 136, 137, 138)
FATAL_124_SHA256 = '01f09757c64ca14261039958b78b3840f61aa315e9721227bf1d28f7d56f1f21'
PHASES_125 = (*PHASES_124, 139, 140)
FATAL_125_SHA256 = 'a0ea03b0c72420d61a862cb440714fab3a7fedf1136fd44090aa4f31a552817e'
PHASES_126_SHA256 = '6e3d7abddc45bcfaede2ed1c0b8fc0f9674680befc29fc0fdb4c60e7091f2b74'
ZERO_STAGES_126_SHA256 = 'e882fab1d335d4d1eeb79a73ab35478dea8343158473263b0450c0c8c1f80da1'
PHASES_127_SHA256 = '058379dea9af71f545fbe832e2c69180896686426a5f7a875686c202142126ba'
ZERO_STAGES_127_SHA256 = '2cf9197eab92ff2fd0bf2859152a0ed8932427c16ab2897c5dce20edbebca699'
SUCCESS_TRACES = {'1.26': (1006, PHASES_126_SHA256, ZERO_STAGES_126_SHA256),
                  '1.27': (1206, PHASES_127_SHA256, ZERO_STAGES_127_SHA256),
                  '1.28': (1206, PHASES_127_SHA256, '3217845eb67ea04169d7bc9fcbc18ab646adcde2b0f6884c76fc9ef2e0f967fb'),
                  '1.29': (1206, PHASES_127_SHA256, '3217845eb67ea04169d7bc9fcbc18ab646adcde2b0f6884c76fc9ef2e0f967fb')}
METASPACE_VERSIONS = ('1.24', '1.25', '1.26', '1.27', '1.28', '1.29')
SEMAPHORE_VERSIONS = ('1.25', '1.26', '1.27', '1.28', '1.29')
CANONICALIZER_VERSIONS = ('1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29')
GC_STRESS_VERSIONS = ('1.27', '1.28', '1.29')
ZIP_VERSIONS = ('1.28', '1.29')
ZIP_BOOLS = ('zipAttempted', 'zipReturned', 'zipCompressionProven', 'javaJarClasspathVerified', 'javaNioMetadataVerified')
ZIP_CODES = ('zipCode',)
ZIP_COUNTS = ('zipResult',)
ZIP_PROOF_POLICY = {'payloadBytes': 4096, 'maximumStepsPerStream': 16, 'repetitionsPerStream': 2,
    'checks': ['CRC32 array and byte/reset', 'Adler32 array and byte/reset', 'zlib wrapper roundtrip',
        'raw DEFLATE roundtrip', 'preset dictionary roundtrip', 'native reset and end', 'malformed bytes rejected'],
    'jarClasspathLoaded': False, 'javaNioMetadataVerified': False}
ZIP_JNI_SYMBOLS = sorted('Java_java_util_zip_' + cls + '_' + method for cls, methods in {
    'Adler32': ('update', 'updateBytes', 'updateByteBuffer'),
    'CRC32': ('update', 'updateBytes0', 'updateByteBuffer0'),
    'Deflater': ('init', 'setDictionary', 'setDictionaryBuffer', 'deflateBytesBytes', 'deflateBytesBuffer',
        'deflateBufferBytes', 'deflateBufferBuffer', 'getAdler', 'reset', 'end'),
    'Inflater': ('initIDs', 'init', 'setDictionary', 'setDictionaryBuffer', 'inflateBytesBytes',
        'inflateBytesBuffer', 'inflateBufferBytes', 'inflateBufferBuffer', 'getAdler', 'reset', 'end')}.items() for method in methods)
ZIP_TABLE_SYMBOLS = sorted([*ZIP_JNI_SYMBOLS, 'JNI_OnLoad_zip'])
GC_STRESS_BOOLS = ('gcAttempted', 'gcReturned', 'gcReferenceDequeued', 'gcReferentCleared',
                   'gcStrongSentinelPreserved', 'stressAttempted', 'stressReturned', 'stressSynchronizationProven')
GC_STRESS_CODES = ('gcCode', 'stressCode')
GC_STRESS_COUNTS = ('gcResult', 'stressResult', 'stressCallbackCalls', 'stressCallbackThreadMask', 'stressCallbackErrors')
GC_PROOF_POLICY = {'targetAllocatedOnlyInHelper': True, 'manualReferenceClearOrEnqueue': False,
    'requiredObservations': ['same WeakReference dequeued', 'referent get is null',
        'strong sentinel identity and contents unchanged'], 'maximumAttempts': 12,
    'pressureBytesPerAttempt': 1048576, 'deadlineMillis': 6000}
STRESS_POLICY = {'workers': 4, 'roundsPerWorker': 64, 'daemonWorkers': True, 'monitorWaitNotify': True,
                 'deadlineMillis': 8000, 'cleanupDeadlineMillis': 1000}
SEMAPHORE_CASES_125 = ('create', 'empty trywait', 'post and wait', 'bounded timeout',
    'available expired deadline', 'destroy', 'initial count', 'final destroy')
SEMAPHORE_STAGES_125 = ('native semaphore preflight begin',
    *('native semaphore case ' + str(i) + ' ' + name + ' passed'
      for i, name in enumerate(SEMAPHORE_CASES_125, 1)), 'native semaphore preflight passed')
CANONICALIZER_CODES = ('canonicalizerResolveCode', 'canonicalizerNativeErrno',
                       'canonicalizerModuleId', 'canonicalizerAdapterCode')
CANONICALIZER_COUNTS = ('canonicalizerNativeCalls', 'canonicalizerBackendAddress')
CANONICALIZER_BOOLS = ('canonicalizerNativeErrnoAvailable', 'canonicalizerNativeReturned',
                       'canonicalizerNativeSucceeded')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, label, minimum=0, maximum=0xffffffffffffffff):
    require(type(value) is int and minimum <= value <= maximum, 'Invalid integer: ' + label)


def fields(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), 'Malformed fields: ' + label)


def sha(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'Malformed SHA-256')
    return value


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
    return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_object,
                      parse_constant=lambda value: require(False, 'Invalid JSON constant: ' + value))


def same_json(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def validate_zero_result(result, version=VERSION):
    require(version in VERSIONS, 'Unsupported console evidence version')
    explicit = version != '1.20'
    canonicalizer = version in CANONICALIZER_VERSIONS
    fields(result, (*BOOL_FIELDS, *CODE_FIELDS, *COUNT_FIELDS, *HASH_FIELDS,
                    'arithmeticResult', 'callbackResult', 'probeLoading',
                    *(RETURN_FLAGS + VM_COUNTS + VM_CODES if explicit else ()),
                    *(GC_STRESS_BOOLS + GC_STRESS_CODES + GC_STRESS_COUNTS if version in GC_STRESS_VERSIONS else ()),
                    *(ZIP_BOOLS + ZIP_CODES + ZIP_COUNTS if version in ZIP_VERSIONS else ()),
                    *(CANONICALIZER_CODES + CANONICALIZER_COUNTS + CANONICALIZER_BOOLS if canonicalizer else ())), 'jvmZeroBootstrap')
    for key in (*BOOL_FIELDS, *(RETURN_FLAGS if explicit else ()), *(CANONICALIZER_BOOLS if canonicalizer else ()),
                *(GC_STRESS_BOOLS if version in GC_STRESS_VERSIONS else ()), *(ZIP_BOOLS if version in ZIP_VERSIONS else ())):
        require(type(result[key]) is bool, 'Invalid native boolean: ' + key)
    for key in (*CODE_FIELDS, *(VM_CODES if explicit else ()), *(CANONICALIZER_CODES if canonicalizer else ()),
                *(GC_STRESS_CODES if version in GC_STRESS_VERSIONS else ()), *(ZIP_CODES if version in ZIP_VERSIONS else ())):
        if explicit and key in ('createReturnCode', 'destroyCode'):
            returned = result['createReturned' if key == 'createReturnCode' else 'destroyReturned']
            if not returned:
                require(result[key] is None, 'Unreturned JNI code must be null: ' + key)
                continue
        integer(result[key], key, -0x80000000, 0x7fffffff)
    for key in (*COUNT_FIELDS, *(VM_COUNTS if explicit else ()), *(CANONICALIZER_COUNTS if canonicalizer else ()),
                *(GC_STRESS_COUNTS if version in GC_STRESS_VERSIONS else ()), *(ZIP_COUNTS if version in ZIP_VERSIONS else ())):
        integer(result[key], key)
    if explicit:
        require(not result['createReturned'] or result['attempted'], 'JNI return without invocation')
        require(not result['destroyAttempted'] or result['createReturned'], 'Destroy attempt before JNI creation returned')
        require(not result['destroyReturned'] or result['destroyAttempted'], 'Destroy return without attempt')
    integer(result['arithmeticResult'], 'arithmeticResult', -0x80000000, 0x7fffffff)
    integer(result['callbackResult'], 'callbackResult', -0x8000000000000000, 0x7fffffffffffffff)
    for key in HASH_FIELDS:
        sha(result[key])
    require(result['probeLoading'] == 'JNI_DefineClass', 'Unexpected probe loading method')
    require(result['runtimeStage'] <= 10, 'Unknown runtime startup gate')
    require(result['exceptionStage'] <= (19 if version in ZIP_VERSIONS else 17 if version in GC_STRESS_VERSIONS else 11), 'Unknown Java exception stage')
    if version in GC_STRESS_VERSIONS:
        require(not result['gcReturned'] or result['gcAttempted'], 'GC return without invocation')
        require(not result['stressReturned'] or result['stressAttempted'], 'Stress return without invocation')
    if version in ZIP_VERSIONS:
        require(not result['zipReturned'] or result['zipAttempted'], 'ZIP return without invocation')


def validate_crash_result(result, log, version=VERSION):
    """Accept only the observed pending call; never reinterpret its sentinel as a return."""
    require(version not in SUCCESS_VERSIONS, version + ' requires the strict success outcome branch')
    validate_zero_result(result, version)
    stages = re.findall(r'^stage=Zero (.+)$', log, re.M)
    expected = ['source-built image SHA256', 'probe bytecode SHA256', 'direct probe class SHA256',
                *(SEMAPHORE_STAGES_125 if version == '1.25' else ()),
                'JNI_CreateJavaVM begin', *('runtime gate ' + str(i) for i in range(1, 11))]
    phases = {'1.21': PHASES_121, '1.22': PHASES_122, '1.23': PHASES_123,
              '1.24': PHASES_124, '1.25': PHASES_125}.get(version, PHASES_121)
    if version != '1.20':
        expected += ['VM phase ' + str(phase) for phase in phases]
    last_phase = {'1.21': 406, '1.22': 460, '1.23': 720, '1.24': 138, '1.25': 140}.get(version, 406)
    final_stage = 'stage=Zero VM phase ' + str(last_phase) if version != '1.20' else 'stage=Zero runtime gate 10'
    require(stages == expected and log.rstrip().endswith(final_stage),
            'Expected one pending JNI call ending at durable gate 10, without a return breadcrumb')
    require('Zero JNI_CreateJavaVM returned' not in log and 'stage=dashboard' not in log and
            'stage=shell-exit-request' not in log and 'USB export:' not in log,
            'Crash cycle cannot claim a JNI return, dashboard, completed export, or clean exit')
    require(result['attempted'] is True and result['runtimeStage'] == 10,
            'The gate-10 JNI invocation was not attempted')
    pending_codes = ('code', 'arithmeticCode', 'callbackCode', 'threadCode', 'fileCode')
    for key in (*pending_codes, *(('createReturnCode', 'destroyCode') if version == '1.20' else ())):
        require(result[key] == ENOSYS, 'Pending native field changed: ' + key)
    if version != '1.20':
        require(all(result[key] is False for key in RETURN_FLAGS) and
                result['createReturnCode'] is None and result['destroyCode'] is None,
                'Crash cannot claim a JNI create/destroy return or destroy attempt')
        # The stage writer appends the breadcrumb before serializing capabilities.
        # A concurrent fatal on VMThread left phase138 in both logs but phase137
        # in both capabilities files; the exact-run retrieval confirms that lag.
        snapshot_phase = 137 if version == '1.24' else last_phase
        require(result['vmPhase'] == snapshot_phase and result['vmPageBytes'] == 16384 and
                result['pollingAllocationBytes'] == 32768 and result['pollingReservedAddress'] > 0 and
                result['pollingReservedAddress'] % result['vmPageBytes'] == 0 and
                all(result[key] == 0 for key in VM_CODES), 'Phase/polling observations contradict the durable trace')
    if version in CANONICALIZER_VERSIONS:
        require(result['canonicalizerResolveCode'] == result['canonicalizerAdapterCode'] == 2 and
                result['canonicalizerModuleId'] == -1 and result['canonicalizerNativeErrno'] == ENOSYS and
                all(result[key] == 0 for key in CANONICALIZER_COUNTS) and
                all(result[key] is False for key in CANONICALIZER_BOOLS),
                'Native canonicalizer lookup failure cannot claim a native call, errno or path success')
    for key in ('imageCode', 'jarCode', 'classCode', 'builtinCode', 'locateCode', 'moduleCode',
                'configurationCode', 'mappingCode', 'signalCode', 'jumpCode',
                'posixSignalsCode', 'minimumStackCode', 'imageMapCode', 'imageUnmapCode'):
        require(result[key] == 0, 'Gate-10 native prerequisite contradicts the trace: ' + key)
    for key in BOOL_FIELDS:
        if key != 'attempted':
            require(result[key] is False, 'Crash cycle cannot claim a VM, Java or collection: ' + key)
    for key in ('arithmeticResult', 'callbackCalls', 'callbackResult', 'allocatedBytes',
                'fileBytes', 'exceptionStage'):
        require(result[key] == 0, 'Unreturned JNI invocation cannot claim Java results: ' + key)
    require(result['imageMappedBytes'] == result['imageBytes'] > 0 and
            result['jarBytes'] > 0 and result['classBytes'] > 0, 'Verified input/mapping bytes missing')
    outcomes = {'status': 'crashed_during_jni_create', 'lastDurableRuntimeGate': 10,
            'runtimeInit2GatesPassed': True, 'jniCreateAttempted': True,
            'jniCreateReturned': False, 'jniCreateReturnCode': None,
            'rawCreateCode': ENOSYS, 'rawCreateCodeMeaning': 'Pending ENOSYS sentinel; not a JNI return',
            'vmCreationConfirmed': False, 'javaExecuted': False, 'nativePlay': False,
            'javaArithmetic': 'not_reached', 'jniCallback': 'not_reached',
            'javaThreadAllocation': 'not_reached', 'javaFileIo': 'not_reached',
            'destroyJavaVm': 'not_reached'}
    if version != '1.20':
        outcomes.update(rawCreateCode=None, rawCreateCodeMeaning='Explicitly null; JNI_CreateJavaVM has not returned',
            rawProbeCode=result['code'], rawProbeCodeMeaning='Pending overall ENOSYS sentinel; not a JNI return',
            destroyAttempted=False, destroyReturned=False, destroyReturnCode=None,
            lastDurableVmPhase=406, lastDurableVmPhaseName='classLoader_init1_begin',
            lastDurableVmPhaseMeaning='Begin breadcrumb; no return breadcrumb or faulting PC established',
            classLoaderInit1Returned=False, vmInitGlobalsCompleted=True,
            polling={'pageBytes': result['vmPageBytes'], 'allocationBytes': result['pollingAllocationBytes'],
                'reservedAddress': result['pollingReservedAddress'], 'badProtectCode': result['pollingBadProtectCode'],
                'goodProtectCode': result['pollingGoodProtectCode']})
    if version in CANONICALIZER_VERSIONS:
        outcomes.update(lastDurableVmPhase=460, lastDurableVmPhaseName='universe_init_begin',
            classLoaderInit1Returned=True, universeInitReturned=False,
            nativePathResolutionConfirmed=False,
            canonicalizer={'resolveCode': result['canonicalizerResolveCode'],
                'adapterCode': result['canonicalizerAdapterCode'], 'moduleId': result['canonicalizerModuleId'],
                'nativeCalls': 0, 'nativeReturned': False, 'nativeSucceeded': False,
                'nativeErrno': ENOSYS, 'nativeErrnoAvailable': False, 'backendAddress': 0})
    if version in ('1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29'):
        outcomes.update(lastDurableVmPhase=720, lastDurableVmPhaseName='universe_metaspace_initialize_begin',
            universeHeapInitializeReturned=True, universeHeapInitializeCode=0,
            genCollectedHeapInitializeReturned=True, genCollectedHeapInitializeCode=0,
            tlabInitializeReturned=True, metaspaceGlobalInitializeReturned=False,
            javaGcExecutionConfirmed=False)
    if version == '1.24':
        outcomes.update(lastDurableVmPhase=138, lastDurableVmPhaseName='vm_info_property_begin',
            lastDurableVmPhaseMeaning='Main startup thread begin breadcrumb; fatal report identifies a concurrent VMThread semaphore guarantee',
            capabilitiesVmPhase=137, capabilitiesVmPhaseName='vm_thread_start_return',
            snapshotLag={'lastLogPhase': 138, 'lastCapabilitiesPhase': 137,
                'meaning': 'Log append precedes capabilities notification; concurrent fatal left the next snapshot unwritten'},
            universeInitReturned=True, metaspaceGlobalInitializeReturned=True,
            initGlobalsReturned=True, vmThreadConstructReturned=True,
            vmThreadStartReturned=True, vmInfoPropertyReturned=False,
            faultingPcEstablished=False)
    if version == '1.25':
        outcomes.update(lastDurableVmPhase=140, lastDurableVmPhaseName='java_lang_classes_begin',
            lastDurableVmPhaseMeaning='Main startup thread began Java class initialization; fatal report identifies missing JNU_NewStringPlatform',
            capabilitiesVmPhase=140, capabilitiesVmPhaseName='java_lang_classes_begin',
            snapshotLag={'lastLogPhase': 140, 'lastCapabilitiesPhase': 140,
                         'meaning': 'Log and capabilities snapshots agree'},
            universeInitReturned=True, metaspaceGlobalInitializeReturned=True,
            initGlobalsReturned=True, vmThreadConstructReturned=True,
            vmThreadStartReturned=True, vmInfoPropertyReturned=True,
            javaLangClassesInitializeReturned=False, nativeSemaphorePreflightPassed=True,
            nativeSemaphoreCasesPassed=8, bootstrapInternalJavaFramesObserved=True,
            userJavaProbeExecuted=False, fullJavaCompatibilityEstablished=False,
            faultingPcEstablished=False)
    return outcomes


def sequence_digest(values):
    return hashlib.sha256(('\n'.join(str(value) for value in values) + '\n').encode()).hexdigest()


def validate_success_result(result, log, version='1.26'):
    """Require every observed JNI/Java/destroy result and the exact successful trace."""
    require(version in SUCCESS_VERSIONS, 'Unsupported success evidence version')
    validate_zero_result(result, version)
    for key in (*BOOL_FIELDS, *RETURN_FLAGS):
        require(result[key] is (version in GC_STRESS_VERSIONS or key != 'gcCollectionProven'), 'Success native boolean mismatch: ' + key)
    for key in (*CODE_FIELDS, *VM_CODES):
        require(result[key] == 0, 'Success native/JNI result code mismatch: ' + key)
    expected = {'arithmeticResult': 229509137, 'callbackCalls': 1, 'callbackResult': 81985529216487020,
        'allocatedBytes': 524288, 'fileBytes': 8, 'exceptionStage': 0, 'runtimeStage': 10,
        'vmPhase': 1009, 'vmPageBytes': 16384, 'pollingAllocationBytes': 32768}
    require(all(result[key] == value for key, value in expected.items()), 'Success Java/VM observed value mismatch')
    if version in GC_STRESS_VERSIONS:
        require(all(result[key] is True for key in GC_STRESS_BOOLS) and
                result['gcCode'] == result['stressCode'] == 0 and
                {key: result[key] for key in GC_STRESS_COUNTS} == {'gcResult': 7,
                    'stressResult': 1108823318528, 'stressCallbackCalls': 256,
                    'stressCallbackThreadMask': 15, 'stressCallbackErrors': 0},
                'Success bounded GC/stress observations or exact callback coverage mismatch')
    if version in ZIP_VERSIONS:
        require(all(result[key] is True for key in ('zipAttempted', 'zipReturned', 'zipCompressionProven')) and
                result['zipCode'] == 0 and result['zipResult'] == 127 and
                result['javaJarClasspathVerified'] is False and result['javaNioMetadataVerified'] is False,
                'Success array ZIP result or narrow proof scope mismatch')
    require(result['pollingReservedAddress'] > 0 and result['pollingReservedAddress'] % 16384 == 0 and
            result['imageMappedBytes'] == result['imageBytes'] > 0 and result['jarBytes'] > 0 and result['classBytes'] > 0,
            'Success polling/mapping or input byte observations missing')
    require(result['canonicalizerResolveCode'] == result['canonicalizerAdapterCode'] == 2 and
            result['canonicalizerModuleId'] == -1 and result['canonicalizerNativeErrno'] == ENOSYS and
            all(result[key] == 0 for key in CANONICALIZER_COUNTS) and
            all(result[key] is False for key in CANONICALIZER_BOOLS),
            'Success cannot claim native realpath or available native errno')
    stages = re.findall(r'^stage=Zero (.+)$', log, re.M)
    phases = re.findall(r'^stage=Zero VM phase ([0-9]+)$', log, re.M)
    phase_count, phase_sha, stage_sha = SUCCESS_TRACES[version]
    require(len(phases) == phase_count and sequence_digest(phases) == phase_sha and
            sequence_digest(stages) == stage_sha,
            'Success startup/Java stage sequence changed, skipped, duplicated or fabricated')
    for marker in ('stage=Zero JNI_CreateJavaVM returned', 'stage=Zero DestroyJavaVM returned',
                   'Zero JNI_CreateJavaVM returned: 0', 'Zero Java arithmetic code: 0',
                   'Zero JNI callback code: 0', 'Zero DestroyJavaVM code: 0', 'stage=dashboard',
                   'USB export: 0', 'stage=shell-exit-request'):
        require(log.splitlines().count(marker) == 1, 'Success completion breadcrumb missing/duplicated: ' + marker)
    require(log.index('stage=Zero JNI_CreateJavaVM returned') < log.index('stage=Zero Java arithmetic') <
            log.index('stage=Zero JNI callback registration') < log.index('stage=Zero Java thread and allocation') <
            log.index('stage=Zero Java file roundtrip') < log.index('stage=Zero DestroyJavaVM returned') <
            log.index('stage=dashboard') < log.index('USB export: 0') < log.index('stage=shell-exit-request') and
            log.rstrip().endswith('stage=shell-exit-request'), 'Success Java/dashboard/export/exit ordering mismatch')
    if version in GC_STRESS_VERSIONS:
        require(log.splitlines().count('Zero Java GC proof code: 0') == 1 and
                log.splitlines().count('Zero Java synchronization stress code: 0') == 1 and
                log.index('stage=Zero Java file roundtrip') < log.index('stage=Zero Java GC collection proof') <
                log.index('stage=Zero JNI stress callback registration') <
                log.index('stage=Zero Java synchronization and JNI stress') < log.index('stage=Zero DestroyJavaVM begin'),
                'Success GC/stress completion code or stage ordering mismatch')
    if version in ZIP_VERSIONS:
        require(log.splitlines().count('Zero Java ZIP compression code: 0') == 1 and
                log.index('stage=Zero Java synchronization and JNI stress') <
                log.index('stage=Zero Java libzip compression checks') < log.index('stage=Zero DestroyJavaVM begin'),
                'Success ZIP completion or stage ordering mismatch')
    outcomes = {'status': 'passed_jni_java_and_clean_exit', 'lastDurableRuntimeGate': 10,
        'runtimeInit2GatesPassed': True, 'jniCreateAttempted': True, 'jniCreateReturned': True,
        'jniCreateReturnCode': 0, 'vmCreationConfirmed': True, 'envPresentConfirmed': True,
        'javaExecuted': True, 'userJavaProbeExecuted': True, 'nativePlay': False,
        'javaArithmetic': 'passed', 'arithmeticResult': 229509137, 'jniCallback': 'passed',
        'callbackCalls': 1, 'callbackResult': 81985529216487020, 'javaThreadAllocation': 'passed',
        'allocatedBytes': 524288, 'javaFileIo': 'passed', 'fileBytes': 8, 'destroyJavaVm': 'passed',
        'destroyAttempted': True, 'destroyReturned': True, 'destroyReturnCode': 0,
        'lastDurableVmPhase': 1009, 'lastDurableVmPhaseName': 'metaspace_get_chunk_result_return',
        'lastStartupVmPhase': 168, 'lastStartupVmPhaseName': 'create_vm_jni_ok_begin',
        'capabilitiesVmPhase': 1009, 'capabilitiesVmPhaseName': 'metaspace_get_chunk_result_return',
        'nativeSemaphorePreflightPassed': True, 'nativeSemaphoreCasesPassed': 8,
        'classLoaderInit1Returned': True, 'metaspaceGlobalInitializeReturned': True,
        'universeInitReturned': True, 'initGlobalsReturned': True, 'vmThreadStartReturned': True,
        'vmInfoPropertyReturned': True, 'javaLangClassesInitializeReturned': True,
        'dashboardReached': True, 'usbExportReturned': True, 'usbExportCode': 0,
        'shellExitRequested': True, 'userConfirmedCleanExit': True,
        'gcCollectionProven': False, 'javaGcExecutionConfirmed': False,
        'nativePathResolutionConfirmed': False, 'fullJavaCompatibilityEstablished': False,
        'minecraftCompatible': False,
        'canonicalizer': {'resolveCode': 2, 'adapterCode': 2, 'moduleId': -1, 'nativeCalls': 0,
            'nativeReturned': False, 'nativeSucceeded': False, 'nativeErrno': ENOSYS,
            'nativeErrnoAvailable': False, 'backendAddress': 0}}
    if version in GC_STRESS_VERSIONS:
        outcomes.update(javaGcProof='passed', gcAttempted=True, gcReturned=True, gcReturnCode=0, gcResult=7,
            gcReferenceDequeued=True, gcReferentCleared=True, gcStrongSentinelPreserved=True,
            gcCollectionProven=True, javaGcExecutionConfirmed=True, javaSynchronizationStress='passed',
            stressAttempted=True, stressReturned=True, stressReturnCode=0, stressResult=1108823318528,
            stressCallbackCalls=256, stressCallbackThreadMask=15, stressCallbackErrors=0, stressSynchronizationProven=True)
    if version in ZIP_VERSIONS:
        outcomes.update(javaZipCompression='passed_array_checks', zipAttempted=True, zipReturned=True,
            zipReturnCode=0, zipResult=127, zipCompressionProven=True, zipArrayChecksPassed=7,
            zipDirectBufferExecutionConfirmed=False, javaJarClasspathVerified=False, javaNioMetadataVerified=False,
            lwjglJavaCompatibilityEstablished=False)
    return outcomes


def validate_canaries(probes):
    """Reject a changed/corrupt canary in the saved foundation results."""
    count = 0
    def walk(value):
        nonlocal count
        if type(value) is dict:
            for key, child in value.items():
                if key.endswith('CanariesIntact') or key == 'canariesIntact':
                    require(child is True, 'Hardware foundation canary mismatch: ' + key)
                    count += 1
                elif type(child) in (dict, list):
                    walk(child)
        elif type(value) is list:
            for child in value:
                walk(child)
    walk(probes)
    require(count >= 7, 'Missing hardware foundation canaries')


class HistoricalInputs:
    """Resolve build-bound paths to their verified historical copies when present."""
    def __init__(self, index_path, expected_sha, build_path, package_sha, version=VERSION):
        self.index_path = Path(index_path).resolve()
        require(digest(self.index_path) == sha(expected_sha), 'Preservation index changed')
        index = read_json(self.index_path)
        require(type(index.get('schema')) is int and index['schema'] == 1 and
                index.get('appVersion') == version and index.get('packageSha256') == package_sha and
                Path(index.get('buildEvidence', '')).resolve() == Path(build_path).resolve() and
                index.get('buildEvidenceSha256') == digest(build_path), 'Historical preservation identity mismatch')
        require(type(index.get('files')) is list and index['files'], 'Missing preserved inputs')
        self.rows, self.verified = {}, {}
        for row in index['files']:
            fields(row, ('originalPath', 'expectedSha256', 'preservedPath', 'preservedSha256',
                         'bytes', 'binding'), 'historical input')
            require(type(row['originalPath']) is str and row['originalPath'], 'Missing original input path')
            original, preserved = Path(row['originalPath']).resolve(), Path(row['preservedPath']).resolve()
            require(original not in self.rows and preserved.is_relative_to(self.index_path.parent) and
                    preserved != self.index_path, 'Duplicate or unsafe historical path')
            integer(row['bytes'], 'preserved bytes')
            require(row['binding'] in ('frozen_build_evidence', 'capture_only_not_in_build_receipt') and
                    sha(row['expectedSha256']) == sha(row['preservedSha256']) and
                    preserved.stat().st_size == row['bytes'] and digest(preserved) == row['preservedSha256'],
                    'Historical copied bytes/hash mismatch: ' + str(original))
            self.rows[original] = row

    def verify(self, path, expected):
        expected, original = sha(expected), Path(path).resolve()
        row = self.rows.get(original)
        if row:
            require(row['binding'] == 'frozen_build_evidence' and row['expectedSha256'] == expected,
                    'Historical source cannot supply a different build hash')
            actual = Path(row['preservedPath']).resolve()
        else:
            actual = original
        if actual not in self.verified:
            self.verified[actual] = digest(actual)
        require(self.verified[actual] == expected, 'Frozen input changed: ' + str(original))
        return actual

    def tree(self, value):
        if type(value) is list:
            for child in value:
                self.tree(child)
        elif type(value) is dict:
            for key, expected in value.items():
                if key.endswith('Sha256'):
                    path_key = key[:-6]
                elif key == 'sha256':
                    choices = [key for key in ('path', 'archive') if type(value.get(key)) is str]
                    require(len(choices) == 1, 'Unbound input hash')
                    path_key = choices[0]
                else:
                    continue
                require(type(value.get(path_key)) is str and value[path_key], 'Missing hash-bound input path: ' + key)
                self.verify(value[path_key], expected)
            for key in ('source', 'header', 'object'):
                if type(value.get(key)) is str:
                    require(key + 'Sha256' in value, 'Input lacks hash: ' + key)
            # `original` is a provenance label; generated source/object have their own hashes.
            for key, child in value.items():
                if key in ('vmStartupTracePhases', 'vmStartupOverrides'):
                    continue  # Relative provenance descriptors are bound separately below.
                if type(child) in (dict, list):
                    self.tree(child)


def verify_reference(reference, label):
    fields(reference, ('path', 'sha256'), label)
    require(type(reference['path']) is str and reference['path'], 'Missing receipt path: ' + label)
    path = Path(reference['path']).resolve()
    require(digest(path) == sha(reference['sha256']), 'Hash mismatch: ' + label)
    return path


def validate_identity(cap, log, evidence, version=VERSION):
    identity = match_capabilities(log, cap)
    require(identity.get('status') == 'matched' and identity.get('appVersion') == version and
            re.findall(r'^stage=main-entry diagnostic ([^\r\n]+)$', log, re.M) == [version] and
            re.findall(r'^stage=run-id=([^\r\n]+)$', log, re.M) == [identity['runId']],
            'Ambiguous or mismatched ' + version + ' run identity')
    require(type(cap.get('schema')) is int and cap['schema'] == 2 and cap.get('target') == 'ps4' and
            cap.get('firmwareTarget') == '11.00' and cap.get('evidence') == evidence and
            cap.get('nativePlay') is False and cap.get('probes', {}).get('java17', {}).get('status') == 'unavailable',
            'Evidence target/type or Java gate mismatch')
    return identity


def bind_vm_startup(zero, history, version='1.21', log=None):
    """Bind phase names to the exact pinned/generated source and compiled objects."""
    require(zero.get('vmStartupTraceHook') == 'ps4jvm_zero_vm_trace', 'Missing VM startup trace hook')
    overrides, phases = zero.get('vmStartupOverrides'), zero.get('vmStartupTracePhases')
    pinned_sources = ('src/hotspot/share/runtime/thread.cpp', 'src/hotspot/share/runtime/init.cpp',
                      'src/hotspot/share/runtime/safepointMechanism.cpp')
    if version in ('1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29'):
        pinned_sources += ('src/hotspot/share/memory/universe.cpp',
                           'src/hotspot/share/gc/shared/genCollectedHeap.cpp')
    if version in METASPACE_VERSIONS:
        pinned_sources += ('src/hotspot/share/memory/metaspace.cpp',
                           'src/hotspot/share/memory/metaspace/metaspaceContext.cpp',
                           'src/hotspot/share/memory/metaspace/chunkManager.cpp')
    require(type(overrides) is list and len(overrides) == len(pinned_sources) and type(phases) is list and phases,
            'Missing VM phase source/compiled-object descriptors')
    bound = {}
    for override in overrides:
        fields(override, ('source', 'generated', 'object', 'originalSha256'), 'VM trace override')
        relative = override['source']
        require(relative in pinned_sources and relative not in bound,
                'Invalid/duplicate VM trace upstream source')
        units = [unit for unit in zero['objects'] if Path(unit['source']).resolve() ==
                 Path(override['generated']).resolve() and Path(unit['object']).resolve() == Path(override['object']).resolve()]
        require(len(units) == 1, 'VM trace generated source/object mismatch')
        unit = units[0]
        original = ROOT / '.deps/openjdk17-bsd' / relative
        history.verify(original, override['originalSha256'])
        source = history.verify(unit['source'], unit['sourceSha256'])
        history.verify(unit['object'], unit['objectSha256'])
        bound[relative] = {**override, 'generatedSha256': unit['sourceSha256'],
                           'objectSha256': unit['objectSha256'], 'text': source.read_text(encoding='utf-8')}
    if version in CANONICALIZER_VERSIONS:
        loader, backend = zero.get('classLoaderBootstrap'), zero.get('canonicalizerBackend')
        require(type(loader) is dict and loader.get('binding') ==
                'CanonicalizeEntry = &JDK_Canonicalize; (actual pinned libjava C export)' and
                loader.get('jniRegistryExpanded') is False and loader.get('vmExitGuardRelaxed') is False,
                'Typed ClassLoader binding or unchanged JNI/exit scope missing')
        require(type(backend) is dict and backend.get('nativeModuleIdentity') == 'libSceLibcInternal' and
                backend.get('nativeExports') == ['realpath'] and backend.get('nativeErrnoAvailable') is False and
                backend.get('nativeErrnoAccessorCalled') is False,
                'Native path dependency or unavailable errno binding changed')
        for relative, descriptor in (('src/hotspot/share/classfile/classLoader.cpp', loader),
                                     ('zero-native-realpath.cpp', backend)):
            units = [unit for unit in zero['objects'] if Path(unit['source']).resolve() ==
                     Path(descriptor.get('source', '')).resolve() and Path(unit['object']).resolve() ==
                     Path(descriptor.get('object', '')).resolve()]
            require(len(units) == 1, 'ClassLoader/backend trace source/object mismatch')
            unit = units[0]
            require(unit['sourceSha256'] == descriptor.get('sourceSha256') and
                    unit['objectSha256'] == descriptor.get('objectSha256'), 'ClassLoader/backend trace hash mismatch')
            source = history.verify(unit['source'], unit['sourceSha256'])
            history.verify(unit['object'], unit['objectSha256'])
            bound[relative] = {'source': relative, 'generated': unit['source'], 'object': unit['object'],
                'generatedSha256': unit['sourceSha256'], 'objectSha256': unit['objectSha256'],
                'text': source.read_text(encoding='utf-8')}
        require(re.search(r'CanonicalizeEntry\s*=\s*&JDK_Canonicalize\s*;',
                          bound['src/hotspot/share/classfile/classLoader.cpp']['text']),
                'Actual typed canonicalizer assignment missing from historical source')
        require(len(phases) == {'1.22': 180, '1.23': 279, '1.24': 365, '1.25': 365, '1.26': 365, '1.27': 365, '1.28': 365, '1.29': 365}[version],
                version + ' startup marker table changed')
    table = {}
    for entry in phases:
        fields(entry, ('phase', 'name', 'source', 'function'), 'VM phase descriptor')
        integer(entry['phase'], 'VM phase', maximum=1100 if version in METASPACE_VERSIONS else 1000)
        require(entry['phase'] not in table and entry['source'] in bound and
                type(entry['name']) is str and entry['name'] and type(entry['function']) is str and entry['function'],
                'Invalid/duplicate VM phase descriptor')
        text = bound[entry['source']]['text']
        direct = text.count('ps4jvm_zero_record_vm_phase(' + str(entry['phase']) + ');')
        scope_names = {775: 'zero_heap_initialize_return'}
        if version in METASPACE_VERSIONS:
            scope_names.update({941: 'zero_metaspace_arbitrary_reservation_return',
                965: 'zero_metaspace_expandable_context_return',
                971: 'zero_metaspace_nonexpandable_context_return',
                1009: 'zero_metaspace_get_chunk_result_return'})
        scoped = (version in ('1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29') and entry['phase'] in scope_names and direct == 0 and
                  text.count('Ps4jvmZeroVmPhaseReturn ' + scope_names[entry['phase']] +
                             '(' + str(entry['phase']) + ');') == 1)
        require((direct == 1 or scoped) and
                entry['function'] in text, 'Phase hook/function absent from hash-bound source')
        table[entry['phase']] = entry
    require(all(phase in table for phase in (*PHASES_121, 407)) and
            table[406]['name'] == 'classLoader_init1_begin' and table[407]['name'] == 'classLoader_init1_return' and
            table[406]['source'] == table[407]['source'] == 'src/hotspot/share/runtime/init.cpp' and
            table[406]['function'] == table[407]['function'] == 'jint init_globals()',
            'Last durable phase label is not bound to classLoader_init1')
    init_text = bound['src/hotspot/share/runtime/init.cpp']['text']
    require(re.search(r'ps4jvm_zero_record_vm_phase\(406\);\s*classLoader_init1\(\);\s*'
                      r'ps4jvm_zero_record_vm_phase\(407\);', init_text), 'ClassLoader begin/return anchors changed')
    observed, last, returned = PHASES_121, 406, 407
    if version in CANONICALIZER_VERSIONS:
        require(all(phase in table for phase in (*PHASES_122, 461)) and
                table[460]['name'] == 'universe_init_begin' and table[461]['name'] == 'universe_init_return' and
                table[460]['source'] == table[461]['source'] == 'src/hotspot/share/runtime/init.cpp' and
                table[460]['function'] == table[461]['function'] == 'jint init_globals()' and
                re.search(r'ps4jvm_zero_record_vm_phase\(460\);\s*jint status = universe_init\(\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(461\);', init_text),
                'Last durable phase label is not bound to universe_init')
        observed, last, returned = PHASES_122, 460, 461
    scope_return = None
    if version in ('1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29'):
        require(all(phase in table for phase in (*PHASES_123, 721)) and
                table[720]['name'] == 'universe_metaspace_initialize_begin' and
                table[721]['name'] == 'universe_metaspace_initialize_return' and
                table[720]['source'] == table[721]['source'] == 'src/hotspot/share/memory/universe.cpp' and
                table[720]['function'] == table[721]['function'] == 'jint universe_init()',
                'Last durable phase label is not bound to Metaspace global initialization')
        universe = bound['src/hotspot/share/memory/universe.cpp']['text']
        gen_heap = bound['src/hotspot/share/gc/shared/genCollectedHeap.cpp']['text']
        require(re.search(r'ps4jvm_zero_record_vm_phase\(720\);\s*Metaspace::global_initialize\(\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(721\);', universe), 'Metaspace begin/return anchors changed')
        require(re.search(r'jint status = Universe::initialize_heap\(\);\s*ps4jvm_zero_record_vm_phase\(717\);\s*'
                          r'if \(status != JNI_OK\) \{\s*ps4jvm_zero_record_vm_phase\(727\);\s*return status;\s*\}\s*'
                          r'ps4jvm_zero_record_vm_phase\(718\);\s*Universe::initialize_tlab\(\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(719\);', universe) and
                re.search(r'ps4jvm_zero_record_vm_phase\(774\);\s*Ps4jvmZeroVmPhaseReturn '
                          r'zero_heap_initialize_return\(775\);\s*return _collectedHeap->initialize\(\);', universe) and
                re.search(r'ps4jvm_zero_record_vm_phase\(838\);\s*return JNI_OK;', gen_heap),
                'Heap return/JNI_OK and TLAB anchors changed')
        header = zero['configurationHeader']
        header_path = history.verify(header['path'], header['sha256'])
        header_text = header_path.read_text(encoding='utf-8')
        require(re.search(r'explicit Ps4jvmZeroVmPhaseReturn\(unsigned phase\)\s*:\s*_phase\(phase\)\s*\{\}', header_text) and
                re.search(r'~Ps4jvmZeroVmPhaseReturn\(\)\s*\{\s*ps4jvm_zero_record_vm_phase\(_phase\);\s*\}', header_text),
                'Heap scope-return marker does not record after the direct return expression')
        scope_return = {'phase': 775, 'source': 'src/hotspot/share/memory/universe.cpp',
                        'configurationHeader': header, 'directReturnExpressionRetained': True,
                        'meaning': 'Destructor breadcrumb after evaluating _collectedHeap->initialize(); not VM creation or GC execution'}
        observed, last, returned = PHASES_123, 720, 721
    branch_evidence = None
    if version in METASPACE_VERSIONS:
        require(type(log) is str, 'Actual ' + version + ' trace required separately from marker inventory')
        observed = tuple(map(int, re.findall(r'^stage=Zero VM phase ([0-9]+)$', log, re.M)))
        expected_observed = PHASES_125 if version == '1.25' else PHASES_124
        next_return = 141 if version == '1.25' else 139
        trace_matches = (len(observed) == SUCCESS_TRACES[version][0] and sequence_digest(observed) == SUCCESS_TRACES[version][1]
                         if version in SUCCESS_VERSIONS else observed == expected_observed)
        require(trace_matches and all(phase in table for phase in (*observed, next_return)),
                'Actual ' + version + ' trace differs from the observed conditional branches')
        expected_labels = {138: 'vm_info_property_begin', 139: 'vm_info_property_return',
            137: 'vm_thread_start_return', 936: 'metaspace_global_initialize_return',
            129: 'init_globals_return'}
        require(all(table[phase]['name'] == name for phase, name in expected_labels.items()),
                version + ' completion/last-phase descriptor changed')
        thread = bound['src/hotspot/share/runtime/thread.cpp']['text']
        metaspace = bound['src/hotspot/share/memory/metaspace.cpp']['text']
        chunk = bound['src/hotspot/share/memory/metaspace/chunkManager.cpp']['text']
        require(re.search(r'ps4jvm_zero_record_vm_phase\(136\);\s*os::start_thread\(vmthread\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(137\);', thread) and
                re.search(r'ps4jvm_zero_record_vm_phase\(138\);\s*'
                          r'Arguments::update_vm_info_property\(VM_Version::vm_info_string\(\)\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(139\);', thread),
                'VMThread start/property begin-return anchors changed')
        require(re.search(r'ps4jvm_zero_record_vm_phase\(720\);\s*Metaspace::global_initialize\(\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(721\);', universe) and
                re.search(r'ps4jvm_zero_record_vm_phase\(128\);\s*jint status = init_globals\(\);\s*'
                          r'ps4jvm_zero_record_vm_phase\(129\);', thread),
                'Returned Metaspace/init_globals anchors changed')
        # Absent conditional markers are not missing sequential phases: the
        # pinned source places them in explicit address/fallback/logging paths.
        require(re.search(r'if \(CompressedClassSpaceBaseAddress != 0\).*?phase\(912\);.*?phase\(913\);',
                          metaspace, re.S) and
                re.search(r'if \(!rs.is_reserved\(\)\) \{\s*ps4jvm_zero_record_vm_phase\(916\);', metaspace) and
                re.search(r'if \(lt.is_enabled\(\)\).*?phase\(932\);.*?phase\(935\);', metaspace, re.S) and
                re.search(r'phase\(998\);\s*if \(c->ensure_committed_locked\(to_commit\) == false\) \{\s*'
                          r'ps4jvm_zero_record_vm_phase\(999\);', chunk) and
                re.search(r'phase\(1008\);\s*Ps4jvmZeroVmPhaseReturn '
                          r'zero_metaspace_get_chunk_result_return\(1009\);\s*return c;', chunk),
                'Conditional/scope-return Metaspace anchors changed')
        branch_evidence = {'scope': 'Observed branches bound to preserved instrumented source; inventory is not an execution sequence',
            'metaspaceGlobalInitialize': [720, 900, 936, 721],
            'compressedClassReservation': [914, 915],
            'unobservedExplicitAddressBranch': [912, 913],
            'unobservedFallbackReservationBranch': [916, 917, 940, 941],
            'unobservedEnabledInfoLoggingBranch': [932, 933, 934, 935],
            'chunkGetEntries': observed.count(980), 'chunkGetScopeReturns': observed.count(1009),
            'observedCommitBeginReturnPairs': observed.count(998),
            'unobservedCommitFailureBranch': [999, 1002, 1003]}
        last, returned = 138, 139
        if version == '1.25':
            require(table[140]['name'] == 'java_lang_classes_begin' and
                    table[141]['name'] == 'java_lang_classes_return' and
                    re.search(r'phase\(140\);\s*initialize_java_lang_classes\(main_thread, CHECK_JNI_ERR\);\s*'
                              r'ps4jvm_zero_record_vm_phase\(141\);', thread),
                    'Java class initialization begin/return anchors changed')
            last, returned = 140, 141
        if version in SUCCESS_VERSIONS:
            require(all(phase in observed for phase in (139, 140, 141, 142, 143, 144, 145, 166, 167, 168)) and
                    table[168]['name'] == 'create_vm_jni_ok_begin' and
                    re.search(r'phase\(168\);\s*return JNI_OK;', thread),
                    'Returned VM startup JNI_OK anchor missing')
            last, returned = 1009, None
    result = {'lastPhase': table[last], 'unobservedReturnPhase': table[returned] if returned is not None else None,
            'observedPhases': [table[phase] for phase in observed],
            'traceInputs': [{key: value for key, value in unit.items() if key != 'text'} for unit in bound.values()],
            'scope': 'Durable begin/return breadcrumbs; no faulting PC or crash cause established'}
    if scope_return is not None:
        result['scopeReturnMarker'] = scope_return
    if version in METASPACE_VERSIONS:
        result.update(markerInventory=phases, markerInventoryCount=365, upstreamOverrideCount=8,
            traceSourceUnitCount=len(bound), observedPhaseCount=len(observed),
            capabilitiesPhase=table[1009 if version in SUCCESS_VERSIONS else 140 if version == '1.25' else 137], snapshotLagAccepted=version == '1.24',
            conditionalBranchEvidence=branch_evidence,
            scope='Main startup thread durable breadcrumbs; independent fatal identifies VMThread guarantee, with no faulting PC established')
        if version == '1.25':
            result['scope'] = ('Main startup thread durable breadcrumbs; independent fatal identifies missing '
                'JNU_NewStringPlatform during internal Java bootstrap, with no returned JNI VM or user Java probe execution')
        if version in SUCCESS_VERSIONS:
            result.update(lastStartupPhase=table[168], startupReturned=True, jniCreateReturned=True,
                observedPhaseSequenceSha256=SUCCESS_TRACES[version][1],
                scope='Durable startup and later metadata-allocation breadcrumbs; exact native results confirm returned JNI VM and user Java probes')
    return result


def bind_run_history(directory, identity, cap_sha, log_sha, endpoint, version='1.22'):
    """Bind the independent exact-run retrieval to the same saved native bytes."""
    directory = Path(directory).resolve()
    ftp_path, cap_path, log_path = (directory / name for name in ('ftp-report.json', 'capabilities.json', 'diagnostic.log'))
    ftp, cap = read_json(ftp_path), read_json(cap_path)
    require(version in CANONICALIZER_VERSIONS, 'Unsupported retained-run version')
    actual = validate_identity(cap, log_path.read_text(encoding='utf-8'), 'console-diagnostic', version)
    folder = version + '-' + identity['runId']
    require(same_json(actual, identity) and digest(cap_path) == cap_sha and digest(log_path) == log_sha and
            ftp.get('schema') == 1 and type(ftp['schema']) is int and ftp.get('status') == 'read_completed' and
            ftp.get('evidence') == 'console-ftp-read' and ftp.get('endpoint') == endpoint and
            ftp.get('runHistory') == folder and ftp.get('remoteDirectory') == '/data/ps4java/runs/' + folder and
            ftp.get('diagnosticsAppVersion') == version and same_json(ftp.get('capabilityIdentity'), actual) and
            same_json(ftp.get('probes'), cap['probes']) and
            (type(ftp.get('lastUsbExportCode')) is int and ftp['lastUsbExportCode'] == 0
             if version in SUCCESS_VERSIONS else ftp.get('lastUsbExportCode') is None),
            'Exact retained run does not match the latest crash bytes and identity')
    entries = ftp.get('files')
    require(type(entries) is list and [row.get('name') for row in entries] ==
            ['diagnostic.log', 'capabilities.json', 'hs_err_zero.log'], 'Invalid retained-run FTP file set')
    for row in entries[:2]:
        fields(row, ('name', 'bytes', 'sha256'), 'retained-run FTP file')
        integer(row['bytes'], 'retained-run FTP bytes')
        path = directory / row['name']
        require(path.stat().st_size == row['bytes'] and digest(path) == sha(row['sha256']),
                'Retrieved retained-run file changed')
    fields(entries[2], ('name', 'error'), 'missing retained-run JVM error file')
    require(entries[2]['error'] == '550 Requested action not taken. File unavailable.' and
            not (directory / 'hs_err_zero.log').exists(), 'Retained-run missing error-log provenance contradicted')
    return {'sourceDirectory': str(directory), 'remoteDirectory': ftp['remoteDirectory'], 'folder': folder,
            'ftpReport': str(ftp_path), 'ftpReportSha256': digest(ftp_path),
            'capabilitiesSha256': cap_sha, 'diagnosticLogSha256': log_sha,
            'status': 'same_run_and_bytes_verified', 'jvmErrorLogAvailable': False}


def bind_fatal_report(directory, ftp_entry, identity, version):
    """Bind the newly observed flat ErrorFile, without assigning it to a run folder."""
    require(version in ('1.24', '1.25'), 'Unexpected available JVM fatal file')
    fields(ftp_entry, ('name', 'bytes', 'sha256'), 'hardware fatal FTP file')
    require(ftp_entry['name'] == 'hs_err_zero.log', 'Unexpected fatal file name')
    integer(ftp_entry['bytes'], 'fatal FTP bytes', minimum=1)
    path = Path(directory) / 'hs_err_zero.log'
    expected_sha = FATAL_125_SHA256 if version == '1.25' else FATAL_124_SHA256
    require(path.stat().st_size == ftp_entry['bytes'] and
            digest(path) == sha(ftp_entry['sha256']) == expected_sha,
            'Retrieved ' + version + ' fatal file hash/bytes changed')
    text = path.read_text(encoding='utf-8')
    header = re.findall(r'^#  Internal Error \((.+\.cpp):(\d+)\), pid=(\d+), tid=(\d+)$', text, re.M)
    require(len(header) == 1, 'Fatal Internal Error/source/process header mismatch')
    source, line, pid, tid = header[0]
    run = re.fullmatch(r'([0-9]+)-([0-9]+)-([0-9]+)', identity['runId'])
    expected_pid, expected_line, expected_source = ((73, '427', 'javaClasses.cpp') if version == '1.25'
                                                  else (68, '45', 'semaphore_posix.cpp'))
    require(run is not None and int(pid) == int(run[2]) == expected_pid and line == expected_line and
            source.endswith(expected_source),
            'Fatal process/source does not match the provided run')
    guarantee = "#  guarantee(ret == 0) failed: Failed to initialize semaphore; error='No space left on device' (errno=ENOSPC)"
    thread_kind, thread_name = 'VMThread', 'VM Thread'
    if version == '1.25':
        guarantee = '#  fatal error: JNU_NewStringPlatform missing'
        thread_kind, thread_name = 'JavaThread', 'main'
    require(text.splitlines().count(guarantee) == 1 and
            'Current thread (' in text and re.search(r'Current thread [^\n]*' + thread_kind + ' "' + thread_name +
                                                      r'" [^\n]*\bid=' + tid + r'(?:,|\])', text) and
            len(re.findall(r'^Command Line: .* -XX:ErrorFile=/data/ps4java/hs_err_zero\.log\s*$', text, re.M)) == 1,
            'Fatal guarantee/thread/flat ErrorFile mismatch')
    times = re.findall(r'^Time: (.+) elapsed time: ([0-9.]+) seconds ', text, re.M)
    require(len(times) == 1, 'Fatal timestamp missing or ambiguous')
    fatal_time = datetime.strptime(times[0][0], '%a %b %d %H:%M:%S %Y').replace(tzinfo=timezone.utc)
    elapsed = float(times[0][1])
    start = int(run[1]) / 1000
    expected_time, expected_elapsed = (('2026-10-08T18:48:13+00:00', 3.350987) if version == '1.25'
                                       else ('2026-10-08T18:18:04+00:00', 3.411158))
    require(fatal_time.isoformat() == expected_time and
            0 <= fatal_time.timestamp() - start < 15 and elapsed == expected_elapsed,
            'Fatal time/elapsed value does not match the provided run')
    report = {'path': str(path.resolve()), 'sha256': ftp_entry['sha256'], 'bytes': ftp_entry['bytes'],
        'remotePath': '/data/ps4java/hs_err_zero.log', 'source': 'flat_latest_ftp_errorfile',
        'associatedRunId': identity['runId'], 'binding': 'Exact retrieved hash plus process id and fatal time agree with the provided run',
        'belongsToRetainedRunFolder': False, 'retainedRunFileAvailable': False,
        'header': {'kind': 'Internal Error', 'sourcePathReported': source, 'sourceLine': int(line),
            'pid': int(pid), 'tid': int(tid), 'time': fatal_time.isoformat(),
            'elapsedSeconds': elapsed, 'currentThreadKind': 'VMThread', 'currentThreadName': 'VM Thread',
            'guarantee': 'ret == 0', 'operation': 'sem_init', 'message': 'Failed to initialize semaphore',
            'errnoName': 'ENOSPC', 'errnoText': 'No space left on device'},
        'faultingPcEstablished': False, 'coreDumpAvailable': False,
        'scope': 'Fatal report establishes the immediate semaphore guarantee failure; underlying ENOSPC cause and a faulting PC are not established'}
    if version == '1.25':
        frames = re.findall(r'istate->_method\s*=\s*([^\r\n]+)', text)
        expected_frames = ['jdk.internal.util.SystemProps$Raw.vmProperties()[Ljava/lang/String;',
            'jdk.internal.util.SystemProps$Raw.cmdProperties()Ljava/util/HashMap;',
            'jdk.internal.util.SystemProps.initProperties()Ljava/util/Map;', 'java.lang.System.initPhase1()V']
        require(frames == expected_frames, 'Fatal internal Java bootstrap frames mismatch')
        report['header'].update(currentThreadKind=thread_kind, currentThreadName=thread_name,
            guarantee=None, operation='JNU_NewStringPlatform lookup', message='JNU_NewStringPlatform missing',
            errnoName=None, errnoText=None)
        report.update(bootstrapInternalJavaFramesObserved=True, bootstrapInternalJavaFrames=frames,
            userJavaProbeExecuted=False, fullJavaCompatibilityEstablished=False,
            scope='Fatal report establishes missing JNU_NewStringPlatform during internal Java bootstrap; no returned JNI VM, user Java probe or complete compatibility established')
    return report


def bind_semaphore_preflight(build, history, source, log):
    """Bind eight observed native cases to the exact delivered private adapter."""
    zero, inputs = build['zeroBuild'], build['zeroInputs']
    adapter = zero.get('semaphoreAdapter')
    require(type(adapter) is dict and adapter.get('redirectedCalls') ==
            ['init', 'destroy', 'post', 'wait', 'trywait', 'timedwait'] and
            adapter.get('pinnedControlFlowPreserved') is True and adapter.get('consoleTested') is False,
            'Delivered private semaphore adapter scope mismatch')
    require(all(type(inputs.get(key)) is str and inputs[key] for key in
                ('clockHeader', 'clockHeaderSha256', 'semaphoreHeader', 'semaphoreHeaderSha256')) and
            Path(inputs['semaphoreHeader']).resolve() == Path(adapter.get('header', '')).resolve() and
            inputs['semaphoreHeaderSha256'] == adapter.get('headerSha256'),
            'Pre-JNI semaphore/clock headers are not bound to production adapter')
    history.tree(adapter)
    generated_units = [unit for unit in zero['objects'] if
        unit['source'] == adapter.get('generatedSource') and unit['sourceSha256'] == adapter.get('generatedSourceSha256') and
        unit['object'] == adapter.get('generatedObject') and unit['objectSha256'] == adapter.get('generatedObjectSha256')]
    native_units = [unit for unit in zero['objects'] if
        unit['object'] == adapter.get('object') and unit['objectSha256'] == adapter.get('objectSha256')]
    require(len(generated_units) == len(native_units) == 1, 'Production semaphore compiled objects mismatch')
    pinned = history.verify(adapter['pinnedSource'], adapter['pinnedSourceSha256']).read_text(encoding='utf-8')
    generated = history.verify(adapter['generatedSource'], adapter['generatedSourceSha256']).read_text(encoding='utf-8')
    expected_generated = '#include "orbis_semaphore.h"\n' + re.sub(
        r'\bsem_(init|destroy|post|wait|trywait|timedwait)\(', r'ps4jvm_orbis_sem_\1(', pinned)
    require(generated == expected_generated, 'Pinned semaphore control flow/call redirections changed')
    original_native = history.verify(adapter['source'], adapter['sourceSha256']).read_text(encoding='utf-8')
    compiled_native = history.verify(native_units[0]['source'], native_units[0]['sourceSha256']).read_text(encoding='utf-8')
    require(original_native == compiled_native and all(name in original_native for name in
        ('sceKernelCreateSema', 'sceKernelDeleteSema', 'sceKernelSignalSema', 'sceKernelPollSema', 'sceKernelWaitSema')),
        'Native semaphore compiled source does not match production adapter')
    references = build['zeroAddedReferences']
    require(len(references) in (5, 6, 7, 8) and [Path(row['path']).name for row in references[3:5]] ==
            ['openjdk-zero-semaphore-reference.json', 'openjdk-zero-semaphore-preflight-reference.json'],
            'Semaphore PC references are missing or mislabeled')
    pc = read_json(history.verify(references[3]['path'], references[3]['sha256']))
    preflight = read_json(history.verify(references[4]['path'], references[4]['sha256']))
    required_symbols = ['ps4jvm_orbis_sem_' + suffix for suffix in adapter['redirectedCalls']]
    require(pc.get('schema') == 1 and type(pc['schema']) is int and
            pc.get('status') == 'passed_pc_mock_real_sdk_and_production_integration' and pc.get('caseGroups') == 14 and
            all(pc.get(key) is False for key in ('consoleVerified', 'nativeSyscallsExecuted', 'javaExecuted')) and
            same_json(pc.get('productionAdapter'), adapter) and same_json(pc.get('productionCandidate'), zero['candidate']) and
            set(pc.get('requiredLinkedSymbols', [])) == set(required_symbols) and
            all(symbol in zero.get('requiredLinkedSymbols', []) for symbol in required_symbols) and
            type(pc.get('integrationChecks')) is dict and len(pc['integrationChecks']) == 12 and
            all(value is True for value in pc['integrationChecks'].values()) and
            pc.get('buildReport', {}).get('sha256') == build['zeroBuildReportSha256'],
            'PC semaphore production integration reference mismatch')
    require(preflight.get('schema') == 1 and type(preflight['schema']) is int and
            preflight.get('status') == 'passed' and preflight.get('completedCases') == 13 and
            preflight.get('preJniFailureGateVerified') is True and preflight.get('successCaseMarkers') == 8 and
            type(preflight.get('cases')) is list and len(preflight['cases']) == 13 and
            [case.get('mode') for case in preflight['cases']] == list(range(13)) and
            all(case.get('status') == 'passed' for case in preflight['cases']) and
            any(Path(row.get('path', '')).resolve() == Path(inputs['source']).resolve() and
                row.get('sha256') == inputs['sourceSha256'] for row in preflight.get('inputs', [])),
            'PC pre-JNI failure-gate reference mismatch')
    require(source.index('r->configuration_code=semaphore_preflight();') <
            source.index('r->configuration_code=ps4jvm_configure_zero_runtime(') <
            source.index('r->attempted=1;mark("Zero JNI_CreateJavaVM begin");') and
            re.search(r'r->configuration_code=semaphore_preflight\(\);\s*'
                      r'if\(r->configuration_code\)return r->code=r->configuration_code;', source) and
            all(source.count('mark("Zero native semaphore case ' + str(i) + ' ' + name + ' passed")') == 1
                for i, name in enumerate(SEMAPHORE_CASES_125, 1)),
            'Hash-bound native preflight markers/early failure gate changed')
    observed = re.findall(r'^stage=Zero (native semaphore [^\r\n]+)$', log, re.M)
    require(observed == list(SEMAPHORE_STAGES_125), 'Eight native semaphore cases were not observed in order')
    return {'status': 'eight_native_cases_passed_before_jni', 'consoleTested': True,
        'completedCases': 8, 'cases': [{'case': i, 'name': name, 'status': 'passed'}
            for i, name in enumerate(SEMAPHORE_CASES_125, 1)],
        'observedStages': observed, 'productionAdapter': adapter,
        'pcBoundaryReference': references[3], 'pcPreJniFailureGateReference': references[4],
        'pcReferencesScope': 'Injected boundary/failure tests and target SDK compilation; hardware evidence is the eight native log cases',
        'preJniFailureGateVerified': True, 'javaExecuted': False,
        'scope': 'Eight typed native semaphore cases on PS4 before JNI creation; no user Java probe or complete VM compatibility established'}


def bind_helper_exports(build, history, version='1.26'):
    references, zero = build['zeroAddedReferences'], build['zeroBuild']
    require(len(references) in (6, 7, 8) and Path(references[5]['path']).name == 'openjdk-zero-helper-exports-reference.json',
            'Success helper export reference missing')
    reference = references[5]
    pc = read_json(history.verify(reference['path'], reference['sha256']))
    registry = zero.get('builtinRegistry', {})
    require(pc.get('schema') == 1 and type(pc['schema']) is int and pc.get('status') == 'passed' and
            pc.get('helperExports') == registry.get('auxiliaryExports') == ['JNU_NewStringPlatform', 'GetStringPlatformChars'] and
            pc.get('registrySource') == {'path': registry.get('source'), 'sha256': registry.get('sourceSha256')} and
            same_json(pc.get('productionCandidate'), zero['candidate']) and
            pc.get('buildReport', {}).get('sha256') == build['zeroBuildReportSha256'] and
            type(pc.get('tableSymbolsVerified')) is int and pc['tableSymbolsVerified'] == (246 if version in ZIP_VERSIONS else 218) and
            type(pc.get('registryBoundaryChecksPassed')) is int and pc['registryBoundaryChecksPassed'] == (287 if version in ZIP_VERSIONS else 256) and
            pc.get('typedFixtureCalls') == 3 and
            all(pc.get(key) is False for key in ('nativeSyscallsExecuted', 'targetJniExecuted', 'consoleTested', 'javaExecuted')) and
            all(pc.get(key) is True for key in ('fullPinnedJniUtilBodyPreserved', 'actualLibjavaAndCandidateDefineHelpers',
                'auxiliaryExportsSeparatedFromJniTable', 'allBoundInputsVerifiedAfterTests')) and
            type(pc.get('integrationChecks')) is dict and len(pc['integrationChecks']) == 4 and
            all(value is True for value in pc['integrationChecks'].values()),
            'Success typed helper export production reference mismatch')
    if version in ZIP_VERSIONS:
        require(all(type(pc.get(key)) is int and pc[key] == value for key, value in {
            'frozenTableSymbolsVerified': 218, 'baselineJavaBindingsPreserved': 216,
            'jimageBindingsPreserved': 2, 'zipBindingsAdded': 28}.items()) and
            pc.get('zipOnLoadFixtureVerified') is True and pc.get('productionZipSymbols') == ZIP_TABLE_SYMBOLS and
            same_json(pc.get('zipBuildReport'), zero.get('zipBuildReport')),
            'ZIP helper registry preservation or OnLoad fixture mismatch')
    registry_text = history.verify(registry['source'], registry['sourceSha256']).read_text(encoding='utf-8')
    require(all(name in registry_text for name in pc['helperExports']), 'Typed helper names absent from frozen registry')
    return {'reference': reference, 'helperExports': pc['helperExports'], 'registry': registry,
        'status': 'production_bindings_and_pc_boundary_verified', 'jniTableSymbols': 246 if version in ZIP_VERSIONS else 218,
        'scope': 'Preserved typed auxiliary helper bindings and PC boundary checks; actual console JNI/Java success is recorded separately'}


def bind_gc_stress(build, history, result, source, version='1.27'):
    """Bind observed PS4 stage proofs to frozen bytecode/native contracts and PC rejections."""
    references, bytecode, inputs = build['zeroAddedReferences'], build['probeBytecode'], build['zeroInputs']
    require(len(references) == (8 if version in ZIP_VERSIONS else 7) and Path(references[6]['path']).name == 'openjdk-zero-java-stress-reference.json',
            'GC/stress desktop reference missing')
    reference = references[6]
    pc = read_json(history.verify(reference['path'], reference['sha256']))
    require(same_json(bytecode.get('gcProofPolicy'), GC_PROOF_POLICY) and
            same_json(bytecode.get('synchronizationStressPolicy'), STRESS_POLICY) and
            all(type(bytecode.get(key)) is int and bytecode[key] == value for key, value in {
                'expectedGcProofReturn': 7, 'expectedSynchronizationStressReturn': 1108823318528,
                'expectedStressCallbackCalls': 256, 'expectedStressCallbackThreadMask': 15}.items()) and
            all(bytecode.get('methods', {}).get(key) == value for key, value in {
                'runGcProof': '()I', 'runSynchronizationStress': '()J', 'nativeStressRoundTrip': '(IIJ[B)J'}.items()) and
            all(bytecode.get(key) is False for key in ('candidateBytecodeExecuted', 'orbisRuntimeCompatible', 'ps4Executed')),
            'Frozen GC/stress bytecode policy or method scope mismatch')
    archive, classfile, java_source = bytecode['archive'], bytecode['classFiles'][0], bytecode.get('source', {})
    golden = {'1.27': ('979e8dd65100267dc8c0fa876cb3166c427010b1dbb28ef227d3bf72b158ac23', 8843,
        '23fbe2d26645552530203dc0c361dad5f38588f01c21ef0c79293e04ff4c55a5', 8691,
        '052b42cf4a56cb26f196da0e2c16a15f24f09e7cb2d6aa3d9eed2c7cf6757b67',
        'b5d38874048d6c7ce995de6d17eab47a43cb6f59173dc4868121c8079ae9598d',
        'fa05950a8c35f0477b6877747bb6b98454b4daae2e1017246edaabd1c7f8f54e'),
        '1.28': ('cf376cc3f0735da6702dd3296113ccb80a2ca812c0f0bb8da59770da2b605014', 11498,
        '0e09b89f69f95c13db5768ef1d8681146ab7956d9a3d4e8bb8ac6b3e521253a0', 11346,
        '9b31395ea261c7e8ab702d58c506871b53247bfc3ba35c3b806d10dee77d9a48',
        '425c566b41aef36e9706d142da7a5226072573518be45c2ca2d9bc3f123daa3e',
        'f7f7f7911c5770e1838f66c6d8688e8e16b1d2574064a5f89431ebbe8c87e16a')}['1.28' if version == '1.29' else version]
    require((archive['sha256'], archive['bytes'], classfile['sha256'], classfile['bytes'],
        java_source.get('sha256'), inputs['sourceSha256'], inputs['headerSha256']) == golden and
        type(archive['bytes']) is int and type(classfile['bytes']) is int,
        'Exact delivered GC/stress Java/native bytes mismatch')
    java = history.verify(java_source['path'], java_source['sha256']).read_text(encoding='utf-8')
    history.verify(inputs['header'], inputs['headerSha256'])
    require(not re.search(r'\.(?:clear|enqueue)\s*\(', java) and
            'WeakReference<byte[]> target = createWeakTarget(queue);' in java and
            'dequeued != target || target.get() != null' in java and
            'Reference.reachabilityFence(sentinel);' in java and 'retained.get() != sentinel' in java and
            'System.gc();' in java and 'queue.remove(25)' in java and
            'workers[worker].setDaemon(true);' in java and
            'progress[0] != iteration * STRESS_WORKERS + id' in java and
            java.index('long actual = nativeStressRoundTrip') < java.index('total[0] += actual;') and
            java.index('boolean survivor = false;') < java.index('if (survivor) throw') and
            'worker.join(Math.max(1, remaining / 1000000L));' in java and
            'worker.interrupt();' in java,
            'Frozen bounded collection/synchronization/cleanup source policy mismatch')
    require(source.index('mark("Zero Java file roundtrip")') < source.index('mark("Zero Java GC collection proof")') <
            source.index('mark("Zero JNI stress callback registration")') <
            source.index('mark("Zero Java synchronization and JNI stress")') < source.index('mark("Zero DestroyJavaVM begin")') and
            'r->gc_code=exception(env,r,13)||r->gc_result!=7?EPROTO:0;' in source and
            'r->gc_collection_proven=r->gc_reference_dequeued=r->gc_referent_cleared=r->gc_strong_sentinel_preserved=1;' in source and
            all('__atomic_load_n(&r->' + key + ',__ATOMIC_RELAXED)!=' + str(value) in source for key, value in
                (('stress_callback_calls', 256), ('stress_callback_thread_mask', 15), ('stress_callback_errors', 0))) and
            'r->stress_result!=1108823318528LL' in source and
            'r->stress_synchronization_proven=!r->stress_code;' in source,
            'Frozen native per-stage proof gates mismatch')
    require(pc.get('schema') == 1 and type(pc['schema']) is int and pc.get('status') == 'passed' and
            all(pc.get(key) is False for key in ('consoleTested', 'orbisRuntimeCompatible', 'targetJniExecuted')) and
            all(pc.get(key) is True for key in ('baselineFourMethodResultsPreserved', 'manualFakeGcRejected',
                'actualGcCollectionObservedOnDesktop', 'actualJniCallbacksFromFourJavaWorkersOnDesktop',
                'actualProductionCallbackBodiesExecutedOnDesktop', 'actualPostCreateControlFlowExecutedOnDesktop',
                'failureStopsLaterStagesAndDestroysVm', 'allStressWorkersJoinedOnSuccessAndFailure',
                'rejectedStressJniSignatureVerified', 'partialNativeCallbackCoverageRejected',
                'coordinatorCancellationDuringNativeCallbackVerified', 'heldMonitorRegressionReproduced',
                'noNonDaemonStressWorkersOnFailure', 'sourceBuiltProbeBytecodeExecutedOnDesktop',
                'nativeStressCountersAtomic', 'allBoundInputsUnchangedAfterTests')) and
            all(type(pc.get(key)) is int and pc[key] == value for key, value in {
                'expectedGcProofReturn': 7, 'expectedStressReturn': 1108823318528,
                'expectedStressCallbackCalls': 256, 'expectedStressCallbackThreadMask': 15, 'failureCasesPassed': 11 if version in ZIP_VERSIONS else 9}.items()),
            'GC/stress desktop rejection reference scope/result mismatch')
    def plain(row):
        return {'path': row['path'], 'sha256': row['sha256']}
    def same_input(left, right):
        return (type(left) is dict and set(left) == {'path', 'sha256'} and
                type(left['path']) is str and left['path'] and
                Path(left['path']).resolve() == Path(right['path']).resolve() and left['sha256'] == right['sha256'])
    require(same_input(pc.get('executedProbeArchive'), plain(archive)) and
            same_input(pc.get('executedProbeClass'), plain(classfile)) and
            same_input(pc.get('nativeProbeSource'), {'path': inputs['source'], 'sha256': inputs['sourceSha256']}) and
            same_input(pc.get('nativeProbeHeader'), {'path': inputs['header'], 'sha256': inputs['headerSha256']}),
            'GC/stress desktop and delivered production input bindings mismatch')
    history.tree(pc.get('inputs'))
    probe_report = pc.get('executedProbeBuildReport', {})
    require(same_json(read_json(history.verify(probe_report.get('path', ''), probe_report.get('sha256'))), bytecode),
            'GC/stress executed bytecode build report mismatch')
    required_inputs = [plain(java_source), plain(archive), plain(classfile), pc['nativeProbeSource'],
                       pc['nativeProbeHeader'], probe_report]
    require(type(pc.get('inputs')) is list and all(any(same_input(row, expected) for row in pc['inputs'])
            for expected in required_inputs), 'GC/stress desktop frozen input inventory incomplete')
    cases = pc.get('cases')
    expected_cases = {'success', 'gc_bad_result', 'gc_target_retained', 'stress_bad_result', 'stress_timeout',
        'native_callback_stall', 'held_monitor_regression', 'partial_callback_coverage', 'file_failure', 'rejected_jni_signature'}
    if version in ZIP_VERSIONS:
        expected_cases.update(('zip_bad_result', 'zip_bad_crc'))
        require(pc.get('actualJavaZipChecksOnDesktop') is True and pc.get('zipFailureRejectedAndVmDestroyed') is True and
                type(pc.get('expectedZipRoundTripReturn')) is int and pc['expectedZipRoundTripReturn'] == 127,
                'ZIP desktop stage reference mismatch')
    require(type(cases) is dict and set(cases) == expected_cases, 'GC/stress desktop ten-case inventory mismatch')
    observed_keys = (*GC_STRESS_BOOLS, *GC_STRESS_CODES, *GC_STRESS_COUNTS, 'gcCollectionProven')
    if version in ZIP_VERSIONS:
        observed_keys += (*ZIP_BOOLS, *ZIP_CODES, *ZIP_COUNTS)
    for name, case in cases.items():
        require(type(case) is dict and case.get('desktopFixture') is True and
                type(case.get('liveStressWorkersBeforeDestroy')) is int and case['liveStressWorkersBeforeDestroy'] == 0 and
                type(case.get('nonDaemonStressWorkersBeforeDestroy')) is int and case['nonDaemonStressWorkersBeforeDestroy'] == 0,
                'GC/stress desktop worker cleanup mismatch: ' + name)
        value = case.get('jvmZeroBootstrap', {})
        require(value.get('destroyAttempted') is True and value.get('destroyReturned') is True and
                type(value.get('destroyCode')) is int and value['destroyCode'] == 0,
                'GC/stress desktop VM cleanup mismatch: ' + name)
        if name == 'success':
            require(all(same_json(value.get(key), result[key]) for key in observed_keys) and
                    type(value.get('code')) is int and value['code'] == 0, 'GC/stress desktop success contract mismatch')
        else:
            require(type(value.get('code')) is int and value['code'] != 0 and value.get('stressSynchronizationProven') is name.startswith('zip_'),
                    'GC/stress desktop failure incorrectly claims success: ' + name)
            if version in ZIP_VERSIONS:
                require(value.get('zipCompressionProven') is False and
                        (value.get('zipAttempted') is True and value.get('zipReturned') is True and
                         type(value.get('zipCode')) is int and value['zipCode'] != 0 and
                         value.get('zipResult') == (63 if name == 'zip_bad_result' else 0)
                         if name.startswith('zip_') else value.get('zipAttempted') is False and value.get('zipReturned') is False),
                        'ZIP desktop failure must not claim compression proof: ' + name)
    require(cases['native_callback_stall'].get('stalledCallbackCoordinatorInterruptObserved') is True and
            cases['held_monitor_regression'].get('stalledCallbackCoordinatorInterruptObserved') is False and
            cases['partial_callback_coverage']['jvmZeroBootstrap'].get('stressCallbackCalls') == 192 and
            cases['partial_callback_coverage']['jvmZeroBootstrap'].get('stressCallbackThreadMask') == 7,
            'GC/stress desktop cancellation/partial-coverage rejection mismatch')
    return {'status': 'passed_bounded_gc_and_serialized_jni_stress', 'consoleTested': True,
        'pcReference': reference, 'probeSource': java_source,
        'nativeProbeSource': pc['nativeProbeSource'], 'nativeProbeHeader': pc['nativeProbeHeader'],
        'gcProofPolicy': GC_PROOF_POLICY, 'synchronizationStressPolicy': STRESS_POLICY,
        'observedResult': {key: result[key] for key in observed_keys},
        'pcReferenceScope': ('Twelve desktop JNI cases, including eleven rejections and bounded worker/VM cleanup; PS4 proof is the separately bound actual result' if version in ZIP_VERSIONS else 'Ten desktop JNI cases, including nine rejections and bounded worker/VM cleanup; PS4 proof is the separately bound actual result'),
        'scope': 'Requested and observed weak-reference collection with a retained strong sentinel; four-worker wait/notify turn-taking and serialized typed JNI callbacks. No simultaneous callbacks or complete Java17/game compatibility established'}


def bind_zip_compression(build, history, result, source):
    """Bound console array proof; desktop direct buffers and JARs remain PC-only."""
    zero, bytecode = build['zeroBuild'], build['probeBytecode']
    require(same_json(bytecode.get('zipProofPolicy'), ZIP_PROOF_POLICY) and
            bytecode.get('methods', {}).get('runZipRoundTrip') == '()I' and
            type(bytecode.get('expectedZipRoundTripReturn')) is int and bytecode['expectedZipRoundTripReturn'] == 127 and
            all(bytecode.get(key) is False for key in ('candidateBytecodeExecuted', 'orbisRuntimeCompatible', 'ps4Executed')),
            'Frozen array ZIP bytecode proof policy mismatch')
    require(all(result.get(key) is True for key in ('zipAttempted', 'zipReturned', 'zipCompressionProven',
        'vmPresent', 'envPresent', 'jniVmCreated', 'javaExecuted', 'createReturned')) and
        type(result.get('createReturnCode')) is int and result['createReturnCode'] == 0 and
        type(result.get('zipCode')) is int and result['zipCode'] == 0 and
        type(result.get('zipResult')) is int and result['zipResult'] == 127 and
        all(result.get(key) is False for key in ('javaJarClasspathVerified', 'javaNioMetadataVerified')),
        'Array ZIP proof requires returned VM/environment, exact result and narrow scope')
    java_ref = bytecode['source']
    java = history.verify(java_ref['path'], java_ref['sha256']).read_text(encoding='utf-8')
    require(java_ref['sha256'] == '9b31395ea261c7e8ab702d58c506871b53247bfc3ba35c3b806d10dee77d9a48' and
        all(marker in java for marker in ('for (int repetition = 0; repetition < 2; repetition++)',
            'step < 16 && !encoder.finished()', 'step < 16 && !decoder.finished()',
            'encoder.reset(); decoder.reset();', '2168770884L', '730658922L',
            'zipRoundTrip(payload, false, null);', 'zipRoundTrip(payload, true, null);',
            'zipRoundTrip(payload, false, Arrays.copyOf(payload, 128));', 'malformed.end();',
            'catch (DataFormatException expected) { rejected = true; }',
            'if (!rejected) throw new AssertionError', 'finally { encoder.end(); }', 'return 127;')),
        'Frozen seven-check bounded array ZIP Java contract mismatch')
    require(source.index('mark("Zero Java synchronization and JNI stress")') <
        source.index('mark("Zero Java libzip compression checks")') < source.index('mark("Zero DestroyJavaVM begin")') and
        'if(!r->stress_code) {' in source and 'GetStaticMethodID(probe,"runZipRoundTrip","()I")' in source and
        'if(exception(env,r,18)||!zip)r->zip_code=EPROTO;' in source and
        'r->zip_attempted=1;r->zip_result=env->CallStaticIntMethod(probe,zip);r->zip_returned=1;' in source and
        'r->zip_code=exception(env,r,19)||r->zip_result!=127?EPROTO:0;' in source and
        'const bool zip_proven=created&&r->zip_attempted&&r->zip_returned&&!r->zip_code&&r->zip_result==127;' in source,
        'Frozen native ZIP invocation, exception or VM proof gate mismatch')
    table, integration = zero.get('builtinTable', {}), zero.get('zipIntegration', {})
    require(type(table.get('symbolCount')) is int and table['symbolCount'] == 246 and
        sorted(table.get('zipSymbols', [])) == ZIP_TABLE_SYMBOLS and
        set(ZIP_TABLE_SYMBOLS).issubset(table.get('symbols', [])) and
        type(table.get('baselineTable', {}).get('symbolCount')) is int and table['baselineTable']['symbolCount'] == 216 and
        type(integration.get('jniBindings')) is int and integration['jniBindings'] == 27 and
        integration.get('staticOnLoad') == 'JNI_OnLoad_zip' and
        all(integration.get(key) is False for key in ('jniExecuted', 'consoleTested', 'javaJarClasspathVerified')),
        'Frozen 246-symbol ZIP runtime integration mismatch')
    zip_report_ref, zip_archive = zero.get('zipBuildReport'), zero.get('zipArchive')
    fields(zip_report_ref, ('path', 'sha256'), 'ZIP build report')
    zip_build = read_json(history.verify(zip_report_ref['path'], zip_report_ref['sha256']))
    # The origin labels the mutable runtime report used when libzip was built.
    # Its bytes are bound by the separate immutable runtimeBuildReport snapshot;
    # they deliberately differ from the later runtime containing this libzip.
    origin, snapshot = zip_build.get('runtimeBuildReportOrigin'), zip_build.get('runtimeBuildReport')
    fields(origin, ('path', 'sha256'), 'ZIP dependency provenance')
    fields(snapshot, ('path', 'sha256'), 'ZIP dependency snapshot')
    require(origin['sha256'] == snapshot['sha256'] and
            Path(origin['path']).name == 'openjdk-zero-runtime-build.json' and
            Path(snapshot['path']).name == 'runtime-build-input.json',
            'ZIP dependency provenance must match its immutable snapshot')
    history.tree({key: value for key, value in zip_build.items() if key != 'runtimeBuildReportOrigin'})
    require(zip_build.get('schema') == 1 and type(zip_build['schema']) is int and
        zip_build.get('status') == 'compiled_and_strict_linked' and
        zip_build.get('sourceCommit') == '4393b4c31a406bdf46aea1c092c1828846a5b962' and
        zip_build.get('target') == 'ps4' and same_json(zip_build.get('archive'), zip_archive) and
        type(zip_build.get('strictLink', {}).get('exitCode')) is int and zip_build['strictLink']['exitCode'] == 0 and
        zip_build.get('jniExports') == ZIP_JNI_SYMBOLS and 'JNI_OnLoad_zip' in zip_build.get('nativeExports', []) and
        all(zip_build.get(key) is True for key in ('upstreamBodiesPreserved', 'staticNative',
            'jniHeadersGeneratedFromPinnedJavaSources', 'allRequiredSymbolsLinked', 'allBoundInputsUnchangedAfterBuild')) and
        all(zip_build.get(key) is False for key in ('hostClassesCopied', 'consoleTested', 'targetJniExecuted')) and
        zip_build.get('selectedUnits') == 5 and same_json(zip_build.get('generatedHeaders'), integration.get('generatedHeaders')),
        'Pinned libzip build/archive and generated header binding mismatch')
    units = zip_build.get('units')
    require(type(units) is list and len(units) == 5 and
        {Path(unit.get('source', {}).get('path', '')).name for unit in units} ==
            {'Adler32.c', 'CRC32.c', 'Deflater.c', 'Inflater.c', 'zip_util.c'} and
        all(unit.get('bodyPreserved') is True and same_json(unit.get('source'), unit.get('compiledSource')) for unit in units),
        'Pinned libzip five source bodies are not preserved')
    references = build['zeroAddedReferences']
    require(len(references) == 8 and Path(references[7]['path']).name == 'libzip-native-reference.json',
        'Actual desktop libzip JNI reference missing')
    reference = references[7]
    pc = read_json(history.verify(reference['path'], reference['sha256']))
    history.tree(pc.get('inputs'))
    require(pc.get('schema') == 1 and type(pc['schema']) is int and pc.get('status') == 'passed' and
        pc.get('sourceCommit') == zip_build['sourceCommit'] and
        same_json(pc.get('buildReport'), zip_report_ref) and same_json(pc.get('targetArchive'), zip_archive) and
        same_json(pc.get('targetCandidate'), zip_build['candidate']) and
        all(pc.get(key) is True for key in ('all27ActualJniWrappersExecuted', 'arrayAndDirectBufferCombinationsVerified',
            'wrappedAndRawDeflateVerified', 'dictionaryRoundTripAndWrongDictionaryVerified',
            'malformedAndTruncatedStreamsRejected', 'allInitializedNativeStreamsEnded',
            'actualStaticOnLoadVersionVerified', 'rejectedJniSignatureVerified', 'allBoundInputsUnchangedAfterTests')) and
        all(pc.get(key) is False for key in ('consoleTested', 'targetJniExecuted', 'desktopDiagnosticSinkExecuted')),
        'Actual desktop libzip reference binding or PC scope mismatch')
    execution = pc.get('actualExecution', {})
    bindings, calls = pc.get('jniBindings'), execution.get('nativeCalls')
    require(type(bindings) is list and len(bindings) == 27 and
        sorted(row.get('symbol') for row in bindings) == ZIP_JNI_SYMBOLS and
        all(row.get('symbol') == 'Java_' + row.get('class', '').replace('/', '_') + '_' + row.get('method', '') and
            type(row.get('signature')) is str and row['signature'].startswith('(') for row in bindings) and
        execution.get('status') == 'passed' and all(type(execution.get(key)) is int and execution[key] == expected
            for key, expected in {'createCode': 0, 'destroyCode': 0, 'javaResult': 17,
                'streamsInitialized': 27, 'streamsEnded': 27, 'nativeZipCases': 7, 'desktopDiagnosticPrintCalls': 0}.items()) and
        type(calls) is dict and set(calls) == set(ZIP_JNI_SYMBOLS) and
        all(type(value) is int and value > 0 for value in calls.values()) and
        pc.get('rejectedSignature', {}).get('signatureRejected') is True and
        type(pc.get('rejectedSignature', {}).get('destroyCode')) is int and pc['rejectedSignature']['destroyCode'] == 0,
        'Actual desktop 27-wrapper coverage or native stream cleanup mismatch')
    return {'status': 'passed_seven_array_zip_checks', 'consoleTested': True, 'completedChecks': 7,
        'proofPolicy': ZIP_PROOF_POLICY, 'observedResult': {key: result[key] for key in (*ZIP_BOOLS, *ZIP_CODES, *ZIP_COUNTS)},
        'probeSource': java_ref, 'zipBuildReport': zip_report_ref, 'zipArchive': zip_archive,
        'runtimeJniTableSymbols': 246, 'productionZipSymbols': ZIP_TABLE_SYMBOLS,
        'pcReference': reference, 'pcReferenceScope': 'Actual desktop 27-wrapper array/direct-buffer JNI and native ZIP tests only; these broader paths were not executed on PS4',
        'zipDirectBufferExecutionConfirmed': False, 'javaJarClasspathVerified': False, 'javaNioMetadataVerified': False,
        'fullJavaCompatibilityEstablished': False, 'lwjglJavaCompatibilityEstablished': False,
        'minecraftCompatible': False, 'nativePlay': False,
        'scope': 'PS4 byte-array CRC32/Adler32, wrapped/raw/dictionary DEFLATE roundtrips, reset/end and malformed-byte rejection; no console direct buffers, JAR classpath, Java NIO metadata or complete Java/game compatibility proof'}


def build_receipts(directory, delivery_path, preservation_index, preservation_sha, review, version=None,
                   run_history_directory=None):
    directory, delivery_path = Path(directory).resolve(), Path(delivery_path).resolve()
    ftp_path, cap_path, log_path = (directory / name for name in ('ftp-report.json', 'capabilities.json', 'diagnostic.log'))
    ftp, cap, delivery = read_json(ftp_path), read_json(cap_path), read_json(delivery_path)
    version = delivery.get('appVersion') if version is None else version
    require(version in VERSIONS, 'Unsupported delivery version')
    success = version in SUCCESS_VERSIONS
    expected_review = ({'reviewedCrashScreen': True, 'source': 'user-supplied PS4 CE error screenshot',
                        'screenshotFileSaved': False} if version == '1.20' else
                       {'reviewedUserCrashReport': True, 'source': 'user_reported_ce_code',
                        'screenshotFileSaved': False, 'ceCodeTranscribed': 'CE-34878-0'})
    if version in CANONICALIZER_VERSIONS:
        expected_review = {'reviewedUserCrashReport': True, 'source': 'user_reported_crash',
                           'screenshotFileSaved': False, 'ceCodeTranscribed': None}
    if success:
        expected_review = {'reviewedUserDashboard': True, 'reviewedUserCleanExit': True,
            'source': 'user_reported_dashboard_and_normal_return', 'screenshotFileSaved': False}
    require(type(review) is dict and same_json(review, expected_review),
            'Explicit reviewed user success provenance required' if success else 'Explicit reviewed user crash provenance required')
    log = log_path.read_text(encoding='utf-8')
    identity = validate_identity(cap, log, 'console-diagnostic', version)
    result = cap['probes'].get('jvmZeroBootstrap')
    outcomes = validate_success_result(result, log, version) if success else validate_crash_result(result, log, version)
    validate_canaries(cap['probes'])
    require(type(delivery.get('schema')) is int and delivery['schema'] == 1 and
            delivery.get('appVersion') == version and delivery.get('transferVerified') is True and
            delivery.get('consoleControl') == 'manual' and delivery.get('consoleStartupVerified') is False and
            delivery.get('javaExecutedOnPs4') is False and delivery.get('nativePlay') is False,
            'Expected original manual ' + version + ' delivery')
    build_path = verify_reference(delivery.get('buildEvidence'), 'build evidence')
    upload_path = verify_reference(delivery.get('uploadReceipt'), 'upload receipt')
    emu_path = verify_reference(delivery.get('emulatorReport'), 'emulator report')
    build, upload, emu = read_json(build_path), read_json(upload_path), read_json(emu_path)
    package_path = Path(delivery.get('package', '')).resolve()
    integer(delivery.get('packageBytes'), 'delivery package bytes')
    require(package_path == build_path.parent / PACKAGE_NAME and package_path.name == build.get('pkg') and
            digest(package_path) == sha(delivery.get('packageSha256')) == build.get('sha256') and
            package_path.stat().st_size == delivery['packageBytes'], 'Delivery/package bytes or hash mismatch')
    package_sha = delivery['packageSha256']
    require(type(build.get('schema')) is int and build['schema'] == 1 and
            build.get('appVersion') == version and build.get('titleId') == TITLE and
            build.get('firmwareTarget') == '11.00' and build.get('target') == 'ps4' and
            build.get('probe') == 'diagnostic' and build.get('packageValidation') == 'passed' and
            build.get('zeroBootstrap') is True and build.get('jniExecuted') is False and
            build.get('javaExecuted') is False, 'Build version/title/bootstrap scope mismatch')
    history = HistoricalInputs(preservation_index, preservation_sha, build_path, package_sha, version)
    zero, inputs, bytecode = build.get('zeroBuild'), build.get('zeroInputs'), build.get('probeBytecode')
    require(type(zero) is dict and zero.get('status') == 'compiled_and_strict_linked' and
            type(zero.get('strictLink', {}).get('exitCode')) is int and zero['strictLink']['exitCode'] == 0 and
            zero.get('jniVmCreated') is False and zero.get('javaExecuted') is False and
            zero.get('runtimeReportSchema') == {'1.20': 2, '1.21': 3, '1.22': 4, '1.23': 4, '1.24': 4, '1.25': 4, '1.26': 4, '1.27': 4, '1.28': 4, '1.29': 4}[version] and type(zero['runtimeReportSchema']) is int and
            zero.get('startupStages') == list(STAGES) and
            zero.get('configurationRequiredBeforeJni') is True,
            'Missing exact strict-linked gate sequence')
    for key in ('builder', 'hotspotArchive', 'libjavaArchive', 'runtimeHost', 'candidate',
                'configurationHeader', 'jimageArchive', 'runtimeImage'):
        require(type(zero.get(key)) is dict and zero[key].get('path') and zero[key].get('sha256'),
                'Missing strict-linked input binding: ' + key)
    require(type(zero.get('objects')) is list and zero['objects'] and
            type(zero.get('inputs')) is list and zero['inputs'], 'Missing compiled Zero objects/inputs')
    for unit in zero['objects']:
        require(type(unit) is dict and all(unit.get(key) for key in
                ('source', 'sourceSha256', 'object', 'objectSha256')), 'Unbound Zero compiled object')
    table = zero.get('builtinTable', {})
    symbols = table.get('symbols')
    require(type(symbols) is list and all(type(symbol) is str for symbol in symbols) and
            len(symbols) == len(set(symbols)) == (246 if version in ZIP_VERSIONS else 218) and
            type(table.get('symbolCount')) is int and table['symbolCount'] == (246 if version in ZIP_VERSIONS else 218) and
            type(zero.get('builtinJniSymbols')) is int and zero['builtinJniSymbols'] == (246 if version in ZIP_VERSIONS else 218) and
            all(name in symbols for name in ('JNI_OnLoad_java', 'JNI_OnLoad_jimage',
                'Java_java_lang_System_registerNatives',
                'Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap')),
            'Missing exact static JNI binding table')
    require(type(inputs) is dict and Path(inputs.get('source', '')).name == 'zero_bootstrap_probe.cpp' and
            all(inputs.get(key) for key in ('sourceSha256', 'headerSha256', 'objectSha256',
                                           'generatedHeaderSha256', 'hashHeaderSha256')),
            'Bootstrap source/object/header binding missing')
    require(type(bytecode) is dict and bytecode.get('status') == 'compiled' and
            type(bytecode.get('classFiles')) is list and len(bytecode['classFiles']) == 1 and
            Path(bytecode['classFiles'][0].get('path', '')).name == 'Ps4JavaBootstrapProbe.class',
            'Direct source-built Java probe bytecode missing')
    io_build = build.get('libjavaIoBuild')
    require(type(io_build) is dict and type(io_build.get('adapter')) is dict,
            'Missing libjava descriptor adapter input')
    io_bound = {**io_build, 'adapter': {**io_build['adapter'],
                'nativeStatHeader': str(ROOT / 'native/openjdk/orbis_file_stat.h')}}
    history.tree([zero, inputs, bytecode, build.get('jvmOsObjects'), build.get('contextOverlay'),
                  build.get('jvmIdentityInputs'), build.get('fileMetadataInputs'), io_bound])
    if version in CANONICALIZER_VERSIONS:
        require(type(build.get('mainInputs')) is dict and type(build.get('zeroAddedReferences')) is list and
                len(build['zeroAddedReferences']) == (8 if version in ZIP_VERSIONS else 7 if version in GC_STRESS_VERSIONS else 6 if success else 5 if version == '1.25' else 3),
                version + ' main source and reference bindings missing')
        history.tree([build['mainInputs'], build['zeroAddedReferences']])
    report_path = history.verify(ROOT / 'artifacts/openjdk-zero-runtime-build.json', build.get('zeroBuildReportSha256'))
    require(same_json(read_json(report_path), zero), 'Copied Zero build receipt differs from package evidence')
    vm_startup = bind_vm_startup(zero, history, version, log) if version != '1.20' else None
    source = history.verify(inputs['source'], inputs['sourceSha256']).read_text(encoding='utf-8')
    semaphore = bind_semaphore_preflight(build, history, source, log) if version in SEMAPHORE_VERSIONS else None
    helpers = bind_helper_exports(build, history, version) if success else None
    gc_stress = bind_gc_stress(build, history, result, source, version) if version in GC_STRESS_VERSIONS else None
    zip_evidence = bind_zip_compression(build, history, result, source) if version in ZIP_VERSIONS else None
    nio_evidence = bind_native_metadata(build, history, cap['probes'].get('nioNativeMetadata'),
        result, log, read_json) if version == '1.29' else None
    pending = 'r->code=r->create_code=r->destroy_code=r->arithmetic_code=r->callback_code=r->thread_code=r->file_code'
    pending += '=r->gc_code=r->stress_code=r->zip_code=ENOSYS' if version in ZIP_VERSIONS else '=r->gc_code=r->stress_code=ENOSYS' if version in GC_STRESS_VERSIONS else '=ENOSYS'
    require(pending in source and
            source.index('r->create_code=JNI_CreateJavaVM(') < source.index('mark("Zero JNI_CreateJavaVM returned")'),
            'Pending sentinel/return semantics do not match hash-bound native source')
    if version != '1.20':
        require(source.index('r->create_code=JNI_CreateJavaVM(') < source.index('r->create_returned=1;') <
                source.index('mark("Zero JNI_CreateJavaVM returned")') and
                'char create_result[32]="null",destroy_result[32]="null";' in source and
                'if(r->create_returned)snprintf(create_result' in source and
                'if(r->destroy_returned)snprintf(destroy_result' in source,
                'Nullable create/destroy state does not match hash-bound serializer')
    for label, reference, relative in (
            ('image', zero['runtimeImage'], 'runtime/lib/modules'),
            ('jar', bytecode['archive'], 'runtime/ps4-java-bootstrap-probe.jar'),
            ('class', bytecode['classFiles'][0], 'runtime/Ps4JavaBootstrapProbe.class')):
        require(result[label + 'Sha256'] == reference['sha256'] and
                result[label + 'Bytes'] == reference['bytes'], 'Hardware input hash/bytes mismatch: ' + label)
        for base in (build_path.parent / 'package', Path(build.get('extractedDirectory', '')) / 'uroot'):
            path = base / relative
            require(path.stat().st_size == reference['bytes'] and digest(path) == reference['sha256'],
                    'Packaged/extracted runtime bytes changed: ' + label)
    require(type(ftp.get('schema')) is int and ftp['schema'] == 1 and
            ftp.get('evidence') == 'console-ftp-read' and ftp.get('status') == 'read_completed' and
            ftp.get('diagnosticsAppVersion') == version and same_json(ftp.get('capabilityIdentity'), identity) and
            same_json(ftp.get('probes'), cap['probes']) and
            (type(ftp.get('lastUsbExportCode')) is int and ftp['lastUsbExportCode'] == 0
             if success else ftp.get('lastUsbExportCode') is None),
            'FTP version/run/probes or incomplete-export binding mismatch')
    entries = ftp.get('files')
    require(type(entries) is list and [row.get('name') for row in entries] ==
            ['diagnostic.log', 'capabilities.json', 'boot-probe.log', 'mesa-probe.ppm', 'hs_err_zero.log'],
            'Retrieved crash file set is missing, duplicated, or unsafe')
    for row in entries[:4]:
        fields(row, ('name', 'bytes', 'sha256'), 'hardware FTP file')
        integer(row['bytes'], 'FTP bytes')
        path = directory / row['name']
        require(path.stat().st_size == row['bytes'] and digest(path) == sha(row['sha256']),
                'Retrieved hardware file changed: ' + row['name'])
    fatal, stale = None, None
    if version in ('1.24', '1.25'):
        require(ftp.get('remoteDirectory') == '/data/ps4java' and ftp.get('runHistory') is None,
                'Available fatal file must be retrieved from the flat ErrorFile location')
        fatal = bind_fatal_report(directory, entries[4], identity, version)
        main = build['mainInputs']
        main_text = history.verify(main['source'], main['sourceSha256']).read_text(encoding='utf-8')
        require('void mesaStage(const char* name) {stage(name);writeReport("/data/ps4java/capabilities.json");}' in main_text and
                'zeroCode=ps4jvm_zero_bootstrap_probe(&zeroReport,mesaStage);' in main_text,
                'Log-before-capabilities stage notification is not bound to delivered source')
    elif success:
        require(ftp.get('remoteDirectory') == '/data/ps4java' and ftp.get('runHistory') is None,
                'Shared stale ErrorFile must be retrieved from the flat location')
        prior = bind_fatal_report(directory, entries[4], {'runId': '1791485288191-73-1827376'}, '1.25')
        current = re.fullmatch(r'([0-9]+)-([0-9]+)-([0-9]+)', identity['runId'])
        require(current is not None and int(current[2]) != prior['header']['pid'] and
                int(current[1]) / 1000 > datetime.fromisoformat(prior['header']['time']).timestamp(),
                'Shared ErrorFile is not demonstrably older than the success run')
        stale = {'path': prior['path'], 'sha256': prior['sha256'], 'bytes': prior['bytes'],
            'remotePath': prior['remotePath'], 'reportedPid': prior['header']['pid'],
            'reportedTime': prior['header']['time'], 'reportedMessage': prior['header']['message'],
            'associatedPriorAppVersion': '1.25', 'associatedPriorRunId': prior['associatedRunId'],
            'currentRunId': identity['runId'], 'excludedFromCurrentOutcome': True,
            'reason': 'Exact 1.25 fatal bytes have a different pid and precede the successful ' + version + ' run; flat ErrorFile was not rewritten'}
    else:
        fields(entries[4], ('name', 'error'), 'missing JVM error file')
        require(entries[4]['error'] == '550 Requested action not taken. File unavailable.' and
                not (directory / 'hs_err_zero.log').exists(), 'Missing-error-log provenance contradicted')
    require(type(upload.get('schema')) is int and upload['schema'] == 1 and upload.get('appVersion') == version and
            upload.get('status') == 'uploaded_and_readback_verified' and upload.get('sha256') == package_sha and
            Path(upload.get('local', '')).resolve() == package_path and
            upload.get('remote') == delivery.get('remote') == '/data/pkg/PS4-Java-Diagnostics-' + version + '.pkg' and
            upload.get('endpoint') == ftp.get('endpoint') and type(upload.get('bytes')) is int and
            upload['bytes'] == delivery['packageBytes'], 'Upload/readback binding mismatch')
    emu_dir = emu_path.parent
    require(type(emu.get('schema')) is int and emu['schema'] == 1 and emu.get('evidence') == 'emulator-only' and
            emu.get('consoleValidated') is False and emu.get('status') == 'passed' and
            emu.get('naturalExit') is True and type(emu.get('exitCode')) is int and emu['exitCode'] == 0 and
            emu.get('zeroBootstrap') is True and Path(emu.get('runDirectory', '')).resolve() == emu_dir and
            emu.get('productionTargetSha256') == digest(build_path.parent / 'package/eboot.bin') and
            emu.get('targetSha256') == digest(emu_dir / 'target/package/eboot.bin'),
            'Emulator guard regression or executable binding mismatch')
    emu_cap_path, emu_log_path = (emu_dir / 'user/data/ps4java' / name for name in ('capabilities.json', 'diagnostic.log'))
    emu_cap, emu_log = read_json(emu_cap_path), emu_log_path.read_text(encoding='utf-8')
    emu_identity = validate_identity(emu_cap, emu_log, 'emulator-only', version)
    emu_result = emu_cap['probes'].get('jvmZeroBootstrap')
    validate_zero_result(emu_result, version)
    require(emu_result['attempted'] is True and emu_result['code'] == emu_result['createReturnCode'] == -1 and
            emu_result['runtimeStage'] == 5 and emu_result['signalCode'] == 92 and
            all(emu_result[key] is False for key in BOOL_FIELDS if key != 'attempted') and
            re.findall(r'^stage=Zero runtime gate ([0-9]+)$', emu_log, re.M) == [str(i) for i in range(1, 6)] and
            emu_log.count('stage=Zero JNI_CreateJavaVM returned\n') == 1 and
            emu_log.count('Zero JNI_CreateJavaVM returned: -1\n') == 1,
            'Emulator JNI failure/real return breadcrumb mismatch')
    if version != '1.20':
        require(emu_result['createReturned'] is True and emu_result['destroyAttempted'] is False and
                emu_result['destroyReturned'] is False and emu_result['destroyCode'] is None and
                all(emu_result[key] == 0 for key in VM_COUNTS) and
                all(emu_result[key] == ENOSYS for key in VM_CODES) and
                'stage=Zero VM phase ' not in emu_log and
                emu.get('checks', {}).get('zero_return_state_explicit') is True,
                'Emulator nullable return state or unexecuted VM phases mismatch')
    if version in CANONICALIZER_VERSIONS:
        require(all(emu_result[key] == ENOSYS for key in ('canonicalizerResolveCode',
                    'canonicalizerNativeErrno', 'canonicalizerAdapterCode')) and
                emu_result['canonicalizerModuleId'] == -1 and
                all(emu_result[key] == 0 for key in CANONICALIZER_COUNTS) and
                all(emu_result[key] is False for key in CANONICALIZER_BOOLS),
                'Emulator gate rejection cannot claim canonicalizer execution')
    if version in GC_STRESS_VERSIONS:
        require(all(emu_result[key] is False for key in GC_STRESS_BOOLS) and
                all(emu_result[key] == ENOSYS for key in GC_STRESS_CODES) and
                all(emu_result[key] == 0 for key in GC_STRESS_COUNTS),
                'Emulator gate rejection cannot claim GC/stress invocation or success')
    if version in ZIP_VERSIONS:
        require(all(emu_result[key] is False for key in ZIP_BOOLS) and emu_result['zipCode'] == ENOSYS and
                emu_result['zipResult'] == 0 and emu.get('checks', {}).get('zero_no_false_zip_claim') is True,
                'Emulator gate rejection cannot claim ZIP invocation, return or compression')
    for key in (*HASH_FIELDS, 'imageBytes', 'jarBytes', 'classBytes', 'probeLoading'):
        require(same_json(emu_result[key], result[key]), 'Emulator input binding mismatch: ' + key)
    for key in ('report_identity_matches_log', 'zero_source_image_verified', 'zero_probe_jar_verified',
                'zero_direct_class_verified', 'zero_native_bindings_registered',
                'zero_emulator_signal_gate_rejected', 'zero_no_false_java_claim',
                'zero_gate_breadcrumb_saved', 'java_remains_unavailable',
                'mesa_native_play_stays_locked', 'shell_exit_requested', 'emulator_closed_successfully'):
        require(emu.get('checks', {}).get(key) is True, 'Emulator regression check missing: ' + key)
    crash_provenance = {**review, 'ceCodeTranscribed': review.get('ceCodeTranscribed'), 'debugCoreDumpAvailable': False,
                        'jvmErrorLogAvailable': fatal is not None, 'jvmErrorLogFtpError': None if fatal or success else entries[4]['error'],
                        'crashCauseEstablished': False}
    if fatal:
        crash_provenance.update(fatalReport=fatal, immediateFatalConditionEstablished=True,
            immediateFatalCondition='VMThread semaphore initialization guarantee failed with ENOSPC',
            underlyingErrnoCauseEstablished=False, faultingPcEstablished=False)
        if version == '1.25':
            crash_provenance.update(immediateFatalCondition='JNU_NewStringPlatform missing during internal Java bootstrap',
                bootstrapInternalJavaFramesObserved=True, userJavaProbeExecuted=False,
                fullJavaCompatibilityEstablished=False)
    bindings = {'schema': 1, 'appVersion': version, 'titleId': TITLE, 'target': 'base PS4',
        'firmware': '11.00', 'runId': identity['runId'], 'sourceDirectory': str(directory),
        'package': str(package_path), 'packageSha256': package_sha, 'packageBytes': delivery['packageBytes'],
        'capabilitiesSha256': digest(cap_path), 'diagnosticLogSha256': digest(log_path),
        'ftpReportSha256': digest(ftp_path), 'deliveryReceipt': str(delivery_path),
        'deliveryReceiptSha256': digest(delivery_path), 'buildEvidence': str(build_path),
        'buildEvidenceSha256': digest(build_path), 'verifiedUpload': upload,
        'verifiedUploadPath': str(upload_path), 'verifiedUploadSha256': digest(upload_path),
        'preservationIndex': str(history.index_path), 'preservationIndexSha256': preservation_sha,
        'historicalInputsScope': 'Copied bytes prove the delivered ' + version + ' build only; no assertion about current source',
        'emulatorEvidence': {'evidence': 'emulator-only', 'report': str(emu_path),
            'reportSha256': digest(emu_path), 'runId': emu_identity['runId'],
            'capabilitiesSha256': digest(emu_cap_path), 'diagnosticLogSha256': digest(emu_log_path),
            'productionTargetSha256': emu['productionTargetSha256'], 'targetSha256': emu['targetSha256'],
            'status': 'guard_regressions_passed', 'jniCreateReturned': True, 'jniCreateReturnCode': -1,
            'runtimeStage': 5, 'javaExecuted': False, 'consoleValidated': False},
        'jniInvocationAttempted': True, 'jniInvocationReturned': success,
        'jniVmCreated': success, 'javaExecuted': success, 'nativePlay': False,
        'crashProvenance': crash_provenance}
    if success:
        bindings.pop('crashProvenance')
        bindings.update(successProvenance=review, staleFatalEvidence=stale,
            gcCollectionProven=version in GC_STRESS_VERSIONS, fullJavaCompatibilityEstablished=False, minecraftCompatible=False)
    if run_history_directory is not None:
        require(version in CANONICALIZER_VERSIONS, 'Retained-run evidence is unsupported for this version')
        bindings['runHistoryEvidence'] = bind_run_history(run_history_directory, identity,
            bindings['capabilitiesSha256'], bindings['diagnosticLogSha256'], ftp['endpoint'], version)
    if version in METASPACE_VERSIONS:
        require(run_history_directory is not None, version +
                (' snapshot lag' if version == '1.24' else ' crash') +
                ' requires independent exact retained-run retrieval')
    if semaphore:
        bindings['semaphorePreflightEvidence'] = semaphore
    if helpers:
        bindings['helperExportsEvidence'] = helpers
    if gc_stress:
        bindings.update(gcStressEvidence=gc_stress, stressSynchronizationProven=True)
    if zip_evidence:
        bindings.update(zipCompressionEvidence=zip_evidence, zipCompressionProven=True,
            javaJarClasspathVerified=False, javaNioMetadataVerified=False, zipDirectBufferExecutionConfirmed=False,
            lwjglJavaCompatibilityEstablished=False)
    if nio_evidence:
        bindings.update(nioNativeMetadataEvidence=nio_evidence, nativeFileIdentityVerified=True)
    receipt = {**bindings, 'files': entries, 'consoleTested': True, 'status': outcomes['status'],
        'diagnostics': {'launch': 'entered_native_probes_then_crashed', 'dashboard': 'not_reached',
            'probes': cap['probes'], 'zeroBootstrap': outcomes, 'usbExport': 'not_reached',
            'exit': 'crash; no clean exit evidenced'}, 'reviewedCleanExit': False}
    if success:
        receipt.update(diagnostics={'launch': 'jni_java_probes_passed_then_dashboard', 'dashboard': 'reached',
            'probes': cap['probes'], 'zeroBootstrap': outcomes, 'usbExport': 'passed',
            'exit': 'shell exit requested; user confirmed normal home-screen return'}, reviewedCleanExit=True)
    component = {**bindings, 'inputs': inputs, 'zeroBuild': zero, 'probeBytecode': bytecode,
        'result': result, 'outcomes': outcomes, 'consoleTested': True,
        'verifiedInputFiles': [{'path': str(path), 'sha256': value} for path, value in history.verified.items()],
        'scope': 'Actual PS4 trace passed runtime os::init_2 gates 1\u201310 and then stopped during JNI_CreateJavaVM. No JNI return, VM, Java or game success.'}
    if version != '1.20':
        component['vmStartupEvidence'] = vm_startup
        component['scope'] = ('Actual PS4 os::init_2 gates 1\u201310 and vm_init_globals phases 200\u2013215 completed; '
            'last durable VM phase406 is classLoader_init1_begin without phase407. JNI create/destroy return codes '
            'are explicitly null; no faulting PC, returned VM, Java or game success established.')
    if version in CANONICALIZER_VERSIONS:
        component['mainInputs'] = build['mainInputs']
        component['zeroAddedReferences'] = build['zeroAddedReferences']
        component['scope'] = ('Actual PS4 ClassLoader initialization returned at phase407 and startup continued '
            'through phase415 to universe_init_begin phase460, without phase461. Native canonicalizer lookup '
            'returned ENOENT with zero native path calls and unavailable native errno. JNI create/destroy '
            'return codes are null; no faulting PC, crash cause, returned VM, Java or game success established.')
    if version == '1.23':
        component['scope'] = ('Actual PS4 ClassLoader initialization returned at phase407; GenCollectedHeap '
            'initialization reached its JNI_OK return and Universe heap/TLAB initialization returned. Startup '
            'then entered Metaspace global initialization at phase720 without phase721. No JNI_CreateJavaVM '
            'return, VM/environment, Java bytecode, GC execution or native path-resolution success established.')
    if version == '1.24':
        component['scope'] = ('Actual PS4 Metaspace global initialization, universe_init and init_globals returned. '
            'VMThread startup returned at phase137, and the main-thread log reached vm_info_property_begin phase138; '
            'capabilities remained at phase137 because the next stage snapshot was not written before a concurrent fatal. '
            'The separately retrieved flat ErrorFile reports a VMThread semaphore initialization guarantee failure '
            'with ENOSPC at semaphore_posix.cpp:45. It is associated by exact hash, process and time, and was unavailable '
            'in the retained-run folder. No JNI create/destroy return, VM/environment, Java execution, GC execution, '
            'native path-resolution success or faulting PC established.')
    if version == '1.25':
        component['scope'] = ('Actual PS4 passed eight native semaphore preflight cases before JNI creation. '
            'Metaspace, universe_init and init_globals returned; VMThread startup and VM-info update returned. '
            'Log and capabilities agree at Java class initialization begin phase140. The independently retrieved '
            'flat ErrorFile reports JNU_NewStringPlatform missing at javaClasses.cpp:427 on main JavaThread, '
            'with internal SystemProps/System.initPhase1 bootstrap frames. JNI_CreateJavaVM did not return and '
            'the user arithmetic, callback, thread/allocation and file probes were not executed. No returned VM/environment, '
            'user Java probe, complete Java compatibility, GC execution, game success or faulting PC established.')
    if success:
        component['scope'] = ('Actual PS4 JNI_CreateJavaVM returned JNI_OK with VM/environment, followed by exact '
            'user Java arithmetic, JNI callback, Java thread/allocation and Java file-I/O results. DestroyJavaVM returned JNI_OK, '
            'the dashboard and USB export were reached, and the user confirmed normal home-screen return after the shell-exit request. '
            'The shared flat 1.25 fatal file is explicitly excluded. GC collection, native realpath, full Java17 compatibility, '
            'Minecraft compatibility and native gameplay remain unproven.')
        if version in GC_STRESS_VERSIONS:
            component['scope'] = ('Actual PS4 JNI/Java baseline probes passed, followed by requested and observed weak-reference '
                'collection with the referent cleared and a strong sentinel preserved, and bounded four-worker wait/notify '
                'turn-taking with 256 serialized typed JNI callbacks, mask15 and zero callback errors. DestroyJavaVM returned JNI_OK, '
                'the dashboard/export completed, and the user confirmed normal home-screen return. Exact frozen Java/native source '
                'and ten desktop JNI cases bind the stage contracts. The shared flat 1.25 fatal is excluded. Simultaneous JNI callbacks, '
                'native realpath, full Java17/Minecraft compatibility and native gameplay remain unproven.')
    if version in ZIP_VERSIONS:
        component['scope'] = ('Actual PS4 JNI/Java baseline, requested and observed weak-reference GC, and bounded four-worker '
            'serialized JNI stress passed, followed by seven array-only CRC32/Adler32 and wrapped/raw/dictionary DEFLATE checks, '
            'native reset/end and malformed-byte rejection returning 127. DestroyJavaVM returned JNI_OK and the user confirmed '
            'dashboard and normal Circle home-screen exit. Frozen source, 246 bindings and separate PC references bind these '
            'stage proofs. The stale flat 1.25 fatal is excluded. Console direct-buffer compression, JAR classpath loading, '
            'Java NIO metadata, native realpath, full Java17, LWJGL Java, Minecraft and native gameplay remain unproven.')
    return receipt, component


def write_receipts(output_directory, receipt, component):
    directory = Path(output_directory)
    directory.mkdir(parents=True, exist_ok=True)
    version = receipt.get('appVersion')
    require(version in VERSIONS and component.get('appVersion') == version, 'Receipt output version mismatch')
    component_name = 'openjdk-zero-bootstrap-console' + ('-' + version if version != '1.20' else '') + '.json'
    if version in SUCCESS_VERSIONS:
        require(receipt.get('status') == component.get('outcomes', {}).get('status') == 'passed_jni_java_and_clean_exit',
                version + ' output requires strict success receipts')
    paths = [directory / ('console-launch-' + version + ('-success' if version in SUCCESS_VERSIONS else '-crash') + '.json'),
             directory / component_name]
    if any(path.exists() for path in paths):
        raise FileExistsError('Historical crash receipts are immutable')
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
        for path in created:
            path.unlink()
        raise
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--delivery', required=True, type=Path)
    parser.add_argument('--preservation-index', required=True, type=Path)
    parser.add_argument('--preservation-sha256', required=True)
    parser.add_argument('--version', choices=VERSIONS, default=VERSION)
    parser.add_argument('--reviewed-user-crash-screen', action='store_true')
    parser.add_argument('--reviewed-user-crash-report', action='store_true')
    parser.add_argument('--reviewed-user-dashboard', action='store_true')
    parser.add_argument('--reviewed-user-clean-exit', action='store_true')
    parser.add_argument('--user-reported-ce-code')
    parser.add_argument('--run-history-directory', type=Path)
    args = parser.parse_args(argv)
    review = {'reviewedCrashScreen': args.reviewed_user_crash_screen,
              'source': 'user-supplied PS4 CE error screenshot', 'screenshotFileSaved': False}
    if args.version in SUCCESS_VERSIONS:
        require(not args.reviewed_user_crash_screen and not args.reviewed_user_crash_report and
                args.user_reported_ce_code is None, 'Success cannot claim crash or CE provenance')
        review = {'reviewedUserDashboard': args.reviewed_user_dashboard, 'reviewedUserCleanExit': args.reviewed_user_clean_exit,
                  'source': 'user_reported_dashboard_and_normal_return', 'screenshotFileSaved': False}
    elif args.version == '1.21':
        review = {'reviewedUserCrashReport': args.reviewed_user_crash_report, 'source': 'user_reported_ce_code',
                  'screenshotFileSaved': False, 'ceCodeTranscribed': args.user_reported_ce_code}
    elif args.version in CANONICALIZER_VERSIONS:
        review = {'reviewedUserCrashReport': args.reviewed_user_crash_report, 'source': 'user_reported_crash',
                  'screenshotFileSaved': False, 'ceCodeTranscribed': args.user_reported_ce_code}
    receipt, component = build_receipts(args.directory, args.delivery, args.preservation_index,
                                        args.preservation_sha256, review, args.version, args.run_history_directory)
    paths = write_receipts(ROOT / 'artifacts', receipt, component)
    print(json.dumps({'receipt': str(paths[0]), 'componentReceipt': str(paths[1]),
                      'runId': receipt['runId'], 'outcomes': component['outcomes']}))


if __name__ == '__main__':
    main()
