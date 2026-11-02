"""Reject mismatched hardware receipts while retaining genuine reader proof."""
import copy
from functools import lru_cache
import importlib.util
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('capability_report', root / 'scripts/write-capability-report.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original_report = module.report


def check_success_bindings(version='1.26'):
    """Focused success regression: concrete Java results, scopes and stale fatal."""
    receipt_path = root / ('artifacts/openjdk-zero-bootstrap-console-' + version + '.json')
    launch_path = root / ('artifacts/console-launch-' + version + '-success.json')
    saved, launch = original_report(receipt_path), original_report(launch_path)
    summary = module.zero_bootstrap_console_summary(root, version)
    assert summary['console_tested'] is True and summary['status'] == 'passed_jni_java_and_clean_exit'
    assert summary['run_id'] == {'1.26': '1791486454534-78-1464415', '1.27': '1791488558385-82-1480282', '1.28': '1791538360072-67-1472584', '1.29': '1791558662664-72-1832430'}[version]
    assert summary['jni_create_returned'] is summary['jni_vm_created'] is summary['env_present'] is True
    assert summary['jni_create_return_code'] == 0
    assert summary['java_executed'] is summary['user_java_probe_executed'] is True
    assert summary['java_arithmetic'] == {'status': 'passed', 'result': 229509137}
    assert summary['jni_callback'] == {'status': 'passed', 'calls': 1, 'result': 81985529216487020}
    assert type(summary['jni_callback']['result']) is int
    assert summary['java_thread_allocation'] == {'status': 'passed', 'allocated_bytes': 524288}
    assert summary['java_file_io'] == {'status': 'passed', 'bytes': 8}
    assert summary['destroy_attempted'] is summary['destroy_returned'] is True
    assert summary['destroy_return_code'] == 0
    assert summary['dashboard_reached'] is summary['usb_export_returned'] is summary['shell_exit_requested'] is summary['user_confirmed_clean_exit'] is True
    assert summary['usb_export_code'] == 0
    assert summary['last_durable_vm_phase'] == summary['capabilities_vm_phase'] == 1009
    assert summary['last_startup_vm_phase'] == 168
    assert summary['vm_startup_evidence']['startupReturned'] is True
    assert summary['vm_startup_evidence']['unobservedReturnPhase'] is None
    assert summary['native_semaphore_preflight']['passed'] is True and summary['native_semaphore_preflight']['passed_cases'] == 8
    assert summary['gc_collection_proven'] is summary['java_gc_execution_confirmed'] is (version in ('1.27', '1.28', '1.29'))
    assert summary['native_path_resolution_confirmed'] is False and summary['canonicalizer']['nativeCalls'] == 0
    assert summary['full_java_compatibility_established'] is summary['minecraft_compatible'] is summary['native_play'] is False
    assert 'crash_provenance' not in summary and 'fatal_report' not in summary
    stale = summary['stale_fatal_evidence']
    assert stale['sha256'] == 'a0ea03b0c72420d61a862cb440714fab3a7fedf1136fd44090aa4f31a552817e'
    assert stale['reportedPid'] == 73 and stale['reportedTime'] == '2026-10-08T18:48:13+00:00'
    assert stale['associatedPriorAppVersion'] == '1.25' and stale['currentRunId'] == summary['run_id']
    assert stale['excludedFromCurrentOutcome'] is True
    assert summary['run_history_evidence']['jvmErrorLogAvailable'] is False
    checked = 1
    if version == '1.29':
        assert summary['native_file_identity_verified'] is True
        assert summary['nio_native_metadata_evidence']['completedCases'] == 4
        assert summary['java_nio_metadata_verified'] is summary['java_jar_classpath_verified'] is False
        checked += 1
    if version in ('1.27', '1.28', '1.29'):
        gc = summary['java_gc_proof']
        assert gc == {'status': 'passed', 'attempted': True, 'returned': True, 'return_code': 0, 'result': 7,
            'reference_dequeued': True, 'referent_cleared': True, 'strong_sentinel_preserved': True,
            'collection_proven': True, 'scope': 'Bounded requested GC observed weak-reference dequeue, referent clearing and a preserved strong sentinel'}
        stress = summary['java_synchronization_stress']
        assert stress['status'] == 'passed' and stress['attempted'] is stress['returned'] is stress['synchronization_proven'] is True
        assert stress['return_code'] == stress['callback_errors'] == 0
        assert stress['result'] == 1108823318528 and stress['callback_calls'] == 256 and stress['callback_thread_mask'] == 15
        assert summary['gc_stress_evidence']['consoleTested'] is True
        assert summary['stress_synchronization_proven'] is True
        checked += 1

    changes = [lambda value: value.update(runId='stale-run'),
        lambda value: value.update(packageSha256='0' * 64),
        lambda value: value.update(preservationIndexSha256='0' * 64),
        lambda value: value.update(jniVmCreated=False),
        lambda value: value.update(javaExecuted=False),
        lambda value: value.update(nativePlay=True),
        lambda value: value.update(gcCollectionProven=version not in ('1.27', '1.28', '1.29')),
        lambda value: value.update(fullJavaCompatibilityEstablished=True),
        lambda value: value.update(minecraftCompatible=True),
        lambda value: value['result'].update(createReturnCode=True),
        lambda value: value['result'].update(callbackResult=float(81985529216487020)),
        lambda value: value['result'].update(callbackCalls=0),
        lambda value: value['result'].update(arithmeticResult=229509138),
        lambda value: value['result'].update(allocatedBytes=524287),
        lambda value: value['result'].update(fileBytes=7),
        lambda value: value['result'].update(destroyReturned=False),
        lambda value: value['result'].update(destroyCode=None),
        lambda value: value['outcomes'].update(userConfirmedCleanExit=False),
        lambda value: value['outcomes'].update(jniCreateReturned=False),
        lambda value: value['outcomes'].update(javaGcExecutionConfirmed=version not in ('1.27', '1.28', '1.29')),
        lambda value: value['outcomes'].update(nativePathResolutionConfirmed=True),
        lambda value: value['successProvenance'].update(reviewedUserCleanExit=False),
        lambda value: value['successProvenance'].update(reviewedUserDashboard=False),
        lambda value: value['semaphorePreflightEvidence'].update(completedCases=14),
        lambda value: value['staleFatalEvidence'].update(excludedFromCurrentOutcome=False),
        lambda value: value['staleFatalEvidence'].update(associatedPriorAppVersion='1.26'),
        lambda value: value['staleFatalEvidence'].update(associatedPriorRunId=value['runId']),
        lambda value: value['staleFatalEvidence'].update(reportedPid=78),
        lambda value: value['staleFatalEvidence'].update(sha256='0' * 64),
        lambda value: value['vmStartupEvidence'].update(startupReturned=False)]
    if version == '1.29':
        changes += [lambda value: value.update(nativeFileIdentityVerified=False),
                    lambda value: value['nioNativeMetadataEvidence'].update(javaNioMetadataVerified=True),
                    lambda value: value['nioNativeMetadataEvidence'].update(completedCases=3)]
    for mutate in changes:
        changed = copy.deepcopy(saved); mutate(changed)
        with patch.object(module, 'report', lambda path: changed if Path(path) == receipt_path else original_report(path)):
            rejected = module.zero_bootstrap_console_summary(root, version)
            assert rejected['console_tested'] is rejected['jni_vm_created'] is rejected['java_executed'] is False
        checked += 1
    if version in ('1.27', '1.28', '1.29'):
        for mutate in (lambda value: value.update(stressSynchronizationProven=False),
                       lambda value: value['outcomes'].update(gcReferenceDequeued=False),
                       lambda value: value['outcomes'].update(gcReferentCleared=False),
                       lambda value: value['outcomes'].update(gcStrongSentinelPreserved=False),
                       lambda value: value['outcomes'].update(gcResult=3),
                       lambda value: value['outcomes'].update(stressCallbackCalls=192),
                       lambda value: value['outcomes'].update(stressCallbackThreadMask=7),
                       lambda value: value['outcomes'].update(stressCallbackErrors=1),
                       lambda value: value['gcStressEvidence'].update(consoleTested=False),
                       lambda value: value['gcStressEvidence']['pcReference'].update(sha256='0' * 64)):
            changed = copy.deepcopy(saved); mutate(changed)
            with patch.object(module, 'report', lambda path: changed if Path(path) == receipt_path else original_report(path)):
                assert module.zero_bootstrap_console_summary(root, version)['console_tested'] is False
            checked += 1
    for mutate in (lambda value: value.update(reviewedCleanExit=False),
                   lambda value: value['successProvenance'].update(reviewedUserCleanExit=False),
                   lambda value: value['diagnostics'].update(dashboard='not_reached'),
                   lambda value: value['diagnostics'].update(usbExport='not_reached')):
        changed = copy.deepcopy(launch); mutate(changed)
        with patch.object(module, 'report', lambda path: changed if Path(path) == launch_path else original_report(path)):
            assert module.zero_bootstrap_console_summary(root, version)['console_tested'] is False
        checked += 1

    # Revalidate the actual hardware fields and ordered log independently of a
    # changed aggregate. In particular, a rounded callback loses int64 evidence.
    spec = importlib.util.spec_from_file_location('success_console_validation', root / 'scripts/record-zero-bootstrap-console.py')
    validator = importlib.util.module_from_spec(spec); spec.loader.exec_module(validator)
    log_path = Path(saved['sourceDirectory']) / 'diagnostic.log'
    log = log_path.read_text(encoding='utf-8')
    if version in ('1.27', '1.28', '1.29'):
        for key, value in (('gcAttempted', False), ('gcReturned', False), ('gcCode', True), ('gcResult', 3),
                           ('gcReferenceDequeued', False), ('gcReferentCleared', False), ('gcStrongSentinelPreserved', False),
                           ('stressAttempted', False), ('stressReturned', False), ('stressCode', True),
                           ('stressResult', float(1108823318528)), ('stressCallbackCalls', 192),
                           ('stressCallbackThreadMask', 7), ('stressCallbackErrors', 1), ('stressSynchronizationProven', False)):
            result = copy.deepcopy(saved['result']); result[key] = value
            try:
                validator.validate_success_result(result, log, version)
            except (ValueError, TypeError):
                pass
            else:
                raise AssertionError('Success validator accepted modified GC/stress field ' + key)
            checked += 1

    for key, value in (('callbackResult', float(81985529216487020)), ('createReturnCode', True),
                       ('arithmeticResult', 0), ('callbackCalls', 0), ('allocatedBytes', 0), ('fileBytes', 0),
                       ('gcCollectionProven', version not in ('1.27', '1.28', '1.29')), ('canonicalizerNativeCalls', 1), ('destroyReturned', False),
                       ('destroyCode', None), ('vmPresent', False), ('envPresent', False)):
        result = copy.deepcopy(saved['result']); result[key] = value
        try:
            validator.validate_success_result(result, log, version)
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError('Success validator accepted modified hardware ' + key)
        checked += 1
    for marker in ('stage=Zero JNI_CreateJavaVM returned', 'stage=Zero Java arithmetic',
                   'stage=Zero JNI callback registration', 'stage=Zero Java thread and allocation',
                   'stage=Zero Java file roundtrip', 'stage=Zero DestroyJavaVM returned',
                   'stage=dashboard', 'USB export: 0', 'stage=shell-exit-request') + (
                   ('stage=Zero Java GC collection proof', 'stage=Zero JNI stress callback registration',
                    'stage=Zero Java synchronization and JNI stress', 'Zero Java GC proof code: 0',
                    'Zero Java synchronization stress code: 0') if version in ('1.27', '1.28', '1.29') else ()):
        bad_log = log.replace(marker + '\n', '', 1)
        try:
            validator.validate_success_result(saved['result'], bad_log, version)
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError('Success validator accepted missing completion ' + marker)
        checked += 1

    # Physical evidence is authoritative: frozen inputs and exact retained-run
    # retrieval cannot be substituted with a current source or another run.
    original_open = Path.open
    index = original_report(Path(saved['preservationIndex']))
    immutable_receipts = {Path(saved[key]).resolve() for key in ('deliveryReceipt', 'buildEvidence', 'verifiedUploadPath')}
    immutable_receipts.add(Path(saved['emulatorEvidence']['report']).resolve())
    mutable_inputs = {Path(row['originalPath']).resolve() for row in index['files']} - immutable_receipts
    def historical_open(path, *args, **kwargs):
        assert path.resolve() not in mutable_inputs, version + ' proof read a current mutable input: ' + str(path)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', historical_open):
        historical = module.zero_bootstrap_console_summary(root, version)
        assert historical['console_tested'] is historical['java_executed'] is True
    checked += 1
    for damaged in (Path(summary['native_source']['historical_path']).resolve(),
                     Path(saved['runHistoryEvidence']['sourceDirectory']) / 'capabilities.json'):
        def corrupt_open(path, *args, **kwargs):
            if path.resolve() == damaged.resolve() and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
                return io.BytesIO(b'altered frozen or retained-run evidence; PC test only')
            return original_open(path, *args, **kwargs)
        with patch.object(Path, 'open', corrupt_open):
            assert module.zero_bootstrap_console_summary(root, version)['console_tested'] is False
        checked += 1

    with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
         patch.object(module, 'zero_bootstrap_console_summary', lru_cache(maxsize=None)(module.zero_bootstrap_console_summary)):
        aggregate = module.collect_evidence(root)
        assert [item['app_version'] for item in aggregate['zero_bootstrap_console_history']] == list(module.ZERO_CONSOLE_VERSIONS)
        assert aggregate['zero_bootstrap_console']['app_version'] == module.ZERO_CONSOLE_VERSIONS[-1]
        assert aggregate['native_components']['openjdk']['jni_vm_created'] is True
        current_path = root / 'artifacts/openjdk-zero-runtime-build.json'
        current = original_report(current_path)
        latest_hardware = aggregate['zero_bootstrap_console']
        owner = latest_hardware['runtime_build_report']
        expected_current = (module.digest(current_path) == owner['sha256'] and
            current == original_report(Path(owner['historical_path'])) and
            all(module.digest(Path(current[key]['path'])) == current[key]['sha256']
                for key in ('builder', 'hotspotArchive', 'libjavaArchive', 'runtimeHost', 'candidate', 'runtimeImage')))
        assert aggregate['zero_runtime_candidate']['console_tested'] is aggregate['zero_runtime_candidate']['jni_vm_created'] is aggregate['zero_runtime_candidate']['java_executed'] is expected_current
        assert aggregate['native_components']['openjdk']['java17_available'] is aggregate['native']['minecraft_playable'] is False
        baseline = next(item for item in aggregate['zero_bootstrap_console_history'] if item['app_version'] == '1.26')
        assert baseline['gc_collection_proven'] is False and 'java_synchronization_stress' not in baseline
        assert aggregate['zero_runtime_candidate']['gc_collection_proven'] is aggregate['zero_runtime_candidate']['stress_synchronization_proven'] is expected_current
        assert all(item['console_tested'] is item.get('jni_vm_created', False) is item.get('java_executed', False) is False
                   for item in aggregate['zero_runtime_candidate']['pc_references'].values())
        candidate_path = root / 'artifacts/openjdk-zero-runtime-build.json'
        changed_candidate = copy.deepcopy(original_report(candidate_path))
        changed_candidate['candidate']['sha256'] = 'f' * 64
        with patch.object(module, 'report', lambda path: changed_candidate if Path(path) == candidate_path else original_report(path)):
            altered = module.collect_evidence(root)
            assert altered['zero_bootstrap_console']['jni_vm_created'] is altered['zero_bootstrap_console']['java_executed'] is True
            assert altered['zero_runtime_candidate']['console_tested'] is altered['zero_runtime_candidate']['jni_vm_created'] is altered['zero_runtime_candidate']['java_executed'] is False
            assert altered['zero_runtime_candidate']['gc_collection_proven'] is altered['zero_runtime_candidate']['stress_synchronization_proven'] is False
        checked += 2
        cached_digest = module.digest
        candidate_binary = Path(saved['zeroBuild']['candidate']['path']).resolve()
        with patch.object(module, 'digest', lambda path: 'f' * 64 if Path(path).resolve() == candidate_binary else cached_digest(path)):
            altered_binary = module.collect_evidence(root)
            assert altered_binary['zero_bootstrap_console']['java_executed'] is True
            assert altered_binary['zero_runtime_candidate']['console_tested'] is False
        checked += 1
    changed = copy.deepcopy(saved); changed['outcomes']['gcCollectionProven'] = version not in ('1.27', '1.28', '1.29')
    # The unaffected immutable history was verified by the aggregate above;
    # only the changed success receipt needs fresh reconstruction here.
    verified_history = {item['app_version']: item for item in aggregate['zero_bootstrap_console_history']}
    original_summary = module.zero_bootstrap_console_summary
    def changed_summary(requested_root, requested_version=None):
        if requested_version is not None and requested_version != version:
            return verified_history[requested_version]
        return original_summary(requested_root, requested_version)
    with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
         patch.object(module, 'zero_bootstrap_console_summary', changed_summary), \
         patch.object(module, 'report', lambda path: changed if Path(path) == receipt_path else original_report(path)):
        fallback = module.collect_evidence(root)
        expected_fallback = '1.28' if version == '1.29' else module.ZERO_CONSOLE_VERSIONS[-1]
        assert fallback['zero_bootstrap_console']['app_version'] == expected_fallback
        assert fallback['zero_bootstrap_console']['jni_vm_created'] is fallback['zero_bootstrap_console']['java_executed'] is True
        assert fallback['zero_runtime_candidate']['console_tested'] is expected_current
        assert all(run['appVersion'] != version for run in fallback['matched_console_run_identities'])
        if version in ('1.27', '1.28', '1.29'):
            assert fallback['zero_bootstrap_console']['gc_collection_proven'] is True
            assert fallback['zero_runtime_candidate']['gc_collection_proven'] is expected_current
        assert fallback['native']['minecraft_playable'] is False
    checked += 1
    if version in ('1.27', '1.28', '1.29'):
        checked += check_java_stress_pc_bindings()
    return checked


def check_java_stress_pc_bindings():
    path = root / 'artifacts/openjdk-zero-java-stress-reference.json'
    saved = original_report(path)
    valid = module.java_stress_pc_summary(root)
    if not valid['current_inputs_verified']:
        assert valid['status'] == 'unverified'
        assert valid['console_tested'] is valid['jni_vm_created'] is valid['java_executed'] is False
        assert any(module.digest(Path(item['path'])) != item['sha256'] for item in saved['inputs']), \
            'Current PC proof was rejected without a changed bound input'
        return 1
    assert valid['status'] == 'passed' and valid['current_inputs_verified'] is True
    assert valid['boundary_cases_passed'] == 12 and valid['failure_cases_passed'] == 11
    assert valid['console_tested'] is valid['jni_vm_created'] is valid['java_executed'] is False
    assert valid['desktop_java_executed'] is valid['desktop_gc_collection_observed'] is valid['desktop_four_worker_jni_callbacks_observed'] is True
    assert valid['desktop_bounded_array_zip_observed'] is True and valid['expected_zip_result'] == 127
    checked = 1
    changes = [lambda value: value.update(consoleTested=True),
               lambda value: value.update(orbisRuntimeCompatible=True),
               lambda value: value.update(targetJniExecuted=True),
               lambda value: value.update(failureCasesPassed=8),
               lambda value: value.update(expectedGcProofReturn=True),
               lambda value: value.update(expectedStressCallbackCalls=192),
               lambda value: value['nativeProbeSource'].update(sha256='0' * 64),
               lambda value: value['executedProbeArchive'].update(sha256='0' * 64),
               lambda value: value['executedProbeClass'].update(sha256='0' * 64),
               lambda value: value['cases']['success']['jvmZeroBootstrap'].update(stressCallbackThreadMask=7),
               lambda value: value['cases']['success']['jvmZeroBootstrap'].update(gcReferenceDequeued=False),
               lambda value: value['cases']['partial_callback_coverage']['jvmZeroBootstrap'].update(code=0),
               lambda value: value['cases']['native_callback_stall'].update(liveStressWorkersBeforeDestroy=1),
               lambda value: value['cases']['success'].update(nonDaemonStressWorkersBeforeDestroy=False),
               lambda value: value['cases'].pop('rejected_jni_signature')]
    for key in ('manualFakeGcRejected', 'failureStopsLaterStagesAndDestroysVm', 'allStressWorkersJoinedOnSuccessAndFailure',
                'nativeStressCountersAtomic', 'allBoundInputsUnchangedAfterTests', 'partialNativeCallbackCoverageRejected',
                'coordinatorCancellationDuringNativeCallbackVerified', 'heldMonitorRegressionReproduced'):
        changes.append(lambda value, key=key: value.update({key: False}))
    with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)):
        cached_digest = module.digest
        for mutate in changes:
            changed = copy.deepcopy(saved); mutate(changed)
            with patch.object(module, 'report', lambda requested: changed if Path(requested) == path else original_report(requested)):
                rejected = module.java_stress_pc_summary(root)
                assert rejected['status'] == 'unverified' and rejected['current_inputs_verified'] is False
                assert rejected['console_tested'] is rejected['jni_vm_created'] is rejected['java_executed'] is False
            checked += 1
        for key in ('executedProbeArchive', 'executedProbeClass', 'nativeProbeSource', 'nativeProbeHeader', 'desktopJvm'):
            damaged = Path(saved[key]['path']).resolve()
            with patch.object(module, 'digest', lambda requested: '0' * 64 if Path(requested).resolve() == damaged else cached_digest(requested)):
                assert module.java_stress_pc_summary(root)['current_inputs_verified'] is False
            checked += 1
    return checked


