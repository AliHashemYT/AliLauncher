"""Collect build and execution evidence without promoting host results to PS4 readiness."""
import hashlib
import argparse
import importlib.util
import json
from pathlib import Path

from ps4_console_evidence import match_capabilities

ZERO_CONSOLE_VERSIONS = ('1.20', '1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29')
ZERO_SUCCESS_VERSIONS = ('1.26', '1.27', '1.28', '1.29')
PC_REFERENCE_MINIMUM_CASES = {
    'openjdk-zero-runtime-reference.json': 44,
    'openjdk-zero-class-loader-reference.json': 11,
    'openjdk-zero-realpath-reference.json': 82,
    'ps4-run-history-reference.json': 17,
    'openjdk-zero-semaphore-reference.json': 14,
    'openjdk-zero-helper-exports-reference.json': 256,
}
ZIP_JNI_SYMBOLS = frozenset('Java_java_util_zip_' + cls + '_' + method
    for cls, methods in {
        'Adler32': ('update', 'updateBytes', 'updateByteBuffer'),
        'CRC32': ('update', 'updateBytes0', 'updateByteBuffer0'),
        'Deflater': ('init', 'setDictionary', 'setDictionaryBuffer', 'deflateBytesBytes', 'deflateBytesBuffer',
                     'deflateBufferBytes', 'deflateBufferBuffer', 'getAdler', 'reset', 'end'),
        'Inflater': ('initIDs', 'init', 'setDictionary', 'setDictionaryBuffer', 'inflateBytesBytes',
                     'inflateBytesBuffer', 'inflateBufferBytes', 'inflateBufferBuffer', 'getAdler', 'reset', 'end'),
    }.items() for method in methods)
ZIP_DESKTOP_FLAGS = ('all27ActualJniWrappersExecuted', 'arrayAndDirectBufferCombinationsVerified',
    'wrappedAndRawDeflateVerified', 'dictionaryRoundTripAndWrongDictionaryVerified',
    'malformedAndTruncatedStreamsRejected', 'allInitializedNativeStreamsEnded', 'explicitDoubleEndIdempotent',
    'actualStaticOnLoadVersionVerified', 'rejectedJniSignatureVerified', 'allBoundInputsUnchangedAfterTests')
ZERO_PENDING_DELIVERIES = {'1.28': {
    'delivery_sha256': 'efd1d2fbc4c37e8bcf265f4f3a26c1327c857fd41278efa67558697706270cec',
    'index_sha256': 'a4d9e5e83744a792c0916f12fdccd4460f3bed7281f678a5faf111903e648c2f',
    'package_sha256': '4fa9c582b26c52f0d0e7e58817931e0c375c3bed3e22b5f418e5bd6871988878',
}}


