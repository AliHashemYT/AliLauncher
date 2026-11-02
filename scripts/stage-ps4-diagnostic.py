"""Stage the validated diagnostic PKG; never install or launch it remotely."""
import argparse
from datetime import datetime
from ftplib import FTP, error_perm
import hashlib
import json
from pathlib import Path


def validate_zero_zip_inputs(root, zero, bytecode, stress, zip_reference=None):
    """Validate local ZIP inputs; desktop evidence does not establish console ZIP support."""
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def number(value, expected):
        return type(value) is int and value == expected

    def bound(item):
        require(isinstance(item, dict) and isinstance(item.get('path'), str)
                and isinstance(item.get('sha256'), str) and len(item['sha256']) == 64,
                'ZIP input needs a path and SHA256')
        require(hashlib.sha256(Path(item['path']).read_bytes()).hexdigest() == item['sha256'],
                'ZIP input changed: ' + item['path'])

    def same(left, right):
        bound(left)
        bound(right)
        require(Path(left['path']).resolve() == Path(right['path']).resolve()
                and left['sha256'] == right['sha256'], 'ZIP build/reference binding differs')

    bound(zero['zipBuildReport'])
    zip_build = json.loads(Path(zero['zipBuildReport']['path']).read_text(encoding='utf-8-sig'))
    if zip_reference is None:
        zip_reference = json.loads((root / 'artifacts/libzip-native-reference.json').read_text(encoding='utf-8'))
    require(zip_build.get('status') == 'compiled_and_strict_linked'
            and zip_build.get('staticNative') is True and zip_build.get('upstreamBodiesPreserved') is True
            and number(zip_build['strictLink'].get('exitCode'), 0), 'Pinned static libzip strict link must pass')
    same(zip_reference['buildReport'], zero['zipBuildReport'])
    same(zip_reference['targetArchive'], zero['zipArchive'])
    same(zip_build['archive'], zero['zipArchive'])
    same(zip_reference['targetCandidate'], zip_build['candidate'])
    same(zip_build['externalZlibArchive'], zero['zipZlibArchive'])
    expected = {'Java_java_util_zip_' + cls + '_' + method
                for cls, methods in {
                    'Adler32': ('update', 'updateBytes', 'updateByteBuffer'),
                    'CRC32': ('update', 'updateBytes0', 'updateByteBuffer0'),
                    'Deflater': ('init', 'setDictionary', 'setDictionaryBuffer', 'deflateBytesBytes',
                                 'deflateBytesBuffer', 'deflateBufferBytes', 'deflateBufferBuffer',
                                 'getAdler', 'reset', 'end'),
                    'Inflater': ('initIDs', 'init', 'setDictionary', 'setDictionaryBuffer',
                                 'inflateBytesBytes', 'inflateBytesBuffer', 'inflateBufferBytes',
                                 'inflateBufferBuffer', 'getAdler', 'reset', 'end'),
                }.items() for method in methods}
    symbols = zip_build['jniExports']
    table = zero['builtinTable']
    require(len(symbols) == 27 and set(symbols) == expected
            and number(table.get('symbolCount'), 246) and len(table['symbols']) == 246
            and len(set(table['symbols'])) == 246
            and set(table['zipSymbols']) == expected | {'JNI_OnLoad_zip'}
            and len(table['zipSymbols']) == 28
            and expected | {'JNI_OnLoad_zip'} <= set(table['symbols'])
            and {'JNI_OnLoad_zip', 'ZIP_InflateFully'} <= set(zip_build['nativeExports']),
            'Expected exactly 246 static bindings and 27 ZIP JNI wrappers plus OnLoad')
    integration = zero['zipIntegration']
    require(number(integration.get('jniBindings'), 27)
            and integration.get('staticOnLoad') == 'JNI_OnLoad_zip'
            and all(integration.get(key) is False for key in ('jniExecuted', 'consoleTested', 'javaJarClasspathVerified'))
            and integration['generatedHeaders'] == zip_build['generatedHeaders'],
            'ZIP integration must bind static headers without console or JAR claims')
    bindings = zip_reference['jniBindings']
    require(len(bindings) == 27 and {item['symbol'] for item in bindings} == expected
            and all(item['symbol'] == 'Java_' + item['class'].replace('/', '_') + '_' + item['method']
                    and isinstance(item.get('signature'), str) and item['signature'].startswith('(')
                    for item in bindings), 'Desktop ZIP reference must cover exactly the actual JNI wrappers')
    flags = ('all27ActualJniWrappersExecuted', 'arrayAndDirectBufferCombinationsVerified',
             'wrappedAndRawDeflateVerified', 'dictionaryRoundTripAndWrongDictionaryVerified',
             'malformedAndTruncatedStreamsRejected', 'allInitializedNativeStreamsEnded',
             'explicitDoubleEndIdempotent', 'actualStaticOnLoadVersionVerified',
             'rejectedJniSignatureVerified', 'allBoundInputsUnchangedAfterTests')
    execution = zip_reference['actualExecution']
    calls = execution['nativeCalls']
    require(zip_reference.get('status') == 'passed' and all(zip_reference.get(flag) is True for flag in flags)
            and all(zip_reference.get(key) is False for key in ('consoleTested', 'targetJniExecuted'))
            and execution.get('status') == 'passed'
            and all(number(execution.get(key), value) for key, value in
                    (('createCode', 0), ('destroyCode', 0), ('javaResult', 17),
                     ('streamsInitialized', 27), ('streamsEnded', 27), ('nativeZipCases', 7)))
            and set(calls) == expected and all(type(value) is int and value > 0 for value in calls.values())
            and zip_reference['rejectedSignature'].get('signatureRejected') is True
            and number(zip_reference['rejectedSignature'].get('destroyCode'), 0),
            'Desktop ZIP checks must execute all 27 wrappers and close all streams and the VM')
    dependency = zero['jimageZipDependency']
    members = dependency['preservedMembers']
    require(dependency.get('removedMember') == 'zip_inflate.o'
            and dependency.get('replacementExport') == 'ZIP_InflateFully'
            and number(zero['jimageArchive'].get('members'), 6)
            and number(dependency['baselineSafeArchive'].get('members'), 7)
            and len(members) == 6 and len({Path(item['path']).name for item in members}) == 6
            and all(Path(item['path']).name != 'zip_inflate.o' for item in members)
            and Path(zero['jimageArchive']['path']).resolve() != Path(dependency['baselineSafeArchive']['path']).resolve(),
            'jimage must preserve six objects while using the real libzip inflate export')
    same(dependency['replacementLibrary'], zero['zipArchive'])
    for item in (zero['jimageArchive'], dependency['baselineSafeArchive'], *members,
                 *zip_build['inputs'], *zip_reference['inputs'], *integration['generatedHeaders']):
        bound(item)
    policy = bytecode['zipProofPolicy']
    require(number(bytecode.get('expectedZipRoundTripReturn'), 127)
            and bytecode['methods'].get('runZipRoundTrip') == '()I'
            and all(number(policy.get(key), value) for key, value in
                    (('payloadBytes', 4096), ('maximumStepsPerStream', 16), ('repetitionsPerStream', 2)))
            and policy.get('checks') == ['CRC32 array and byte/reset', 'Adler32 array and byte/reset',
                                         'zlib wrapper roundtrip', 'raw DEFLATE roundtrip',
                                         'preset dictionary roundtrip', 'native reset and end', 'malformed bytes rejected']
            and all(policy.get(key) is False for key in ('jarClasspathLoaded', 'javaNioMetadataVerified')),
            'Console ZIP probe must keep the bounded seven-check array-only policy')
    for item in (bytecode['source'], bytecode['builder'], bytecode['archive'], *bytecode['classFiles']):
        bound(item)
    require(number(stress.get('expectedZipRoundTripReturn'), 127)
            and type(stress.get('failureCasesPassed')) is int and stress['failureCasesPassed'] >= 11
            and len(stress['cases']) >= 12
            and stress.get('actualJavaZipChecksOnDesktop') is True
            and stress.get('zipFailureRejectedAndVmDestroyed') is True,
            'Desktop Java ZIP checks need successful execution and both rejected ZIP cases')
    for name in ('success', 'zip_bad_result', 'zip_bad_crc'):
        result = stress['cases'][name]['jvmZeroBootstrap']
        require(all(result.get(key) is True for key in ('zipAttempted', 'zipReturned', 'destroyAttempted', 'destroyReturned'))
                and number(result.get('destroyCode'), 0)
                and all(result.get(key) is False for key in ('javaJarClasspathVerified', 'javaNioMetadataVerified')),
                'Desktop ZIP case must close the VM without JAR or NIO claims')
        require((number(result.get('zipCode'), 0) and number(result.get('zipResult'), 127)
                 and result.get('zipCompressionProven') is True) if name == 'success' else
                (number(result.get('zipCode'), 134) and result.get('zipCompressionProven') is False),
                'Desktop ZIP result does not match the positive or rejected case')