def check_zip_pc_bindings():
    """Reject stale tables, broken native calls and inflated desktop/hardware scopes."""
    zero_path = root / 'artifacts/openjdk-zero-runtime-build.json'
    zip_path = root / 'artifacts/libzip-native-reference.json'
    zip_build_path = root / 'artifacts/libzip-native-build.json'
    stress_path = root / 'artifacts/openjdk-zero-java-stress-reference.json'
    probe_path = root / 'artifacts/openjdk-runtime-image-bootstrap-probe.json'
    helper_path = root / 'artifacts/openjdk-zero-helper-exports-reference.json'
    zero, zip_saved, zip_build = (original_report(path) for path in (zero_path, zip_path, zip_build_path))
    stress, probe, helper = (original_report(path) for path in (stress_path, probe_path, helper_path))
    checked = 0
    with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)):
        cached_digest = module.digest
        native = module.libzip_pc_summary(root, zero)
        assert native['current_inputs_verified'] is native['compiled_and_strict_linked'] is True
        assert native['static_table_symbols'] == 246 and native['jni_wrappers_executed_on_desktop'] == 27
        assert native['desktop_native_streams_initialized'] == native['desktop_native_streams_ended'] == 27
        assert native['console_tested'] is native['target_jni_executed'] is native['java_executed'] is False
        assert native['zip_compression_proven_on_ps4'] is native['java_jar_classpath_verified'] is native['java_nio_metadata_verified'] is False
        assert module.java_stress_pc_summary(root)['boundary_cases_passed'] == 12
        assert module.pc_reference_summary(root, helper_path.name, zero, 'builtinRegistry')['jni_table_symbols'] == 246
        checked += 3
        mutations = []
        def add(path, original, target, value, validator):
            mutations.append((path, original, target, value, validator))
        native_validator = lambda current_zero=zero: module.libzip_pc_summary(root, current_zero)
        for key in module.ZIP_DESKTOP_FLAGS:
            add(zip_path, zip_saved, (key,), False, native_validator)
        for key in ('consoleTested', 'targetJniExecuted'):
            add(zip_path, zip_saved, (key,), True, native_validator)
        for key, value in (('streamsEnded', 26), ('streamsInitialized', '27'), ('createCode', True), ('destroyCode', -1)):
            add(zip_path, zip_saved, ('actualExecution', key), value, native_validator)
        for value in (0, True, '15'):
            add(zip_path, zip_saved, ('actualExecution', 'nativeCalls', 'Java_java_util_zip_Inflater_end'), value, native_validator)
        add(zip_path, zip_saved, ('actualExecution', 'nativeCalls'),
            dict(list(zip_saved['actualExecution']['nativeCalls'].items())[:-1]), native_validator)
        for key in ('targetArchive', 'targetCandidate', 'buildReport'):
            add(zip_path, zip_saved, (key, 'sha256'), '0' * 64, native_validator)
        add(zip_path, zip_saved, ('jniBindings',), zip_saved['jniBindings'][:-1], native_validator)
        for target, value in ((('consoleTested',), True), (('staticNative',), False),
                              (('strictLink', 'exitCode'), False), (('nativeExports',),
                               [name for name in zip_build['nativeExports'] if name != 'JNI_OnLoad_zip']),
                              (('externalZlibArchive', 'sha256'), '0' * 64),
                              (('runtimeBuildReport', 'sha256'), '0' * 64)):
            add(zip_build_path, zip_build, target, value, native_validator)
        for target, value in ((('builtinTable', 'symbolCount'), 218), (('builtinTable', 'symbolCount'), '246'),
                              (('builtinTable', 'zipSymbols'), list(module.ZIP_JNI_SYMBOLS)),
                              (('zipIntegration', 'jniBindings'), True), (('zipIntegration', 'staticOnLoad'), 'JNI_OnLoad'),
                              (('zipIntegration', 'consoleTested'), True), (('zipIntegration', 'jniExecuted'), True),
                              (('zipIntegration', 'javaJarClasspathVerified'), True), (('zipArchive', 'sha256'), '0' * 64),
                              (('zipZlibArchive', 'sha256'), '0' * 64), (('jimageArchive', 'members'), 7),
                              (('jimageZipDependency', 'removedMember'), 'other.o')):
            changed = copy.deepcopy(zero)
            item = changed
            for key in target[:-1]: item = item[key]
            item[target[-1]] = value
            rejected = module.libzip_pc_summary(root, changed)
            assert rejected['current_inputs_verified'] is rejected['compiled_and_strict_linked'] is False
            checked += 1
        java_validator = lambda: module.java_stress_pc_summary(root)
        for target, value in ((('expectedZipRoundTripReturn',), True), (('failureCasesPassed',), 9),
                              (('actualJavaZipChecksOnDesktop',), False), (('zipFailureRejectedAndVmDestroyed',), False),
                              (('cases', 'success', 'jvmZeroBootstrap', 'zipResult'), 63),
                              (('cases', 'success', 'jvmZeroBootstrap', 'zipCompressionProven'), False),
                              (('cases', 'zip_bad_crc', 'jvmZeroBootstrap', 'zipCompressionProven'), True),
                              (('cases', 'zip_bad_result', 'jvmZeroBootstrap', 'destroyReturned'), False),
                              (('cases', 'success', 'jvmZeroBootstrap', 'javaJarClasspathVerified'), True)):
            add(stress_path, stress, target, value, java_validator)
        for target, value in ((('expectedZipRoundTripReturn',), '127'), (('methods', 'runZipRoundTrip'), '()J'),
                              (('zipProofPolicy', 'payloadBytes'), 8192), (('zipProofPolicy', 'maximumStepsPerStream'), 10000),
                              (('zipProofPolicy', 'repetitionsPerStream'), 1), (('zipProofPolicy', 'checks'), []),
                              (('zipProofPolicy', 'jarClasspathLoaded'), True), (('zipProofPolicy', 'javaNioMetadataVerified'), True)):
            add(probe_path, probe, target, value, java_validator)
        helper_validator = lambda: module.pc_reference_summary(root, helper_path.name, zero, 'builtinRegistry')
        for target, value in ((('tableSymbolsVerified',), 218), (('tableSymbolsVerified',), '246'),
                              (('frozenTableSymbolsVerified',), 246), (('zipOnLoadFixtureVerified',), False),
                              (('productionZipSymbols',), list(module.ZIP_JNI_SYMBOLS)),
                              (('zipBuildReport', 'sha256'), '0' * 64), (('targetJniExecuted',), True)):
            add(helper_path, helper, target, value, helper_validator)
        for path, original, target, value, validator in mutations:
            changed = copy.deepcopy(original)
            item = changed
            for key in target[:-1]: item = item[key]
            item[target[-1]] = value
            with patch.object(module, 'report', lambda requested, path=path, changed=changed:
                              changed if Path(requested).resolve() == path.resolve() else original_report(requested)):
                rejected = validator()
                assert rejected['status'] == 'unverified' and rejected['current_inputs_verified'] is False, target
                assert rejected['console_tested'] is rejected['java_executed'] is False
            checked += 1
        for item in (zero['zipArchive'], zero['zipZlibArchive'], zero['jimageArchive'], zero['zipBuildReport'],
                     zip_build['runtimeBuildReport'], zip_build['generatedHeaders'][0], zip_saved['inputs'][0],
                     stress['executedProbeArchive'], stress['executedProbeClass'], stress['nativeProbeSource']):
            damaged = Path(item['path']).resolve()
            with patch.object(module, 'digest', lambda requested, damaged=damaged:
                              '0' * 64 if Path(requested).resolve() == damaged else cached_digest(requested)):
                result = java_validator() if item in (stress['executedProbeArchive'], stress['executedProbeClass'], stress['nativeProbeSource']) else native_validator()
                assert result['current_inputs_verified'] is False, damaged
            checked += 1
    return checked