def report(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8-sig'))
        return value if isinstance(value, dict) else {'status': 'not_run'}
    except (OSError, ValueError):
        return {'status': 'not_run'}


def digest(path):
    try:
        with path.open('rb') as source:
            result = hashlib.sha256()
            for block in iter(lambda: source.read(1024 * 1024), b''):
                result.update(block)
        return result.hexdigest()
    except OSError:
        return None


def nio_java_console_summary(root):
    """Keep the 251-binding NIO derivative separate from the 246-binding baseline."""
    path = root / 'artifacts/console-launch-1.30-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.30', 'console_tested': False,
        'java_nio_metadata_verified': False, 'java_jar_classpath_verified': False,
        'native_play': False, 'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if type(saved.get('cleanExitUserConfirmed')) is not bool:
            return summary
        spec = importlib.util.spec_from_file_location('nio_console_recorder', root / 'native/libnio/record-console.py')
        recorder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recorder)
        files = saved['consoleFiles']
        directory = Path(next(row['path'] for row in files if Path(row['path']).name == 'capabilities.json')).parent
        rebuilt = recorder.record(directory, saved['cleanExitUserConfirmed'])
        if rebuilt != saved:
            return summary
        summary.update(status='passed_console_java_nio_metadata', console_tested=True,
            java_nio_metadata_verified=True, java_nio_result=63, run_id=saved['runId'],
            package_sha256=saved['packageSha256'], package_bytes=saved['packageBytes'],
            static_jni_bindings=251, preserved_vm_members=503, preserved_files=saved['preservedFiles'],
            gc_collection_proven=True, stress_synchronization_proven=True, zip_compression_proven=True,
            destroy_code=0, clean_exit_user_confirmed=saved['cleanExitUserConfirmed'],
            console_files=files, scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def jar_java_console_summary(root):
    """Revalidate the exact compressed-JAR run without changing baseline receipts."""
    path = root / 'artifacts/console-launch-1.31-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.31', 'console_tested': False,
        'java_jar_classpath_verified': False, 'native_play': False,
        'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if type(saved.get('cleanExitUserConfirmed')) is not bool:
            return summary
        spec = importlib.util.spec_from_file_location('jar_console_recorder', root / 'native/libjar/record-console.py')
        recorder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in saved['consoleFiles'] if Path(row['path']).name == 'capabilities.json')).parent
        rebuilt = recorder.record(directory, saved['cleanExitUserConfirmed'])
        if rebuilt != saved:
            return summary
        summary.update(status='passed_console_java_jar_classpath', console_tested=True,
            java_jar_classpath_verified=True, java_nio_metadata_verified=True,
            archive_read_result=8192, classpath_result=900, run_id=saved['runId'],
            package_sha256=saved['packageSha256'], package_bytes=saved['packageBytes'],
            static_jni_bindings=251, preserved_vm_members=503, preserved_files=saved['preservedFiles'],
            gc_collection_proven=True, stress_synchronization_proven=True, zip_compression_proven=True,
            destroy_code=0, clean_exit_user_confirmed=saved['cleanExitUserConfirmed'],
            console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def lwjgl_java_console_summary(root):
    """Rebuild the hardware core receipt; do not promote it to complete LWJGL."""
    path = root / 'artifacts/console-launch-1.33-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.33', 'console_tested': False,
        'java_lwjgl_core_verified': False, 'complete_lwjgl_runtime': False,
        'java_opengl_verified': False, 'native_play': False,
        'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if type(saved.get('cleanExitUserConfirmed')) is not bool:
            return summary
        spec = importlib.util.spec_from_file_location('lwjgl_console_recorder', root / 'native/lwjgl/record-console-1.33.py')
        recorder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in saved['consoleFiles'] if Path(row['path']).name == 'capabilities.json')).parent
        if recorder.record(directory, saved['cleanExitUserConfirmed']) != saved:
            return summary
        summary.update(status='passed_console_java_lwjgl_core', console_tested=True,
            java_lwjgl_core_verified=True, java_lwjgl_core_result=255, run_id=saved['runId'],
            package_sha256=saved['packageSha256'], package_bytes=saved['packageBytes'],
            static_jni_bindings=1818, preserved_vm_members=502, preserved_files=saved['preservedFiles'],
            java_jar_classpath_verified=True, java_nio_metadata_verified=True,
            gc_collection_proven=True, stress_synchronization_proven=True, zip_compression_proven=True,
            destroy_code=0, clean_exit_user_confirmed=saved['cleanExitUserConfirmed'],
            console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def opengl_java_console_summary(root):
    """Require the exact delivered Java GL run and its frozen runtime closure."""
    path = root / 'artifacts/console-launch-1.34-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.34', 'console_tested': False,
        'java_opengl_verified': False, 'complete_lwjgl_runtime': False, 'native_play': False,
        'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if type(saved.get('cleanExitUserConfirmed')) is not bool:
            return summary
        spec = importlib.util.spec_from_file_location('gl_console_recorder', root / 'native/lwjgl/opengl/record-console-1.34.py')
        recorder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in saved['consoleFiles'] if Path(row['path']).name == 'capabilities.json')).parent
        if recorder.record(directory, saved['cleanExitUserConfirmed']) != saved:
            return summary
        summary.update(status='passed_console_java_opengl', console_tested=True,
            java_opengl_verified=True, java_opengl_result=511, java_lwjgl_core_verified=True,
            run_id=saved['runId'], package_sha256=saved['packageSha256'], package_bytes=saved['packageBytes'],
            static_jni_bindings=4050, preserved_vm_members=503, preserved_files=saved['preservedFiles'],
            java_jar_classpath_verified=True, java_nio_metadata_verified=True,
            gc_collection_proven=True, stress_synchronization_proven=True, zip_compression_proven=True,
            destroy_code=0, clean_exit_user_confirmed=saved['cleanExitUserConfirmed'],
            console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def glfw_java_console_summary(root):
    """Keep actual Java callbacks separate from physical input/presentation."""
    path = root / 'artifacts/console-launch-1.35-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.35', 'console_tested': False,
        'java_glfw_verified': False, 'controller_events_verified': False,
        'video_out_presented': False, 'complete_lwjgl_runtime': False, 'native_play': False,
        'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if type(saved.get('cleanExitUserConfirmed')) is not bool:
            return summary
        spec = importlib.util.spec_from_file_location('glfw_console_recorder', root / 'native/lwjgl/glfw/record-console-1.35.py')
        recorder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in saved['consoleFiles'] if Path(row['path']).name == 'capabilities.json')).parent
        if recorder.record(directory, saved['cleanExitUserConfirmed']) != saved:
            return summary
        summary.update(status='passed_console_java_glfw', console_tested=True,
            java_glfw_verified=True, java_glfw_result=511, java_opengl_verified=True,
            java_lwjgl_core_verified=True, run_id=saved['runId'], package_sha256=saved['packageSha256'],
            package_bytes=saved['packageBytes'], static_jni_bindings=4054, preserved_vm_members=503,
            preserved_files=saved['preservedFiles'], java_jar_classpath_verified=True, java_nio_metadata_verified=True,
            gc_collection_proven=True, stress_synchronization_proven=True, zip_compression_proven=True,
            destroy_code=0, clean_exit_user_confirmed=saved['cleanExitUserConfirmed'],
            console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def usb_native_console_summary(root):
    """Revalidate the retained USB run and its separate normal-exit confirmation."""
    path = root / 'artifacts/console-launch-1.37-confirmed-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.37', 'console_tested': False,
        'physical_keyboard_verified': False, 'physical_mouse_verified': False,
        'native_gamepad_recognized': False, 'java_input_verified': False, 'native_play': False,
        'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        initial = saved['initialReceipt']
        if digest(Path(initial['path'])) != initial['sha256'] or saved.get('cleanExitUserConfirmed') is not True:
            return summary
        original = report(Path(initial['path']))
        spec = importlib.util.spec_from_file_location('usb_console_recorder', root / 'native/lwjgl/glfw/devices/record-console-1.37.py')
        recorder = importlib.util.module_from_spec(spec); spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in original['consoleFiles'] if Path(row['path']).name == 'capabilities.json')).parent
        if recorder.record(directory, False) != original:
            return summary
        expected = dict(original, cleanExitUserConfirmed=True, physicalTextObserved=True,
            exitConfirmation='User confirmed: Returned normally, after Diagnostics 1.37.', initialReceipt=initial)
        if saved != expected:
            return summary
        cap = report(directory / 'capabilities.json'); usb = cap['probes']['nativeInput']
        if type(usb['charCallbacks']) is not int or usb['charCallbacks'] <= 0 or usb['characterCode'] != 0:
            return summary
        summary.update(status='passed_console_direct_usb_input', console_tested=True,
            physical_keyboard_verified=True, physical_text_observed=True, physical_mouse_verified=True,
            native_gamepad_recognized=True, run_id=saved['runId'], package_sha256=saved['packageSha256'],
            package_bytes=saved['packageBytes'], native_input=usb, clean_exit_user_confirmed=True,
            console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def usb_java_console_summary(root):
    """Bind physical Java callbacks to the exact delivered and retained run."""
    path = root / 'artifacts/console-launch-1.38-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.38', 'console_tested': False,
        'physical_java_input_verified': False, 'java_gamepad_recognized': False,
        'controller_events_verified': False, 'video_out_presented': False, 'native_play': False,
        'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if saved.get('cleanExitUserConfirmed') is not True:
            return summary
        spec = importlib.util.spec_from_file_location('usb_java_console_recorder',
            root / 'native/lwjgl/glfw/devices/record-console-1.38.py')
        recorder = importlib.util.module_from_spec(spec); spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in saved['consoleFiles']
            if Path(row['path']).name == 'capabilities.json')).parent
        if recorder.record(directory, True) != saved:
            return summary
        usb = report(directory / 'capabilities.json')['probes']['javaPhysicalInput']
        summary.update(status='passed_console_java_physical_input', console_tested=True,
            physical_java_input_verified=True, java_gamepad_recognized=True,
            physical_input_result=255, physical_input=usb, clean_exit_user_confirmed=True,
            run_id=saved['runId'], package_sha256=saved['packageSha256'],
            package_bytes=saved['packageBytes'], console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def frame_java_console_summary(root):
    """Promote frame presentation only from the exact retained hardware run."""
    path = root / 'artifacts/console-launch-1.39-success.json'
    summary = {'status': 'not_verified', 'app_version': '1.39', 'console_tested': False,
        'video_out_presented': False, 'gpu_accelerated': False, 'native_play': False,
        'physical_input_retested': False, 'receipt': {'path': str(path), 'sha256': digest(path)}}
    try:
        saved = report(path)
        if saved.get('cleanExitUserConfirmed') is not True:
            return summary
        spec = importlib.util.spec_from_file_location('frame_console_recorder',
            root / 'native/lwjgl/glfw/devices/record-console-1.39.py')
        recorder = importlib.util.module_from_spec(spec); spec.loader.exec_module(recorder)
        directory = Path(next(row['path'] for row in saved['consoleFiles']
            if Path(row['path']).name == 'capabilities.json')).parent
        if recorder.record(directory, True) != saved:
            return summary
        frame = report(directory / 'capabilities.json')['probes']['javaFrame']
        summary.update(status='passed_console_java_frame_presentation', console_tested=True,
            video_out_presented=True, frame_result=31, presented_frames=4, frame_details=frame,
            clean_exit_user_confirmed=True, run_id=saved['runId'], package_sha256=saved['packageSha256'],
            package_bytes=saved['packageBytes'], console_files=saved['consoleFiles'], scope=saved['scope'])
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return summary
    return summary


def recorded_inputs_verified(value):
    """Check recursively recorded path/hash pairs and source/object hash fields."""
    checked = {}
    def actual(path):
        path = Path(path).resolve()
        if path not in checked:
            checked[path] = digest(path)
        return checked[path]
    def visit(item):
        if isinstance(item, list):
            return all(visit(row) for row in item)
        if not isinstance(item, dict):
            return True
        if 'path' in item and 'sha256' in item:
            if (not isinstance(item['path'], str) or not isinstance(item['sha256'], str)
                    or len(item['sha256']) != 64 or actual(item['path']) != item['sha256']):
                return False
        for key, expected in item.items():
            if key.endswith('Sha256') and key[:-6] in item:
                target = item[key[:-6]]
                if not isinstance(target, str) or not isinstance(expected, str) or actual(target) != expected:
                    return False
        return all(visit(child) for child in item.values())
    try:
        return visit(value)
    except (OSError, ValueError, TypeError):
        return False


def java_frame_pc_summary(root):
    """Keep supplied VideoOut results explicitly separate from hardware proof."""
    path = root / 'artifacts/glfw-java-frame-reference.json'
    saved = report(path)
    summary = {'status': 'not_verified', 'console_tested': False,
        'video_out_presented': False, 'native_play': False,
        'report': {'path': str(path), 'sha256': digest(path)}}
    if (saved.get('status') != 'passed_desktop_java_frame_consumer_and_strict_linked_orbis'
            or type(saved.get('checks')) is not int or saved['checks'] < 64
            or any(saved.get(key) is not True for key in ('actualJavaGlfwSwapExecuted',
                'actualOpenGLTextureDrawExecuted', 'productionVideoConsumerExecuted', 'suppliedKernelDriver'))
            or any(saved.get(key) is not False for key in ('consoleTested','videoOutPresented','nativePlay'))
            or not recorded_inputs_verified(saved)):
        return summary
    summary.update(status='passed_pc_java_frame_consumer', checks=saved['checks'],
        source_resolution=saved['sourceResolution'], destination_resolution=saved['destinationResolution'],
        supplied_kernel_driver=True, scope=saved['scope'])
    return summary


def matched_console(item):
    """Require saved file hashes and matching log/report identity for current runs."""
    directory = item.get('sourceDirectory')
    if not directory:
        return None
    directory = Path(directory)
    files = {entry.get('name'): entry for entry in item.get('files', [])}
    for name in ('diagnostic.log', 'capabilities.json'):
        expected = files.get(name, {}).get('sha256')
        if not expected or digest(directory / name) != expected:
            return None
    try:
        log = (directory / 'diagnostic.log').read_text(encoding='utf-8-sig')
    except (OSError, UnicodeError):
        return None
    capabilities = report(directory / 'capabilities.json')
    identity = match_capabilities(log, capabilities)
    if (identity.get('status') != 'matched'
            or identity.get('appVersion') != item.get('appVersion')
            or identity.get('runId') != item.get('runId')):
        return None
    return capabilities


def package_summary(directory, build, matched):
    pkg = directory / build.get('pkg', 'IV0000-PSJV00001_00-PS4JAVAPROBE0000.pkg')
    pkg_hash = digest(pkg)
    return {
        'diagnostic_package_built': pkg.is_file(),
        'package_hash_verified': pkg_hash is not None and pkg_hash == build.get('sha256'),
        'package_validation': build.get('packageValidation', 'not_run'),
        'package_sha256': pkg_hash,
        'app_version': build.get('appVersion'),
        'artifact_structure': report(directory / 'artifact-structure.json'),
        'console_tested': any(item.get('appVersion') == build.get('appVersion')
                              and item.get('packageSha256') == pkg_hash for item, _ in matched),
    }


def component_artifact(build, path_key='library', hash_key='librarySha256'):
    library = build.get(path_key)
    actual = digest(Path(library)) if library else None
    return {
        'library': library,
        'library_present': actual is not None,
        'library_hash_verified': actual is not None and actual == build.get(hash_key),
        'library_sha256': actual,
    }


def input_verified(item):
    return isinstance(item, dict) and all(item.get(key) and
        digest(Path(item[key])) == item.get(key + 'Sha256')
        for key in ('source', 'header', 'object'))


def pc_reference_summary(root, name, zero_build=None, section=None):
    """Expose current PC proof only when its production inputs still match."""
    path = root / 'artifacts' / name
    saved = report(path)
    semaphore_reference = name == 'openjdk-zero-semaphore-reference.json'
    helper_reference = name == 'openjdk-zero-helper-exports-reference.json'
    summary = {'report': str(path), 'report_sha256': digest(path),
               'status': 'unverified', 'current_inputs_verified': False,
               'boundary_cases_passed': 0, 'console_tested': False,
               'jni_vm_created': False, 'java_executed': False}
    checked = {}

    def actual(value):
        resolved = Path(value).resolve()
        if resolved not in checked:
            checked[resolved] = digest(resolved)
        return checked[resolved]

    def bound(item):
        return (isinstance(item, dict) and isinstance(item.get('path'), str) and
                isinstance(item.get('sha256'), str) and
                actual(item['path']) == item['sha256'])

    def recorded_bindings(value):
        if isinstance(value, list):
            return all(recorded_bindings(item) for item in value)
        if not isinstance(value, dict):
            return True
        if 'path' in value and 'sha256' in value and not bound(value):
            return False
        for key, expected in value.items():
            if key.endswith('Sha256') and key[:-6] in value:
                target = value[key[:-6]]
                if not isinstance(target, str) or not isinstance(expected, str) or actual(target) != expected:
                    return False
        return all(recorded_bindings(item) for item in value.values())

    try:
        expected_status = 'passed_pc_mock_real_sdk_and_production_integration' if semaphore_reference else 'passed'
        console_flag = 'consoleVerified' if semaphore_reference else 'consoleTested'
        if saved.get('status') != expected_status or saved.get(console_flag) is not False:
            return summary
        if semaphore_reference and (saved.get('nativeSyscallsExecuted') is not False or
                saved.get('javaExecuted') is not False):
            return summary
        if helper_reference and (saved.get('nativeSyscallsExecuted') is not False or
                saved.get('targetJniExecuted') is not False):
            return summary
        if not recorded_bindings(saved):
            return summary
        if zero_build is not None:
            build_path = root / 'artifacts/openjdk-zero-runtime-build.json'
            binding = saved['buildReport']
            if (Path(binding['path']).resolve() != build_path.resolve() or
                    not bound(binding) or not recorded_bindings(zero_build) or
                    (not semaphore_reference and saved.get('sourceCommit') != zero_build.get('sourceCommit')) or
                    not bound(zero_build['builder']) or not bound(zero_build['hotspotArchive']) or
                    not bound(zero_build['candidate']) or
                    saved.get('jniVmCreated', False if semaphore_reference or helper_reference else None) is not False or
                    saved.get('javaExecuted') is not False):
                return summary
            if 'builder' in saved and saved['builder'] != zero_build['builder']:
                return summary
            if section:
                component = zero_build[section]
                saved_section = ('productionAdapter' if semaphore_reference else
                                 'productionRegistry' if helper_reference else section)
                if saved.get(saved_section) != component:
                    return summary
                for prefix in ('source', 'object'):
                    if digest(Path(component[prefix])) != component[prefix + 'Sha256']:
                        return summary
            for key in ('source', 'testScript'):
                if key in saved and not bound(saved[key]):
                    return summary
            if semaphore_reference:
                integration = saved.get('integrationChecks')
                required_checks = ('pinnedControlFlowPreserved', 'exactSixCallRedirectionsAndSingleInclude',
                    'productionSourceAndHeaderMatchPcTests', 'productionAdapterAndGeneratedObjectsHashesVerified',
                    'pinnedSourceHashVerified', 'sdkHeadersMatchProductionBindings', 'requiredLinkedSymbolsDeclared',
                    'requiredLinkedSymbolsPresentInCandidate', 'candidateSha256Verified',
                    'allProductionInputsVerifiedBeforeTests', 'allProductionInputsVerifiedAfterTests',
                    'buildReportAndCandidateUnchangedDuringTests')
                if (not isinstance(integration, dict) or
                        not all(integration.get(key) is True for key in required_checks) or
                        not all(value is True for value in integration.values()) or
                        saved.get('productionCandidate') != zero_build['candidate'] or
                        saved.get('requiredLinkedSymbols') != sorted('ps4jvm_orbis_sem_' + operation
                            for operation in ('init', 'destroy', 'post', 'wait', 'trywait', 'timedwait'))):
                    return summary
                cases = saved.get('caseGroups')
            elif helper_reference:
                helper_flags = ('fullPinnedJniUtilBodyPreserved', 'actualLibjavaAndCandidateDefineHelpers',
                    'auxiliaryExportsSeparatedFromJniTable', 'allBoundInputsVerifiedAfterTests')
                helper_checks = ('productionRegistrySourceMatchesPcTests', 'productionTypedHeadersVerified',
                    'productionRegistryHelperRelocationsVerified', 'immutable218EntryJniTablePreserved')
                checks = saved.get('integrationChecks')
                if (not all(saved.get(key) is True for key in helper_flags) or not isinstance(checks, dict) or
                        not all(checks.get(key) is True for key in helper_checks) or
                        not all(value is True for value in checks.values()) or
                        saved.get('productionCandidate') != zero_build['candidate'] or
                        saved.get('helperExports') != ['JNU_NewStringPlatform', 'GetStringPlatformChars'] or
                        saved.get('helperSignatures') != {
                            'JNU_NewStringPlatform': 'jstring (JNICALL *)(JNIEnv*, const char*)',
                            'GetStringPlatformChars': 'const char* (*)(JNIEnv*, jstring, jboolean*)'} or
                        type(saved.get('tableSymbolsVerified')) is not int or
                        saved['tableSymbolsVerified'] != (246 if zero_build.get('zipArchive') else 218) or
                        type(saved.get('oldMissingHelpersReproduced')) is not int or saved['oldMissingHelpersReproduced'] < 2 or
                        type(saved.get('typedFixtureCalls')) is not int or saved['typedFixtureCalls'] < 3):
                    return summary
                if zero_build.get('zipArchive') and (
                        type(saved.get('frozenTableSymbolsVerified')) is not int or saved['frozenTableSymbolsVerified'] != 218 or
                        saved.get('zipOnLoadFixtureVerified') is not True or
                        saved.get('zipBuildReport') != zero_build.get('zipBuildReport') or
                        not isinstance(saved.get('productionZipSymbols'), list) or
                        len(saved['productionZipSymbols']) != 28 or
                        set(saved['productionZipSymbols']) != ZIP_JNI_SYMBOLS | {'JNI_OnLoad_zip'} or
                        set(zero_build['builtinTable']['zipSymbols']) != set(saved['productionZipSymbols'])):
                    return summary
                cases = saved.get('registryBoundaryChecksPassed')
            else:
                cases = saved.get('boundaryChecksPassed', saved.get('boundaryCasesPassed'))
        else:
            expected = {'nativeSource': root / 'native/ps4/main.cpp',
                        'readerSource': root / 'scripts/read-ps4-diagnostics.py',
                        'testSource': root / 'scripts/test-ps4-run-history.py'}
            for key, expected_path in expected.items():
                if (not bound(saved[key]) or
                        Path(saved[key]['path']).resolve() != expected_path.resolve()):
                    return summary
            native_text = expected['nativeSource'].read_text(encoding='utf-8')
            start = native_text.index('// BEGIN_PS4JAVA_RUN_HISTORY') + len('// BEGIN_PS4JAVA_RUN_HISTORY')
            helpers = native_text[start:native_text.index('// END_PS4JAVA_RUN_HISTORY', start)]
            if hashlib.sha256(helpers.encode()).hexdigest() != saved.get('nativeHelperSha256'):
                return summary
            if not isinstance(saved['cases'], list) or not all(isinstance(case, str) for case in saved['cases']):
                return summary
            cases = len(saved['cases'])
        if type(cases) is not int or cases < PC_REFERENCE_MINIMUM_CASES.get(name, 1):
            return summary
        if 'imageMappingBoundaryCasesPassed' in saved and (
                type(saved['imageMappingBoundaryCasesPassed']) is not int or saved['imageMappingBoundaryCasesPassed'] <= 0):
            return summary
        summary.update(status='passed', current_inputs_verified=True,
                       boundary_cases_passed=cases, scope=saved.get('scope', saved.get('limitations')))
        if 'imageMappingBoundaryCasesPassed' in saved:
            summary['image_mapping_boundary_cases_passed'] = saved['imageMappingBoundaryCasesPassed']
        if helper_reference:
            summary.update(typed_fixture_calls=saved['typedFixtureCalls'],
                old_missing_helpers_reproduced=saved['oldMissingHelpersReproduced'],
                jni_table_symbols=saved['tableSymbolsVerified'], helper_exports=saved['helperExports'])
        return summary
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return summary


def java_stress_pc_summary(root):
    """Bind the desktop GC/stress/array-ZIP fixture to the current probe bytes."""
    path = root / 'artifacts/openjdk-zero-java-stress-reference.json'
    saved = report(path)
    summary = {'report': str(path), 'report_sha256': digest(path), 'status': 'unverified',
        'current_inputs_verified': False, 'boundary_cases_passed': 0, 'failure_cases_passed': 0,
        'console_tested': False, 'jni_vm_created': False, 'java_executed': False}
    hashes = {}
    def bound(value):
        if isinstance(value, list):
            return all(bound(item) for item in value)
        if not isinstance(value, dict):
            return True
        if 'path' in value and 'sha256' in value:
            target = Path(value['path']).resolve()
            if target not in hashes:
                hashes[target] = digest(target)
            if hashes[target] != value['sha256']:
                return False
        return all(bound(item) for item in value.values())
    try:
        if (type(saved.get('schema')) is not int or saved['schema'] != 1 or saved.get('status') != 'passed' or
                not all(saved.get(key) is False for key in ('consoleTested', 'orbisRuntimeCompatible', 'targetJniExecuted')) or
                not bound(saved)):
            return summary
        references = ('executedProbeBuildReport', 'executedProbeArchive', 'executedProbeClass',
                      'nativeProbeSource', 'nativeProbeHeader', 'desktopJvm')
        if (not isinstance(saved.get('inputs'), list) or len(saved['inputs']) < 10 or
                any(not isinstance(saved[key].get('path'), str) or not isinstance(saved[key].get('sha256'), str)
                    or len(saved[key]['sha256']) != 64 for key in references) or
                any(type(command.get('exitCode')) is not int or command['exitCode'] != 0 for command in saved['commands'])):
            return summary
        required = ('baselineFourMethodResultsPreserved', 'manualFakeGcRejected', 'actualGcCollectionObservedOnDesktop',
            'actualJniCallbacksFromFourJavaWorkersOnDesktop', 'actualProductionCallbackBodiesExecutedOnDesktop',
            'actualPostCreateControlFlowExecutedOnDesktop', 'failureStopsLaterStagesAndDestroysVm',
            'allStressWorkersJoinedOnSuccessAndFailure', 'rejectedStressJniSignatureVerified',
            'partialNativeCallbackCoverageRejected', 'coordinatorCancellationDuringNativeCallbackVerified',
            'heldMonitorRegressionReproduced', 'noNonDaemonStressWorkersOnFailure',
            'sourceBuiltProbeBytecodeExecutedOnDesktop', 'nativeStressCountersAtomic', 'allBoundInputsUnchangedAfterTests',
            'actualJavaZipChecksOnDesktop', 'zipFailureRejectedAndVmDestroyed')
        if not all(saved.get(key) is True for key in required):
            return summary
        expected = {'expectedGcProofReturn': 7, 'expectedStressReturn': 1108823318528,
                    'expectedStressCallbackCalls': 256, 'expectedStressCallbackThreadMask': 15, 'failureCasesPassed': 11,
                    'expectedZipRoundTripReturn': 127}
        if any(type(saved.get(key)) is not int or saved[key] != value for key, value in expected.items()):
            return summary
        for key, expected_path in {'executedProbeBuildReport': root / 'artifacts/openjdk-runtime-image-bootstrap-probe.json',
                                  'nativeProbeSource': root / 'native/openjdk/zero_bootstrap_probe.cpp',
                                  'nativeProbeHeader': root / 'native/openjdk/zero_bootstrap_probe.h'}.items():
            if Path(saved[key]['path']).resolve() != expected_path.resolve():
                return summary
        probe = report(Path(saved['executedProbeBuildReport']['path']))
        policy = probe['zipProofPolicy']
        if (type(probe.get('expectedZipRoundTripReturn')) is not int or probe['expectedZipRoundTripReturn'] != 127 or
                probe['methods'].get('runZipRoundTrip') != '()I' or
                any(type(policy.get(key)) is not int or policy[key] != value for key, value in
                    (('payloadBytes', 4096), ('maximumStepsPerStream', 16), ('repetitionsPerStream', 2))) or
                policy.get('checks') != ['CRC32 array and byte/reset', 'Adler32 array and byte/reset',
                    'zlib wrapper roundtrip', 'raw DEFLATE roundtrip', 'preset dictionary roundtrip',
                    'native reset and end', 'malformed bytes rejected'] or
                any(policy.get(key) is not False for key in ('jarClasspathLoaded', 'javaNioMetadataVerified')) or
                not bound(probe)):
            return summary
        if saved['executedProbeArchive'] != {key: probe['archive'][key] for key in ('path', 'sha256')}:
            return summary
        if not any(saved['executedProbeClass'] == {key: row[key] for key in ('path', 'sha256')}
                   for row in probe['classFiles']):
            return summary
        expected_cases = {'success', 'gc_bad_result', 'gc_target_retained', 'stress_bad_result', 'stress_timeout',
                          'native_callback_stall', 'held_monitor_regression', 'partial_callback_coverage',
                          'file_failure', 'rejected_jni_signature', 'zip_bad_result', 'zip_bad_crc'}
        cases = saved['cases']
        if not isinstance(cases, dict) or set(cases) != expected_cases:
            return summary
        for name, case in cases.items():
            result = case['jvmZeroBootstrap']
            if (case.get('desktopFixture') is not True or type(result['code']) is not int or
                    result['code'] != (0 if name == 'success' else 134) or
                    result.get('destroyReturned') is not True or type(result.get('destroyCode')) is not int or result['destroyCode'] != 0 or
                    type(case.get('liveStressWorkersBeforeDestroy')) is not int or
                    type(case.get('nonDaemonStressWorkersBeforeDestroy')) is not int or
                    case.get('liveStressWorkersBeforeDestroy') != 0 or case.get('nonDaemonStressWorkersBeforeDestroy') != 0):
                return summary
            if (any(result.get(key) is not False for key in ('javaJarClasspathVerified', 'javaNioMetadataVerified')) or
                    (name in ('success', 'zip_bad_result', 'zip_bad_crc') and
                     (any(result.get(key) is not True for key in ('zipAttempted', 'zipReturned', 'destroyAttempted')) or
                      any(type(result.get(key)) is not int or result[key] != value for key, value in
                          (('zipCode', 0 if name == 'success' else 134),
                           ('zipResult', 127 if name == 'success' else 63 if name == 'zip_bad_result' else 0))) or
                      result.get('zipCompressionProven') is not (name == 'success')))):
                return summary
        success = cases['success']['jvmZeroBootstrap']
        for key, expected_value in {'gcCode': 0, 'gcResult': 7, 'stressCode': 0, 'stressResult': 1108823318528,
                                   'stressCallbackCalls': 256, 'stressCallbackThreadMask': 15, 'stressCallbackErrors': 0}.items():
            if type(success.get(key)) is not int or success[key] != expected_value:
                return summary
        if not all(success.get(key) is True for key in ('gcAttempted', 'gcReturned', 'gcReferenceDequeued',
                   'gcReferentCleared', 'gcStrongSentinelPreserved', 'gcCollectionProven', 'stressAttempted',
                   'stressReturned', 'stressSynchronizationProven')):
            return summary
        summary.update(status='passed', current_inputs_verified=True, boundary_cases_passed=12, failure_cases_passed=11,
            scope=saved['scope'], desktop_java_executed=True, desktop_gc_collection_observed=True,
            desktop_four_worker_jni_callbacks_observed=True, desktop_bounded_array_zip_observed=True,
            expected_zip_result=127, zip_proof_policy=policy,
            java_jar_classpath_verified=False, java_nio_metadata_verified=False)
        return summary
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return summary


def libzip_pc_summary(root, zero_build):
    """Expose the actual desktop JNI port fixture only with the current static bindings."""
    path = root / 'artifacts/libzip-native-reference.json'
    saved = report(path)
    summary = {'report': str(path), 'report_sha256': digest(path), 'status': 'unverified',
        'current_inputs_verified': False, 'compiled_and_strict_linked': False,
        'static_table_symbols': 0, 'jni_wrappers_executed_on_desktop': 0,
        'console_tested': False, 'target_jni_executed': False, 'java_executed': False,
        'zip_compression_proven_on_ps4': False, 'java_jar_classpath_verified': False,
        'java_nio_metadata_verified': False, 'native_play': False}
    try:
        build_path = root / 'artifacts/libzip-native-build.json'
        build = report(build_path)
        # The origin names a mutable historical report; its frozen copy is the build input.
        zip_inputs = {key: value for key, value in build.items() if key != 'runtimeBuildReportOrigin'}
        table, integration = zero_build['builtinTable'], zero_build['zipIntegration']
        if (any(type(item.get('schema')) is not int or item['schema'] != 1 for item in (saved, build, zero_build)) or
                zero_build.get('status') != 'compiled_and_strict_linked' or build.get('status') != 'compiled_and_strict_linked' or
                saved.get('status') != 'passed' or build.get('staticNative') is not True or
                build.get('upstreamBodiesPreserved') is not True or build.get('libraryName') != 'zip' or
                any(saved.get(key) is not False or build.get(key) is not False for key in ('consoleTested', 'targetJniExecuted')) or
                any(zero_build.get(key) is not False for key in ('consoleTested', 'javaExecuted')) or
                not all(saved.get(key) is True for key in ZIP_DESKTOP_FLAGS) or
                not recorded_inputs_verified([saved, zip_inputs, zero_build]) or
                build['runtimeBuildReportOrigin']['sha256'] != build['runtimeBuildReport']['sha256'] or
                saved['buildReport'] != zero_build['zipBuildReport'] or
                Path(saved['buildReport']['path']).resolve() != build_path.resolve() or
                saved['buildReport']['sha256'] != digest(build_path) or
                saved['targetArchive'] != build['archive'] or build['archive'] != zero_build['zipArchive'] or
                saved['targetCandidate'] != build['candidate'] or
                build['externalZlibArchive'] != zero_build['zipZlibArchive'] or
                saved.get('sourceCommit') != build.get('sourceCommit') or build.get('sourceCommit') != zero_build.get('sourceCommit') or
                type(build['strictLink'].get('exitCode')) is not int or build['strictLink']['exitCode'] != 0):
            return summary
        if (type(table.get('symbolCount')) is not int or table['symbolCount'] != 246 or
                len(table['symbols']) != 246 or len(set(table['symbols'])) != 246 or
                len(table['zipSymbols']) != 28 or set(table['zipSymbols']) != ZIP_JNI_SYMBOLS | {'JNI_OnLoad_zip'} or
                not ZIP_JNI_SYMBOLS | {'JNI_OnLoad_zip'} <= set(table['symbols']) or
                len(build['jniExports']) != 27 or set(build['jniExports']) != ZIP_JNI_SYMBOLS or
                not {'JNI_OnLoad_zip', 'ZIP_InflateFully'} <= set(build['nativeExports']) or
                type(integration.get('jniBindings')) is not int or integration['jniBindings'] != 27 or
                integration.get('staticOnLoad') != 'JNI_OnLoad_zip' or
                integration['generatedHeaders'] != build['generatedHeaders'] or
                any(integration.get(key) is not False for key in ('jniExecuted', 'consoleTested', 'javaJarClasspathVerified'))):
            return summary
        bindings, execution = saved['jniBindings'], saved['actualExecution']
        calls = execution['nativeCalls']
        if (len(bindings) != 27 or {row['symbol'] for row in bindings} != ZIP_JNI_SYMBOLS or
                any(row['symbol'] != 'Java_' + row['class'].replace('/', '_') + '_' + row['method'] or
                    not isinstance(row['signature'], str) or not row['signature'].startswith('(') for row in bindings) or
                execution.get('status') != 'passed' or
                any(type(execution.get(key)) is not int or execution[key] != value for key, value in
                    (('createCode', 0), ('destroyCode', 0), ('javaResult', 17), ('streamsInitialized', 27),
                     ('streamsEnded', 27), ('nativeZipCases', 7))) or
                set(calls) != ZIP_JNI_SYMBOLS or any(type(value) is not int or value <= 0 for value in calls.values()) or
                saved['rejectedSignature'].get('signatureRejected') is not True or
                type(saved['rejectedSignature'].get('destroyCode')) is not int or saved['rejectedSignature']['destroyCode'] != 0):
            return summary
        dependency = zero_build['jimageZipDependency']
        members = dependency['preservedMembers']
        if (dependency.get('removedMember') != 'zip_inflate.o' or dependency.get('replacementExport') != 'ZIP_InflateFully' or
                dependency['replacementLibrary'] != zero_build['zipArchive'] or
                type(zero_build['jimageArchive'].get('members')) is not int or zero_build['jimageArchive']['members'] != 6 or
                len(members) != 6 or len({Path(row['path']).name for row in members}) != 6 or
                any(Path(row['path']).name == 'zip_inflate.o' for row in members)):
            return summary
        summary.update(status='passed', current_inputs_verified=True, compiled_and_strict_linked=True,
            static_table_symbols=246, jni_wrappers_executed_on_desktop=27, desktop_java_executed=True,
            desktop_native_streams_initialized=27, desktop_native_streams_ended=27,
            desktop_create_code=0, desktop_destroy_code=0, desktop_array_and_direct_buffers_verified=True,
            static_onload_verified=True, archive=zero_build['zipArchive'], zlib_archive=zero_build['zipZlibArchive'],
            jimage_archive=zero_build['jimageArchive'],
            scope='All 27 unchanged pinned libzip JNI wrappers executed on a desktop JVM, including array/direct buffers, wrapped/raw streams, dictionaries, malformed input and native cleanup. Current Orbis static table has 246 bindings. Console ZIP, Java JAR classpath and NIO metadata require separate hardware evidence.')
        return summary
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return summary


def pending_zero_delivery_summary(root, version='1.28'):
    """Bind delivery and frozen inputs without inferring hardware execution."""
    path = root / ('artifacts/diagnostic-' + version + '-delivery.json')
    summary = {'app_version': version, 'delivery_receipt': str(path), 'delivery_receipt_sha256': digest(path),
        'status': 'unverified', 'delivery_bindings_verified': False, 'preserved_inputs_verified': False,
        'console_tested': False, 'jni_vm_created': False, 'java_executed': False,
        'gc_collection_proven': False, 'stress_synchronization_proven': False,
        'zip_compression_proven': False, 'java_jar_classpath_verified': False,
        'java_nio_metadata_verified': False, 'native_play': False}
    try:
        pinned = ZERO_PENDING_DELIVERIES[version]
        delivery = report(path)
        if (digest(path) != pinned['delivery_sha256'] or type(delivery.get('schema')) is not int or delivery['schema'] != 1 or
                delivery.get('appVersion') != version or delivery.get('packageSha256') != pinned['package_sha256'] or
                delivery.get('transferVerified') is not True or delivery.get('consoleControl') != 'manual' or
                any(delivery.get(key) is not False for key in ('consoleStartupVerified', 'javaExecutedOnPs4', 'nativePlay')) or
                not recorded_inputs_verified(delivery)):
            return summary
        package = Path(delivery['package'])
        if (type(delivery.get('packageBytes')) is not int or delivery['packageBytes'] <= 0 or
                package.stat().st_size != delivery['packageBytes'] or digest(package) != pinned['package_sha256']):
            return summary
        build_path = Path(delivery['buildEvidence']['path'])
        index_path = build_path.parent / 'preserved-inputs/index.json'
        index = report(index_path)
        if (digest(index_path) != pinned['index_sha256'] or type(index.get('schema')) is not int or index['schema'] != 1 or
                index.get('appVersion') != version or index.get('packageSha256') != pinned['package_sha256'] or
                index.get('deliveryReceipt') != str(path.resolve()) or index.get('deliveryReceiptSha256') != pinned['delivery_sha256'] or
                index.get('buildEvidence') != str(build_path) or index.get('buildEvidenceSha256') != delivery['buildEvidence']['sha256'] or
                index.get('uploadReceipt') != delivery['uploadReceipt'] or index.get('emulatorReport') != delivery['emulatorReport'] or
                any(index.get(key) is not False for key in ('consoleStartupVerified', 'javaExecutedOnPs4', 'nativePlay')) or
                not isinstance(index.get('files'), list) or len(index['files']) < 876):
            return summary
        frozen = {}
        targets = set()
        for row in index['files']:
            original, target = Path(row['originalPath']).resolve(), Path(row['preservedPath']).resolve()
            if (original in frozen or target in targets or not target.is_relative_to(index_path.parent.resolve()) or
                    target == index_path.resolve() or row.get('binding') != 'frozen_build_evidence' or
                    row.get('expectedSha256') != row.get('preservedSha256') or
                    type(row.get('bytes')) is not int or row['bytes'] < 0 or target.stat().st_size != row['bytes'] or
                    digest(target) != row.get('expectedSha256')):
                return summary
            frozen[original] = row
            targets.add(target)
        def frozen_report(item):
            row = frozen[Path(item['path']).resolve()]
            if row['expectedSha256'] != item['sha256']:
                raise ValueError('Pending delivery frozen report binding differs')
            return report(Path(row['preservedPath']))
        if frozen_report({'path':str(path), 'sha256':pinned['delivery_sha256']}) != delivery:
            return summary
        build = frozen_report(delivery['buildEvidence'])
        upload = frozen_report(delivery['uploadReceipt'])
        emulator = frozen_report(delivery['emulatorReport'])
        if (any(type(item.get('schema')) is not int or item['schema'] != 1 for item in (build, upload, emulator)) or
                build.get('appVersion') != version or build.get('sha256') != pinned['package_sha256'] or
                build.get('pkg') != package.name or build.get('packageValidation') != 'passed' or build.get('zeroBootstrap') is not True or
                any(build.get(key) is not False for key in ('consoleTested', 'jniExecuted', 'javaExecuted')) or
                upload.get('appVersion') != version or upload.get('status') != 'uploaded_and_readback_verified' or
                upload.get('sha256') != pinned['package_sha256'] or type(upload.get('bytes')) is not int or
                upload['bytes'] != delivery['packageBytes'] or Path(upload['local']).resolve() != package.resolve() or
                upload.get('remote') != delivery.get('remote') or delivery.get('remote') != '/data/pkg/PS4-Java-Diagnostics-' + version + '.pkg' or
                emulator.get('evidence') != 'emulator-only' or emulator.get('status') != 'passed' or
                emulator.get('naturalExit') is not True or emulator.get('consoleValidated') is not False or
                type(emulator.get('exitCode')) is not int or emulator['exitCode'] != 0 or
                not isinstance(emulator.get('checks'), dict) or len(emulator['checks']) != 73 or
                not all(value is True for value in emulator['checks'].values()) or
                emulator['checks'].get('zero_no_false_zip_claim') is not True):
            return summary
        owner = frozen_report({'path': str(root/'artifacts/openjdk-zero-runtime-build.json'),
                               'sha256': build['zeroBuildReportSha256']})
        if owner != build['zeroBuild'] or type(owner['builtinTable'].get('symbolCount')) is not int or owner['builtinTable']['symbolCount'] != 246:
            return summary
        summary.update(status='verified_prelaunch_transfer_snapshot', delivery_bindings_verified=True,
            preserved_inputs_verified=True, preserved_input_count=len(frozen),
            preservation_index=str(index_path), preservation_index_sha256=pinned['index_sha256'],
            package_sha256=pinned['package_sha256'], package_bytes=delivery['packageBytes'],
            remote=delivery['remote'], emulator_guard_checks=73, runtime_build_report_sha256=build['zeroBuildReportSha256'],
            scope='Immutable prelaunch transfer snapshot: exact 1.28 package, 876 preserved inputs and 73 emulator guard checks. Its original false hardware flags describe transfer-time evidence only; subsequent hardware execution is separately bound by zero_bootstrap_console.')
        return summary
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return summary


def embedded_preflight_summary(root):
    """Revalidate immutable 1.19 evidence; a saved PASS string is insufficient."""
    artifacts=root/'artifacts'
    saved=report(artifacts/'openjdk-embedded-preflight-console.json')
    launch=report(artifacts/'console-launch-1.19.json')
    unavailable={'console_tested':False,'status':'unverified','jni_vm_created':False,
                 'java_executed':False,'native_play':False}
    try:
        spec=importlib.util.spec_from_file_location('embedded_console_binding',root/'scripts/record-embedded-preflight-console.py')
        validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
        rebuilt_launch,rebuilt=validator.build_receipts(Path(saved['sourceDirectory']),
            Path(saved['buildEvidence']).parent,Path(saved['emulatorEvidence']['report']),
            artifacts,launch['reviewedControllerCycle'])
        if saved!=rebuilt or launch!=rebuilt_launch:
            return unavailable
        return {'console_tested':True,'status':rebuilt['outcomes']['nativePreflight'],
                'app_version':rebuilt['appVersion'],'run_id':rebuilt['runId'],
                'package_sha256':rebuilt['packageSha256'],'outcomes':rebuilt['outcomes'],
                'receipt':str(artifacts/'openjdk-embedded-preflight-console.json'),
                'receipt_sha256':digest(artifacts/'openjdk-embedded-preflight-console.json'),
                'jni_vm_created':False,'java_executed':False,'native_play':False}
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return unavailable


def zero_bootstrap_console_summary(root, version=None):
    """Rebuild a versioned hardware receipt using its preserved build inputs."""
    if version is None:
        for candidate in reversed(ZERO_CONSOLE_VERSIONS):
            summary = zero_bootstrap_console_summary(root, candidate)
            if summary['console_tested']:
                return summary
        return summary
    artifacts = root / 'artifacts'
    receipt_path = artifacts / ('openjdk-zero-bootstrap-console' + ('-' + version if version != '1.20' else '') + '.json')
    launch_path = artifacts / ('console-launch-' + version + ('-success' if version in ZERO_SUCCESS_VERSIONS else '-crash') + '.json')
    saved, launch = report(receipt_path), report(launch_path)
    unavailable = {'console_tested': False, 'status': 'unverified',
                   'jni_invocation_attempted': False, 'jni_create_returned': False,
                   'jni_create_return_code': None, 'jni_vm_created': False,
                   'java_executed': False, 'native_play': False,
                   'runtime_init_2_gates_passed': False}
    try:
        spec = importlib.util.spec_from_file_location('zero_console_binding',
                    root / 'scripts/record-zero-bootstrap-console.py')
        validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validator)
        # Strict parsing also rejects duplicate keys and non-finite numbers in
        # the immutable receipts; JSON equality distinguishes bool from int.
        if (not validator.same_json(saved, validator.read_json(receipt_path))
                or not validator.same_json(launch, validator.read_json(launch_path))):
            return unavailable
        review_keys = (('reviewedUserDashboard', 'reviewedUserCleanExit', 'source', 'screenshotFileSaved') if version in ZERO_SUCCESS_VERSIONS else
                       ('reviewedCrashScreen', 'source', 'screenshotFileSaved') if version == '1.20' else
                       ('reviewedUserCrashReport', 'source', 'screenshotFileSaved', 'ceCodeTranscribed'))
        review = {key: launch['successProvenance' if version in ZERO_SUCCESS_VERSIONS else 'crashProvenance'][key] for key in review_keys}
        history_args = ({'run_history_directory': saved['runHistoryEvidence']['sourceDirectory']}
                        if version in ('1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29') else {})
        rebuilt_launch, rebuilt = validator.build_receipts(saved['sourceDirectory'],
            saved['deliveryReceipt'], saved['preservationIndex'],
            saved['preservationIndexSha256'], review, version, **history_args)
        if (not validator.same_json(saved, rebuilt)
                or not validator.same_json(launch, rebuilt_launch)):
            return unavailable
        outcomes, inputs = rebuilt['outcomes'], rebuilt['inputs']
        historical = validator.read_json(rebuilt['preservationIndex'])
        source = next(row for row in historical['files'] if
                      Path(row['originalPath']).resolve() == Path(inputs['source']).resolve())
        if version in ZERO_SUCCESS_VERSIONS:
            result = rebuilt['result']
            owner = next(row for row in historical['files'] if
                         Path(row['originalPath']).resolve() == (artifacts / 'openjdk-zero-runtime-build.json').resolve())
            summary = {'console_tested': True, 'status': outcomes['status'],
                'app_version': version, 'run_id': rebuilt['runId'],
                'package_sha256': rebuilt['packageSha256'],
                'receipt': str(receipt_path), 'receipt_sha256': digest(receipt_path),
                'launch_receipt': str(launch_path), 'launch_receipt_sha256': digest(launch_path),
                'last_durable_runtime_gate': outcomes['lastDurableRuntimeGate'],
                'runtime_init_2_gates_passed': outcomes['runtimeInit2GatesPassed'],
                'jni_invocation_attempted': outcomes['jniCreateAttempted'],
                'jni_create_returned': outcomes['jniCreateReturned'],
                'jni_create_return_code': outcomes['jniCreateReturnCode'],
                'jni_vm_created': outcomes['vmCreationConfirmed'],
                'env_present': outcomes['envPresentConfirmed'],
                'java_executed': outcomes['javaExecuted'],
                'user_java_probe_executed': outcomes['userJavaProbeExecuted'],
                'java_arithmetic': {'status': outcomes['javaArithmetic'], 'result': outcomes['arithmeticResult']},
                'jni_callback': {'status': outcomes['jniCallback'], 'calls': outcomes['callbackCalls'], 'result': outcomes['callbackResult']},
                'java_thread_allocation': {'status': outcomes['javaThreadAllocation'], 'allocated_bytes': outcomes['allocatedBytes']},
                'java_file_io': {'status': outcomes['javaFileIo'], 'bytes': outcomes['fileBytes']},
                'destroy_attempted': outcomes['destroyAttempted'],
                'destroy_returned': outcomes['destroyReturned'],
                'destroy_return_code': outcomes['destroyReturnCode'],
                'dashboard_reached': outcomes['dashboardReached'],
                'usb_export_returned': outcomes['usbExportReturned'],
                'usb_export_code': outcomes['usbExportCode'],
                'shell_exit_requested': outcomes['shellExitRequested'],
                'user_confirmed_clean_exit': outcomes['userConfirmedCleanExit'],
                'last_durable_vm_phase': outcomes['lastDurableVmPhase'],
                'last_durable_vm_phase_name': outcomes['lastDurableVmPhaseName'],
                'last_startup_vm_phase': outcomes['lastStartupVmPhase'],
                'last_startup_vm_phase_name': outcomes['lastStartupVmPhaseName'],
                'capabilities_vm_phase': outcomes['capabilitiesVmPhase'],
                'capabilities_vm_phase_name': outcomes['capabilitiesVmPhaseName'],
                'class_loader_init1_returned': outcomes['classLoaderInit1Returned'],
                'universe_init_returned': outcomes['universeInitReturned'],
                'metaspace_global_initialize_returned': outcomes['metaspaceGlobalInitializeReturned'],
                'native_vm_startup': {
                    'init_globals_returned': outcomes['initGlobalsReturned'],
                    'vm_thread_start_returned': outcomes['vmThreadStartReturned'],
                    'vm_info_property_returned': outcomes['vmInfoPropertyReturned'],
                    'java_lang_classes_initialize_returned': outcomes['javaLangClassesInitializeReturned'],
                },
                'native_semaphore_preflight': {
                    'console_tested': True, 'app_version': version, 'run_id': rebuilt['runId'],
                    'passed': outcomes['nativeSemaphorePreflightPassed'],
                    'passed_cases': outcomes['nativeSemaphoreCasesPassed'],
                    'scope': 'Eight native semaphore preflight cases passed before JNI creation; broader timing and scheduling semantics remain unverified',
                },
                'semaphore_preflight_evidence': rebuilt['semaphorePreflightEvidence'],
                'helper_exports_evidence': rebuilt['helperExportsEvidence'],
                'gc_collection_proven': outcomes['gcCollectionProven'],
                'java_gc_execution_confirmed': outcomes['javaGcExecutionConfirmed'],
                'native_path_resolution_confirmed': outcomes['nativePathResolutionConfirmed'],
                'canonicalizer': outcomes['canonicalizer'],
                'full_java_compatibility_established': outcomes['fullJavaCompatibilityEstablished'],
                'minecraft_compatible': outcomes['minecraftCompatible'], 'native_play': outcomes['nativePlay'],
                'raw_result': result, 'outcomes': outcomes,
                'native_source': {'original_path': inputs['source'], 'build_sha256': inputs['sourceSha256'],
                    'historical_path': source['preservedPath'], 'historical_sha256': source['preservedSha256']},
                'runtime_build_report': {'path': owner['originalPath'], 'sha256': owner['expectedSha256'],
                    'historical_path': owner['preservedPath']},
                'preservation_index': rebuilt['preservationIndex'],
                'preservation_index_sha256': rebuilt['preservationIndexSha256'],
                'source_scope': rebuilt['historicalInputsScope'],
                'success_provenance': rebuilt['successProvenance'],
                'stale_fatal_evidence': rebuilt['staleFatalEvidence'],
                'run_history_evidence': rebuilt['runHistoryEvidence'],
                'vm_startup_evidence': rebuilt['vmStartupEvidence'],
                'scope': 'Verified 1.26 JNI creation, Java arithmetic, native JNI callback, Java thread/allocation and file roundtrip, JNI shutdown, dashboard, USB export and user-confirmed clean home-screen exit. GC collection, native path resolution, full Java 17 compatibility, Minecraft compatibility and native gameplay remain unverified; the unchanged 1.25 fatal file is excluded from this run'}
            if version in ('1.27', '1.28', '1.29'):
                summary.update(java_gc_proof={
                    'status': outcomes['javaGcProof'], 'attempted': outcomes['gcAttempted'],
                    'returned': outcomes['gcReturned'], 'return_code': outcomes['gcReturnCode'],
                    'result': outcomes['gcResult'], 'reference_dequeued': outcomes['gcReferenceDequeued'],
                    'referent_cleared': outcomes['gcReferentCleared'],
                    'strong_sentinel_preserved': outcomes['gcStrongSentinelPreserved'],
                    'collection_proven': outcomes['gcCollectionProven'],
                    'scope': 'Bounded requested GC observed weak-reference dequeue, referent clearing and a preserved strong sentinel',
                }, java_synchronization_stress={
                    'status': outcomes['javaSynchronizationStress'], 'attempted': outcomes['stressAttempted'],
                    'returned': outcomes['stressReturned'], 'return_code': outcomes['stressReturnCode'],
                    'result': outcomes['stressResult'], 'callback_calls': outcomes['stressCallbackCalls'],
                    'callback_thread_mask': outcomes['stressCallbackThreadMask'],
                    'callback_errors': outcomes['stressCallbackErrors'],
                    'synchronization_proven': outcomes['stressSynchronizationProven'],
                    'scope': 'Four Java workers completed the bounded monitor/wait-notify and serialized JNI callback fixture; 256 calls covered all four workers',
                }, stress_synchronization_proven=outcomes['stressSynchronizationProven'],
                gc_stress_evidence=rebuilt['gcStressEvidence'],
                scope='Verified 1.27 preserved the 1.26 JNI/Java/file/shutdown baseline and clean user-confirmed exit, observed all three bounded GC proof conditions and passed the four-worker monitor/JNI callback fixture. Broader GC behavior, full Java 17 compatibility, Minecraft, LWJGL, native path resolution and gameplay remain unverified; stale 1.25 fatal bytes are excluded')
            if version in ('1.28', '1.29'):
                summary.update(zip_compression_proven=outcomes['zipCompressionProven'],
                    java_zip_compression={'status': outcomes['javaZipCompression'],
                        'attempted': outcomes['zipAttempted'], 'returned': outcomes['zipReturned'],
                        'return_code': outcomes['zipReturnCode'], 'result': outcomes['zipResult'],
                        'array_checks_passed': outcomes['zipArrayChecksPassed'],
                        'direct_buffer_execution_confirmed': outcomes['zipDirectBufferExecutionConfirmed']},
                    zip_compression_evidence=rebuilt['zipCompressionEvidence'],
                    java_jar_classpath_verified=False, java_nio_metadata_verified=False,
                    scope=rebuilt['scope'])
            if version == '1.29':
                summary.update(native_file_identity_verified=True,
                    nio_native_metadata_evidence=rebuilt['nioNativeMetadataEvidence'],
                    java_nio_metadata_verified=False, java_jar_classpath_verified=False,
                    scope=rebuilt['scope'] + ' Additional native-only stat checks passed for two packaged files; Java NIO/JAR loading remains unverified.')
            return summary
        summary = {'console_tested': True, 'status': outcomes['status'],
                'app_version': rebuilt['appVersion'], 'run_id': rebuilt['runId'],
                'package_sha256': rebuilt['packageSha256'],
                'receipt': str(receipt_path), 'receipt_sha256': digest(receipt_path),
                'launch_receipt': str(launch_path), 'launch_receipt_sha256': digest(launch_path),
                'last_durable_runtime_gate': outcomes['lastDurableRuntimeGate'],
                'runtime_init_2_gates_passed': outcomes['runtimeInit2GatesPassed'],
                'jni_invocation_attempted': outcomes['jniCreateAttempted'],
                'jni_create_returned': outcomes['jniCreateReturned'],
                'jni_create_return_code': outcomes['jniCreateReturnCode'],
                'raw_create_code': outcomes['rawCreateCode'],
                'raw_create_code_meaning': outcomes['rawCreateCodeMeaning'],
                'raw_result': rebuilt['result'], 'outcomes': outcomes,
                'native_source': {'original_path': inputs['source'],
                    'build_sha256': inputs['sourceSha256'],
                    'historical_path': source['preservedPath'],
                    'historical_sha256': source['preservedSha256']},
                'preservation_index': rebuilt['preservationIndex'],
                'preservation_index_sha256': rebuilt['preservationIndexSha256'],
                'source_scope': rebuilt['historicalInputsScope'],
                'crash_provenance': rebuilt['crashProvenance'],
                'scope': 'Verified 1.20 os::init_2 gates 1–10; crash after gate 10 during JNI_CreateJavaVM, with no return or confirmed VM/Java/game success',
                'jni_vm_created': False, 'java_executed': False, 'native_play': False}
        if version in ('1.21', '1.22', '1.23', '1.24', '1.25'):
            summary.update(last_durable_vm_phase=outcomes['lastDurableVmPhase'],
                last_durable_vm_phase_name=outcomes['lastDurableVmPhaseName'],
                last_durable_vm_phase_meaning=outcomes['lastDurableVmPhaseMeaning'],
                vm_init_globals_completed=outcomes['vmInitGlobalsCompleted'],
                class_loader_init1_returned=outcomes['classLoaderInit1Returned'],
                destroy_attempted=outcomes['destroyAttempted'], destroy_returned=outcomes['destroyReturned'],
                destroy_return_code=outcomes['destroyReturnCode'], raw_probe_code=outcomes['rawProbeCode'],
                raw_probe_code_meaning=outcomes['rawProbeCodeMeaning'], polling=outcomes['polling'],
                vm_startup_evidence=rebuilt['vmStartupEvidence'],
                scope='Verified 1.21 crash at durable classLoader_init1_begin phase406 without phase407; create/destroy returns null; no faulting PC, returned VM, Java or game success established')
        if version in ('1.22', '1.23', '1.24', '1.25'):
            summary.update(universe_init_returned=outcomes['universeInitReturned'],
                native_path_resolution_confirmed=outcomes['nativePathResolutionConfirmed'],
                canonicalizer=outcomes['canonicalizer'],
                run_history_evidence=rebuilt['runHistoryEvidence'],
                scope='Verified 1.22 ClassLoader phase407 returned and startup reached phase415 then universe_init_begin phase460 without phase461; create/destroy returns null; native canonicalizer lookup failed with no native call or path success; no faulting PC, returned VM, Java or game success established')
        if version in ('1.23', '1.24', '1.25'):
            summary.update(native_heap_startup={
                    'universe_heap_initialize_returned': outcomes['universeHeapInitializeReturned'],
                    'universe_heap_initialize_code': outcomes['universeHeapInitializeCode'],
                    'gen_collected_heap_initialize_returned': outcomes['genCollectedHeapInitializeReturned'],
                    'gen_collected_heap_initialize_code': outcomes['genCollectedHeapInitializeCode'],
                    'tlab_initialize_returned': outcomes['tlabInitializeReturned'],
                    'metaspace_global_initialize_returned': outcomes['metaspaceGlobalInitializeReturned'],
                    'java_gc_execution_confirmed': outcomes['javaGcExecutionConfirmed'],
                },
                scope='Verified 1.23 native heap initialization returned JNI_OK and TLAB initialization returned before universe_metaspace_initialize_begin phase720 without phase721; JNI_CreateJavaVM and destroy remain unreturned; Java and GC execution unconfirmed; native canonicalizer lookup failed with no native call or path success')
        if version == '1.24':
            summary.update(capabilities_vm_phase=outcomes['capabilitiesVmPhase'],
                capabilities_vm_phase_name=outcomes['capabilitiesVmPhaseName'],
                snapshot_lag=outcomes['snapshotLag'],
                native_vm_startup={
                    'init_globals_returned': outcomes['initGlobalsReturned'],
                    'vm_thread_construct_returned': outcomes['vmThreadConstructReturned'],
                    'vm_thread_start_returned': outcomes['vmThreadStartReturned'],
                    'vm_info_property_returned': outcomes['vmInfoPropertyReturned'],
                },
                fatal_report=rebuilt['crashProvenance']['fatalReport'],
                immediate_fatal_condition_established=rebuilt['crashProvenance']['immediateFatalConditionEstablished'],
                underlying_errno_cause_established=rebuilt['crashProvenance']['underlyingErrnoCauseEstablished'],
                faulting_pc_established=outcomes['faultingPcEstablished'],
                scope='Verified 1.24 Metaspace, Universe and init_globals returned; VMThread construction/start returned before main-thread vm_info_property_begin phase138. Capabilities remain at phase137. The hash-bound flat JVM fatal report identifies a concurrent VMThread sem_init guarantee failure with ENOSPC; its underlying cause and a faulting PC are unestablished. JNI_CreateJavaVM and destroy remain unreturned; no VM/environment, Java, GC or native path-resolution success')
        if version == '1.25':
            fatal = rebuilt['crashProvenance']['fatalReport']
            summary.update(capabilities_vm_phase=outcomes['capabilitiesVmPhase'],
                capabilities_vm_phase_name=outcomes['capabilitiesVmPhaseName'],
                snapshot_lag=outcomes['snapshotLag'],
                native_vm_startup={
                    'init_globals_returned': outcomes['initGlobalsReturned'],
                    'vm_thread_construct_returned': outcomes['vmThreadConstructReturned'],
                    'vm_thread_start_returned': outcomes['vmThreadStartReturned'],
                    'vm_info_property_returned': outcomes['vmInfoPropertyReturned'],
                    'java_lang_classes_initialize_returned': outcomes['javaLangClassesInitializeReturned'],
                },
                native_semaphore_preflight={
                    'console_tested': True, 'app_version': version, 'run_id': rebuilt['runId'],
                    'passed': outcomes['nativeSemaphorePreflightPassed'],
                    'passed_cases': outcomes['nativeSemaphoreCasesPassed'],
                    'scope': 'Eight native semaphore preflight cases passed before JNI creation; broader timing and scheduling semantics remain unverified',
                },
                semaphore_preflight_evidence=rebuilt['semaphorePreflightEvidence'],
                bootstrap_internal_java_frames_observed=outcomes['bootstrapInternalJavaFramesObserved'],
                bootstrap_internal_java_frames=fatal['bootstrapInternalJavaFrames'],
                user_java_probe_executed=outcomes['userJavaProbeExecuted'],
                full_java_compatibility_established=outcomes['fullJavaCompatibilityEstablished'],
                fatal_report=fatal,
                immediate_fatal_condition_established=rebuilt['crashProvenance']['immediateFatalConditionEstablished'],
                faulting_pc_established=outcomes['faultingPcEstablished'],
                scope='Verified 1.25 passed eight native semaphore preflight cases and VMThread startup; log and capabilities agree at Java class initialization begin phase140. The bound flat fatal report identifies missing JNU_NewStringPlatform at javaClasses.cpp:427 on the main thread and shows internal SystemProps bootstrap Java frames. JNI creation remains unreturned with no returned VM/environment, user Java probe, complete Java compatibility, Java GC or gameplay success')
        return summary
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return unavailable