def validate_nio_native_inputs(root, evidence):
    def require(value, message):
        if not value: raise ValueError(message)
    def number(value, expected):
        return type(value) is int and value == expected
    def bound(item):
        require(isinstance(item,dict) and type(item.get('path')) is str and type(item.get('sha256')) is str,
                'NIO input binding missing')
        require(hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256'],'NIO input hash changed')
    def same(left, right):
        bound(left); bound(right)
        return Path(left['path']).resolve() == Path(right['path']).resolve() and left['sha256'] == right['sha256']
    require(evidence.get('appVersion')=='1.29' and evidence.get('nioNativeMetadataProbe') is True,
            'Expected native metadata diagnostic 1.29')
    native=evidence['nioMetadataInputs']
    require(native.get('jniExecuted') is False and native.get('javaNioMetadataVerified') is False,
            'Native metadata package cannot claim Java NIO execution')
    for key in ('source','header','object'):
        bound({'path':native[key],'sha256':native[key+'Sha256']})
    for key in ('backendSource','backendObject','reference','targetBuild'):bound(native[key])
    build=json.loads(Path(native['targetBuild']['path']).read_text())
    pc=json.loads(Path(native['reference']['path']).read_text())
    require(build.get('status')=='compiled_and_strict_linked' and build.get('sourceCommit')=='4393b4c31a406bdf46aea1c092c1828846a5b962'
            and build.get('currentDirectoryBackendAvailable') is False,'Unverified NIO target build')
    require(pc.get('status')=='passed' and number(pc.get('pinnedAttributeFieldsVerified'),14) and
            pc.get('nativeIdentityProbeAndFormatterVerified') is True and
            pc.get('actualDesktopJniExecuted') is True and pc.get('javaFileKeyEqualityVerifiedWithInjectedStat') is True and
            number(pc.get('actualCreateCode'),0) and number(pc.get('actualDestroyCode'),0) and
            pc.get('consoleTested') is False and pc.get('targetJniExecuted') is False and
            pc.get('fileKeyIdentityHardwareVerified') is False and pc.get('injectedKernelStat') is True and
            same(pc.get('buildReport'),native['targetBuild']),'NIO PC reference or scope mismatch')
    require(pc['consoleProbeSource']=={'path':native['source'],'sha256':native['sourceSha256']} and
            pc['consoleProbeHeader']=={'path':native['header'],'sha256':native['headerSha256']},'NIO probe differs from tested source')
    unit=next(unit for unit in build['units'] if Path(unit['source']['path']).name=='orbis_metadata.cpp')
    require(unit['source']==native['backendSource'] and unit['object']==native['backendObject'],'Wrong packaged NIO backend')
    for row in pc['inputs']:bound(row)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--host')
parser.add_argument('--validate-zero-zip-inputs', action='store_true', help='Validate local 1.28 ZIP inputs and exit without FTP')
parser.add_argument('--port', type=int, default=2121)
parser.add_argument('--runtime-dependencies', action='store_true')
parser.add_argument('--mesa-probe', action='store_true')
parser.add_argument('--lwjgl-core-probe', action='store_true')
parser.add_argument('--jvm-foundation-probe', action='store_true')
parser.add_argument('--jvm-os-probe', action='store_true')
parser.add_argument('--jvm-context-probe', action='store_true')
parser.add_argument('--jvm-module-probe', action='store_true')
parser.add_argument('--libjava-io-probe', action='store_true')
parser.add_argument('--jvm-protection-probe', action='store_true')
parser.add_argument('--jvm-identity-probe', action='store_true')
parser.add_argument('--file-metadata-probe', action='store_true')
parser.add_argument('--jvm-bootstrap-probe', action='store_true')
parser.add_argument('--embedded-preflight', action='store_true')
parser.add_argument('--zero-bootstrap', action='store_true')
parser.add_argument('--build-directory', type=Path)
parser.add_argument('--emulator-report', type=Path)
args = parser.parse_args()
if args.validate_zero_zip_inputs:
    local_root = Path(__file__).resolve().parents[1]
    reports = [json.loads((local_root / 'artifacts' / name).read_text(encoding='utf-8-sig'))
               for name in ('openjdk-zero-runtime-build.json', 'openjdk-runtime-image-bootstrap-probe.json',
                            'openjdk-zero-java-stress-reference.json')]
    validate_zero_zip_inputs(local_root, *reports)
    print('Local 1.28 ZIP input bindings passed; console ZIP remains unverified.')
    raise SystemExit(0)
if not args.host:
    parser.error('--host is required for staging')
if args.zero_bootstrap:
    args.file_metadata_probe = True
if args.embedded_preflight:
    args.file_metadata_probe = True
if args.jvm_bootstrap_probe:
    args.file_metadata_probe = True
if args.file_metadata_probe:
    args.jvm_identity_probe = True
if args.jvm_identity_probe:
    args.jvm_protection_probe = True
if args.jvm_protection_probe:
    args.libjava_io_probe = True
if args.libjava_io_probe:
    args.jvm_module_probe = True
if args.jvm_module_probe:
    args.jvm_context_probe = True
if args.jvm_context_probe:
    args.jvm_os_probe = True
if args.jvm_os_probe:
    args.jvm_foundation_probe = True
if args.jvm_foundation_probe:
    args.lwjgl_core_probe = True
root = Path(__file__).resolve().parents[1]
build = root / ('build/ps4-jni-bootstrap' if args.jvm_bootstrap_probe else 'build/ps4-file-metadata' if args.file_metadata_probe else 'build/ps4-jvm-identity' if args.jvm_identity_probe else 'build/ps4-jvm-protection' if args.jvm_protection_probe else 'build/ps4-libjava-io' if args.libjava_io_probe else 'build/ps4-jvm-module-context' if args.jvm_module_probe else 'build/ps4-jvm-context' if args.jvm_context_probe else 'build/ps4-jvm-os' if args.jvm_os_probe else 'build/ps4-jvm-foundation' if args.jvm_foundation_probe else 'build/ps4-lwjgl' if args.lwjgl_core_probe else 'build/ps4-mesa' if args.mesa_probe else 'build/ps4-runtime' if args.runtime_dependencies else 'build/ps4')
if args.build_directory:
    build=args.build_directory.resolve()
evidence = json.loads((build / 'build-evidence.json').read_text(encoding='utf-8-sig'))
structure = json.loads((build / 'artifact-structure.json').read_text(encoding='utf-8'))
if evidence['packageValidation'] != 'passed' or structure['status'] != 'passed':
    raise ValueError('Package validation and structural checks must pass before upload')
if len(structure['package_stage']['extracted_files']) < 6:
    raise ValueError('Package extraction checks are incomplete')
package = build / evidence['pkg']
expected = hashlib.sha256(package.read_bytes()).hexdigest()
if expected != evidence['sha256']:
    raise ValueError('Local package SHA256 differs from its build report')
if args.zero_bootstrap:
    if evidence.get('zeroBootstrap') is not True or evidence.get('appVersion') not in ('1.28','1.29'):
        raise ValueError('Expected source-built Zero startup diagnostic')
    if evidence.get('appVersion')=='1.29':validate_nio_native_inputs(root,evidence)
    main=evidence['mainInputs']
    for key in ('source','object','builder'):
        if hashlib.sha256(Path(main[key]).read_bytes()).hexdigest()!=main[key+'Sha256']:
            raise ValueError('Diagnostic entry source/object/builder changed')
    if '-DPS4JAVA_ZERO_BOOTSTRAP=1' not in main['defines']:
        raise ValueError('Diagnostic entry is missing the Zero bootstrap define')
    zero=evidence['zeroBuild']
    if zero.get('status')!='compiled_and_strict_linked':
        raise ValueError('Zero strict link must pass')
    added=evidence['zeroAddedReferences']
    required={'openjdk-zero-class-loader-reference.json','openjdk-zero-realpath-reference.json','ps4-run-history-reference.json','openjdk-zero-semaphore-reference.json','openjdk-zero-semaphore-preflight-reference.json','openjdk-zero-helper-exports-reference.json','openjdk-zero-java-stress-reference.json','libzip-native-reference.json'}
    if {Path(item['path']).name for item in added}!=required or len(added)!=len(required):
        raise ValueError('Canonicalizer and retained-run reference receipts are required')
    for item in added:
        if Path(item['path']).resolve() != (root/'artifacts'/Path(item['path']).name).resolve():
            raise ValueError('Zero reference receipt must be the exact local packaged input')
        if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Canonicalizer/history receipt changed after packaging')
    loader=json.loads((root/'artifacts/openjdk-zero-class-loader-reference.json').read_text())
    native_path=json.loads((root/'artifacts/openjdk-zero-realpath-reference.json').read_text())
    history=json.loads((root/'artifacts/ps4-run-history-reference.json').read_text())
    semaphore=json.loads((root/'artifacts/openjdk-zero-semaphore-reference.json').read_text())
    sem_preflight=json.loads((root/'artifacts/openjdk-zero-semaphore-preflight-reference.json').read_text())
    helpers=json.loads((root/'artifacts/openjdk-zero-helper-exports-reference.json').read_text())
    stress=json.loads((root/'artifacts/openjdk-zero-java-stress-reference.json').read_text())
    bytecode=evidence['probeBytecode']
    native=evidence['zeroInputs']
    validate_zero_zip_inputs(root, zero, bytecode, stress)
    stress_flags=('baselineFourMethodResultsPreserved','manualFakeGcRejected','actualGcCollectionObservedOnDesktop',
                 'actualJniCallbacksFromFourJavaWorkersOnDesktop','actualProductionCallbackBodiesExecutedOnDesktop',
                 'actualPostCreateControlFlowExecutedOnDesktop','failureStopsLaterStagesAndDestroysVm',
                 'allStressWorkersJoinedOnSuccessAndFailure','rejectedStressJniSignatureVerified',
                 'partialNativeCallbackCoverageRejected','sourceBuiltProbeBytecodeExecutedOnDesktop',
                 'nativeStressCountersAtomic','allBoundInputsUnchangedAfterTests',
                 'coordinatorCancellationDuringNativeCallbackVerified','heldMonitorRegressionReproduced',
                 'noNonDaemonStressWorkersOnFailure','actualJavaZipChecksOnDesktop','zipFailureRejectedAndVmDestroyed')
    if (stress.get('status')!='passed' or stress.get('failureCasesPassed',0)<11
            or len(stress.get('cases',{}))<12 or stress.get('expectedZipRoundTripReturn')!=127
            or stress.get('expectedGcProofReturn')!=7 or stress.get('expectedStressReturn')!=1108823318528
            or stress.get('expectedStressCallbackCalls')!=256 or stress.get('expectedStressCallbackThreadMask')!=15
            or stress.get('consoleTested') is not False or stress.get('orbisRuntimeCompatible') is not False
            or any(stress.get(flag) is not True for flag in stress_flags)
            or stress['executedProbeBuildReport']['sha256']!=hashlib.sha256((root/'artifacts/openjdk-runtime-image-bootstrap-probe.json').read_bytes()).hexdigest()
            or stress['executedProbeArchive']['sha256']!=bytecode['archive']['sha256']
            or stress['executedProbeClass']['sha256']!=bytecode['classFiles'][0]['sha256']
            or stress['nativeProbeSource']['sha256']!=native['sourceSha256']
            or stress['nativeProbeHeader']['sha256']!=native['headerSha256']):
        raise ValueError('GC/JNI stress checks must bind the actual packaged bytecode and native stage implementation')
    for item in stress['inputs']:
        if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('GC/JNI stress test input changed after packaging')
    if (helpers.get('status')!='passed' or helpers['buildReport']['sha256']!=evidence['zeroBuildReportSha256']
            or helpers.get('registryBoundaryChecksPassed',0)<256 or helpers.get('oldMissingHelpersReproduced')!=2
            or helpers.get('helperExports')!=['JNU_NewStringPlatform','GetStringPlatformChars']
            or helpers['productionRegistry']!=zero['builtinRegistry'] or helpers['productionCandidate']!=zero['candidate']
            or any(helpers.get(flag) is not True for flag in ('fullPinnedJniUtilBodyPreserved','actualLibjavaAndCandidateDefineHelpers','auxiliaryExportsSeparatedFromJniTable','allBoundInputsVerifiedAfterTests'))
            or not helpers.get('integrationChecks') or any(value is not True for value in helpers['integrationChecks'].values())):
        raise ValueError('Typed helper lookup tests do not bind the actual linked libjava implementation')
    for item in helpers['inputs']:
        if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Helper lookup input changed')
    if (semaphore.get('status')!='passed_pc_mock_real_sdk_and_production_integration'
            or semaphore.get('caseGroups',0)<14
            or semaphore['buildReport']['sha256']!=evidence['zeroBuildReportSha256']
            or semaphore['productionAdapter']!=zero['semaphoreAdapter']
            or semaphore['productionCandidate']!=zero['candidate']
            or not semaphore.get('integrationChecks')
            or any(value is not True for value in semaphore['integrationChecks'].values())):
        raise ValueError('Semaphore tests do not bind the compiled HotSpot integration')
    if (sem_preflight.get('status')!='passed' or sem_preflight.get('completedCases',0)<13
            or sem_preflight.get('successCaseMarkers')!=8
            or sem_preflight.get('preJniFailureGateVerified') is not True):
        raise ValueError('Pre-JNI semaphore failure/cleanup checks did not pass')
    for item in semaphore['inputs']+sem_preflight['inputs']:
        if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Semaphore test input changed')
    if (loader.get('status')!='passed' or loader['buildReport']['sha256']!=evidence['zeroBuildReportSha256']
            or loader.get('boundaryChecksPassed',0)<11 or not loader.get('originalFailureReproduced')
            or not loader.get('loaderRelocationToActualExportVerified')):
        raise ValueError('ClassLoader reference does not bind the compiled fix')
    if (native_path.get('status')!='passed' or native_path['buildReport']['sha256']!=evidence['zeroBuildReportSha256']
            or native_path.get('boundaryChecksPassed',0)<82 or not native_path.get('exactGeneratedSourceCompiledUnchanged')
            or not native_path.get('targetCanonicalizerRelocationToAdapterVerified')
            or not native_path.get('nullNativeResultIsUnsupportedDependencyVerified')
            or native_path.get('nativeErrnoAvailable') is not False or native_path.get('nativeErrnoAccessorCalled') is not False):
        raise ValueError('Native path reference does not bind the guarded resolver')
    for key in ('source','object'):
        if (native_path['canonicalizerBackend'][key+'Sha256']!=zero['canonicalizerBackend'][key+'Sha256']
                or hashlib.sha256(Path(zero['canonicalizerBackend'][key]).read_bytes()).hexdigest()!=zero['canonicalizerBackend'][key+'Sha256']):
            raise ValueError('Native path backend changed')
    if history.get('status')!='passed' or len(history.get('cases',[]))<17 or history['nativeSource']['sha256']!=main['sourceSha256']:
        raise ValueError('Run-history tests do not bind the diagnostic entry')
    for item in [history['readerSource'],history['testSource'],native_path['testScript'],native_path['builder'],loader['builder']]+native_path['sdkHeaders']+native_path['sourceInputsVerifiedBeforeAndAfter']:
        if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Canonicalizer/history test input changed')
    for item in zero['inputs']+[zero[key] for key in ('hotspotArchive','libjavaArchive','runtimeHost','configurationHeader','runtimeImage','jimageArchive','zipArchive','zipBuildReport','zipZlibArchive','candidate')]:
        if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Zero runtime input changed: '+item['path'])
    unit=evidence['zeroInputs']
    for key in ('source','header','object','generatedHeader','hashHeader','semaphoreHeader','clockHeader'):
        if hashlib.sha256(Path(unit[key]).read_bytes()).hexdigest()!=unit[key+'Sha256']:
            raise ValueError('Zero startup probe input changed')
    for native_unit in (zero['builtinTable'],zero['builtinRegistry'],zero['builtinHandleAdapter']):
        for key in ('source','object'):
            if hashlib.sha256(Path(native_unit[key]).read_bytes()).hexdigest()!=native_unit[key+'Sha256']:
                raise ValueError('Zero JNI registry/table changed')
    for name in ('openjdk-zero-runtime-reference.json','openjdk-zero-builtin-reference.json','openjdk-zero-process-handle-reference.json','openjdk-zero-startup-trace-reference.json','openjdk-probe-sha256-reference.json','openjdk-zero-probe-files-reference.json','openjdk-zero-probe-report-reference.json'):
        checks=json.loads((root/'artifacts'/name).read_text())
        if checks.get('status')!='passed':
            raise ValueError('Zero reference tests must pass: '+name)
    reference=json.loads((root/'artifacts/openjdk-zero-runtime-reference.json').read_text())
    if reference['buildReport']['sha256']!=evidence['zeroBuildReportSha256'] or reference.get('boundaryCasesPassed',0)<44:
        raise ValueError('Zero reference tests do not bind this build')
    builtin_reference=json.loads((root/'artifacts/openjdk-zero-builtin-reference.json').read_text())
    if builtin_reference['buildReport']['sha256']!=evidence['zeroBuildReportSha256'] or builtin_reference['tableSymbolsVerified']!=246:
        raise ValueError('JNI library tests do not bind this build')
    handle_reference=json.loads((root/'artifacts/openjdk-zero-process-handle-reference.json').read_text())
    if handle_reference['buildReport']['sha256']!=evidence['zeroBuildReportSha256']:
        raise ValueError('Native-library discovery tests do not bind this build')
    startup_reference=json.loads((root/'artifacts/openjdk-zero-startup-trace-reference.json').read_text())
    if (startup_reference['buildReport']['sha256']!=evidence['zeroBuildReportSha256']
            or startup_reference.get('actualPhaseMarkersVerified',0)!=365
            or startup_reference['actualPhaseMarkersVerified']!=len(zero['vmStartupTracePhases'])
            or startup_reference.get('recorderBoundaryChecksPassed')!=6
            or len(startup_reference.get('pinnedStartupSourcesPreserved',[]))!=8
            or len(startup_reference['pinnedStartupSourcesPreserved'])!=len(zero['vmStartupOverrides'])):
        raise ValueError('Startup trace preservation/recorder tests do not bind this build')
    if zero.get('baseRuntimeImage',zero['runtimeImage'])['sha256']!=zero['runtimeImage']['sha256']:
        image_reference=json.loads((root/'artifacts/openjdk-runtime-system-modules-reference.json').read_text())
        if image_reference.get('status')!='passed' or image_reference.get('testsPassed',0)<16 or image_reference['buildReport']['sha256']!=zero['runtimeImageBuildReport']['sha256']:
            raise ValueError('System-module image tests do not bind this runtime')
    if reference.get('imageMappingBoundaryCasesPassed',0)<15:
        raise ValueError('Image mapping cleanup/error boundary tests must pass')
    file_reference=json.loads((root/'artifacts/openjdk-zero-probe-files-reference.json').read_text())
    if file_reference['sourceSha256']!=unit['sourceSha256'] or len(file_reference['cases'])<11:
        raise ValueError('Bootstrap reader tests do not bind this source')
    report_reference=json.loads((root/'artifacts/openjdk-zero-probe-report-reference.json').read_text())
    if report_reference['sourceSha256']!=unit['sourceSha256'] or len(report_reference['cases'])<34:
        raise ValueError('JNI pending/returned formatter tests do not bind this source')
    hash_reference=json.loads((root/'artifacts/openjdk-probe-sha256-reference.json').read_text())
    if hash_reference['headerSha256']!=unit['hashHeaderSha256']:
        raise ValueError('SHA256 tests do not bind the compiled header')
    for field,relative in (('runtimeImage','runtime/lib/modules'),):
        if hashlib.sha256((build/'package'/relative).read_bytes()).hexdigest()!=zero[field]['sha256']:
            raise ValueError('Packaged runtime image changed')
    jar=evidence['probeBytecode']['archive']
    if evidence['probeBytecode']['runtimeImage']['sha256']!=zero.get('baseRuntimeImage',zero['runtimeImage'])['sha256']:
        raise ValueError('Probe bytecode belongs to a different source-built base image')
    if hashlib.sha256((build/'package/runtime/ps4-java-bootstrap-probe.jar').read_bytes()).hexdigest()!=jar['sha256']:
        raise ValueError('Packaged probe bytecode changed')
    classes=evidence['probeBytecode']['classFiles']
    if len(classes)!=1 or Path(classes[0]['path']).name!='Ps4JavaBootstrapProbe.class':
        raise ValueError('Expected one direct bootstrap class')
    for path in (Path(classes[0]['path']),build/'package/runtime/Ps4JavaBootstrapProbe.class'):
        if path.stat().st_size!=classes[0]['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=classes[0]['sha256']:
            raise ValueError('Direct bootstrap class changed')
if args.embedded_preflight:
    if evidence.get('embeddedPreflight') is not True or evidence.get('appVersion') != '1.19':
        raise ValueError('Expected labelled embedded primitive probe')
    for unit in evidence['embeddedInputs']:
        for key in ('source','header','object'):
            if unit.get(key) and hashlib.sha256(Path(unit[key]).read_bytes()).hexdigest()!=unit[key+'Sha256']:
                raise ValueError('Embedded probe input changed')
        for key in ('jumpInputs','jumpObjects','zeroInputs'):
            for item in unit.get(key,[]):
                if hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()!=item['sha256']:
                    raise ValueError('Signal input changed')
    for name in ('openjdk-memory-audit-reference.json','openjdk-zero-signals-reference.json',
                 'openjdk-zero-signals-jump-reference.json','openjdk-builtin-java-reference.json'):
        tests=json.loads((root/'artifacts'/name).read_text())
        if tests.get('status')!='passed':
            raise ValueError('Embedded primitive checks must pass: '+name)
if args.jvm_bootstrap_probe:
    if evidence.get('jvmBootstrapProbe') is not True or evidence.get('appVersion') != '1.18':
        raise ValueError('Expected the labelled blocked JNI startup diagnostic')
    bootstrap = evidence['hotspotBootstrapBuild']
    if hashlib.sha256(Path(bootstrap['archive']).read_bytes()).hexdigest() != bootstrap['sha256']:
        raise ValueError('HotSpot archive changed after packaging')
    for unit in bootstrap['forcedIncludeInputs']:
        if hashlib.sha256(Path(unit['path']).read_bytes()).hexdigest() != unit['sha256']:
            raise ValueError('HotSpot ABI header changed after packaging')
    for unit in bootstrap['productionInputs']:
        for key in ('source', 'object'):
            if hashlib.sha256(Path(unit[key]).read_bytes()).hexdigest() != unit[key + 'Sha256']:
                raise ValueError('HotSpot bootstrap production input changed after packaging')
    unit = evidence['jvmBootstrapInputs']
    for key in ('source', 'header', 'object'):
        if hashlib.sha256(Path(unit[key]).read_bytes()).hexdigest() != unit[key + 'Sha256']:
            raise ValueError('JNI entry probe changed after packaging')
    context = json.loads((root / 'artifacts/openjdk-signal-context-reference.json').read_text())
    if context['status'] != 'passed' or context['sourceSha256'] != hashlib.sha256(Path(context['source']).read_bytes()).hexdigest():
        raise ValueError('Current signal context reader boundary checks must pass')
    abi = json.loads((root / 'artifacts/openjdk-signal-abi-reference.json').read_text())
    if abi['status'] != 'passed' or abi['checks'] != 23:
        raise ValueError('Target signal ABI checks must pass')
    for unit in abi['inputs']:
        if hashlib.sha256(Path(unit['path']).read_bytes()).hexdigest() != unit['sha256']:
            raise ValueError('Signal ABI checks are stale')
    if context['headerSha256'] != hashlib.sha256(Path(context['header']).read_bytes()).hexdigest():
        raise ValueError('Signal context header changed after checks')
if args.file_metadata_probe:
    boundary = json.loads((root / 'artifacts/libjava-io-reference.json').read_text())
    adapter = evidence['libjavaIoBuild']['adapter']
    if boundary.get('status') != 'passed' or boundary.get('cases') != 55:
        raise ValueError('File metadata boundary tests must pass')
    for key in ('source', 'header', 'object'):
        if hashlib.sha256(Path(adapter[key]).read_bytes()).hexdigest() != adapter[key + 'Sha256']:
            raise ValueError('Metadata adapter changed after packaging')
    if boundary['adapterSourceSha256'] != adapter['sourceSha256'] or boundary['adapterHeaderSha256'] != adapter['headerSha256']:
        raise ValueError('File metadata tests do not match the package adapter')
    for key in ('source', 'header', 'object'):
        unit = evidence['fileMetadataInputs']
        if hashlib.sha256(Path(unit[key]).read_bytes()).hexdigest() != unit[key + 'Sha256']:
            raise ValueError('Metadata console probe changed after packaging')
if args.jvm_identity_probe:
    reference = json.loads((root / 'artifacts/openjdk-module-bridge-reference.json').read_text())
    if reference['status'] != 'passed' or reference['sourceSha256'] != hashlib.sha256(
            (root / 'native/openjdk/orbis_module_bridge.cpp').read_bytes()).hexdigest():
        raise ValueError('Current production bridge must pass its boundary checks')
    for unit in evidence['jvmIdentityInputs']:
        for key in ('source', 'header', 'object'):
            if hashlib.sha256(Path(unit[key]).read_bytes()).hexdigest() != unit[key + 'Sha256']:
                raise ValueError('Production module bridge input changed after packaging')
if args.mesa_probe or args.lwjgl_core_probe:
    target_hash = hashlib.sha256((build / 'package/eboot.bin').read_bytes()).hexdigest()
    checked = []
    for path in ([args.emulator_report] if args.emulator_report else (root / 'build/emulator').glob('*/run-report.json')):
        run = json.loads(path.read_text(encoding='utf-8-sig'))
        if (run.get('status') == 'passed' and run.get('mesaProbe') is True
                and run.get('productionTargetSha256') == target_hash
                and run.get('checks', {}).get('mesa_opengl32_passed') is True
                and (not args.lwjgl_core_probe or (run.get('lwjglCoreProbe') is True
                    and run.get('checks', {}).get('lwjgl_core_passed') is True))
                and (not args.jvm_foundation_probe or (run.get('jvmFoundationProbe') is True
                    and run.get('checks', {}).get('jimage_reader_passed') is True
                    and run.get('checks', {}).get('memory_query_no_emulator_estimates') is True))
                and (not args.jvm_os_probe or (run.get('jvmOsProbe') is True
                    and run.get('checks', {}).get('native_pool_queries_passed') is True
                    and run.get('checks', {}).get('signal_stub_skipped_without_delivery') is True))
                and (not args.jvm_context_probe or (run.get('jvmContextProbe') is True
                    and run.get('checks', {}).get('context_stub_skipped_without_estimates') is True))
                and (not args.jvm_module_probe or (run.get('jvmModuleProbe') is True
                    and run.get('checks', {}).get('module_stub_skipped_without_estimates') is True))
                and (not args.libjava_io_probe or (run.get('libjavaIoProbe') is True
                    and run.get('checks', {}).get('libjava_file_io_passed') is True
                    and run.get('checks', {}).get('address_audit_no_false_pc_success') is True))
                and (not args.jvm_protection_probe or (run.get('jvmProtectionProbe') is True
                    and run.get('checks', {}).get('protection_no_false_pc_success') is True
                    and run.get('checks', {}).get('module_failure_reason_recorded') is True))
                and (not args.jvm_identity_probe or (run.get('jvmIdentityProbe') is True
                    and run.get('checks', {}).get('production_module_bridge_code') is True
                    and run.get('checks', {}).get('production_module_bridge_expected_data_rejection') is True
                    and run.get('checks', {}).get('production_module_bridge_no_fake_saved_pc') is True))
                and (not args.jvm_bootstrap_probe or (run.get('jvmBootstrapProbe') is True
                    and run.get('checks', {}).get('jni_entry_returned_blocked') is True
                    and run.get('checks', {}).get('jni_startup_phase_memory_unavailable') is True
                    and run.get('checks', {}).get('jni_entry_stages_logged') is True))
                and (not args.file_metadata_probe or (run.get('fileMetadataProbe') is True
                    and run.get('checks', {}).get('file_metadata_path_read_passed') is True
                    and run.get('checks', {}).get('file_metadata_timestamp_stub_rejected') is True
                    and run.get('checks', {}).get('file_metadata_remaining_cases_not_faked') is True))
                and (not args.zero_bootstrap or (run.get('zeroBootstrap') is True
                    and all(run.get('checks', {}).get(key) is True for key in
                            ('zero_source_image_verified','zero_probe_jar_verified','zero_direct_class_verified','zero_native_bindings_registered',
                             'zero_emulator_signal_gate_rejected','zero_no_false_java_claim','zero_no_false_gc_stress_claim','zero_no_false_zip_claim','zero_gate_breadcrumb_saved','zero_return_state_explicit',
                             'zero_canonicalizer_not_run_in_emulator','zero_retained_run_snapshot','zero_retained_run_log',
                             'zero_native_semaphore_preflight','zero_native_semaphore_eight_cases'))))):
            if evidence.get('appVersion') == '1.29' and not all(
                    run.get('checks', {}).get(key) is True for key in
                    ('nio_native_probe_recorded', 'nio_java_execution_not_claimed',
                     'nio_status_requires_all_cases')):
                continue
            checked.append(path)
    if not checked:
        raise ValueError('The matching Mesa diagnostic must pass actual target graphics execution in the emulator before upload')
version = evidence['appVersion']
if not version.replace('.', '').isdigit():
    raise ValueError('Invalid diagnostic version')
name = f'PS4-Java-Diagnostics-{version}.pkg'
remote = '/data/pkg/' + name
receipt = {'schema': 1, 'appVersion': version, 'endpoint': f'{args.host}:{args.port}',
           'local': str(package), 'remote': remote, 'sha256': expected,
           'bytes': package.stat().st_size, 'scope': 'Stage and read back own diagnostic package only; no install/launch',
           'consoleStartupVerified': False}
ftp = FTP(timeout=20)
try:
    ftp.connect(args.host, args.port)
    ftp.login()
    ftp.voidcmd('TYPE I')
    try:
        ftp.cwd('/data/pkg')
    except error_perm:
        ftp.mkd('/data/pkg')
        ftp.cwd('/data/pkg')
    try:
        existing = ftp.size(name)
    except error_perm:
        existing = None
    if existing is not None:
        raise RuntimeError(f'{remote} already exists; refusing to overwrite it')
    with package.open('rb') as source:
        ftp.storbinary('STOR ' + name, source, blocksize=65536)
    actual = hashlib.sha256()
    received = 0

    def verify(chunk):
        global received
        received += len(chunk)
        if received > receipt['bytes']:
            raise RuntimeError('Read-back file exceeds uploaded size')
        actual.update(chunk)

    ftp.retrbinary('RETR ' + name, verify, blocksize=65536)
    if received != receipt['bytes'] or actual.hexdigest() != expected:
        raise ValueError('Transferred file hash/length mismatch')
    receipt['status'] = 'uploaded_and_readback_verified'
except Exception as error:
    receipt['status'] = 'failed'
    receipt['error'] = str(error)
finally:
    ftp.close()
    target = root / 'artifacts' / ('ftp-package-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')
    target.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print(json.dumps(receipt, indent=2))
raise SystemExit(0 if receipt['status'] == 'uploaded_and_readback_verified' else 1)