def check_pending_128_delivery_bindings():
    path = root / 'artifacts/diagnostic-1.28-delivery.json'
    delivery = original_report(path)
    index_path = Path(delivery['buildEvidence']['path']).parent / 'preserved-inputs/index.json'
    index = original_report(index_path)
    frozen = {Path(row['originalPath']).resolve(): row for row in index['files']}
    checked = 0
    with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)):
        cached_digest = module.digest
        valid = module.pending_zero_delivery_summary(root)
        assert valid['status'] == 'verified_prelaunch_transfer_snapshot'
        assert valid['delivery_bindings_verified'] is valid['preserved_inputs_verified'] is True
        assert valid['preserved_input_count'] == 876 and valid['emulator_guard_checks'] == 73
        assert all(valid[key] is False for key in ('console_tested', 'jni_vm_created', 'java_executed',
                   'gc_collection_proven', 'stress_synchronization_proven', 'zip_compression_proven'))
        checked += 1
        mutations = [(path, delivery, ('consoleStartupVerified',), True),
                     (path, delivery, ('javaExecutedOnPs4',), True), (path, delivery, ('transferVerified',), 1),
                     (path, delivery, ('packageBytes',), str(delivery['packageBytes'])),
                     (path, delivery, ('packageSha256',), '0' * 64),
                     (index_path, index, ('consoleStartupVerified',), True),
                     (index_path, index, ('packageSha256',), '0' * 64),
                     (index_path, index, ('files',), index['files'][:-1]),
                     (index_path, index, ('files', 0, 'binding'), 'live_source'),
                     (index_path, index, ('files', 0, 'bytes'), True)]
        for key in ('buildEvidence', 'uploadReceipt', 'emulatorReport'):
            frozen_path = Path(frozen[Path(delivery[key]['path']).resolve()]['preservedPath'])
            saved = original_report(frozen_path)
            for target, value in ((('consoleTested',), True),) if key == 'buildEvidence' else \
                    ((('bytes',), True),) if key == 'uploadReceipt' else \
                    ((('consoleValidated',), True), (('exitCode',), False), (('checks', 'zero_no_false_zip_claim'), False)):
                mutations.append((frozen_path, saved, target, value))
        for requested_path, original, target, value in mutations:
            changed = copy.deepcopy(original)
            item = changed
            for key in target[:-1]: item = item[key]
            item[target[-1]] = value
            with patch.object(module, 'report', lambda requested, requested_path=requested_path, changed=changed:
                              changed if Path(requested).resolve() == requested_path.resolve() else original_report(requested)):
                rejected = module.pending_zero_delivery_summary(root)
                assert rejected['delivery_bindings_verified'] is False, target
                assert rejected['console_tested'] is rejected['zip_compression_proven'] is False
            checked += 1
        for damaged in (path, index_path, Path(delivery['package']), Path(index['files'][0]['preservedPath'])):
            with patch.object(module, 'digest', lambda requested, damaged=damaged:
                              '0' * 64 if Path(requested).resolve() == damaged.resolve() else cached_digest(requested)):
                assert module.pending_zero_delivery_summary(root)['delivery_bindings_verified'] is False
            checked += 1
        with patch.object(module, 'zero_bootstrap_console_summary', lru_cache(maxsize=None)(module.zero_bootstrap_console_summary)):
            aggregate = module.collect_evidence(root)
        assert aggregate['zero_bootstrap_console']['app_version'] == '1.29'
        assert [item['app_version'] for item in aggregate['zero_bootstrap_console_history']] == list(module.ZERO_CONSOLE_VERSIONS)
        assert aggregate['zero_bootstrap_console']['gc_collection_proven'] is aggregate['zero_bootstrap_console']['stress_synchronization_proven'] is True
        assert all(aggregate['zero_runtime_candidate'][key] is True for key in ('console_tested', 'jni_vm_created',
                   'java_executed', 'gc_collection_proven', 'stress_synchronization_proven', 'zip_compression_proven'))
        assert aggregate['zero_runtime_candidate']['static_jni_table_symbols_verified'] == 246
        checked += 1
    return checked


if '--zip-pc-only' in sys.argv:
    print(f'PASS: {check_zip_pc_bindings()} current static/desktop ZIP and {check_pending_128_delivery_bindings()} transfer/history binding checks; hardware proof remains separately bound')
    raise SystemExit(0)


if '--java-stress-pc-only' in sys.argv:
    print(f'PASS: {check_java_stress_pc_bindings()} current desktop GC/stress binding checks; console claims remain excluded')
    raise SystemExit(0)

if '--success-only' in sys.argv:
    latest = module.ZERO_CONSOLE_VERSIONS[-1]
    print(f'PASS: {check_success_bindings(latest)} focused {latest} success binding checks; broad compatibility remains unverified')
    raise SystemExit(0)

receipt = original_report(root / 'artifacts/jimage-native-console.json')
assert receipt.get('consoleTested') is True, 'A retrieved hardware reader run is required'