def bound_component_runs(root, matched, build_dir, key, input_key, statuses=('passed', 'failed')):
    """Bind current native component proof to the uploaded package and build inputs."""
    build = report(root / build_dir / 'build-evidence.json')
    inputs = build.get(input_key, [])
    if isinstance(inputs, dict):
        inputs = [inputs]
    if not inputs or not all(input_verified(item) for item in inputs):
        return []
    pkg = root / build_dir / build.get('pkg', 'absent')
    if digest(pkg) != build.get('sha256'):
        return []
    return [{'appVersion': item['appVersion'], 'runId': item['runId'],
             'packageSha256': build['sha256'], 'sourceDirectory': item['sourceDirectory'],
             'probe': cap['probes'][key]}
            for item, cap in matched if item.get('appVersion') == build.get('appVersion')
            and item.get('packageSha256') == build.get('sha256')
            and cap.get('probes', {}).get(key, {}).get('status') in statuses]


def collect_evidence(root):
    artifacts = root / 'artifacts'
    embedded_summary=embedded_preflight_summary(root)
    zero_console_versions = {version: zero_bootstrap_console_summary(root, version) for version in ZERO_CONSOLE_VERSIONS}
    zero_console_history = [summary for summary in zero_console_versions.values() if summary['console_tested']]
    zero_console_summary = zero_console_history[-1] if zero_console_history else zero_console_versions[ZERO_CONSOLE_VERSIONS[-1]]
    runtime_image=report(artifacts/'openjdk-runtime-image.json')
    zero_build=report(artifacts/'openjdk-zero-runtime-build.json')
    delivered_runtime = zero_console_summary.get('runtime_build_report', {})
    current_zero_console_bound = bool(zero_console_summary.get('jni_vm_created') is True and
        delivered_runtime.get('path') and digest(Path(delivered_runtime['path'])) == delivered_runtime.get('sha256') and
        json.dumps(zero_build, sort_keys=True) == json.dumps(report(Path(delivered_runtime['historical_path'])), sort_keys=True) and
        all(zero_build.get(key, {}).get('path') and
            digest(Path(zero_build[key]['path'])) == zero_build[key].get('sha256')
            for key in ('builder', 'hotspotArchive', 'libjavaArchive', 'runtimeHost', 'candidate', 'runtimeImage')))
    zero_references = {
        'runtime_gate': pc_reference_summary(root, 'openjdk-zero-runtime-reference.json', zero_build),
        'class_loader': pc_reference_summary(root, 'openjdk-zero-class-loader-reference.json', zero_build,
                                             'classLoaderBootstrap'),
        'native_realpath': pc_reference_summary(root, 'openjdk-zero-realpath-reference.json', zero_build,
                                                'canonicalizerBackend'),
        'run_history': pc_reference_summary(root, 'ps4-run-history-reference.json'),
        'semaphore': pc_reference_summary(root, 'openjdk-zero-semaphore-reference.json', zero_build,
                                          'semaphoreAdapter'),
        'helper_exports': pc_reference_summary(root, 'openjdk-zero-helper-exports-reference.json', zero_build,
                                               'builtinRegistry'),
        'java_gc_stress': java_stress_pc_summary(root),
        'libzip_native': libzip_pc_summary(root, zero_build),
    }
    system_image=report(artifacts/'openjdk-runtime-system-modules.json')
    native = report(root / 'build/ps4/build-evidence.json')
    runtime = report(root / 'build/ps4-runtime/build-evidence.json')
    graphics_package = report(root / 'build/ps4-mesa/build-evidence.json')
    lwjgl_package = report(root / 'build/ps4-lwjgl/build-evidence.json')
    jvm_foundation_package = report(root / 'build/ps4-jvm-foundation/build-evidence.json')
    jvm_os_package = report(root / 'build/ps4-jvm-os/build-evidence.json')
    jvm_context_package = report(root / 'build/ps4-jvm-context/build-evidence.json')
    jvm_module_package = report(root / 'build/ps4-jvm-module-context/build-evidence.json')
    libjava_io_package = report(root / 'build/ps4-libjava-io/build-evidence.json')
    protection_package = report(root / 'build/ps4-jvm-protection/build-evidence.json')
    identity_package = report(root / 'build/ps4-jvm-identity/build-evidence.json')
    metadata_package = report(root / 'build/ps4-file-metadata/build-evidence.json')
    bootstrap_package = report(root / 'build/ps4-jni-bootstrap/build-evidence.json')
    console_history = [report(path) for path in sorted(artifacts.glob('console-launch-*.json'))]
    matched = [(item, capabilities) for item in console_history
               if (capabilities := matched_console(item)) is not None
               and (item.get('appVersion') not in zero_console_versions or
                    (zero_console_versions[item['appVersion']]['console_tested'] and
                     item.get('runId') == zero_console_versions[item['appVersion']]['run_id'] and
                     item.get('packageSha256') == zero_console_versions[item['appVersion']]['package_sha256']))]
    identity_runs = bound_component_runs(root, matched, Path('build/ps4-jvm-identity'),
                                        'jvmProductionModuleBridge', 'jvmIdentityInputs')
    identity_runs += bound_component_runs(root, matched, Path('build/ps4-file-metadata'),
                                         'jvmProductionModuleBridge', 'jvmIdentityInputs')
    metadata_runs = bound_component_runs(root, matched, Path('build/ps4-file-metadata'),
                                        'libjavaFileMetadata', 'fileMetadataInputs')
    # The file probe alone is insufficient: require the exact production adapter too.
    metadata_adapter = metadata_package.get('libjavaIoBuild', {}).get('adapter', {})
    if (not input_verified(metadata_adapter)
            or metadata_adapter.get('sourceSha256') != digest(root / 'native/libjava/orbis_io.cpp')
            or metadata_adapter.get('headerSha256') != digest(root / 'native/libjava/orbis_io.h')):
        metadata_runs = []
    bootstrap_build = bootstrap_package.get('hotspotBootstrapBuild', {})
    bootstrap_valid = bool(bootstrap_build.get('archive') and
        digest(Path(bootstrap_build['archive'])) == bootstrap_build.get('sha256'))
    bootstrap_valid = bootstrap_valid and bool(bootstrap_build.get('forcedIncludeInputs')) and all(
        item.get('path') and digest(Path(item['path'])) == item.get('sha256')
        for item in bootstrap_build.get('forcedIncludeInputs', []))
    bootstrap_valid = bootstrap_valid and bool(bootstrap_build.get('productionInputs')) and all(
        all(item.get(key) and digest(Path(item[key])) == item.get(key + 'Sha256')
            for key in ('source', 'object'))
        for item in bootstrap_build.get('productionInputs', []))
    bootstrap_runs = bound_component_runs(root, matched, Path('build/ps4-jni-bootstrap'),
        'jvmBootstrap', 'jvmBootstrapInputs', ('blocked', 'failed')) if bootstrap_valid else []
    bootstrap_entry_executed = any(item['probe'].get('attempted') is True
        and item['probe'].get('createReturnCode') == -1 and item['probe'].get('vmPresent') is False
        and item['probe'].get('envPresent') is False and item['probe'].get('javaExecuted') is False
        for item in bootstrap_runs)
    foundation_keys = ('display', 'pad', 'storage', 'heap', 'threads', 'clock',
                       'networkLoopback', 'executableMapping')
    completed_foundation = [item for item in console_history if all(
        item.get('diagnostics', {}).get('foundationProbes', {}).get(key, {}).get('status') == 'passed'
        for key in foundation_keys)]
    dependency_keys = ('libffiCalls', 'zlibCompression', 'openjdkMath')
    runtime_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'],
         'sourceDirectory': item['sourceDirectory'],
         'probes': {key: capabilities['probes'][key] for key in dependency_keys}}
        for item, capabilities in matched
        if item.get('appVersion') == runtime.get('appVersion') and all(
            capabilities.get('probes', {}).get(key, {}).get('status') in ('passed', 'failed')
            for key in dependency_keys)
    ]
    runtime_summary = package_summary(root / 'build/ps4-runtime', runtime, matched)
    component_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'],
         'sourceDirectory': item['sourceDirectory'],
         'probes': {key: capabilities['probes'][key] for key in dependency_keys}}
        for item, capabilities in matched if all(
            capabilities.get('probes', {}).get(key, {}).get('status') in ('passed', 'failed')
            for key in dependency_keys)
    ]
    runtime_summary.update({
        'runtime_dependencies': runtime.get('runtimeDependencies', []),
        'runtime_dependencies_console_tested': bool(runtime_runs),
        'matched_console_runs': runtime_runs,
        'scope': 'Compiled dependency probes only; no Java/JNI, OpenGL or Minecraft execution',
    })
    emulator = report(artifacts / 'emulator-report.json')
    runtime_summary['emulator_probe_results'] = (
        emulator.get('runtimeDependencies', {})
        if emulator.get('sourceAppVersion') == runtime.get('appVersion') else {})
    runtime_summary['emulator_evidence_scope'] = 'Emulator only; no console validation'
    libffi = report(artifacts / 'libffi-native-build.json')
    zlib = report(artifacts / 'zlib-native-build.json')
    openjdk = report(artifacts / 'openjdk-native-compile.json')
    openjdk_link = report(artifacts / 'openjdk-native-link.json')
    jimage = report(artifacts / 'jimage-native-build.json')
    jimage_console = report(artifacts / 'jimage-native-console.json')
    jimage_artifact = component_artifact(jimage, 'archive', 'archiveSha256')
    image_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'],
         'sourceDirectory': item['sourceDirectory'], 'probe': capabilities['probes']['jimageReader'],
         'memoryQuery': capabilities['probes'].get('jvmMemoryQueries', {})}
        for item, capabilities in matched
        if item.get('appVersion') == jimage_console.get('appVersion')
        and item.get('runId') == jimage_console.get('runId')
        and item.get('packageSha256') == jimage_console.get('packageSha256')
        and digest(Path(item['sourceDirectory']) / 'capabilities.json') == jimage_console.get('capabilitiesSha256')
        and jimage_artifact['library_hash_verified']
        and jimage_console.get('readerArchiveSha256') == jimage_artifact['library_sha256']
        and capabilities.get('probes', {}).get('jimageReader') == jimage_console.get('imageResult')
    ]
    os_build = report(artifacts / 'openjdk-os-probes-build.json')
    os_console = report(artifacts / 'openjdk-os-probes-console.json')
    os_objects_valid = bool(os_build.get('objects')) and all(
        digest(Path(obj[path_key])) == obj[hash_key]
        for obj in os_build.get('objects', [])
        for path_key, hash_key in (('path', 'sha256'), ('source', 'sourceSha256'), ('header', 'headerSha256')))
    os_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'],
         'sourceDirectory': item['sourceDirectory'], 'probes': os_console['results']}
        for item, capabilities in matched
        if os_objects_valid and os_console.get('objects') == os_build.get('objects')
        and item.get('appVersion') == os_console.get('appVersion')
        and item.get('runId') == os_console.get('runId')
        and item.get('packageSha256') == os_console.get('packageSha256')
        and digest(Path(item['sourceDirectory']) / 'capabilities.json') == os_console.get('capabilitiesSha256')
        and all(capabilities.get('probes', {}).get(key) == os_console.get('results', {}).get(key)
                for key in ('jvmNativePools', 'jvmSelfSignal'))
    ]
    context_build = report(artifacts / 'openjdk-context-probes-build.json')
    context_console = report(artifacts / 'openjdk-context-probes-console.json')
    context_objects_valid = bool(context_build.get('objects')) and all(
        digest(Path(obj[path_key])) == obj[hash_key]
        for obj in context_build.get('objects', [])
        for path_key, hash_key in (('path', 'sha256'), ('source', 'sourceSha256'), ('header', 'headerSha256')))
    context_overlay = context_build.get('overlay', {})
    context_overlay_valid = all(context_overlay.get(key) and
        digest(Path(context_overlay[key])) == context_overlay.get(key + 'Sha256')
        for key in ('source', 'generated', 'extension'))
    context_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'], 'sourceDirectory': item['sourceDirectory'],
         'probes': context_console['results'],
         'register_prefix_verified': capabilities['probes']['jvmSelfSignal'].get('contextLayoutMatches') is True
            and capabilities['probes']['jvmSignalContext'].get('selectorsMatch') is True,
         'executable_mapping_verified': capabilities['probes']['jvmSignalContext'].get('pcExecutableMapping') is True}
        for item, capabilities in matched
        if context_objects_valid and context_overlay_valid
        and context_console.get('objects') == context_build.get('objects')
        and context_console.get('contextOverlay') == context_overlay
        and item.get('appVersion') == context_console.get('appVersion')
        and item.get('runId') == context_console.get('runId')
        and item.get('packageSha256') == context_console.get('packageSha256')
        and digest(Path(item['sourceDirectory']) / 'capabilities.json') == context_console.get('capabilitiesSha256')
        and all(capabilities.get('probes', {}).get(key) == context_console.get('results', {}).get(key)
                for key in ('jvmNativePools', 'jvmSelfSignal', 'jvmSignalContext'))
    ]
    module_build = report(artifacts / 'openjdk-module-context-build.json')
    module_console = report(artifacts / 'openjdk-module-context-console.json')
    module_inputs_valid = bool(module_build.get('objects')) and all(
        digest(Path(obj[path_key])) == obj[hash_key]
        for obj in module_build.get('objects', [])
        for path_key, hash_key in (('path', 'sha256'), ('source', 'sourceSha256'), ('header', 'headerSha256')))
    module_overlay = module_build.get('overlay', {})
    module_inputs_valid = module_inputs_valid and all(module_overlay.get(key) and
        digest(Path(module_overlay[key])) == module_overlay.get(key + 'Sha256')
        for key in ('source', 'generated', 'extension'))
    module_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'], 'probes': module_console['results']}
        for item, capabilities in matched
        if module_inputs_valid and module_console.get('objects') == module_build.get('objects')
        and module_console.get('contextOverlay') == module_overlay
        and item.get('appVersion') == module_console.get('appVersion')
        and item.get('runId') == module_console.get('runId')
        and item.get('packageSha256') == module_console.get('packageSha256')
        and digest(Path(item['sourceDirectory']) / 'capabilities.json') == module_console.get('capabilitiesSha256')
        and all(capabilities.get('probes', {}).get(key) == module_console.get('results', {}).get(key)
                for key in ('jvmNativePools', 'jvmSelfSignal', 'jvmSignalContext', 'jvmModuleAddress'))
    ]
    protection_build = report(artifacts / 'openjdk-protection-context-build.json')
    protection_console = report(artifacts / 'openjdk-protection-context-console.json')
    protection_overlay = protection_build.get('overlay', {})
    protection_valid = len(protection_build.get('objects', [])) == 2 and all(
        digest(Path(obj[path_key])) == obj[hash_key]
        for obj in protection_build.get('objects', [])
        for path_key, hash_key in (('path', 'sha256'), ('source', 'sourceSha256'), ('header', 'headerSha256')))
    protection_valid = protection_valid and all(protection_overlay.get(key) and
        digest(Path(protection_overlay[key])) == protection_overlay.get(key + 'Sha256')
        for key in ('source', 'generated', 'extension'))
    protection_runs = [
        {'appVersion': item['appVersion'], 'runId': item['runId'], 'probes': protection_console['results']}
        for item, capabilities in matched
        if protection_valid and protection_console.get('objects') == protection_build.get('objects')
        and protection_console.get('contextOverlay') == protection_overlay
        and item.get('appVersion') == protection_console.get('appVersion')
        and item.get('runId') == protection_console.get('runId')
        and item.get('packageSha256') == protection_console.get('packageSha256') == protection_package.get('sha256')
        and digest(root / 'build/ps4-jvm-protection' / protection_package.get('pkg', 'absent')) == protection_package.get('sha256')
        and digest(Path(item['sourceDirectory']) / 'capabilities.json') == protection_console.get('capabilitiesSha256')
        and all(capabilities.get('probes', {}).get(key) == protection_console.get('results', {}).get(key)
                for key in ('jvmNativePools', 'jvmSelfSignal', 'jvmSignalContext', 'jvmModuleAddress',
                            'jvmExecutableAddresses', 'jvmSignalRestoration', 'jvmModuleValidation'))
    ]
    jni = report(artifacts / 'jni-native-build.json')
    libjava = report(artifacts / 'libjava-native-build.json')
    process_adapter = libjava.get('processAdapter', {})
    process_inputs_valid = bool(process_adapter.get('overlays')) and all(
        input_verified(process_adapter) and item.get('original')
        and digest(Path(item['original'])) == item.get('originalSha256')
        and (digest(Path(item['generated'])) == item.get('generatedSha256') if item.get('generated')
             else digest(Path(item['replacement'])) == item.get('replacementSha256'))
        for item in process_adapter.get('overlays', []))
    process_inputs_valid = bool(process_inputs_valid and libjava.get('archive')
        and digest(Path(libjava['archive'])) == libjava.get('archiveSha256')
        and libjava.get('strictSharedLibraryCandidate')
        and digest(Path(libjava['strictSharedLibraryCandidate'])) == libjava.get('strictSharedLibraryCandidateSha256')
        and libjava.get('strictLinkExitCode') == 0 and libjava.get('compiledUnits') == libjava.get('selectedUnits'))
    lwjgl = report(artifacts / 'lwjgl-native-build.json')
    mesa = report(artifacts / 'mesa-native-build.json')
    mesa_manifest = report(root / 'build/mesa-ps4/archive-link-group.json')
    mesa_libraries = [component_artifact({'library': path, 'librarySha256': mesa_manifest.get('sha256', {}).get(path)})
                      for path in mesa_manifest.get('libraries', [])]
    graphics_summary = package_summary(root / 'build/ps4-mesa', graphics_package, matched)
    graphics_runs = [{'appVersion': item['appVersion'], 'runId': item['runId'],
                      'sourceDirectory': item['sourceDirectory'],
                      'probe': capabilities['probes']['openGL32']}
                     for item, capabilities in matched
                     if item.get('appVersion') == graphics_package.get('appVersion')
                     and capabilities.get('probes', {}).get('openGL32', {}).get('status') in ('passed', 'failed')]
    graphics_summary.update({'matched_console_runs': graphics_runs,
                             'graphics_console_tested': bool(graphics_runs),
                             'scope': 'OpenGL context/shader/texture/depth/FBO/readback correctness; no Minecraft or performance guarantee'})
    graphics_self = digest(root / 'build/ps4-mesa/package/eboot.bin')
    graphics_emulator = []
    for path in sorted((root / 'build/emulator').glob('*/run-report.json')):
        run = report(path)
        if (run.get('mesaProbe') is True and graphics_self
                and run.get('productionTargetSha256') == graphics_self
                and run.get('targetSha256') == digest(path.parent / 'target/package/eboot.bin')):
            graphics_emulator.append({'report': str(path), 'status': run.get('status'),
                                      'checks': run.get('checks', {}), 'evidence': 'emulator-only'})
    graphics_summary['emulator_results_for_current_package'] = graphics_emulator
    lwjgl_summary = package_summary(root / 'build/ps4-lwjgl', lwjgl_package, matched)
    lwjgl_runs = [{'appVersion': item['appVersion'], 'runId': item['runId'],
                   'sourceDirectory': item['sourceDirectory'],
                   'probe': capabilities['probes']['lwjglCore']}
                  for item, capabilities in matched
                  if item.get('appVersion') == lwjgl_package.get('appVersion')
                  and capabilities.get('probes', {}).get('lwjglCore', {}).get('status') in ('passed', 'failed')]
    lwjgl_summary.update({'matched_console_runs': lwjgl_runs,
                          'core_wrappers_console_tested': bool(lwjgl_runs),
                          'scope': 'Ten C/native wrapper and ABI checks; no JVM, callbacks, GLFW or OpenAL execution'})
    math = openjdk.get('fdlibm', {})
    hotspot_archive = openjdk.get('hotspotComponentArchive', {})
    native_summary = package_summary(root / 'build/ps4', native, matched)
    native_summary.update({
        'java17_port_built': False,
        'mesa_port_built': mesa.get('probeLinked') is True and bool(mesa_libraries) and all(
            item['library_hash_verified'] for item in mesa_libraries),
        'mesa_console_gl_verified': any(item['probe'].get('status') == 'passed' for item in graphics_runs),
        'lwjgl_ports_built': False,
        'full_launcher_ui_ported': False,
        'minecraft_playable': False,
    })
    return {
        'schema': 2,
        'target': {'console': 'base PS4', 'firmware': '11.00', 'minecraft': '1.20.1',
                   'loader': 'Fabric', 'java': 17},
        'native': native_summary,
        'runtime_dependency_package': runtime_summary,
        'runtime_component_console_runs': component_runs,
        'graphics_diagnostic_package': graphics_summary,
        'lwjgl_diagnostic_package': lwjgl_summary,
        'jvm_foundation_diagnostic_package': package_summary(root / 'build/ps4-jvm-foundation', jvm_foundation_package, matched),
        'jvm_os_diagnostic_package': package_summary(root / 'build/ps4-jvm-os', jvm_os_package, matched),
        'jvm_context_diagnostic_package': package_summary(root / 'build/ps4-jvm-context', jvm_context_package, matched),
        'jvm_module_diagnostic_package': package_summary(root / 'build/ps4-jvm-module-context', jvm_module_package, matched),
        'libjava_io_diagnostic_package': package_summary(root / 'build/ps4-libjava-io', libjava_io_package, matched),
        'jvm_protection_diagnostic_package': package_summary(root / 'build/ps4-jvm-protection', protection_package, matched),
        'jvm_identity_diagnostic_package': package_summary(root / 'build/ps4-jvm-identity', identity_package, matched),
        'file_metadata_diagnostic_package': package_summary(root / 'build/ps4-file-metadata', metadata_package, matched),
        'jni_bootstrap_diagnostic_package': package_summary(root / 'build/ps4-jni-bootstrap', bootstrap_package, matched),
        'embedded_preflight_console':embedded_summary,
        'zero_bootstrap_console': zero_console_summary,
        'zero_bootstrap_console_history': zero_console_history,
        'nio_java_console': nio_java_console_summary(root),
        'jar_java_console': jar_java_console_summary(root),
        'lwjgl_java_console': lwjgl_java_console_summary(root),
        'opengl_java_console': opengl_java_console_summary(root),
        'glfw_java_console': glfw_java_console_summary(root),
        'usb_native_console': usb_native_console_summary(root),
        'usb_java_console': usb_java_console_summary(root),
        'java_frame_console': frame_java_console_summary(root),
        'java_frame_pc_reference': java_frame_pc_summary(root),
        'zero_pending_delivery': pending_zero_delivery_summary(root),
        'source_built_java_image':{
            'status':runtime_image.get('status','not_run'),
            'runtime_image':runtime_image.get('runtimeImage',{}),
            'image_hash_verified':bool(runtime_image.get('runtimeImage',{}).get('path')) and
                digest(Path(runtime_image['runtimeImage']['path']))==runtime_image['runtimeImage'].get('sha256'),
            'host_classes_copied':runtime_image.get('hostClassesCopied'),
            'scope':'Source-built java.base bootstrap candidate; complete Minecraft runtime pending',
            'console_tested':False,'java_executed':False},
        'source_built_system_module_image':{
            'status':system_image.get('status','not_run'),
            'runtime_image':system_image.get('runtimeImage',{}),
            'image_hash_verified':bool(system_image.get('runtimeImage',{}).get('path')) and
                digest(Path(system_image['runtimeImage']['path']))==system_image['runtimeImage'].get('sha256'),
            'core_class_byte_comparisons':system_image.get('imageClassVerification',{}).get('imageSourceClassByteComparisons',0),
            'core_class_audit_passed':system_image.get('imageClassVerification',{}).get('status')=='passed',
            'two_identical_jlink_runs':system_image.get('reproduction',{}).get('status')=='passed' and
                system_image.get('reproduction',{}).get('independentJlinkRuns')==2 and
                system_image.get('reproduction',{}).get('identicalSha256') is True,
            'host_classes_copied':system_image.get('hostClassesCopied'),
            'scope':'Source-built java.base with audited generated module metadata; no complete Minecraft runtime',
            'console_tested':False,'java_executed':False},
        'zero_runtime_candidate':{
            'status':zero_build.get('status','not_run'),
            'archive':zero_build.get('hotspotArchive',{}),'image':zero_build.get('runtimeImage',{}),
            'build_report': {'path': str(artifacts/'openjdk-zero-runtime-build.json'),
                             'sha256': digest(artifacts/'openjdk-zero-runtime-build.json')},
            'candidate': zero_build.get('candidate', {}),
            'current_boundary_checks_passed': zero_references['runtime_gate']['current_inputs_verified'],
            'pc_references': zero_references,
            'canonicalizer_native_errno_available': zero_build.get('canonicalizerBackend', {}).get('nativeErrnoAvailable'),
            'canonicalizer_native_errno_accessor_called': zero_build.get('canonicalizerBackend', {}).get('nativeErrnoAccessorCalled'),
            'console_tested':current_zero_console_bound,'jni_vm_created':current_zero_console_bound,
            'java_executed':current_zero_console_bound,
            'gc_collection_proven':current_zero_console_bound and zero_console_summary.get('gc_collection_proven', False),
            'stress_synchronization_proven':current_zero_console_bound and zero_console_summary.get('stress_synchronization_proven', False),
            'zip_compression_proven':current_zero_console_bound and zero_console_summary.get('zip_compression_proven', False),
            'zip_static_integration_verified':zero_references['libzip_native']['current_inputs_verified'],
            'static_jni_table_symbols_verified':zero_references['libzip_native']['static_table_symbols'],
            'java_jar_classpath_verified':False,'java_nio_metadata_verified':False,
            'full_java_compatibility_established':False,
            'minecraft_compatible':False,'native_play':False,
            'console_scope':'Exact delivered runtime passed the versioned probe scope, including its bounded GC/stress observations when present; full Java 17 and Minecraft compatibility remain unverified' if current_zero_console_bound else 'Current build lacks matching successful bootstrap hardware evidence',
            'successful_console_run_id':zero_console_summary['run_id'] if current_zero_console_bound else None,
            'manual_console_control':True},
        'ps4_capture_and_control': {
            'evidence': report(artifacts / 'ps4-capture-control-console.json'),
            'controller_helper_build': report(artifacts / 'chiaki-session-build.json'),
            'native_play': False,
        },
        'native_components': {
            'libzip': zero_references['libzip_native'],
            'libffi': {**component_artifact(libffi), 'report': 'artifacts/libffi-native-build.json',
                       'version': libffi.get('version'), 'call_cases': libffi.get('callCases'),
                       'build_report_execution': libffi.get('execution', 'not_run'),
                       'closures': libffi.get('closures', 'unavailable')},
            'zlib': {**component_artifact(zlib), 'report': 'artifacts/zlib-native-build.json',
                     'version': zlib.get('version'), 'status': zlib.get('status', 'not_run'),
                     'source_files': zlib.get('sourceFiles'), 'scope': zlib.get('scope')},
            'openjdk': {
                'report': 'artifacts/openjdk-native-compile.json',
                'source_commit': openjdk.get('sourceCommit'), 'build_method': openjdk.get('buildMethod'),
                'selected_hotspot_units': len(openjdk.get('hotspot', [])),
                'compiled_hotspot_units': sum(unit.get('compiled') is True for unit in openjdk.get('hotspot', [])),
                'hotspot_component_archive': component_artifact(hotspot_archive, 'archive', 'sha256'),
                'unresolved_external_symbols': hotspot_archive.get('externalSymbolCount'),
                'fdlibm': {**component_artifact(math, 'archive', 'sha256'),
                           'compiled_sources': math.get('compiled'), 'total_sources': math.get('total')},
                'jvm_library_built': openjdk.get('jvmLibraryBuilt', False),
                'java17_available': False, 'scope': openjdk.get('warning'),
                'strict_elf_link': {**component_artifact(openjdk_link, 'strictSharedLibraryCandidate', 'strictSharedLibraryCandidateSha256'),
                                    'exit_code': openjdk_link.get('strictSharedLibraryLink', {}).get('exitCode'),
                                    'undefined_symbols': openjdk_link.get('undefinedSymbols'), 'usable_orbis_jvm': False},
                'memory_query_reference': report(artifacts / 'openjdk-memory-reference.json'),
                'signal_reference': report(artifacts / 'openjdk-signal-reference.json'),
                'os_probe_build': os_build,
                'os_probe_objects_verified': os_objects_valid,
                'os_probes_console_tested': bool(os_runs), 'os_probe_console_runs': os_runs,
                'context_probe_build': context_build,
                'context_probe_inputs_verified': context_objects_valid and context_overlay_valid,
                'context_probe_console_tested': bool(context_runs), 'context_probe_console_runs': context_runs,
                'context_probe_reference': report(artifacts / 'openjdk-context-reference.json'),
                'module_context_build': report(artifacts / 'openjdk-module-context-build.json'),
                'module_context_reference': report(artifacts / 'openjdk-module-context-reference.json'),
                'module_context_inputs_verified': module_inputs_valid,
                'module_context_console_tested': bool(module_runs), 'module_context_console_runs': module_runs,
                'protection_context_build': protection_build,
                'protection_context_reference': report(artifacts / 'openjdk-protection-context-reference.json'),
                'protection_context_inputs_verified': protection_valid,
                'protection_context_console_tested': bool(protection_runs),
                'protection_context_console_runs': protection_runs,
                'bootstrap_emulator': report(artifacts / 'openjdk-bootstrap-emulator.json'),
                'bootstrap_inputs_verified': bootstrap_valid,
                'jni_invocation_console_executed': bootstrap_entry_executed or zero_console_summary.get('jni_invocation_attempted', False),
                'jni_vm_created': zero_console_summary.get('jni_vm_created', False),
                'jni_bootstrap_console_runs': bootstrap_runs,
                'zero_bootstrap_console': zero_console_summary,
                'semaphore_preflight_console': zero_console_summary.get('native_semaphore_preflight',
                    {'console_tested': False, 'passed': False, 'passed_cases': 0}),
                'signal_constants_target_checks': report(artifacts / 'openjdk-signal-abi-reference.json'),
                'signal_context_reader_boundary_checks': report(artifacts / 'openjdk-signal-context-reference.json'),
                'production_module_bridge_console_runs': identity_runs,
                'production_module_bridge_console_tested': bool(identity_runs),
            },
            'jimage': {**jimage_artifact,
                       'status': jimage.get('status'), 'console_tested': bool(image_runs), 'java_executed': False,
                       'matched_console_runs': image_runs,
                       'probe_build': report(artifacts / 'jimage-console-probe-build.json'),
                       'scope': 'Real target reader/static ZIP inflate and data-only desktop module fixture'},
            'jni': {**component_artifact(jni), 'report': 'artifacts/jni-native-build.json',
                    'status': jni.get('status', 'not_run'), 'source_files': jni.get('sourceFiles'),
                    'jni_exports': len(jni.get('jniExports', [])),
                    'jni_executed': False, 'scope': jni.get('scope')},
            'libjava': {**component_artifact(libjava, 'archive', 'archiveSha256'),
                        'report': 'artifacts/libjava-native-build.json',
                        'status': libjava.get('status'), 'selected_units': libjava.get('selectedUnits'),
                        'compiled_units': libjava.get('compiledUnits'), 'jni_export_count': len(libjava.get('jniExports', [])),
                        'strict_link_exit_code': libjava.get('strictLinkExitCode'),
                        'undefined_symbols': libjava.get('undefinedSymbols', []),
                        'replaced_units': libjava.get('replacedUnits', 0),
                        'process_adapter': process_adapter,
                        'process_inputs_verified': process_inputs_valid,
                        'process_reference': report(artifacts / 'libjava-process-reference.json'),
                        'process_console_tested': False,
                        'io_adapter': libjava.get('ioAdapter', {}),
                        'io_reference': report(artifacts / 'libjava-io-reference.json'),
                        'io_probe_build': report(artifacts / 'libjava-io-probe-build.json'),
                        'address_audit_reference': report(artifacts / 'openjdk-address-audit-reference.json'),
                        'file_metadata_console_runs': metadata_runs,
                        'file_metadata_console_tested': bool(metadata_runs),
                        'file_metadata_scope': 'Native adapter cases; no Java/JNI or complete libjava runtime',
                        'usable_orbis_library': False, 'console_tested': False, 'java_executed': False},
            'mesa': {'report': 'artifacts/mesa-native-build.json',
                     'console_tested': bool(graphics_runs),
                     'libraries': mesa_libraries,
                     **{key: mesa.get(key) for key in
                        ('mesaVersion', 'status', 'backend', 'osmesaBuilt', 'configureExitCode',
                         'compileExitCode', 'configureLog', 'compileLog', 'probeLinkExitCode')}},
            'lwjgl_core': {**component_artifact(lwjgl, 'archive', 'archiveSha256'),
                           'report': 'artifacts/lwjgl-native-build.json',
                           'source_version': lwjgl.get('sourceVersion'),
                           'source_commit': lwjgl.get('sourceCommit'),
                           'status': lwjgl.get('status', 'not_run'),
                           'export_count': lwjgl.get('exportCount'),
                           'complete_lwjgl_runtime': False,
                           'core_wrappers_console_tested': bool(lwjgl_runs),
                           'jni_executed_on_console': False,
                           'emulator': report(artifacts / 'lwjgl-native-emulator.json'),
                           'desktop_reference': report(artifacts / 'lwjgl-native-host-reference.json')},
        },
        'console_launch_history': console_history,
        'latest_console_launch_evidence': console_history[-1] if console_history else {'status': 'not_run'},
        'latest_console_foundation_evidence': completed_foundation[-1] if completed_foundation else {'status': 'not_run'},
        'matched_console_run_identities': [{'appVersion': item['appVersion'], 'runId': item['runId']}
                                          for item, _ in matched],
        'boot_control_build': report(root / 'build/ps4-boot/build-evidence.json'),
        'emulator': emulator,
        'desktop': {
            'java': report(artifacts / 'desktop-java-report.json'),
            'embedded_java': report(artifacts / 'desktop-embedded-java-report.json'),
            'jvm_invocation': report(artifacts / 'jvm-runner-host-reference.json'),
            'graphics': report(artifacts / 'desktop-gl-report.json'),
            'live_service_smoke': report(artifacts / 'service-smoke.json'),
            'http_integration': report(artifacts / 'http-report.json'),
            'controller_mod': report(artifacts / 'controller-build-report.json'),
            'launcher_ui': report(artifacts / 'ui-report.json'),
        },
        'external_requirements': ['Own Microsoft public-client registration and Minecraft API access',
                                  'Actual PS4 hardware validation'],
        'unfinished_ports': ['OpenJDK 17 Zero/HotSpot and class-library Orbis integration',
                             'Mesa software rendering performance and game workload validation',
                             'LWJGL GLFW/OpenGL/audio/image/platform natives',
                             'Full launcher services/UI deployment inside native PS4 package'],
    }


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh-java-input', action='store_true',
        help='Revalidate the saved Java input run and frame reference; preserve other report sections.')
    args = parser.parse_args()
    artifacts = root / 'artifacts'
    artifacts.mkdir(exist_ok=True)
    if args.refresh_java_input:
        previous = artifacts / 'capability-report.json'
        evidence = report(previous)
        if not evidence:
            raise ValueError('A complete capability report is required before a scoped refresh')
        previous_hash = digest(previous)
        evidence['usb_java_console'] = usb_java_console_summary(root)
        evidence['java_frame_console'] = frame_java_console_summary(root)
        evidence['java_frame_pc_reference'] = java_frame_pc_summary(root)
        evidence['incremental_refresh'] = {'sections': ['usb_java_console','java_frame_console','java_frame_pc_reference'],
            'previous_report_sha256': previous_hash,
            'other_sections_revalidated': False}
    else:
        evidence = collect_evidence(root)
    (artifacts / 'capability-report.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print('Capability report saved; native gameplay remains unavailable.')