# Files are read-only throughout this test. Cache hashes to avoid rescanning the
# unchanged component archives for every independently altered receipt.
# The new crash summary is independent of the older receipts altered below.
# Cache it only during those read-only legacy regression cases.
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'zero_bootstrap_console_summary',
                  lru_cache(maxsize=None)(module.zero_bootstrap_console_summary)):
    evidence = module.collect_evidence(root)
    reader = evidence['native_components']['jimage']
    assert reader['console_tested'] is True and reader['java_executed'] is False
    assert evidence['native']['minecraft_playable'] is False
    assert reader['matched_console_runs'][0]['probe']['javaExecuted'] is False
    cases = 1
    embedded = evidence['embedded_preflight_console']
    assert embedded['console_tested'] is True and embedded['app_version'] == '1.19'
    assert embedded['status'] == 'passed' and embedded['outcomes']['numericMemory'] == 'unavailable'
    assert embedded['outcomes']['physicalMemoryMeasured'] is False
    zero = next(summary for summary in evidence['zero_bootstrap_console_history'] if summary['app_version'] == '1.20')
    assert zero['console_tested'] is True and zero['status'] == 'crashed_during_jni_create'
    assert zero['app_version'] == '1.20' and zero['run_id'] == '1791429179820-67-1550805'
    assert zero['last_durable_runtime_gate'] == 10 and zero['runtime_init_2_gates_passed'] is True
    assert zero['jni_invocation_attempted'] is True and zero['jni_create_returned'] is False
    assert zero['jni_create_return_code'] is None and zero['raw_create_code'] == 78
    assert zero['raw_result']['createReturnCode'] == 78 and 'ENOSYS sentinel' in zero['raw_create_code_meaning']
    assert zero['jni_vm_created'] is zero['java_executed'] is zero['native_play'] is False
    assert zero['crash_provenance']['debugCoreDumpAvailable'] is False
    assert zero['crash_provenance']['jvmErrorLogAvailable'] is False
    latest_zero = next(summary for summary in evidence['zero_bootstrap_console_history'] if summary['app_version'] == '1.21')
    assert latest_zero['app_version'] == '1.21' and latest_zero['run_id'] == '1791431006807-85-1687875'
    assert latest_zero['last_durable_vm_phase'] == 406
    assert latest_zero['last_durable_vm_phase_name'] == 'classLoader_init1_begin'
    assert latest_zero['vm_init_globals_completed'] is True and latest_zero['class_loader_init1_returned'] is False
    assert latest_zero['jni_create_return_code'] is latest_zero['destroy_return_code'] is None
    assert latest_zero['jni_create_returned'] is latest_zero['destroy_returned'] is False
    assert latest_zero['raw_create_code'] is None and latest_zero['raw_probe_code'] == 78
    assert latest_zero['polling']['pageBytes'] == 16384 and latest_zero['polling']['allocationBytes'] == 32768
    assert latest_zero['crash_provenance']['source'] == 'user_reported_ce_code'
    assert latest_zero['crash_provenance']['ceCodeTranscribed'] == 'CE-34878-0'
    assert latest_zero['crash_provenance']['crashCauseEstablished'] is False
    latest_zero = next(summary for summary in evidence['zero_bootstrap_console_history'] if summary['app_version'] == '1.22')
    assert latest_zero['app_version'] == '1.22' and latest_zero['run_id'] == '1791450115512-72-1835745'
    assert latest_zero['last_durable_vm_phase'] == 460 and latest_zero['last_durable_vm_phase_name'] == 'universe_init_begin'
    assert latest_zero['class_loader_init1_returned'] is True and latest_zero['universe_init_returned'] is False
    assert latest_zero['native_path_resolution_confirmed'] is False
    assert latest_zero['jni_create_return_code'] is latest_zero['destroy_return_code'] is None
    assert latest_zero['jni_create_returned'] is latest_zero['destroy_returned'] is False
    assert latest_zero['jni_vm_created'] is latest_zero['java_executed'] is latest_zero['native_play'] is False
    assert latest_zero['canonicalizer'] == {'resolveCode': 2, 'adapterCode': 2, 'moduleId': -1,
        'nativeCalls': 0, 'nativeReturned': False, 'nativeSucceeded': False,
        'nativeErrno': 78, 'nativeErrnoAvailable': False, 'backendAddress': 0}
    assert latest_zero['crash_provenance']['source'] == 'user_reported_crash'
    assert latest_zero['crash_provenance']['ceCodeTranscribed'] is None
    assert latest_zero['crash_provenance']['crashCauseEstablished'] is False
    assert latest_zero['run_history_evidence']['status'] == 'same_run_and_bytes_verified'
    latest_zero = next(summary for summary in evidence['zero_bootstrap_console_history'] if summary['app_version'] == '1.23')
    assert latest_zero['app_version'] == '1.23' and latest_zero['run_id'] == '1791451267132-77-1575581'
    assert latest_zero['last_durable_vm_phase'] == 720
    assert latest_zero['last_durable_vm_phase_name'] == 'universe_metaspace_initialize_begin'
    assert latest_zero['class_loader_init1_returned'] is True and latest_zero['universe_init_returned'] is False
    assert latest_zero['native_heap_startup'] == {
        'universe_heap_initialize_returned': True, 'universe_heap_initialize_code': 0,
        'gen_collected_heap_initialize_returned': True, 'gen_collected_heap_initialize_code': 0,
        'tlab_initialize_returned': True, 'metaspace_global_initialize_returned': False,
        'java_gc_execution_confirmed': False}
    assert latest_zero['vm_startup_evidence']['scopeReturnMarker']['phase'] == 775
    assert latest_zero['vm_startup_evidence']['scopeReturnMarker']['directReturnExpressionRetained'] is True
    assert latest_zero['jni_create_return_code'] is latest_zero['destroy_return_code'] is None
    assert latest_zero['jni_create_returned'] is latest_zero['jni_vm_created'] is latest_zero['java_executed'] is False
    assert latest_zero['native_path_resolution_confirmed'] is False
    assert latest_zero['canonicalizer']['nativeCalls'] == 0 and latest_zero['canonicalizer']['nativeErrnoAvailable'] is False
    latest_zero = next(summary for summary in evidence['zero_bootstrap_console_history'] if summary['app_version'] == '1.24')
    assert latest_zero['app_version'] == '1.24' and latest_zero['console_tested'] is True
    assert latest_zero['run_id'] == '1791483478840-68-1473320'
    assert latest_zero['last_durable_vm_phase'] == 138
    assert latest_zero['last_durable_vm_phase_name'] == 'vm_info_property_begin'
    assert latest_zero['capabilities_vm_phase'] == latest_zero['raw_result']['vmPhase'] == 137
    assert latest_zero['snapshot_lag']['lastLogPhase'] == 138
    assert latest_zero['snapshot_lag']['lastCapabilitiesPhase'] == 137
    assert latest_zero['universe_init_returned'] is True
    assert latest_zero['native_heap_startup']['metaspace_global_initialize_returned'] is True
    assert latest_zero['native_heap_startup']['java_gc_execution_confirmed'] is False
    assert latest_zero['native_vm_startup'] == {
        'init_globals_returned': True, 'vm_thread_construct_returned': True,
        'vm_thread_start_returned': True, 'vm_info_property_returned': False}
    assert latest_zero['vm_startup_evidence']['markerInventoryCount'] == 365
    assert latest_zero['vm_startup_evidence']['observedPhaseCount'] == 361
    assert latest_zero['vm_startup_evidence']['upstreamOverrideCount'] == 8
    assert latest_zero['vm_startup_evidence']['traceSourceUnitCount'] == 10
    assert latest_zero['jni_create_return_code'] is latest_zero['destroy_return_code'] is None
    assert latest_zero['jni_create_returned'] is latest_zero['destroy_returned'] is False
    assert latest_zero['jni_vm_created'] is latest_zero['java_executed'] is latest_zero['native_play'] is False
    assert latest_zero['fatal_report']['header']['operation'] == 'sem_init'
    assert latest_zero['fatal_report']['header']['errnoName'] == 'ENOSPC'
    assert latest_zero['fatal_report']['header']['sourceLine'] == 45
    assert latest_zero['fatal_report']['header']['currentThreadKind'] == 'VMThread'
    assert latest_zero['fatal_report']['associatedRunId'] == latest_zero['run_id']
    assert latest_zero['fatal_report']['belongsToRetainedRunFolder'] is False
    assert latest_zero['crash_provenance']['jvmErrorLogAvailable'] is True
    assert latest_zero['crash_provenance']['crashCauseEstablished'] is False
    assert latest_zero['immediate_fatal_condition_established'] is True
    assert latest_zero['underlying_errno_cause_established'] is latest_zero['faulting_pc_established'] is False
    assert latest_zero['run_history_evidence']['jvmErrorLogAvailable'] is False
    latest_zero = next(summary for summary in evidence['zero_bootstrap_console_history'] if summary['app_version'] == '1.25')
    assert latest_zero['app_version'] == '1.25' and latest_zero['console_tested'] is True
    assert latest_zero['run_id'] == '1791485288191-73-1827376'
    assert latest_zero['last_durable_vm_phase'] == latest_zero['capabilities_vm_phase'] == latest_zero['raw_result']['vmPhase'] == 140
    assert latest_zero['last_durable_vm_phase_name'] == 'java_lang_classes_begin'
    assert latest_zero['snapshot_lag']['lastLogPhase'] == latest_zero['snapshot_lag']['lastCapabilitiesPhase'] == 140
    assert latest_zero['native_vm_startup']['vm_thread_start_returned'] is True
    assert latest_zero['native_vm_startup']['vm_info_property_returned'] is True
    assert latest_zero['native_vm_startup']['java_lang_classes_initialize_returned'] is False
    assert latest_zero['native_semaphore_preflight']['console_tested'] is True
    assert latest_zero['native_semaphore_preflight']['passed'] is True
    assert latest_zero['native_semaphore_preflight']['passed_cases'] == 8
    assert latest_zero['semaphore_preflight_evidence']['status'] == 'eight_native_cases_passed_before_jni'
    assert latest_zero['semaphore_preflight_evidence']['consoleTested'] is True
    assert latest_zero['semaphore_preflight_evidence']['completedCases'] == 8
    assert len(latest_zero['semaphore_preflight_evidence']['cases']) == 8
    assert latest_zero['semaphore_preflight_evidence']['preJniFailureGateVerified'] is True
    assert latest_zero['semaphore_preflight_evidence']['javaExecuted'] is False
    assert latest_zero['bootstrap_internal_java_frames_observed'] is True
    assert latest_zero['bootstrap_internal_java_frames'] == [
        'jdk.internal.util.SystemProps$Raw.vmProperties()[Ljava/lang/String;',
        'jdk.internal.util.SystemProps$Raw.cmdProperties()Ljava/util/HashMap;',
        'jdk.internal.util.SystemProps.initProperties()Ljava/util/Map;',
        'java.lang.System.initPhase1()V']
    assert latest_zero['user_java_probe_executed'] is latest_zero['full_java_compatibility_established'] is False
    assert latest_zero['jni_create_return_code'] is latest_zero['destroy_return_code'] is None
    assert latest_zero['jni_create_returned'] is latest_zero['jni_vm_created'] is latest_zero['java_executed'] is latest_zero['native_play'] is False
    assert latest_zero['native_heap_startup']['java_gc_execution_confirmed'] is False
    assert latest_zero['fatal_report']['header']['message'] == 'JNU_NewStringPlatform missing'
    assert latest_zero['fatal_report']['header']['sourceLine'] == 427
    assert latest_zero['fatal_report']['header']['currentThreadKind'] == 'JavaThread'
    assert latest_zero['fatal_report']['header']['currentThreadName'] == 'main'
    assert latest_zero['fatal_report']['belongsToRetainedRunFolder'] is False
    assert latest_zero['vm_startup_evidence']['observedPhaseCount'] == 363
    assert latest_zero['vm_startup_evidence']['snapshotLagAccepted'] is False
    assert latest_zero['run_history_evidence']['jvmErrorLogAvailable'] is False
    latest_zero = evidence['zero_bootstrap_console']
    assert latest_zero['app_version'] == '1.29' and latest_zero['jni_vm_created'] is latest_zero['java_executed'] is True
    assert [summary['app_version'] for summary in evidence['zero_bootstrap_console_history']] == ['1.20', '1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29']
    assert evidence['native_components']['openjdk']['zero_bootstrap_console'] == latest_zero
    assert evidence['native_components']['openjdk']['semaphore_preflight_console'] == latest_zero['native_semaphore_preflight']
    assert evidence['zero_runtime_candidate']['console_tested'] is current_live_tested
    historical_zero = original_report(root / 'artifacts/openjdk-zero-bootstrap-console.json')
    current_zero = original_report(root / 'artifacts/openjdk-zero-runtime-build.json')
    assert current_zero['hotspotArchive']['sha256'] != historical_zero['zeroBuild']['hotspotArchive']['sha256']
    assert evidence['zero_runtime_candidate']['archive'] == current_zero['hotspotArchive']
    assert {'appVersion': '1.20', 'runId': zero['run_id']} in evidence['matched_console_run_identities']
    cases += 1
    for key in ('runId', 'packageSha256', 'readerArchiveSha256', 'capabilitiesSha256'):
        altered = copy.deepcopy(receipt)
        altered[key] = 'mismatched-receipt'

        def read(path):
            return altered if Path(path).name == 'jimage-native-console.json' else original_report(path)

        with patch.object(module, 'report', read):
            result = module.collect_evidence(root)
            assert result['native_components']['jimage']['console_tested'] is False, key
            assert result['native']['minecraft_playable'] is False
        cases += 1

    altered = copy.deepcopy(receipt)
    altered['imageResult']['readBytes'] = 0
    with patch.object(module, 'report', lambda path: altered if Path(path).name == 'jimage-native-console.json'
                      else original_report(path)):
        assert module.collect_evidence(root)['native_components']['jimage']['console_tested'] is False
    cases += 1

    context_receipt = original_report(root / 'artifacts/openjdk-context-probes-console.json')
    context = evidence['native_components']['openjdk']
    assert context['context_probe_console_tested'] is True
    observed = context['context_probe_console_runs'][0]
    assert observed['register_prefix_verified'] is True and observed['executable_mapping_verified'] is False
    cases += 1
    for key in ('runId', 'packageSha256', 'capabilitiesSha256', 'contextOverlay'):
        altered_context = copy.deepcopy(context_receipt)
        altered_context[key] = 'mismatched-receipt'
        with patch.object(module, 'report', lambda path: altered_context
                          if Path(path).name == 'openjdk-context-probes-console.json' else original_report(path)):
            result = module.collect_evidence(root)
            assert result['native_components']['openjdk']['context_probe_console_tested'] is False, key
            assert result['native']['minecraft_playable'] is False
        cases += 1

    metadata = evidence['native_components']['libjava']
    assert metadata['file_metadata_console_tested'] is True
    assert metadata['file_metadata_console_runs'][0]['probe']['completedCases'] == 6
    assert metadata['file_metadata_console_runs'][0]['probe']['jniExecuted'] is False
    assert context['production_module_bridge_console_tested'] is True
    cases += 1
    bootstrap = evidence['native_components']['openjdk']
    libjava_path = root / 'artifacts/libjava-native-build.json'
    libjava_build = original_report(libjava_path)
    assert evidence['native_components']['libjava']['process_inputs_verified'] is True
    assert evidence['native_components']['libjava']['process_console_tested'] is False
    cases += 1
    for key in ('sourceSha256', 'objectSha256'):
        changed = copy.deepcopy(libjava_build)
        changed['processAdapter'][key] = 'mismatched-process-input'
        with patch.object(module, 'report', lambda path: changed if Path(path) == libjava_path
                          else original_report(path)):
            result = module.collect_evidence(root)
            assert result['native_components']['libjava']['process_inputs_verified'] is False
            assert result['native']['minecraft_playable'] is False
        cases += 1
    assert bootstrap['bootstrap_inputs_verified'] is True
    assert bootstrap['jni_invocation_console_executed'] is True
    assert bootstrap['jni_vm_created'] is True
    assert bootstrap['jni_bootstrap_console_runs'][0]['probe']['runtimeImageCode'] == 2
    cases += 1
    bootstrap_path = root / 'build/ps4-jni-bootstrap/build-evidence.json'
    bootstrap_build = original_report(bootstrap_path)
    for field in ('sha256', 'archive', 'forcedIncludeInputs', 'productionInputs', 'jvmBootstrapInputs'):
        changed = copy.deepcopy(bootstrap_build)
        if field == 'sha256':
            changed[field] = 'mismatched-package'
        elif field == 'archive':
            changed['hotspotBootstrapBuild']['sha256'] = 'mismatched-archive'
        elif field == 'forcedIncludeInputs':
            changed['hotspotBootstrapBuild'][field][0]['sha256'] = 'mismatched-abi'
        elif field == 'productionInputs':
            changed['hotspotBootstrapBuild'][field][0]['sourceSha256'] = 'mismatched-source'
        else:
            changed[field]['objectSha256'] = 'mismatched-object'
        with patch.object(module, 'report', lambda path: changed if Path(path) == bootstrap_path
                          else original_report(path)):
            result = module.collect_evidence(root)
            assert result['native_components']['openjdk']['jni_bootstrap_console_runs'] == [], field
            assert result['native_components']['openjdk']['jni_invocation_console_executed'] is True
            assert result['native_components']['openjdk']['jni_vm_created'] is True
            assert result['native']['minecraft_playable'] is False
        cases += 1
    def mismatched_bootstrap_runs(path):
        value = original_report(path)
        if Path(path).name.startswith('console-launch-1.18'):
            value = copy.deepcopy(value)
            value['runId'] = 'mismatched-run'
        return value
    with patch.object(module, 'report', mismatched_bootstrap_runs):
        mismatched = module.collect_evidence(root)['native_components']['openjdk']
        assert mismatched['jni_bootstrap_console_runs'] == []
        assert mismatched['jni_invocation_console_executed'] is True and mismatched['jni_vm_created'] is True
    cases += 1
    metadata_path = root / 'build/ps4-file-metadata/build-evidence.json'
    metadata_build = original_report(metadata_path)
    for field in ('sha256', 'fileMetadataInputs', 'libjavaIoBuild'):
        changed = copy.deepcopy(metadata_build)
        if field == 'sha256':
            changed[field] = 'mismatched-package'
        elif field == 'fileMetadataInputs':
            changed[field]['sourceSha256'] = 'mismatched-source'
        else:
            changed[field]['adapter']['objectSha256'] = 'mismatched-object'
        with patch.object(module, 'report', lambda path: changed if Path(path) == metadata_path
                          else original_report(path)):
            result = module.collect_evidence(root)
            assert result['native_components']['libjava']['file_metadata_console_tested'] is False
            assert result['native']['minecraft_playable'] is False
        cases += 1

    changed_receipt = original_report(root / 'artifacts/console-launch-1.17.json')
    changed_receipt = copy.deepcopy(changed_receipt)
    changed_receipt['runId'] = 'mismatched-run'
    with patch.object(module, 'report', lambda path: changed_receipt
                      if Path(path).name == 'console-launch-1.17.json' else original_report(path)):
        result = module.collect_evidence(root)
        assert result['native_components']['libjava']['file_metadata_console_tested'] is False
    cases += 1

    module_receipt = original_report(root / 'artifacts/openjdk-module-context-console.json')
    assert evidence['native_components']['openjdk']['module_context_console_tested'] is True
    assert evidence['native_components']['openjdk']['module_context_console_runs'][0]['probes']['jvmModuleAddress']['status'] == 'failed'
    cases += 1
    for key in ('runId', 'packageSha256', 'capabilitiesSha256', 'contextOverlay'):
        changed = copy.deepcopy(module_receipt); changed[key] = 'mismatched-receipt'
        with patch.object(module, 'report', lambda path: changed if Path(path).name == 'openjdk-module-context-console.json'
                          else original_report(path)):
            result = module.collect_evidence(root)
            assert result['native_components']['openjdk']['module_context_console_tested'] is False
            assert result['native']['minecraft_playable'] is False
        cases += 1

zero_path = root / 'artifacts/openjdk-zero-bootstrap-console.json'
launch_path = root / 'artifacts/console-launch-1.20-crash.json'
zero_receipt, launch_receipt = original_report(zero_path), original_report(launch_path)

# Saved PASS strings, pending-as-return fields, version changes and typed JSON
# tampering must fail full reconstruction of the immutable crash receipts.
changes = [lambda value: value.update(appVersion='1.19'),
           lambda value: value.update(runId='stale-run'),
           lambda value: value.update(packageSha256='0' * 64),
           lambda value: value.update(preservationIndexSha256='0' * 64),
           lambda value: value['result'].update(createReturnCode=0),
           lambda value: value['result'].update(runtimeStage='10'),
           lambda value: value['outcomes'].update(status='passed', jniCreateReturned=True,
                                                  jniCreateReturnCode=78),
           lambda value: value['outcomes'].update(jniCreateReturned=0),
           lambda value: value.update(jniVmCreated=True, javaExecuted=True, nativePlay=True)]
for change in changes:
    altered = copy.deepcopy(zero_receipt)
    change(altered)
    with patch.object(module, 'report', lambda path: altered if Path(path) == zero_path else original_report(path)):
        summary = module.zero_bootstrap_console_summary(root, '1.20')
        assert summary['console_tested'] is False and summary['status'] == 'unverified'
        assert summary['jni_create_return_code'] is None and summary['jni_create_returned'] is False
        assert summary['jni_vm_created'] is summary['java_executed'] is summary['native_play'] is False
    cases += 1

altered_launch = copy.deepcopy(launch_receipt)
altered_launch['crashProvenance']['debugCoreDumpAvailable'] = True
with patch.object(module, 'report', lambda path: altered_launch if Path(path) == launch_path else original_report(path)):
    assert module.zero_bootstrap_console_summary(root, '1.20')['console_tested'] is False
cases += 1

# Refuse reads of every mutable original preserved for 1.20. A changed canonical
# 1.21 builder/report/source must not invalidate the hash-bound historical run.
index = original_report(Path(zero_receipt['preservationIndex']))
original_open = Path.open
mutable_originals = {Path(row['originalPath']).resolve() for row in index['files']}
def historical_open(path, *args, **kwargs):
    assert path.resolve() not in mutable_originals, 'Historical proof read current mutable input: ' + str(path)
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', historical_open):
    historical_summary = module.zero_bootstrap_console_summary(root, '1.20')
    assert historical_summary['console_tested'] is True
    source = historical_summary['native_source']
    assert source['build_sha256'] == source['historical_sha256']
    assert Path(source['historical_path']).is_relative_to(Path(zero_receipt['preservationIndex']).parent)
    assert 'no assertion about current source' in historical_summary['source_scope']
cases += 1

# Simulate corrupt frozen bytes without changing any real file or receipt.
frozen_source = Path(historical_summary['native_source']['historical_path']).resolve()
builder_original = Path(zero_receipt['zeroBuild']['builder']['path']).resolve()
frozen_builder = Path(next(row['preservedPath'] for row in index['files'] if
                          Path(row['originalPath']).resolve() == builder_original)).resolve()
for damaged_path in (frozen_source, frozen_builder,
                     Path(zero_receipt['zeroBuild']['hotspotArchive']['path']).resolve()):
    def corrupt_open(path, *args, **kwargs):
        if path.resolve() == damaged_path and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
            return io.BytesIO(b'corrupted historical input; PC test only')
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', corrupt_open):
        assert module.zero_bootstrap_console_summary(root, '1.20')['console_tested'] is False, damaged_path
    cases += 1

# Native counters and canaries are checked before a gate-10 interpretation.
hardware_path = Path(zero_receipt['sourceDirectory']) / 'capabilities.json'
hardware = original_report(hardware_path)
for area, key, value in (('jvmZeroBootstrap', 'createReturnCode', 0),
                        ('jvmZeroBootstrap', 'runtimeStage', '10'),
                        ('jvmSynchronization', 'canariesIntact', False)):
    changed = copy.deepcopy(hardware)
    changed['probes'][area][key] = value
    def changed_hardware_open(path, *args, **kwargs):
        if path == hardware_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(json.dumps(changed))
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', changed_hardware_open):
        assert module.zero_bootstrap_console_summary(root, '1.20')['console_tested'] is False, (area, key)
    cases += 1

# Invalid 1.20 evidence cannot enter the matched hardware set or promote the
# any candidate through its invalid receipt; genuine later successes remain available.
altered = copy.deepcopy(zero_receipt)
altered['outcomes']['jniCreateReturned'] = True
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: altered if Path(path) == zero_path else original_report(path)):
    rejected = module.collect_evidence(root)
    assert rejected['zero_bootstrap_console']['app_version'] == '1.29'
    assert [summary['app_version'] for summary in rejected['zero_bootstrap_console_history']] == ['1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29']
    assert all(run['appVersion'] != '1.20' for run in rejected['matched_console_run_identities'])
    assert rejected['embedded_preflight_console']['console_tested'] is True
    assert rejected['native_components']['openjdk']['jni_invocation_console_executed'] is True
    assert rejected['zero_runtime_candidate']['console_tested'] is current_live_tested
    assert rejected['native']['minecraft_playable'] is False
cases += 1

zero121_path = root / 'artifacts/openjdk-zero-bootstrap-console-1.21.json'
zero121 = original_report(zero121_path)
for change in (lambda value: value['result'].update(createReturnCode=78),
               lambda value: value.update(appVersion='1.22'),
               lambda value: value.update(runId='stale-run'),
               lambda value: value.update(packageSha256='0' * 64),
               lambda value: value.update(preservationIndexSha256='0' * 64),
               lambda value: value['result'].update(createReturned=True),
               lambda value: value['result'].update(destroyCode=0),
               lambda value: value['result'].update(vmPhase=407),
               lambda value: value['outcomes'].update(classLoaderInit1Returned=True),
               lambda value: value['crashProvenance'].update(source='attached screenshot', screenshotFileSaved=True),
               lambda value: value['crashProvenance'].update(crashCauseEstablished=True),
               lambda value: value['vmStartupEvidence']['lastPhase'].update(name='create_vm_success')):
    changed = copy.deepcopy(zero121)
    change(changed)
    with patch.object(module, 'report', lambda path: changed if Path(path) == zero121_path else original_report(path)):
        summary = module.zero_bootstrap_console_summary(root, '1.21')
        assert summary['console_tested'] is False and summary['jni_create_return_code'] is None
        assert summary['jni_vm_created'] is summary['java_executed'] is summary['native_play'] is False
    cases += 1

index121 = original_report(Path(zero121['preservationIndex']))
mutable121 = {Path(row['originalPath']).resolve() for row in index121['files']}
def historical121_open(path, *args, **kwargs):
    assert path.resolve() not in mutable121, '1.21 proof read a current mutable input: ' + str(path)
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', historical121_open):
    summary121 = module.zero_bootstrap_console_summary(root, '1.21')
    assert summary121['console_tested'] is True and summary121['last_durable_vm_phase'] == 406
cases += 1

trace_source = Path(next(unit['generated'] for unit in zero121['vmStartupEvidence']['traceInputs'] if
                        unit['source'] == 'src/hotspot/share/runtime/init.cpp')).resolve()
def corrupt_trace_open(path, *args, **kwargs):
    if path.resolve() == trace_source and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
        return io.BytesIO(b'corrupted phase source; PC test only')
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', corrupt_trace_open):
    assert module.zero_bootstrap_console_summary(root, '1.21')['console_tested'] is False
cases += 1

hardware121_path = Path(zero121['sourceDirectory']) / 'capabilities.json'
hardware121 = original_report(hardware121_path)
for key, value in (('createReturnCode', 78), ('destroyCode', 78), ('vmPhase', 407), ('pollingBadProtectCode', 78)):
    changed121 = copy.deepcopy(hardware121)
    changed121['probes']['jvmZeroBootstrap'][key] = value
    def invalid121_open(path, *args, **kwargs):
        if path == hardware121_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(json.dumps(changed121))
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid121_open):
        assert module.zero_bootstrap_console_summary(root, '1.21')['console_tested'] is False, key
    cases += 1

log121_path = Path(zero121['sourceDirectory']) / 'diagnostic.log'
log121 = log121_path.read_text(encoding='utf-8')
for invalid_log in (log121.replace('stage=Zero VM phase 215\n', ''), log121 + 'stage=Zero VM phase 407\n'):
    def invalid_phase_open(path, *args, **kwargs):
        if path == log121_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_log)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_phase_open):
        assert module.zero_bootstrap_console_summary(root, '1.21')['console_tested'] is False
    cases += 1

changed121 = copy.deepcopy(zero121)
changed121['outcomes']['jniCreateReturned'] = True
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: changed121 if Path(path) == zero121_path else original_report(path)):
    fallback = module.collect_evidence(root)
    assert fallback['zero_bootstrap_console']['app_version'] == '1.29'
    assert [summary['app_version'] for summary in fallback['zero_bootstrap_console_history']] == ['1.20', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29']
    assert all(run['appVersion'] != '1.21' for run in fallback['matched_console_run_identities'])
    assert fallback['embedded_preflight_console']['console_tested'] is True
    assert fallback['native_components']['openjdk']['jni_invocation_console_executed'] is True
    assert fallback['zero_runtime_candidate']['console_tested'] is current_live_tested
    assert fallback['native']['minecraft_playable'] is False
cases += 1

# The new 1.22 observation advances beyond ClassLoader while retaining explicit
# failed native-path resolution and absent JNI returns. It must reconstruct
# both flat capture and exact per-run FTP history, using frozen production bytes.
zero122_path = root / 'artifacts/openjdk-zero-bootstrap-console-1.22.json'
zero122 = original_report(zero122_path)
for change in (lambda value: value.update(runId='stale-run'),
               lambda value: value.update(packageSha256='0' * 64),
               lambda value: value.update(preservationIndexSha256='0' * 64),
               lambda value: value['result'].update(createReturnCode=78),
               lambda value: value['result'].update(destroyCode=0),
               lambda value: value['result'].update(createReturned=True),
               lambda value: value['result'].update(vmPhase=461),
               lambda value: value['result'].update(canonicalizerNativeCalls=1),
               lambda value: value['result'].update(canonicalizerNativeSucceeded=True),
               lambda value: value['result'].update(canonicalizerNativeErrnoAvailable=True),
               lambda value: value['outcomes'].update(classLoaderInit1Returned=False),
               lambda value: value['outcomes'].update(universeInitReturned=True),
               lambda value: value['outcomes'].update(nativePathResolutionConfirmed=True),
               lambda value: value['outcomes']['canonicalizer'].update(nativeCalls=1),
               lambda value: value['crashProvenance'].update(ceCodeTranscribed='CE-34878-0'),
               lambda value: value['runHistoryEvidence'].update(capabilitiesSha256='0' * 64)):
    changed122 = copy.deepcopy(zero122); change(changed122)
    with patch.object(module, 'report', lambda path: changed122 if Path(path) == zero122_path else original_report(path)):
        summary = module.zero_bootstrap_console_summary(root, '1.22')
        assert summary['console_tested'] is False and summary['jni_create_return_code'] is None
        assert summary['jni_vm_created'] is summary['java_executed'] is summary['native_play'] is False
    cases += 1

index122 = original_report(Path(zero122['preservationIndex']))
mutable122 = {Path(row['originalPath']).resolve() for row in index122['files']}
def historical122_open(path, *args, **kwargs):
    assert path.resolve() not in mutable122, '1.22 proof read a current mutable input: ' + str(path)
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', historical122_open):
    summary122 = module.zero_bootstrap_console_summary(root, '1.22')
    assert summary122['console_tested'] is True and summary122['last_durable_vm_phase'] == 460
    assert summary122['class_loader_init1_returned'] is True
    assert summary122['canonicalizer']['nativeCalls'] == 0
    assert summary122['canonicalizer']['nativeErrnoAvailable'] is False
cases += 1

for original in (zero122['zeroBuild']['classLoaderBootstrap']['source'],
                 zero122['zeroBuild']['canonicalizerBackend']['source']):
    preserved = Path(next(row['preservedPath'] for row in index122['files'] if
                         Path(row['originalPath']).resolve() == Path(original).resolve())).resolve()
    def corrupted122_open(path, *args, **kwargs):
        if path.resolve() == preserved and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
            return io.BytesIO(b'corrupted frozen ClassLoader/native-realpath; PC test only')
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', corrupted122_open):
        assert module.zero_bootstrap_console_summary(root, '1.22')['console_tested'] is False
    cases += 1

hardware122_path = Path(zero122['sourceDirectory']) / 'capabilities.json'
hardware122 = original_report(hardware122_path)
for key, value in (('createReturnCode', 78), ('vmPhase', 461), ('canonicalizerNativeCalls', 1),
                   ('canonicalizerNativeSucceeded', True), ('canonicalizerNativeErrnoAvailable', True)):
    changed_hardware122 = copy.deepcopy(hardware122)
    changed_hardware122['probes']['jvmZeroBootstrap'][key] = value
    def invalid122_open(path, *args, **kwargs):
        if path == hardware122_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(json.dumps(changed_hardware122))
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid122_open):
        assert module.zero_bootstrap_console_summary(root, '1.22')['console_tested'] is False, key
    cases += 1

log122_path = Path(zero122['sourceDirectory']) / 'diagnostic.log'
log122 = log122_path.read_text(encoding='utf-8')
for invalid_log in (log122.replace('stage=Zero VM phase 407\n', ''), log122 + 'stage=Zero VM phase 461\n'):
    def invalid_phase122_open(path, *args, **kwargs):
        if path == log122_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_log)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_phase122_open):
        assert module.zero_bootstrap_console_summary(root, '1.22')['console_tested'] is False
    cases += 1

history122_cap = Path(zero122['runHistoryEvidence']['sourceDirectory']) / 'capabilities.json'
def corrupt_exact_history_open(path, *args, **kwargs):
    if path == history122_cap and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
        return io.BytesIO(b'corrupted exact run history; PC test only')
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', corrupt_exact_history_open):
    assert module.zero_bootstrap_console_summary(root, '1.22')['console_tested'] is False
cases += 1

changed122 = copy.deepcopy(zero122)
changed122['outcomes']['nativePathResolutionConfirmed'] = True
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: changed122 if Path(path) == zero122_path else original_report(path)):
    fallback122 = module.collect_evidence(root)
    assert fallback122['zero_bootstrap_console']['app_version'] == '1.29'
    assert fallback122['zero_bootstrap_console']['last_durable_vm_phase'] == 1009
    assert [summary['app_version'] for summary in fallback122['zero_bootstrap_console_history']] == ['1.20', '1.21', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29']
    assert all(run['appVersion'] != '1.22' for run in fallback122['matched_console_run_identities'])
    assert fallback122['zero_runtime_candidate']['console_tested'] is current_live_tested
    assert fallback122['zero_runtime_candidate']['jni_vm_created'] is fallback122['zero_runtime_candidate']['java_executed'] is current_live_tested
cases += 1

# Native heap initialization return codes stay separate from JNI_CreateJavaVM
# and Java/GC execution. Validate source-bound scope return and Gen heap phases.
zero123_path = root / 'artifacts/openjdk-zero-bootstrap-console-1.23.json'
zero123 = original_report(zero123_path)
for change in (lambda value: value.update(runId='stale-run'),
               lambda value: value.update(packageSha256='0' * 64),
               lambda value: value['result'].update(createReturnCode=0),
               lambda value: value['result'].update(createReturned=True),
               lambda value: value['result'].update(vmPhase=721),
               lambda value: value['outcomes'].update(universeHeapInitializeCode=78),
               lambda value: value['outcomes'].update(genCollectedHeapInitializeCode=78),
               lambda value: value['outcomes'].update(tlabInitializeReturned=False),
               lambda value: value['outcomes'].update(metaspaceGlobalInitializeReturned=True),
               lambda value: value['outcomes'].update(javaGcExecutionConfirmed=True),
               lambda value: value['vmStartupEvidence'].update(observedPhaseCount=365),
               lambda value: value['vmStartupEvidence'].update(markerInventoryCount=361),
               lambda value: value['outcomes'].update(jniCreateReturned=True, jniCreateReturnCode=0),
               lambda value: value['outcomes'].update(nativePathResolutionConfirmed=True),
               lambda value: value['vmStartupEvidence']['scopeReturnMarker'].update(phase=776),
               lambda value: value['vmStartupEvidence']['scopeReturnMarker'].update(directReturnExpressionRetained=False)):
    changed123 = copy.deepcopy(zero123); change(changed123)
    with patch.object(module, 'report', lambda path: changed123 if Path(path) == zero123_path else original_report(path)):
        rejected123 = module.zero_bootstrap_console_summary(root, '1.23')
        assert rejected123['console_tested'] is False and rejected123['jni_create_return_code'] is None
        assert rejected123['jni_vm_created'] is rejected123['java_executed'] is rejected123['native_play'] is False
    cases += 1

index123 = original_report(Path(zero123['preservationIndex']))
mutable123 = {Path(row['originalPath']).resolve() for row in index123['files']}
def historical123_open(path, *args, **kwargs):
    assert path.resolve() not in mutable123, '1.23 proof read a current mutable input: ' + str(path)
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', historical123_open):
    summary123 = module.zero_bootstrap_console_summary(root, '1.23')
    assert summary123['console_tested'] is True and summary123['last_durable_vm_phase'] == 720
    assert summary123['native_heap_startup']['universe_heap_initialize_code'] == 0
    assert summary123['native_heap_startup']['java_gc_execution_confirmed'] is False
cases += 1

scope_header = zero123['vmStartupEvidence']['scopeReturnMarker']['configurationHeader']['path']
gen_heap = next(unit['generated'] for unit in zero123['vmStartupEvidence']['traceInputs'] if
                unit['source'] == 'src/hotspot/share/gc/shared/genCollectedHeap.cpp')
for original in (scope_header, gen_heap):
    preserved123 = Path(next(row['preservedPath'] for row in index123['files'] if
                            Path(row['originalPath']).resolve() == Path(original).resolve())).resolve()
    def corrupt_heap_source_open(path, *args, **kwargs):
        if path.resolve() == preserved123 and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
            return io.BytesIO(b'corrupted heap scope return/source; PC test only')
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', corrupt_heap_source_open):
        assert module.zero_bootstrap_console_summary(root, '1.23')['console_tested'] is False
    cases += 1

log123_path = Path(zero123['sourceDirectory']) / 'diagnostic.log'
log123 = log123_path.read_text(encoding='utf-8')
for invalid_log in (log123.replace('stage=Zero VM phase 718\n', ''),
                    log123.replace('stage=Zero VM phase 775\n', ''),
                    log123.replace('stage=Zero VM phase 838\n', ''),
                    log123 + 'stage=Zero VM phase 721\n'):
    def invalid_heap_log_open(path, *args, **kwargs):
        if path == log123_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_log)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_heap_log_open):
        assert module.zero_bootstrap_console_summary(root, '1.23')['console_tested'] is False
    cases += 1

changed123 = copy.deepcopy(zero123)
changed123['outcomes']['javaGcExecutionConfirmed'] = True
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: changed123 if Path(path) == zero123_path else original_report(path)):
    fallback123 = module.collect_evidence(root)
    assert fallback123['zero_bootstrap_console']['app_version'] == '1.29'
    assert fallback123['zero_bootstrap_console']['last_durable_vm_phase'] == 1009
    assert [summary['app_version'] for summary in fallback123['zero_bootstrap_console_history']] == ['1.20', '1.21', '1.22', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29']
    assert all(run['appVersion'] != '1.23' for run in fallback123['matched_console_run_identities'])
    assert fallback123['zero_runtime_candidate']['console_tested'] is current_live_tested
    assert fallback123['zero_runtime_candidate']['jni_vm_created'] is fallback123['zero_runtime_candidate']['java_executed'] is current_live_tested
cases += 1

# The 1.24 crash has two simultaneous observations: phase138 was appended to
# the main-thread log, phase137 remained in the capabilities snapshot, and the
# fixed flat ErrorFile identifies the VMThread semaphore guarantee separately.
zero124_path = root / 'artifacts/openjdk-zero-bootstrap-console-1.24.json'
zero124 = original_report(zero124_path)
fatal124 = zero124['crashProvenance']['fatalReport']
assert fatal124['sha256'] == '01f09757c64ca14261039958b78b3840f61aa315e9721227bf1d28f7d56f1f21'
assert fatal124['header']['time'] == '2026-10-08T18:18:04+00:00'
assert fatal124['header']['elapsedSeconds'] == 3.411158
for change in (lambda value: value.update(runId='stale-run'),
               lambda value: value.update(packageSha256='0' * 64),
               lambda value: value.update(preservationIndexSha256='0' * 64),
               lambda value: value['result'].update(vmPhase=138),
               lambda value: value['result'].update(createReturned=True, createReturnCode=0),
               lambda value: value['result'].update(vmPresent=True),
               lambda value: value['result'].update(envPresent=True),
               lambda value: value['result'].update(javaExecuted=True),
               lambda value: value['outcomes'].update(lastDurableVmPhase=137),
               lambda value: value['outcomes'].update(capabilitiesVmPhase=138),
               lambda value: value['outcomes']['snapshotLag'].update(lastCapabilitiesPhase=138),
               lambda value: value['outcomes'].update(metaspaceGlobalInitializeReturned=False),
               lambda value: value['outcomes'].update(initGlobalsReturned=False),
               lambda value: value['outcomes'].update(vmThreadStartReturned=False),
               lambda value: value['outcomes'].update(vmInfoPropertyReturned=True),
               lambda value: value['outcomes'].update(javaGcExecutionConfirmed=True),
               lambda value: value['crashProvenance']['fatalReport'].update(sha256='0' * 64),
               lambda value: value['crashProvenance']['fatalReport'].update(belongsToRetainedRunFolder=True),
               lambda value: value['crashProvenance']['fatalReport']['header'].update(time='2026-10-08T18:17:04+00:00'),
               lambda value: value['crashProvenance']['fatalReport']['header'].update(pid=77),
               lambda value: value['crashProvenance']['fatalReport']['header'].update(errnoName='ENOMEM'),
               lambda value: value['crashProvenance'].update(underlyingErrnoCauseEstablished=True),
               lambda value: value['runHistoryEvidence'].update(jvmErrorLogAvailable=True)):
    changed124 = copy.deepcopy(zero124); change(changed124)
    with patch.object(module, 'report', lambda path: changed124 if Path(path) == zero124_path else original_report(path)):
        rejected124 = module.zero_bootstrap_console_summary(root, '1.24')
        assert rejected124['console_tested'] is False and rejected124['jni_create_return_code'] is None
        assert rejected124['jni_vm_created'] is rejected124['java_executed'] is rejected124['native_play'] is False
    cases += 1

index124 = original_report(Path(zero124['preservationIndex']))
# Immutable delivery/build/upload/emulator receipts are intentionally checked
# at their original paths. Production inputs must use historical copied bytes.
receipt_paths124 = {Path(zero124[key]).resolve() for key in
                   ('deliveryReceipt', 'buildEvidence', 'verifiedUploadPath')}
receipt_paths124.add(Path(zero124['emulatorEvidence']['report']).resolve())
mutable124 = {Path(row['originalPath']).resolve() for row in index124['files']} - receipt_paths124
def historical124_open(path, *args, **kwargs):
    assert path.resolve() not in mutable124, '1.24 proof read a current mutable input: ' + str(path)
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', historical124_open):
    summary124 = module.zero_bootstrap_console_summary(root, '1.24')
    assert summary124['console_tested'] is True and summary124['last_durable_vm_phase'] == 138
    assert summary124['capabilities_vm_phase'] == 137
    assert summary124['fatal_report']['header']['errnoName'] == 'ENOSPC'
cases += 1

fatal124_path = Path(fatal124['path'])
fatal124_text = fatal124_path.read_text(encoding='utf-8')
def corrupt_fatal124_open(path, *args, **kwargs):
    if path == fatal124_path and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
        return io.BytesIO(b'corrupted fixed flat ErrorFile; PC test only')
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', corrupt_fatal124_open):
    assert module.zero_bootstrap_console_summary(root, '1.24')['console_tested'] is False
cases += 1

for invalid_fatal in (fatal124_text.replace('Thu Oct  8 18:18:04 2026', 'Thu Oct  8 18:17:04 2026'),
                      fatal124_text.replace('3.411158 seconds', '3.000000 seconds'),
                      fatal124_text.replace('pid=68, tid=101170', 'pid=77, tid=101170'),
                      fatal124_text.replace('(errno=ENOSPC)', '(errno=ENOMEM)')):
    def invalid_fatal124_open(path, *args, **kwargs):
        if path == fatal124_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_fatal)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_fatal124_open):
        assert module.zero_bootstrap_console_summary(root, '1.24')['console_tested'] is False
    cases += 1

latest124_cap = Path(zero124['sourceDirectory']) / 'capabilities.json'
latest124 = original_report(latest124_cap)
for key, value in (('vmPhase', 138), ('createReturned', True), ('vmPresent', True), ('envPresent', True)):
    changed_latest124 = copy.deepcopy(latest124)
    changed_latest124['probes']['jvmZeroBootstrap'][key] = value
    def invalid_latest124_open(path, *args, **kwargs):
        if path == latest124_cap and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(json.dumps(changed_latest124))
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_latest124_open):
        assert module.zero_bootstrap_console_summary(root, '1.24')['console_tested'] is False, key
    cases += 1

log124_path = Path(zero124['sourceDirectory']) / 'diagnostic.log'
log124 = log124_path.read_text(encoding='utf-8')
for invalid_log in (log124.replace('stage=Zero VM phase 138\n', ''),
                    log124 + 'stage=Zero VM phase 139\n'):
    def invalid_latest124_log_open(path, *args, **kwargs):
        if path == log124_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_log)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_latest124_log_open):
        assert module.zero_bootstrap_console_summary(root, '1.24')['console_tested'] is False
    cases += 1

history124_cap = Path(zero124['runHistoryEvidence']['sourceDirectory']) / 'capabilities.json'
def corrupt_exact124_open(path, *args, **kwargs):
    if path == history124_cap and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
        return io.BytesIO(b'corrupted independently retrieved exact snapshot; PC test only')
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', corrupt_exact124_open):
    assert module.zero_bootstrap_console_summary(root, '1.24')['console_tested'] is False
cases += 1

changed124 = copy.deepcopy(zero124)
changed124['crashProvenance']['fatalReport']['sha256'] = '0' * 64
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: changed124 if Path(path) == zero124_path else original_report(path)):
    fallback124 = module.collect_evidence(root)
    assert fallback124['zero_bootstrap_console']['app_version'] == '1.29'
    assert fallback124['zero_bootstrap_console']['last_durable_vm_phase'] == 1009
    assert [summary['app_version'] for summary in fallback124['zero_bootstrap_console_history']] == ['1.20', '1.21', '1.22', '1.23', '1.25', '1.26', '1.27', '1.28', '1.29']
    assert all(run['appVersion'] != '1.24' for run in fallback124['matched_console_run_identities'])
    assert fallback124['zero_runtime_candidate']['console_tested'] is current_live_tested
    assert fallback124['native']['minecraft_playable'] is False
cases += 1

# A new current candidate cannot inherit hardware validation from the frozen
# 1.26 trace, even if its altered build report claims it has been console-tested.
current126_path = root / 'artifacts/openjdk-zero-runtime-build.json'
candidate126 = copy.deepcopy(original_report(current126_path))
candidate126['hotspotArchive']['sha256'] = 'f' * 64
candidate126['consoleTested'] = True
candidate126['jniVmCreated'] = True
candidate126['javaExecuted'] = True
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: candidate126 if Path(path) == current126_path else original_report(path)):
    separate126 = module.collect_evidence(root)
    assert separate126['zero_bootstrap_console']['app_version'] == '1.29'
    assert separate126['zero_bootstrap_console']['last_durable_vm_phase'] == 1009
    assert separate126['zero_runtime_candidate']['archive'] == candidate126['hotspotArchive']
    assert separate126['zero_runtime_candidate']['console_tested'] is False
    assert separate126['zero_runtime_candidate']['jni_vm_created'] is separate126['zero_runtime_candidate']['java_executed'] is False
    assert separate126['native']['minecraft_playable'] is False
cases += 1

# The 1.25 native semaphore observations and internal Java bootstrap frames
# do not establish a returned JNI VM or a successful user Java probe.
zero125_path = root / 'artifacts/openjdk-zero-bootstrap-console-1.25.json'
zero125 = original_report(zero125_path)
fatal125 = zero125['crashProvenance']['fatalReport']
assert fatal125['sha256'] == 'a0ea03b0c72420d61a862cb440714fab3a7fedf1136fd44090aa4f31a552817e'
assert fatal125['header']['time'] == '2026-10-08T18:48:13+00:00'
assert fatal125['header']['elapsedSeconds'] == 3.350987
for change in (lambda value: value.update(runId='stale-run'),
               lambda value: value.update(preservationIndexSha256='0' * 64),
               lambda value: value['result'].update(vmPhase=139),
               lambda value: value['result'].update(createReturned=True, createReturnCode=0),
               lambda value: value['result'].update(vmPresent=True),
               lambda value: value['result'].update(envPresent=True),
               lambda value: value['result'].update(javaExecuted=True),
               lambda value: value['outcomes'].update(lastDurableVmPhase=141),
               lambda value: value['outcomes'].update(javaLangClassesInitializeReturned=True),
               lambda value: value['outcomes'].update(nativeSemaphorePreflightPassed=False),
               lambda value: value['outcomes'].update(nativeSemaphoreCasesPassed=14),
               lambda value: value['outcomes'].update(bootstrapInternalJavaFramesObserved=False),
               lambda value: value['outcomes'].update(userJavaProbeExecuted=True),
               lambda value: value['outcomes'].update(fullJavaCompatibilityEstablished=True),
               lambda value: value['outcomes'].update(javaGcExecutionConfirmed=True),
               lambda value: value['semaphorePreflightEvidence'].update(status='passed'),
               lambda value: value['semaphorePreflightEvidence'].update(completedCases=14),
               lambda value: value['semaphorePreflightEvidence']['cases'][0].update(status='failed'),
               lambda value: value['semaphorePreflightEvidence']['productionAdapter'].update(sourceSha256='0' * 64),
               lambda value: value['semaphorePreflightEvidence']['pcBoundaryReference'].update(sha256='0' * 64),
               lambda value: value['semaphorePreflightEvidence']['pcPreJniFailureGateReference'].update(sha256='0' * 64),
               lambda value: value['semaphorePreflightEvidence'].update(preJniFailureGateVerified=False),
               lambda value: value['semaphorePreflightEvidence'].update(javaExecuted=True),
               lambda value: value['crashProvenance']['fatalReport'].update(sha256='0' * 64),
               lambda value: value['crashProvenance']['fatalReport'].update(belongsToRetainedRunFolder=True),
               lambda value: value['crashProvenance']['fatalReport']['header'].update(sourceLine=45),
               lambda value: value['crashProvenance']['fatalReport']['header'].update(pid=68),
               lambda value: value['crashProvenance']['fatalReport']['header'].update(errnoName='ENOSPC'),
               lambda value: value['crashProvenance']['fatalReport'].update(bootstrapInternalJavaFrames=[]),
               lambda value: value['crashProvenance']['fatalReport'].update(userJavaProbeExecuted=True),
               lambda value: value['crashProvenance']['fatalReport'].update(fullJavaCompatibilityEstablished=True),
               lambda value: value['runHistoryEvidence'].update(jvmErrorLogAvailable=True)):
    changed125 = copy.deepcopy(zero125); change(changed125)
    with patch.object(module, 'report', lambda path: changed125 if Path(path) == zero125_path else original_report(path)):
        rejected125 = module.zero_bootstrap_console_summary(root, '1.25')
        assert rejected125['console_tested'] is False and rejected125['jni_create_return_code'] is None
        assert rejected125['jni_vm_created'] is rejected125['java_executed'] is rejected125['native_play'] is False
    cases += 1

index125 = original_report(Path(zero125['preservationIndex']))
receipt_paths125 = {Path(zero125[key]).resolve() for key in
                   ('deliveryReceipt', 'buildEvidence', 'verifiedUploadPath')}
receipt_paths125.add(Path(zero125['emulatorEvidence']['report']).resolve())
mutable125 = {Path(row['originalPath']).resolve() for row in index125['files']} - receipt_paths125
def historical125_open(path, *args, **kwargs):
    assert path.resolve() not in mutable125, '1.25 proof read a current mutable input: ' + str(path)
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', historical125_open):
    summary125 = module.zero_bootstrap_console_summary(root, '1.25')
    assert summary125['console_tested'] is True and summary125['last_durable_vm_phase'] == 140
    assert summary125['native_semaphore_preflight']['passed_cases'] == 8
    assert summary125['bootstrap_internal_java_frames_observed'] is True
    assert summary125['user_java_probe_executed'] is summary125['full_java_compatibility_established'] is False
cases += 1

for original in (zero125['semaphorePreflightEvidence']['productionAdapter']['source'],
                 zero125['semaphorePreflightEvidence']['productionAdapter']['generatedSource']):
    preserved125 = Path(next(row['preservedPath'] for row in index125['files'] if
                            Path(row['originalPath']).resolve() == Path(original).resolve())).resolve()
    def corrupt_native_sem125_open(path, *args, **kwargs):
        if path.resolve() == preserved125 and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
            return io.BytesIO(b'corrupted frozen native semaphore adapter/redirect; PC test only')
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', corrupt_native_sem125_open):
        assert module.zero_bootstrap_console_summary(root, '1.25')['console_tested'] is False
    cases += 1

fatal125_path = Path(fatal125['path'])
fatal125_text = fatal125_path.read_text(encoding='utf-8')
def corrupt_fatal125_open(path, *args, **kwargs):
    if path == fatal125_path and (args[0] if args else kwargs.get('mode', 'r')) == 'rb':
        return io.BytesIO(b'corrupted fixed Java bootstrap ErrorFile; PC test only')
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', corrupt_fatal125_open):
    assert module.zero_bootstrap_console_summary(root, '1.25')['console_tested'] is False
cases += 1

for invalid_fatal in (fatal125_text.replace('Thu Oct  8 18:48:13 2026', 'Thu Oct  8 18:18:04 2026'),
                      fatal125_text.replace('3.350987 seconds', '3.000000 seconds'),
                      fatal125_text.replace('pid=73, tid=101132', 'pid=68, tid=101132'),
                      fatal125_text.replace('JNU_NewStringPlatform missing', 'JNU_NewStringPlatform linked'),
                      fatal125_text.replace('jdk.internal.util.SystemProps$Raw.vmProperties()', 'Ps4JavaBootstrapProbe.main()')):
    def invalid_fatal125_open(path, *args, **kwargs):
        if path == fatal125_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_fatal)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_fatal125_open):
        assert module.zero_bootstrap_console_summary(root, '1.25')['console_tested'] is False
    cases += 1

log125_path = Path(zero125['sourceDirectory']) / 'diagnostic.log'
log125 = log125_path.read_text(encoding='utf-8')
native_case = 'stage=Zero native semaphore case 4 bounded timeout passed\n'
for invalid_log in (log125.replace(native_case, ''),
                    log125.replace(native_case, native_case + native_case),
                    log125.replace('stage=Zero native semaphore preflight passed\n', ''),
                    log125.replace('stage=Zero VM phase 140\n', ''),
                    log125 + 'stage=Zero VM phase 141\n'):
    def invalid_native_sem125_log_open(path, *args, **kwargs):
        if path == log125_path and (args[0] if args else kwargs.get('mode', 'r')) == 'r':
            return io.StringIO(invalid_log)
        return original_open(path, *args, **kwargs)
    with patch.object(Path, 'open', invalid_native_sem125_log_open):
        assert module.zero_bootstrap_console_summary(root, '1.25')['console_tested'] is False
    cases += 1

changed125 = copy.deepcopy(zero125)
changed125['outcomes']['fullJavaCompatibilityEstablished'] = True
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)), \
     patch.object(module, 'report', lambda path: changed125 if Path(path) == zero125_path else original_report(path)):
    fallback125 = module.collect_evidence(root)
    assert fallback125['zero_bootstrap_console']['app_version'] == '1.29'
    assert fallback125['zero_bootstrap_console']['last_durable_vm_phase'] == 1009
    assert [summary['app_version'] for summary in fallback125['zero_bootstrap_console_history']] == ['1.20', '1.21', '1.22', '1.23', '1.24', '1.26', '1.27', '1.28', '1.29']
    assert all(run['appVersion'] != '1.25' for run in fallback125['matched_console_run_identities'])
    assert fallback125['native_components']['openjdk']['semaphore_preflight_console']['console_tested'] is True
    assert fallback125['zero_runtime_candidate']['console_tested'] is current_live_tested
    assert fallback125['native']['minecraft_playable'] is False
cases += 1

# PC candidate references cannot inherit the historical hardware result. A
# matching saved PASS must still bind the current report and production bytes.
pc_references = (
    ('openjdk-zero-runtime-reference.json', None, 44),
    ('openjdk-zero-class-loader-reference.json', 'classLoaderBootstrap', 11),
    ('openjdk-zero-realpath-reference.json', 'canonicalizerBackend', 82),
)
current_zero = original_report(root / 'artifacts/openjdk-zero-runtime-build.json')
with patch.object(module, 'digest', lru_cache(maxsize=None)(module.digest)):
    cached_digest = module.digest
    for name, section, count in pc_references:
        path = root / 'artifacts' / name
        saved = original_report(path)
        valid = module.pc_reference_summary(root, name, current_zero, section)
        assert valid['status'] == 'passed' and valid['current_inputs_verified'] is True, name
        assert type(valid['boundary_cases_passed']) is int and valid['boundary_cases_passed'] >= count
        assert valid['console_tested'] is valid['jni_vm_created'] is valid['java_executed'] is False
        cases += 1
        mutations = [lambda value: value['buildReport'].update(sha256='0' * 64),
                     lambda value: value['buildReport'].update(path=str(root / 'artifacts/openjdk-zero-bootstrap-console-1.21.json')),
                     lambda value: value.update(sourceCommit='stale-source'),
                     lambda value: value.update(consoleTested=True),
                     lambda value: value.update(jniVmCreated=True),
                     lambda value: value.update(javaExecuted=True),
                     lambda value: value.update(**({'boundaryChecksPassed': False} if 'boundaryChecksPassed' in value
                                                   else {'boundaryCasesPassed': False})),
                     lambda value: value.update(**({'boundaryChecksPassed': count - 1} if 'boundaryChecksPassed' in value
                                                   else {'boundaryCasesPassed': count - 1}))]
        if section:
            mutations.append(lambda value: value[section].update(objectSha256='0' * 64))
            mutations.append(lambda value: value['builder'].update(sha256='0' * 64))
        for mutate in mutations:
            altered_pc = copy.deepcopy(saved); mutate(altered_pc)
            with patch.object(module, 'report', lambda requested: altered_pc if Path(requested) == path else original_report(requested)):
                rejected_pc = module.pc_reference_summary(root, name, current_zero, section)
                assert rejected_pc['status'] == 'unverified' and rejected_pc['current_inputs_verified'] is False, name
                assert rejected_pc['boundary_cases_passed'] == 0
                assert rejected_pc['console_tested'] is rejected_pc['jni_vm_created'] is rejected_pc['java_executed'] is False
            cases += 1
        corrupt_paths = [Path(current_zero[key]['path']).resolve() for key in ('builder', 'hotspotArchive', 'candidate')]
        if section:
            corrupt_paths += [Path(current_zero[section][key]).resolve() for key in ('source', 'object')]
        else:
            corrupt_paths.append(Path(saved['source']['path']).resolve())
            corrupt_paths.append(Path(saved['imageMappingReference']['path']).resolve())
        if section == 'classLoaderBootstrap':
            corrupt_paths += [Path(current_zero[section][key]).resolve() for key in
                              ('canonicalizerSource', 'canonicalizerObject')]
            corrupt_paths.append(Path(current_zero[section]['canonicalizerHeaders'][0]['path']).resolve())
        if section == 'canonicalizerBackend':
            corrupt_paths += [Path(saved['metadataRecorder'][key]).resolve() for key in ('source', 'object')]
            corrupt_paths.append(Path(saved['sdkHeaders'][0]['path']).resolve())
            corrupt_paths.append(Path(saved['testScript']['path']).resolve())
        corrupt_paths.append(Path(current_zero['inputs'][0]['path']).resolve())
        for damaged in corrupt_paths:
            def damaged_digest(requested):
                return '0' * 64 if Path(requested).resolve() == damaged else cached_digest(requested)
            with patch.object(module, 'digest', damaged_digest):
                rejected_pc = module.pc_reference_summary(root, name, current_zero, section)
                assert rejected_pc['status'] == 'unverified' and rejected_pc['current_inputs_verified'] is False, (name, damaged)
            cases += 1

    semaphore_name = 'openjdk-zero-semaphore-reference.json'
    semaphore_path = root / 'artifacts' / semaphore_name
    semaphore = original_report(semaphore_path)
    valid_semaphore = module.pc_reference_summary(root, semaphore_name, current_zero, 'semaphoreAdapter')
    assert valid_semaphore['status'] == 'passed' and valid_semaphore['current_inputs_verified'] is True
    assert type(valid_semaphore['boundary_cases_passed']) is int and valid_semaphore['boundary_cases_passed'] >= 14
    assert valid_semaphore['console_tested'] is valid_semaphore['jni_vm_created'] is valid_semaphore['java_executed'] is False
    cases += 1
    semaphore_changes = [lambda value: value.update(status='passed'),
        lambda value: value.update(consoleVerified=True),
        lambda value: value.update(nativeSyscallsExecuted=True),
        lambda value: value.update(javaExecuted=True),
        lambda value: value.update(caseGroups=False),
        lambda value: value.update(caseGroups=13),
        lambda value: value['buildReport'].update(sha256='0' * 64),
        lambda value: value['productionCandidate'].update(sha256='0' * 64),
        lambda value: value['productionAdapter'].update(objectSha256='0' * 64),
        lambda value: value['productionAdapter'].update(generatedSourceSha256='0' * 64),
        lambda value: value.update(requiredLinkedSymbols=value['requiredLinkedSymbols'][:-1])]
    for mutate in semaphore_changes:
        changed_semaphore = copy.deepcopy(semaphore); mutate(changed_semaphore)
        with patch.object(module, 'report', lambda requested: changed_semaphore if Path(requested) == semaphore_path else original_report(requested)):
            rejected_semaphore = module.pc_reference_summary(root, semaphore_name, current_zero, 'semaphoreAdapter')
            assert rejected_semaphore['status'] == 'unverified' and rejected_semaphore['current_inputs_verified'] is False
            assert rejected_semaphore['console_tested'] is rejected_semaphore['jni_vm_created'] is rejected_semaphore['java_executed'] is False
        cases += 1
    for integration_key in semaphore['integrationChecks']:
        changed_semaphore = copy.deepcopy(semaphore)
        changed_semaphore['integrationChecks'][integration_key] = False
        with patch.object(module, 'report', lambda requested: changed_semaphore if Path(requested) == semaphore_path else original_report(requested)):
            assert module.pc_reference_summary(root, semaphore_name, current_zero, 'semaphoreAdapter')['current_inputs_verified'] is False
        cases += 1
    for source_key in ('source', 'header', 'object', 'generatedSource', 'generatedObject', 'pinnedSource'):
        damaged_semaphore = Path(current_zero['semaphoreAdapter'][source_key]).resolve()
        with patch.object(module, 'digest', lambda requested: '0' * 64
                          if Path(requested).resolve() == damaged_semaphore else cached_digest(requested)):
            assert module.pc_reference_summary(root, semaphore_name, current_zero, 'semaphoreAdapter')['current_inputs_verified'] is False
        cases += 1

    helper_name = 'openjdk-zero-helper-exports-reference.json'
    helper_path = root / 'artifacts' / helper_name
    helper = original_report(helper_path)
    valid_helper = module.pc_reference_summary(root, helper_name, current_zero, 'builtinRegistry')
    assert valid_helper['status'] == 'passed' and valid_helper['current_inputs_verified'] is True
    assert type(valid_helper['boundary_cases_passed']) is int and valid_helper['boundary_cases_passed'] >= 256
    assert valid_helper['typed_fixture_calls'] >= 3 and valid_helper['old_missing_helpers_reproduced'] >= 2
    assert valid_helper['jni_table_symbols'] == current_zero['builtinTable']['symbolCount']
    assert valid_helper['console_tested'] is valid_helper['jni_vm_created'] is valid_helper['java_executed'] is False
    cases += 1
    for mutate in (lambda value: value.update(consoleTested=True),
                   lambda value: value.update(targetJniExecuted=True),
                   lambda value: value.update(nativeSyscallsExecuted=True),
                   lambda value: value.update(javaExecuted=True),
                   lambda value: value.update(registryBoundaryChecksPassed=255),
                   lambda value: value.update(typedFixtureCalls=True),
                   lambda value: value.update(oldMissingHelpersReproduced=1),
                   lambda value: value.update(tableSymbolsVerified=220),
                   lambda value: value.update(fullPinnedJniUtilBodyPreserved=False),
                   lambda value: value.update(auxiliaryExportsSeparatedFromJniTable=False),
                   lambda value: value['buildReport'].update(sha256='0' * 64),
                   lambda value: value['productionRegistry'].update(sourceSha256='0' * 64),
                   lambda value: value['productionCandidate'].update(sha256='0' * 64),
                   lambda value: value.update(helperExports=value['helperExports'][:1]),
                   lambda value: value['helperSignatures'].update(JNU_NewStringPlatform='void* (*)(void*)')):
        changed_helper = copy.deepcopy(helper); mutate(changed_helper)
        with patch.object(module, 'report', lambda requested: changed_helper if Path(requested) == helper_path else original_report(requested)):
            rejected_helper = module.pc_reference_summary(root, helper_name, current_zero, 'builtinRegistry')
            assert rejected_helper['status'] == 'unverified' and rejected_helper['current_inputs_verified'] is False
            assert rejected_helper['console_tested'] is rejected_helper['jni_vm_created'] is rejected_helper['java_executed'] is False
        cases += 1
    for key in helper['integrationChecks']:
        changed_helper = copy.deepcopy(helper); changed_helper['integrationChecks'][key] = False
        with patch.object(module, 'report', lambda requested: changed_helper if Path(requested) == helper_path else original_report(requested)):
            assert module.pc_reference_summary(root, helper_name, current_zero, 'builtinRegistry')['current_inputs_verified'] is False
        cases += 1
    for damaged_helper in (Path(helper['productionRegistry']['source']).resolve(),
                           Path(helper['productionRegistry']['object']).resolve(),
                           Path(helper['fullPinnedHelperObject']['path']).resolve(),
                           Path(helper['frozen125Registry']['path']).resolve()):
        with patch.object(module, 'digest', lambda requested: '0' * 64
                          if Path(requested).resolve() == damaged_helper else cached_digest(requested)):
            assert module.pc_reference_summary(root, helper_name, current_zero, 'builtinRegistry')['current_inputs_verified'] is False
        cases += 1

    history_name = 'ps4-run-history-reference.json'
    history_path = root / 'artifacts' / history_name
    history = original_report(history_path)
    valid_history = module.pc_reference_summary(root, history_name)
    assert valid_history['status'] == 'passed' and type(valid_history['boundary_cases_passed']) is int
    assert valid_history['boundary_cases_passed'] >= 17
    assert valid_history['console_tested'] is valid_history['jni_vm_created'] is valid_history['java_executed'] is False
    cases += 1
    for mutate in (lambda value: value['nativeSource'].update(sha256='0' * 64),
                   lambda value: value['readerSource'].update(sha256='0' * 64),
                   lambda value: value['testSource'].update(sha256='0' * 64),
                   lambda value: value.update(nativeHelperSha256='0' * 64),
                   lambda value: value.update(consoleTested=True),
                   lambda value: value.update(cases='malformed'),
                   lambda value: value.update(cases=value['cases'][:16])):
        altered_history = copy.deepcopy(history); mutate(altered_history)
        with patch.object(module, 'report', lambda requested: altered_history if Path(requested) == history_path else original_report(requested)):
            assert module.pc_reference_summary(root, history_name)['current_inputs_verified'] is False
        cases += 1

    # The aggregate retains genuine latest hardware evidence when a current PC
    # reference is stale; the exact successful hardware build remains verified.
    stale_realpath = original_report(root / 'artifacts/openjdk-zero-realpath-reference.json')
    stale_realpath['buildReport']['sha256'] = '0' * 64
    with patch.object(module, 'report', lambda requested: stale_realpath
                      if Path(requested).name == 'openjdk-zero-realpath-reference.json' else original_report(requested)):
        aggregate = module.collect_evidence(root)
        assert aggregate['zero_bootstrap_console']['app_version'] == '1.29'
        assert aggregate['zero_bootstrap_console']['last_durable_vm_phase'] == 1009
        assert aggregate['zero_bootstrap_console']['native_path_resolution_confirmed'] is False
        assert aggregate['zero_runtime_candidate']['pc_references']['native_realpath']['current_inputs_verified'] is False
        assert aggregate['zero_runtime_candidate']['console_tested'] is current_live_tested
        assert aggregate['zero_runtime_candidate']['jni_vm_created'] is aggregate['zero_runtime_candidate']['java_executed'] is current_live_tested
    cases += 1

cases += sum(check_success_bindings(version) for version in module.ZERO_SUCCESS_VERSIONS)
print(f'PASS: {cases} hardware receipt and native-input binding checks; native gameplay remains unavailable')
