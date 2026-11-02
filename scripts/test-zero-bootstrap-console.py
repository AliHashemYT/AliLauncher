"""PC-only malformed/tamper tests for immutable 1.20â€“1.25 crashes and 1.26–1.27 success receipts.

Use captured native JSON/logs with tiny explicitly synthetic local package and
build stand-ins. Tests never access a console, FTP, UI, or real output receipts.
"""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from ps4_console_evidence import match_capabilities

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / 'artifacts/console-ftp-20261008-051348-527860'
REAL_BUILD = Path('D:/PS4-Java-Builds/diagnostics-1.20-final')
REAL_EMU = Path('D:/PS4-Java-Builds/emulator-1.20-final')
spec = importlib.util.spec_from_file_location('zero_console_recorder', ROOT / 'scripts/record-zero-bootstrap-console.py')
recorder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recorder)
REVIEW = {'reviewedCrashScreen': True, 'source': 'user-supplied PS4 CE error screenshot',
          'screenshotFileSaved': False}
REVIEW_121 = {'reviewedUserCrashReport': True, 'source': 'user_reported_ce_code',
              'screenshotFileSaved': False, 'ceCodeTranscribed': 'CE-34878-0'}
REVIEW_122 = {'reviewedUserCrashReport': True, 'source': 'user_reported_crash',
              'screenshotFileSaved': False, 'ceCodeTranscribed': None}
REVIEW_126 = {'reviewedUserDashboard': True, 'reviewedUserCleanExit': True,
              'source': 'user_reported_dashboard_and_normal_return', 'screenshotFileSaved': False}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


class Fixture:
    def __init__(self, root, version='1.20'):
        self.version = version
        real = {'1.20': REAL, '1.21': ROOT / 'artifacts/console-ftp-20261008-054352-645166',
                '1.22': ROOT / 'artifacts/console-ftp-20261008-110220-322509',
                '1.23': ROOT / 'artifacts/console-ftp-20261008-112133-329560',
                '1.24': ROOT / 'artifacts/console-ftp-20261008-201811-189938',
                '1.25': ROOT / 'artifacts/console-ftp-20261008-204859-844087',
                '1.26': ROOT / 'artifacts/console-ftp-20261008-210822-722579',
                '1.27': ROOT / 'artifacts/console-ftp-20261008-214338-703712'}[version]
        real_build = REAL_BUILD if version == '1.20' else Path('D:/PS4-Java-Builds/diagnostics-' + version)
        real_emu = REAL_EMU if version == '1.20' else Path('D:/PS4-Java-Builds/emulator-' + version)
        actual_build = recorder.read_json(real_build / 'build-evidence.json')
        self.root, self.build, self.hardware, self.emu = root, root / 'build', root / 'hardware', root / 'emulator'
        for directory in (self.build, self.hardware, self.emu):
            directory.mkdir()
        self.counter, self.files = 0, []
        self.cap = recorder.read_json(real / 'capabilities.json')
        self.ftp = recorder.read_json(real / 'ftp-report.json')
        for name in ('diagnostic.log', 'boot-probe.log', 'mesa-probe.ppm'):
            shutil.copyfile(real / name, self.hardware / name)
        if version in recorder.METASPACE_VERSIONS:
            shutil.copyfile(real / 'hs_err_zero.log', self.hardware / 'hs_err_zero.log')
        self.log = self.hardware / 'diagnostic.log'
        original_source = Path(actual_build['zeroInputs']['source']).resolve()
        preserved = recorder.read_json(real_build / 'preserved-inputs/index.json')
        def historical_bytes(path, expected=None):
            row = next((row for row in preserved['files'] if
                        Path(row['originalPath']).resolve() == Path(path).resolve()), None)
            if row is not None:
                return Path(row['preservedPath']).read_bytes()
            # The older capture omitted some immutable generated files; require
            # their original build hash rather than silently using current bytes.
            immutable_generated = Path(path).resolve().is_relative_to(Path('D:/PS4-Java-Builds/zero-runtime').resolve())
            recorder.require((version in ('1.20', '1.21') or immutable_generated) and expected is not None and
                             recorder.digest(path) == expected, 'Missing hash-bound historical fixture input')
            return Path(path).read_bytes()
        zero_source = historical_bytes(original_source)
        inputs = self.unit('zero_bootstrap_probe.cpp', zero_source)
        if version == '1.27':
            Path(inputs['header']).write_bytes(historical_bytes(actual_build['zeroInputs']['header']))
            inputs['headerSha256'] = recorder.digest(inputs['header'])
        inputs.update(self.named_hash('generatedHeader', 'zero_probe_inputs.h'))
        inputs.update(self.named_hash('hashHeader', 'probe_sha256.h'))
        self.mutable_source = Path(inputs['source'])
        self.mutable_object = Path(inputs['object'])
        zero = {'schema': 1, 'status': 'compiled_and_strict_linked',
            'strictLink': {'exitCode': 0}, 'jniVmCreated': False, 'javaExecuted': False,
            'runtimeReportSchema': {'1.20': 2, '1.21': 3, '1.22': 4, '1.23': 4, '1.24': 4, '1.25': 4, '1.26': 4, '1.27': 4}[version], 'startupStages': list(recorder.STAGES),
            'configurationRequiredBeforeJni': True, 'builtinJniSymbols': 218,
            'objects': [self.unit('zero-os-posix.cpp')], 'inputs': [self.path_hash('baseline.o')]}
        for key in ('builder', 'hotspotArchive', 'libjavaArchive', 'runtimeHost', 'candidate',
                    'configurationHeader', 'jimageArchive', 'runtimeImage'):
            if version in ('1.23', '1.24', '1.25', '1.26', '1.27') and key == 'configurationHeader':
                actual = actual_build['zeroBuild'][key]
                zero[key] = self.path_hash(key, historical_bytes(actual['path'], actual['sha256']))
            else:
                zero[key] = self.path_hash(key)
        zero['runtimeImage']['bytes'] = Path(zero['runtimeImage']['path']).stat().st_size
        table = self.unit('zero-builtin-table.cpp')
        table.update(symbols=actual_build['zeroBuild']['builtinTable']['symbols'],
                     symbolCount=218)
        zero['builtinTable'] = table
        if version != '1.20':
            zero.update(vmStartupTraceHook='ps4jvm_zero_vm_trace',
                        vmStartupTracePhases=copy.deepcopy(actual_build['zeroBuild']['vmStartupTracePhases']),
                        vmStartupOverrides=[])
            for override in actual_build['zeroBuild']['vmStartupOverrides']:
                generated = Path(override['generated'])
                original_unit = next(unit for unit in actual_build['zeroBuild']['objects'] if
                                     Path(unit['source']).resolve() == generated.resolve())
                unit = self.unit(generated.name, historical_bytes(generated, original_unit['sourceSha256']))
                zero['objects'].append(unit)
                original = root / '.deps/openjdk17-bsd' / override['source']
                original.parent.mkdir(parents=True, exist_ok=True)
                original.write_bytes(historical_bytes(ROOT / '.deps/openjdk17-bsd' / override['source'],
                                                       override['originalSha256']))
                self.files.append(original)
                zero['vmStartupOverrides'].append({**override, 'generated': unit['source'], 'object': unit['object']})
        if version in recorder.CANONICALIZER_VERSIONS:
            for key in ('classLoaderBootstrap', 'canonicalizerBackend'):
                actual = actual_build['zeroBuild'][key]
                unit = self.unit(Path(actual['source']).name, historical_bytes(actual['source']))
                zero['objects'].append(unit)
                zero[key] = {field: unit[field] for field in ('source', 'sourceSha256', 'object', 'objectSha256')}
                for field in (('binding', 'jniRegistryExpanded', 'vmExitGuardRelaxed') if key == 'classLoaderBootstrap'
                              else ('nativeModuleIdentity', 'nativeExports', 'nativeErrnoAvailable', 'nativeErrnoAccessorCalled')):
                    zero[key][field] = copy.deepcopy(actual[field])
        if version in recorder.SEMAPHORE_VERSIONS:
            actual = actual_build['zeroBuild']['semaphoreAdapter']
            adapter = copy.deepcopy(actual)
            pinned = self.path_hash('semaphore_posix.cpp', historical_bytes(actual['pinnedSource']))
            adapter.update(pinnedSource=pinned['path'], pinnedSourceSha256=pinned['sha256'])
            for key in ('source', 'header'):
                reference = self.path_hash(Path(actual[key]).name, historical_bytes(actual[key]))
                adapter[key], adapter[key + 'Sha256'] = reference['path'], reference['sha256']
            generated = self.unit('zero-posix-semaphore.cpp', historical_bytes(actual['generatedSource']))
            original_native_unit = next(unit for unit in actual_build['zeroBuild']['objects'] if unit['object'] == actual['object'])
            native = self.unit('zero-orbis-semaphore.cpp', historical_bytes(original_native_unit['source']))
            zero['objects'].extend((generated, native))
            adapter.update(object=native['object'], objectSha256=native['objectSha256'],
                generatedSource=generated['source'], generatedSourceSha256=generated['sourceSha256'],
                generatedObject=generated['object'], generatedObjectSha256=generated['objectSha256'],
                sdkHeaders=[self.path_hash(Path(row['path']).name, historical_bytes(row['path'])) for row in actual['sdkHeaders']])
            zero['semaphoreAdapter'] = adapter
            zero['requiredLinkedSymbols'] = copy.deepcopy(actual_build['zeroBuild']['requiredLinkedSymbols'])
            inputs.update(semaphoreHeader=adapter['header'], semaphoreHeaderSha256=adapter['headerSha256'])
            inputs.update(self.named_hash('clockHeader', 'orbis_clock.hpp',
                                         historical_bytes(actual_build['zeroInputs']['clockHeader'])))
        if version in recorder.SUCCESS_VERSIONS:
            actual = actual_build['zeroBuild']['builtinRegistry']
            zero['builtinRegistry'] = self.unit('orbis_zero_builtin_java.cpp', historical_bytes(actual['source']))
            zero['builtinRegistry']['auxiliaryExports'] = copy.deepcopy(actual['auxiliaryExports'])
        bytecode = {'status': 'compiled', 'archive': self.path_hash('probe.jar'),
                    'classFiles': [self.path_hash('Ps4JavaBootstrapProbe.class')]}
        if version == '1.27':
            actual = actual_build['probeBytecode']
            bytecode = copy.deepcopy(actual)
            bytecode['source'] = self.path_hash('image-bootstrap.java', historical_bytes(actual['source']['path']))
            bytecode['archive'] = self.path_hash('probe.jar', historical_bytes(actual['archive']['path']))
            bytecode['classFiles'] = [self.path_hash('Ps4JavaBootstrapProbe.class', historical_bytes(actual['classFiles'][0]['path']))]
            # Preserve actual Java/native bytes, remap the other immutable build
            # dependencies into this explicitly synthetic, local-only fixture.
            for key in ('builder', 'runtimeImage', 'runtimeImageBuildReport', 'javac'):
                bytecode[key] = self.path_hash(key, historical_bytes(actual[key]['path']))
        for reference in (bytecode['archive'], bytecode['classFiles'][0]):
            reference['bytes'] = Path(reference['path']).stat().st_size
        # Native stat header metadata historically has a known repository path.
        native_header = root / 'native/openjdk/orbis_file_stat.h'
        native_header.parent.mkdir(parents=True)
        native_header.write_bytes(b'PC fixture native stat header')
        self.files.append(native_header)
        self.build_report = root / 'artifacts/openjdk-zero-runtime-build.json'
        save(self.build_report, zero)
        self.files.append(self.build_report)
        extracted = self.build / 'extracted'
        self.evidence = {'schema': 1, 'appVersion': version, 'titleId': 'PSJV00001',
            'firmwareTarget': '11.00', 'target': 'ps4', 'probe': 'diagnostic',
            'packageValidation': 'passed', 'zeroBootstrap': True, 'jniExecuted': False, 'javaExecuted': False,
            'pkg': recorder.PACKAGE_NAME, 'extractedDirectory': str(extracted),
            'zeroInputs': inputs, 'zeroBuild': zero, 'probeBytecode': bytecode,
            'zeroBuildReportSha256': recorder.digest(self.build_report),
            'libjavaIoBuild': {'adapter': {'nativeStatHeaderSha256': recorder.digest(native_header)}}}
        if version in recorder.CANONICALIZER_VERSIONS:
            self.evidence['mainInputs'] = self.unit('main.cpp', historical_bytes(actual_build['mainInputs']['source']))
            self.evidence['mainInputs'].update(self.named_hash('builder', 'build-ps4.ps1',
                historical_bytes(actual_build['mainInputs']['builder'])))
            self.evidence['zeroAddedReferences'] = [self.path_hash(Path(reference['path']).name,
                historical_bytes(reference['path'])) for reference in actual_build['zeroAddedReferences']]
            if version in recorder.SEMAPHORE_VERSIONS:
                sem_ref = self.evidence['zeroAddedReferences'][3]
                sem_pc = recorder.read_json(sem_ref['path'])
                sem_pc.update(productionAdapter=zero['semaphoreAdapter'], productionCandidate=zero['candidate'],
                              buildReport={'path': str(self.build_report), 'sha256': recorder.digest(self.build_report)})
                save(Path(sem_ref['path']), sem_pc)
                sem_ref['sha256'] = recorder.digest(sem_ref['path'])
                pre_ref = self.evidence['zeroAddedReferences'][4]
                pre_pc = recorder.read_json(pre_ref['path'])
                pre_pc['inputs'] = [{'path': inputs['source'], 'sha256': inputs['sourceSha256']}]
                save(Path(pre_ref['path']), pre_pc)
                pre_ref['sha256'] = recorder.digest(pre_ref['path'])
            if version in recorder.SUCCESS_VERSIONS:
                helper_ref = self.evidence['zeroAddedReferences'][5]
                helper_pc = recorder.read_json(helper_ref['path'])
                helper_pc.update(registrySource={'path': zero['builtinRegistry']['source'],
                    'sha256': zero['builtinRegistry']['sourceSha256']}, productionCandidate=zero['candidate'],
                    buildReport={'path': str(self.build_report), 'sha256': recorder.digest(self.build_report)})
                save(Path(helper_ref['path']), helper_pc)
                helper_ref['sha256'] = recorder.digest(helper_ref['path'])
            if version == '1.27':
                stress_ref = self.evidence['zeroAddedReferences'][6]
                stress_pc = recorder.read_json(stress_ref['path'])
                probe_report = self.path_hash('openjdk-runtime-image-bootstrap-probe.json',
                    (json.dumps(bytecode, indent=2) + '\n').encode())
                def plain(row):
                    return {'path': row['path'], 'sha256': row['sha256']}
                stress_pc.update(executedProbeBuildReport=probe_report,
                    executedProbeArchive=plain(bytecode['archive']), executedProbeClass=plain(bytecode['classFiles'][0]),
                    nativeProbeSource={'path': inputs['source'], 'sha256': inputs['sourceSha256']},
                    nativeProbeHeader={'path': inputs['header'], 'sha256': inputs['headerSha256']})
                stress_pc['inputs'] = [probe_report, plain(bytecode['source']), plain(bytecode['archive']),
                    plain(bytecode['classFiles'][0]), stress_pc['nativeProbeSource'], stress_pc['nativeProbeHeader']]
                save(Path(stress_ref['path']), stress_pc)
                stress_ref['sha256'] = recorder.digest(stress_ref['path'])
        self.package = self.build / recorder.PACKAGE_NAME
        self.package.write_bytes(b'PC fixture package only; never console executable')
        self.evidence['sha256'] = recorder.digest(self.package)
        for label, reference, relative in (
                ('image', zero['runtimeImage'], 'runtime/lib/modules'),
                ('jar', bytecode['archive'], 'runtime/ps4-java-bootstrap-probe.jar'),
                ('class', bytecode['classFiles'][0], 'runtime/Ps4JavaBootstrapProbe.class')):
            for directory in (self.build / 'package', extracted / 'uroot'):
                target = directory / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(reference['path'], target)
            result = self.cap['probes']['jvmZeroBootstrap']
            result[label + 'Sha256'], result[label + 'Bytes'] = reference['sha256'], reference['bytes']
        result['imageMappedBytes'] = result['imageBytes']
        self.sync_ftp()
        production, target = self.build / 'package/eboot.bin', self.emu / 'target/package/eboot.bin'
        target.parent.mkdir(parents=True)
        production.write_bytes(b'PC fixture production executable')
        target.write_bytes(b'PC fixture emulator executable')
        emu_data = self.emu / 'user/data/ps4java'
        emu_data.mkdir(parents=True)
        self.emu_cap = recorder.read_json(real_emu / 'user/data/ps4java/capabilities.json')
        for key in (*recorder.HASH_FIELDS, 'imageBytes', 'jarBytes', 'classBytes', 'imageMappedBytes'):
            self.emu_cap['probes']['jvmZeroBootstrap'][key] = result[key]
        self.emu_cap_path, self.emu_log_path = emu_data / 'capabilities.json', emu_data / 'diagnostic.log'
        save(self.emu_cap_path, self.emu_cap)
        shutil.copyfile(real_emu / 'user/data/ps4java/diagnostic.log', self.emu_log_path)
        self.emu_report = recorder.read_json(real_emu / 'run-report.json')
        self.emu_report.update(runDirectory=str(self.emu), targetSha256=recorder.digest(target),
                               productionTargetSha256=recorder.digest(production))
        self.emu_report_path = self.emu / 'run-report.json'
        save(self.emu_report_path, self.emu_report)
        self.upload = {'schema': 1, 'appVersion': version, 'status': 'uploaded_and_readback_verified',
            'sha256': self.evidence['sha256'], 'local': str(self.package),
            'remote': '/data/pkg/PS4-Java-Diagnostics-' + version + '.pkg', 'bytes': self.package.stat().st_size,
            'endpoint': self.ftp['endpoint']}
        self.upload_path = root / 'upload.json'
        save(self.upload_path, self.upload)
        self.build_path = self.build / 'build-evidence.json'
        save(self.build_path, self.evidence)
        self.index_path = self.build / 'preserved-inputs/index.json'
        self.index_path.parent.mkdir()
        rows = []
        for i, path in enumerate(self.files):
            expected = recorder.digest(path)
            preserved = self.index_path.parent / (str(i) + '-' + path.name)
            shutil.copyfile(path, preserved)
            rows.append({'originalPath': str(path), 'expectedSha256': expected,
                         'preservedPath': str(preserved), 'preservedSha256': expected,
                         'bytes': preserved.stat().st_size, 'binding': 'frozen_build_evidence'})
        self.index = {'schema': 1, 'appVersion': version, 'packageSha256': self.evidence['sha256'],
                      'buildEvidence': str(self.build_path), 'buildEvidenceSha256': recorder.digest(self.build_path),
                      'files': rows}
        self.sync_index()
        self.delivery = {'schema': 1, 'appVersion': version, 'package': str(self.package),
            'packageSha256': self.evidence['sha256'], 'packageBytes': self.package.stat().st_size,
            'remote': self.upload['remote'], 'transferVerified': True, 'consoleControl': 'manual',
            'consoleStartupVerified': False, 'javaExecutedOnPs4': False, 'nativePlay': False}
        self.delivery_path = root / 'delivery.json'
        self.sync_delivery()

    def path_hash(self, name, data=None):
        self.counter += 1
        directory = self.build / str(self.counter)
        directory.mkdir()
        path = directory / name
        path.write_bytes(data if data is not None else ('PC fixture ' + name).encode())
        self.files.append(path)
        return {'path': str(path), 'sha256': recorder.digest(path)}

    def named_hash(self, key, name, data=None):
        reference = self.path_hash(name, data)
        return {key: reference['path'], key + 'Sha256': reference['sha256']}

    def unit(self, name, data=None):
        return {**self.named_hash('source', name, data), **self.named_hash('header', name + '.h'),
                **self.named_hash('object', name + '.o')}

    def sync_index(self):
        save(self.index_path, self.index)
        self.index_sha = recorder.digest(self.index_path)

    def sync_delivery(self):
        for key, path in (('uploadReceipt', self.upload_path), ('buildEvidence', self.build_path),
                          ('emulatorReport', self.emu_report_path)):
            self.delivery[key] = {'path': str(path), 'sha256': recorder.digest(path)}
        save(self.delivery_path, self.delivery)

    def sync_build(self):
        save(self.build_path, self.evidence)
        self.index['buildEvidenceSha256'] = recorder.digest(self.build_path)
        self.sync_index()
        self.sync_delivery()

    def sync_ftp(self):
        save(self.hardware / 'capabilities.json', self.cap)
        self.ftp['capabilityIdentity'] = match_capabilities(self.log.read_text(encoding='utf-8'), self.cap)
        self.ftp['probes'] = copy.deepcopy(self.cap['probes'])
        self.ftp['files'] = [{'name': name, 'bytes': (self.hardware / name).stat().st_size,
            'sha256': recorder.digest(self.hardware / name)} for name in
            ('diagnostic.log', 'capabilities.json', 'boot-probe.log', 'mesa-probe.ppm')]
        fatal_path = self.hardware / 'hs_err_zero.log'
        self.ftp['files'].append({'name': 'hs_err_zero.log', 'bytes': fatal_path.stat().st_size,
            'sha256': recorder.digest(fatal_path)} if self.version in recorder.METASPACE_VERSIONS else
            {'name': 'hs_err_zero.log', 'error': '550 Requested action not taken. File unavailable.'})
        save(self.hardware / 'ftp-report.json', self.ftp)

    def receipts(self, review=None, run_history_directory=None):
        if self.version in recorder.METASPACE_VERSIONS and run_history_directory is None:
            run_history_directory = self.retained_run()
        return recorder.build_receipts(self.hardware, self.delivery_path, self.index_path, self.index_sha,
            {'1.20': REVIEW, '1.21': REVIEW_121, '1.22': REVIEW_122, '1.23': REVIEW_122,
             '1.24': REVIEW_122, '1.25': REVIEW_122, '1.26': REVIEW_126, '1.27': REVIEW_126}[self.version] if review is None else review,
            run_history_directory=run_history_directory)

    def retained_run(self):
        directory = self.root / 'retained-run'
        directory.mkdir(exist_ok=True)
        for name in ('diagnostic.log', 'capabilities.json'):
            shutil.copyfile(self.hardware / name, directory / name)
        folder = self.version + '-' + self.cap['runId']
        ftp = copy.deepcopy(self.ftp)
        ftp.update(remoteDirectory='/data/ps4java/runs/' + folder, runHistory=folder)
        ftp['files'] = [row for row in ftp['files'] if row['name'] in
                        ('diagnostic.log', 'capabilities.json', 'hs_err_zero.log')]
        ftp['files'][2] = {'name': 'hs_err_zero.log',
                          'error': '550 Requested action not taken. File unavailable.'}
        save(directory / 'ftp-report.json', ftp)
        return directory


class ZeroCrashReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero-crash-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name))
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_actual_pending_code_is_not_a_jni_return(self):
        launch, component = self.fixture.receipts()
        outcomes = component['outcomes']
        self.assertEqual(launch['status'], 'crashed_during_jni_create')
        self.assertEqual(component['result']['createReturnCode'], 78)
        self.assertIsNone(outcomes['jniCreateReturnCode'])
        self.assertFalse(outcomes['jniCreateReturned'])
        self.assertEqual(outcomes['lastDurableRuntimeGate'], 10)
        self.assertTrue(outcomes['runtimeInit2GatesPassed'])
        self.assertTrue(launch['jniInvocationAttempted'])
        for key in ('jniVmCreated', 'javaExecuted', 'nativePlay', 'reviewedCleanExit'):
            self.assertFalse(launch[key])
        self.assertEqual(component['emulatorEvidence']['jniCreateReturnCode'], -1)
        self.assertTrue(component['emulatorEvidence']['jniCreateReturned'])
        self.assertEqual(launch['diagnostics']['probes']['jvmModuleAddress']['status'], 'failed')
        self.assertEqual(launch['diagnostics']['probes']['jvmMemoryQueries']['physicalBytes'], 0)
        self.assertFalse(launch['crashProvenance']['debugCoreDumpAvailable'])
        self.assertFalse(launch['crashProvenance']['jvmErrorLogAvailable'])

    def test_pending_as_return_and_java_results_rejected(self):
        base = copy.deepcopy(self.fixture.cap['probes']['jvmZeroBootstrap'])
        log = self.fixture.log.read_text(encoding='utf-8')
        for key, value in (('createReturnCode', 0), ('createReturnCode', -1), ('code', 0),
                ('vmPresent', True), ('envPresent', True), ('jniVmCreated', True), ('javaExecuted', True),
                ('callbackCalls', 1), ('arithmeticResult', 229509137), ('allocatedBytes', 524288),
                ('gcCollectionProven', True), ('destroyCode', 0)):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    recorder.validate_crash_result({**base, key: value}, log)
        for suffix in ('stage=Zero JNI_CreateJavaVM returned\nZero JNI_CreateJavaVM returned: 78\n',
                       'stage=dashboard\n', 'stage=shell-exit-request\n', 'USB export: 0\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaises(ValueError):
                    recorder.validate_crash_result(base, log + suffix)

    def test_malformed_serialization_rejected(self):
        base = self.fixture.cap['probes']['jvmZeroBootstrap']
        changes = [('code', False), ('createReturnCode', '78'), ('runtimeStage', 10.0),
                   ('attempted', 1), ('callbackResult', 1 << 63), ('imageBytes', -1),
                   ('imageSha256', 'X' * 64), ('probeLoading', 'classPathJar'),
                   ('signalCode', None), ('jniCreateReturned', True)]
        for key, value in changes:
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    recorder.validate_zero_result({**base, key: value})
        altered = {key: value for key, value in base.items() if key != 'destroyCode'}
        with self.assertRaises(ValueError):
            recorder.validate_zero_result(altered)

    def test_duplicate_json_keys_and_nonfinite_values_rejected(self):
        path = self.fixture.hardware / 'capabilities.json'
        for text in ('{"appVersion":"1.20","appVersion":"1.19"}', '{"code":NaN}'):
            path.write_text(text, encoding='utf-8')
            with self.assertRaises(ValueError):
                self.fixture.receipts()

    def test_startup_gate_gaps_duplicates_and_prerequisite_failures_rejected(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for changed in (log.replace('stage=Zero runtime gate 6\n', ''),
                        log.replace('stage=Zero runtime gate 3\n', 'stage=Zero runtime gate 3\n' * 2),
                        log.replace('runtime gate 10', 'runtime gate 11')):
            with self.assertRaises(ValueError):
                recorder.validate_crash_result(result, changed)
        for key in ('mappingCode', 'signalCode', 'jumpCode', 'posixSignalsCode',
                    'minimumStackCode', 'imageUnmapCode', 'moduleCode', 'classCode'):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    recorder.validate_crash_result({**result, key: 92}, log)

    def test_hash_bound_malformed_hardware_and_canary_rejected(self):
        base = copy.deepcopy(self.fixture.cap)
        for area, key, value in (('jvmZeroBootstrap', 'runtimeStage', '10'),
                                 ('jvmSynchronization', 'canariesIntact', False),
                                 ('jvmNativePools', 'canariesIntact', 1)):
            with self.subTest(area=area, key=key):
                self.fixture.cap = copy.deepcopy(base)
                self.fixture.cap['probes'][area][key] = value
                self.fixture.sync_ftp()
                with self.assertRaises(ValueError):
                    self.fixture.receipts()

    def test_historical_copies_allow_later_current_source_edits(self):
        self.fixture.mutable_source.write_bytes(b'new 1.21 source is unrelated to historical 1.20')
        self.fixture.mutable_object.write_bytes(b'new mutable object')
        launch, component = self.fixture.receipts()
        self.assertEqual(launch['appVersion'], '1.20')
        self.assertIn('no assertion about current source', component['historicalInputsScope'])
        verified = [row['path'] for row in component['verifiedInputFiles']]
        self.assertNotIn(str(self.fixture.mutable_source), verified)

    def test_preserved_source_object_archive_and_registry_tampering_rejected(self):
        source_paths = [self.fixture.evidence['zeroInputs']['source'], self.fixture.evidence['zeroInputs']['object'],
                        self.fixture.evidence['zeroBuild']['hotspotArchive']['path'],
                        self.fixture.evidence['zeroBuild']['builtinTable']['source']]
        for original in source_paths:
            with self.subTest(original=original):
                row = next(row for row in self.fixture.index['files'] if row['originalPath'] == original)
                path = Path(row['preservedPath'])
                saved = path.read_bytes()
                path.write_bytes(saved + b'tampered historical bytes')
                try:
                    with self.assertRaisesRegex(ValueError, 'Historical copied bytes/hash mismatch'):
                        self.fixture.receipts()
                finally:
                    path.write_bytes(saved)

    def test_preservation_index_hash_identity_capture_only_and_unsafe_paths_rejected(self):
        saved = copy.deepcopy(self.fixture.index)
        for mutate in (lambda index: index.update(appVersion='1.19'),
                       lambda index: index['files'][0].update(binding='capture_only_not_in_build_receipt'),
                       lambda index: index['files'][0].update(preservedPath=str(self.fixture.mutable_source)),
                       lambda index: index['files'].append(copy.deepcopy(index['files'][0]))):
            self.fixture.index = copy.deepcopy(saved)
            mutate(self.fixture.index)
            self.fixture.sync_index()
            with self.assertRaises(ValueError):
                self.fixture.receipts()
        self.fixture.index = saved
        self.fixture.sync_index()
        self.fixture.index_path.write_bytes(self.fixture.index_path.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'Preservation index changed'):
            self.fixture.receipts()

    def test_package_runtime_and_extracted_payload_hashes_rejected(self):
        for path in (self.fixture.package, self.fixture.build / 'package/runtime/lib/modules',
                     self.fixture.build / 'extracted/uroot/runtime/Ps4JavaBootstrapProbe.class'):
            with self.subTest(path=path):
                data = path.read_bytes()
                path.write_bytes(data + b'tampered')
                try:
                    with self.assertRaises(ValueError):
                        self.fixture.receipts()
                finally:
                    path.write_bytes(data)

    def test_delivery_upload_build_and_emulator_receipt_hashes_rejected(self):
        for path in (self.fixture.upload_path, self.fixture.build_path, self.fixture.emu_report_path):
            with self.subTest(path=path):
                data = path.read_bytes()
                path.write_bytes(data + b' ')
                try:
                    with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
                        self.fixture.receipts()
                finally:
                    path.write_bytes(data)

    def test_versions_title_run_endpoint_and_upload_semantics_rejected(self):
        for area, key, value in (('cap', 'appVersion', '1.19'), ('cap', 'runId', 'stale-run'),
                                ('delivery', 'appVersion', '1.19'), ('build', 'titleId', 'FAKE00001'),
                                ('build', 'appVersion', '1.19'), ('upload', 'endpoint', 'wrong-console'),
                                ('upload', 'status', 'uploaded'), ('upload', 'bytes', True),
                                ('upload', 'sha256', '0' * 64)):
            with self.subTest(area=area, key=key):
                values = {'cap': self.fixture.cap, 'delivery': self.fixture.delivery,
                          'build': self.fixture.evidence, 'upload': self.fixture.upload}
                saved = copy.deepcopy(values[area])
                values[area][key] = value
                self.fixture.sync_ftp()
                save(self.fixture.upload_path, self.fixture.upload)
                self.fixture.sync_build()
                try:
                    with self.assertRaises(ValueError):
                        self.fixture.receipts()
                finally:
                    values[area].clear()
                    values[area].update(saved)
                    self.fixture.sync_ftp()
                    save(self.fixture.upload_path, self.fixture.upload)
                    self.fixture.sync_build()

    def test_hardware_log_ftp_files_probes_and_missing_error_provenance_rejected(self):
        original = copy.deepcopy(self.fixture.ftp)
        for mutate in (lambda ftp: ftp['files'][0].update(sha256='0' * 64),
                       lambda ftp: ftp['files'][0].update(name='../diagnostic.log'),
                       lambda ftp: ftp['files'][-1].update(error='transfer interrupted'),
                       lambda ftp: ftp['probes']['jvmZeroBootstrap'].update(attempted=1),
                       lambda ftp: ftp.update(lastUsbExportCode=0)):
            changed = copy.deepcopy(original)
            mutate(changed)
            save(self.fixture.hardware / 'ftp-report.json', changed)
            with self.assertRaises(ValueError):
                self.fixture.receipts()
        self.fixture.sync_ftp()
        self.fixture.log.write_text(self.fixture.log.read_text(encoding='utf-8') + 'stage=run-id=another-run\n', encoding='utf-8')
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.fixture.receipts()

    def test_emulator_is_not_hardware_and_requires_a_real_failed_return(self):
        original = copy.deepcopy(self.fixture.emu_report)
        for key, value in (('evidence', 'console-diagnostic'), ('consoleValidated', True),
                           ('productionTargetSha256', '0' * 64), ('targetSha256', '0' * 64),
                           ('naturalExit', False), ('exitCode', True)):
            save(self.fixture.emu_report_path, {**original, key: value})
            self.fixture.sync_delivery()
            with self.assertRaises(ValueError):
                self.fixture.receipts()
        save(self.fixture.emu_report_path, original)
        self.fixture.sync_delivery()
        self.fixture.emu_cap['probes']['jvmZeroBootstrap']['createReturnCode'] = 78
        save(self.fixture.emu_cap_path, self.fixture.emu_cap)
        with self.assertRaisesRegex(ValueError, 'Emulator JNI failure'):
            self.fixture.receipts()

    def test_review_cannot_claim_saved_screenshot_or_debug_core(self):
        for review in ({**REVIEW, 'reviewedCrashScreen': False},
                       {**REVIEW, 'reviewedCrashScreen': 1},
                       {**REVIEW, 'screenshotFileSaved': 0},
                       {**REVIEW, 'screenshotFileSaved': True},
                       {**REVIEW, 'source': 'debug core dump'},
                       {**REVIEW, 'debugCoreDumpAvailable': True}):
            with self.assertRaises(ValueError):
                self.fixture.receipts(review)

    def test_exclusive_crash_receipts_preserve_119_and_118(self):
        output = self.fixture.root / 'output'
        output.mkdir()
        older = [output / name for name in ('console-launch-1.18.json', 'console-launch-1.19.json',
                                            'openjdk-embedded-preflight-console.json')]
        for path in older:
            path.write_bytes(b'immutable prior evidence\n')
        originals = [path.read_bytes() for path in older]
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(output, launch, component)
        created = [path.read_bytes() for path in paths]
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, {**launch, 'status': 'passed'}, component)
        self.assertEqual([path.read_bytes() for path in paths], created)
        self.assertEqual([path.read_bytes() for path in older], originals)
        blocked = self.fixture.root / 'blocked'
        blocked.mkdir()
        (blocked / 'openjdk-zero-bootstrap-console.json').write_bytes(b'existing')
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(blocked, launch, component)
        self.assertFalse((blocked / 'console-launch-1.20-crash.json').exists())


class Zero121CrashReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero121-crash-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.21')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_nullable_create_destroy_and_exact_phase_boundaries(self):
        launch, component = self.fixture.receipts()
        result, outcomes = component['result'], component['outcomes']
        self.assertFalse(result['createReturned'])
        self.assertIsNone(result['createReturnCode'])
        self.assertFalse(result['destroyAttempted'])
        self.assertFalse(result['destroyReturned'])
        self.assertIsNone(result['destroyCode'])
        self.assertEqual(result['code'], 78)
        self.assertIsNone(outcomes['rawCreateCode'])
        self.assertEqual(outcomes['rawProbeCode'], 78)
        self.assertEqual(outcomes['lastDurableVmPhase'], 406)
        self.assertEqual(outcomes['lastDurableVmPhaseName'], 'classLoader_init1_begin')
        self.assertFalse(outcomes['classLoaderInit1Returned'])
        self.assertTrue(outcomes['vmInitGlobalsCompleted'])
        self.assertEqual(outcomes['polling']['pageBytes'], 16384)
        self.assertEqual(outcomes['polling']['allocationBytes'], 32768)
        self.assertEqual(outcomes['polling']['badProtectCode'], 0)
        self.assertEqual(outcomes['polling']['goodProtectCode'], 0)
        self.assertEqual([phase['phase'] for phase in component['vmStartupEvidence']['observedPhases']],
                         list(recorder.PHASES_121))
        self.assertEqual(component['vmStartupEvidence']['unobservedReturnPhase']['phase'], 407)
        self.assertEqual(launch['crashProvenance']['source'], 'user_reported_ce_code')
        self.assertEqual(launch['crashProvenance']['ceCodeTranscribed'], 'CE-34878-0')
        self.assertFalse(launch['crashProvenance']['crashCauseEstablished'])
        self.assertFalse(launch['crashProvenance']['screenshotFileSaved'])
        self.assertFalse(component['javaExecuted'])
        self.assertFalse(component['jniVmCreated'])

    def test_nullable_pending_fields_cannot_be_reinterpreted_as_codes(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for key, value in (('createReturnCode', 78), ('createReturnCode', 0), ('destroyCode', 78),
                           ('createReturned', 0), ('createReturned', True), ('destroyAttempted', True),
                           ('destroyReturned', True), ('vmPhase', '406'), ('pollingBadProtectCode', False),
                           ('pollingGoodProtectCode', 78), ('vmPageBytes', 4096),
                           ('pollingAllocationBytes', 16384), ('pollingReservedAddress', 0)):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    recorder.validate_crash_result({**result, key: value}, log, '1.21')
        malformed = {key: value for key, value in result.items() if key != 'destroyReturned'}
        with self.assertRaises(ValueError):
            recorder.validate_zero_result(malformed, '1.21')

    def test_phase_trace_requires_globals_and_polling_sequence_without_a_return(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for changed in (log.replace('stage=Zero VM phase 205\n', ''),
                        log.replace('stage=Zero VM phase 301\n', 'stage=Zero VM phase 301\n' * 2),
                        log.replace('stage=Zero VM phase 406\n', 'stage=Zero VM phase 407\n'),
                        log + 'stage=Zero VM phase 407\n',
                        log + 'stage=Zero JNI_CreateJavaVM returned\nZero JNI_CreateJavaVM returned: 78\n'):
            with self.assertRaises(ValueError):
                recorder.validate_crash_result(result, changed, '1.21')

    def test_phase_descriptors_must_match_actual_generated_source_and_object(self):
        zero = self.fixture.evidence['zeroBuild']
        history = recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, self.fixture.evidence['sha256'], '1.21')
        for change in (lambda value: next(entry for entry in value['vmStartupTracePhases'] if entry['phase'] == 406).update(name='returned_successfully'),
                       lambda value: value['vmStartupOverrides'][0].update(object=str(self.fixture.build / 'unrelated.o')),
                       lambda value: value['vmStartupTracePhases'][0].update(phase=999),
                       lambda value: value['vmStartupOverrides'][1].update(originalSha256='0' * 64)):
            altered = copy.deepcopy(zero)
            change(altered)
            with self.assertRaises(ValueError):
                recorder.bind_vm_startup(altered, history)

    def test_new_119_retrieval_cannot_validate_a_121_crash(self):
        wrong = ROOT / 'artifacts/console-ftp-20261008-053842-164786'
        self.fixture.cap = recorder.read_json(wrong / 'capabilities.json')
        self.fixture.log.write_bytes((wrong / 'diagnostic.log').read_bytes())
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'mismatched 1.21 run identity'):
            self.fixture.receipts()

    def test_121_version_delivery_canary_and_ce_provenance_fail_closed(self):
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = False
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'canary mismatch'):
            self.fixture.receipts()
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = True
        self.fixture.sync_ftp()
        for review in ({**REVIEW_121, 'ceCodeTranscribed': 'CE-99999-0'},
                       {**REVIEW_121, 'screenshotFileSaved': True},
                       {**REVIEW_121, 'reviewedUserCrashReport': 1}):
            with self.assertRaises(ValueError):
                self.fixture.receipts(review)
        self.fixture.delivery['appVersion'] = '1.20'
        self.fixture.sync_delivery()
        with self.assertRaises(ValueError):
            self.fixture.receipts()

    def test_versioned_121_outputs_never_overwrite_120_canonical_receipts(self):
        output = self.fixture.root / 'versioned-output'
        output.mkdir()
        old = [output / name for name in ('console-launch-1.20-crash.json', 'openjdk-zero-bootstrap-console.json')]
        for path in old:
            path.write_bytes(b'preserved historical1.20receipt\n')
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(output, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.21-crash.json',
                                                       'openjdk-zero-bootstrap-console-1.21.json'])
        self.assertTrue(all(path.read_bytes() == b'preserved historical1.20receipt\n' for path in old))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, launch, component)


class Zero122CrashReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero122-crash-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.22')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_classloader_return_and_universe_begin_are_not_vm_or_native_path_success(self):
        launch, component = self.fixture.receipts()
        result, outcomes = component['result'], component['outcomes']
        self.assertTrue(outcomes['classLoaderInit1Returned'])
        self.assertFalse(outcomes['universeInitReturned'])
        self.assertEqual(outcomes['lastDurableVmPhase'], 460)
        self.assertEqual(outcomes['lastDurableVmPhaseName'], 'universe_init_begin')
        self.assertFalse(outcomes['nativePathResolutionConfirmed'])
        self.assertEqual(outcomes['canonicalizer'], {'resolveCode': 2, 'adapterCode': 2, 'moduleId': -1,
            'nativeCalls': 0, 'nativeReturned': False, 'nativeSucceeded': False,
            'nativeErrno': 78, 'nativeErrnoAvailable': False, 'backendAddress': 0})
        self.assertEqual([entry['phase'] for entry in component['vmStartupEvidence']['observedPhases']],
                         list(recorder.PHASES_122))
        self.assertEqual(component['vmStartupEvidence']['unobservedReturnPhase']['phase'], 461)
        self.assertEqual(component['zeroBuild']['runtimeReportSchema'], 4)
        self.assertIn('mainInputs', component)
        self.assertEqual(len(component['zeroAddedReferences']), 3)
        self.assertIsNone(launch['crashProvenance']['ceCodeTranscribed'])
        for key in ('createReturnCode', 'destroyCode'):
            self.assertIsNone(result[key])
        for key in ('vmPresent', 'envPresent', 'jniVmCreated', 'javaExecuted'):
            self.assertFalse(result[key])

    def test_unexecuted_native_path_and_nullable_jni_fields_fail_closed(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        changes = (('canonicalizerResolveCode', 0), ('canonicalizerAdapterCode', 0),
            ('canonicalizerNativeErrno', 2), ('canonicalizerNativeErrnoAvailable', True),
            ('canonicalizerModuleId', 2), ('canonicalizerNativeCalls', 1),
            ('canonicalizerNativeReturned', True), ('canonicalizerNativeSucceeded', True),
            ('canonicalizerBackendAddress', 16384), ('canonicalizerNativeCalls', False),
            ('createReturned', True), ('createReturnCode', 0), ('vmPresent', True),
            ('javaExecuted', True), ('vmPhase', 406), ('vmPhase', 461))
        for key, value in changes:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                recorder.validate_crash_result({**result, key: value}, log, '1.22')
        for key in recorder.CANONICALIZER_CODES + recorder.CANONICALIZER_BOOLS + recorder.CANONICALIZER_COUNTS:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                recorder.validate_zero_result({k: v for k, v in result.items() if k != key}, '1.22')

    def test_classloader_and_backend_trace_cannot_skip_duplicate_or_invent_a_return(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for changed in (log.replace('stage=Zero VM phase 407\n', ''),
                        log.replace('stage=Zero VM phase 604\n', ''),
                        log.replace('stage=Zero VM phase 626\n', '', 1),
                        log.replace('stage=Zero VM phase 627\n', 'stage=Zero VM phase 630\n', 1),
                        log.replace('stage=Zero VM phase 415\n', 'stage=Zero VM phase 415\n' * 2),
                        log + 'stage=Zero VM phase 461\n',
                        log + 'stage=Zero JNI_CreateJavaVM returned\n'):
            with self.assertRaises(ValueError):
                recorder.validate_crash_result(result, changed, '1.22')

    def test_hash_bound_loader_backend_and_universe_descriptors_reject_changed_claims(self):
        zero = self.fixture.evidence['zeroBuild']
        history = recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, self.fixture.evidence['sha256'], '1.22')
        changes = (lambda z: z['classLoaderBootstrap'].update(binding='successful VM'),
            lambda z: z['classLoaderBootstrap'].update(jniRegistryExpanded=True),
            lambda z: z['canonicalizerBackend'].update(nativeErrnoAccessorCalled=True),
            lambda z: z['canonicalizerBackend'].update(object=z['classLoaderBootstrap']['object']),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 460).update(name='heap_success'),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 461).update(source='zero-native-realpath.cpp'))
        for change in changes:
            altered = copy.deepcopy(zero)
            change(altered)
            with self.assertRaises(ValueError):
                recorder.bind_vm_startup(altered, history, '1.22')

    def test_main_source_and_added_reference_copies_are_bound_to_the_delivered_build(self):
        references = [self.fixture.evidence['mainInputs']['source'],
                      self.fixture.evidence['zeroAddedReferences'][0]['path']]
        for original in references:
            row = next(row for row in self.fixture.index['files'] if row['originalPath'] == original)
            saved = Path(row['preservedPath'])
            before = saved.read_bytes()
            saved.write_bytes(b'changed frozen1.22input')
            with self.assertRaises(ValueError):
                self.fixture.receipts()
            saved.write_bytes(before)
        for original in references:
            Path(original).write_bytes(b'later current1.23source unrelated to preserved1.22')
        launch, component = self.fixture.receipts()
        self.assertEqual(launch['appVersion'], '1.22')
        self.assertFalse(component['javaExecuted'])

    def test_exact_run_retrieval_binds_identical_bytes_and_rejects_other_folder(self):
        directory = self.fixture.retained_run()
        launch, component = self.fixture.receipts(run_history_directory=directory)
        bound = launch['runHistoryEvidence']
        self.assertEqual(bound, component['runHistoryEvidence'])
        self.assertEqual(bound['status'], 'same_run_and_bytes_verified')
        self.assertEqual(bound['capabilitiesSha256'], launch['capabilitiesSha256'])
        self.assertEqual(bound['diagnosticLogSha256'], launch['diagnosticLogSha256'])
        ftp_path = directory / 'ftp-report.json'
        ftp = recorder.read_json(ftp_path)
        ftp['runHistory'] = '1.22-100-7-200'
        save(ftp_path, ftp)
        with self.assertRaisesRegex(ValueError, 'Exact retained run'):
            self.fixture.receipts(run_history_directory=directory)
        ftp['runHistory'] = bound['folder']
        save(ftp_path, ftp)
        (directory / 'diagnostic.log').write_bytes(b'another saved log')
        with self.assertRaises(ValueError):
            self.fixture.receipts(run_history_directory=directory)

    def test_unreported_ce_code_and_later_emulator_execution_are_rejected(self):
        for review in ({**REVIEW_122, 'ceCodeTranscribed': 'CE-34878-0'},
                       {**REVIEW_122, 'reviewedUserCrashReport': False},
                       {**REVIEW_122, 'screenshotFileSaved': True}):
            with self.assertRaises(ValueError):
                self.fixture.receipts(review)
        self.fixture.emu_cap['probes']['jvmZeroBootstrap']['canonicalizerNativeCalls'] = 1
        save(self.fixture.emu_cap_path, self.fixture.emu_cap)
        with self.assertRaisesRegex(ValueError, 'Emulator gate rejection'):
            self.fixture.receipts()

    def test_122_outputs_are_exclusive_and_preserve_120_and_121_receipts(self):
        directory = self.fixture.root / 'output'
        directory.mkdir()
        names = ('console-launch-1.20-crash.json', 'openjdk-zero-bootstrap-console.json',
                 'console-launch-1.21-crash.json', 'openjdk-zero-bootstrap-console-1.21.json')
        for name in names:
            (directory / name).write_bytes(b'older immutable console evidence')
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(directory, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.22-crash.json',
                                                       'openjdk-zero-bootstrap-console-1.22.json'])
        self.assertTrue(all((directory / name).read_bytes() == b'older immutable console evidence' for name in names))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(directory, launch, component)


class Zero123CrashReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero123-crash-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.23')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_heap_and_tlab_return_before_metaspace_entry_do_not_claim_vm_java_or_gc(self):
        launch, component = self.fixture.receipts()
        outcomes, result = component['outcomes'], component['result']
        self.assertEqual(outcomes['lastDurableVmPhase'], 720)
        self.assertEqual(outcomes['lastDurableVmPhaseName'], 'universe_metaspace_initialize_begin')
        for key in ('classLoaderInit1Returned', 'universeHeapInitializeReturned',
                    'genCollectedHeapInitializeReturned', 'tlabInitializeReturned'):
            self.assertTrue(outcomes[key])
        for key in ('universeHeapInitializeCode', 'genCollectedHeapInitializeCode'):
            self.assertEqual(outcomes[key], 0)
        for key in ('universeInitReturned', 'metaspaceGlobalInitializeReturned',
                    'nativePathResolutionConfirmed', 'javaGcExecutionConfirmed',
                    'jniCreateReturned', 'vmCreationConfirmed', 'javaExecuted'):
            self.assertFalse(outcomes[key])
        for key in ('createReturnCode', 'destroyCode'):
            self.assertIsNone(result[key])
        self.assertFalse(result['gcCollectionProven'])
        self.assertIsNone(launch['crashProvenance']['ceCodeTranscribed'])
        startup = component['vmStartupEvidence']
        self.assertEqual(startup['unobservedReturnPhase']['phase'], 721)
        self.assertEqual([entry['phase'] for entry in startup['observedPhases']], list(recorder.PHASES_123))
        self.assertEqual(len(startup['traceInputs']), 7)
        self.assertEqual(startup['scopeReturnMarker']['phase'], 775)
        self.assertTrue(startup['scopeReturnMarker']['directReturnExpressionRetained'])
        self.assertEqual(outcomes['canonicalizer']['nativeCalls'], 0)
        self.assertFalse(outcomes['canonicalizer']['nativeErrnoAvailable'])

    def test_heap_tlab_scope_return_and_metaspace_trace_cannot_be_skipped_or_fabricated(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for phase in (407, 838, 775, 717, 718, 780, 781, 782, 783, 719, 720):
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log.replace('stage=Zero VM phase ' + str(phase) + '\n', ''), '1.23')
        for suffix in ('stage=Zero VM phase 721\n', 'stage=Zero VM phase 839\n',
                       'stage=Zero JNI_CreateJavaVM returned\n', 'stage=dashboard\n'):
            with self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log + suffix, '1.23')
        for key, value in (('vmPhase', 460), ('vmPhase', 721), ('createReturnCode', 0),
                           ('createReturned', True), ('vmPresent', True), ('javaExecuted', True),
                           ('gcCollectionProven', True), ('canonicalizerNativeCalls', 1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                recorder.validate_crash_result({**result, key: value}, log, '1.23')

    def test_pinned_universe_gen_heap_and_scope_marker_descriptors_are_required(self):
        zero = self.fixture.evidence['zeroBuild']
        history = recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, self.fixture.evidence['sha256'], '1.23')
        changes = (lambda z: z['vmStartupOverrides'].pop(2),
            lambda z: next(o for o in z['vmStartupOverrides'] if o['source'].endswith('universe.cpp')).update(originalSha256='0' * 64),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 720).update(name='vm_created'),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 775).update(source='zero-native-realpath.cpp'),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 838).update(function='JNI_CreateJavaVM'),
            lambda z: z['vmStartupTracePhases'].pop())
        for change in changes:
            altered = copy.deepcopy(zero)
            change(altered)
            with self.assertRaises(ValueError):
                recorder.bind_vm_startup(altered, history, '1.23')

    def test_scope_return_destructor_and_heap_jni_ok_branch_are_source_bound(self):
        zero = self.fixture.evidence['zeroBuild']
        selected = [zero['configurationHeader']['path'],
                    next(o['generated'] for o in zero['vmStartupOverrides'] if o['source'].endswith('universe.cpp'))]
        replacements = ((b'ps4jvm_zero_record_vm_phase(_phase);', b'ps4jvm_zero_record_vm_phase(0);'),
                        (b'if (status != JNI_OK)', b'if (status == JNI_OK)'))
        for original, (before, after) in zip(selected, replacements):
            row = next(row for row in self.fixture.index['files'] if row['originalPath'] == original)
            path = Path(row['preservedPath'])
            contents = path.read_bytes()
            self.assertIn(before, contents)
            path.write_bytes(contents.replace(before, after))
            with self.assertRaises(ValueError):
                self.fixture.receipts()
            path.write_bytes(contents)
        launch, component = self.fixture.receipts()
        self.assertEqual(launch['appVersion'], '1.23')
        self.assertFalse(component['jniVmCreated'])

    def test_later_current_edits_do_not_rewrite_delivered_pinned_startup_evidence(self):
        zero = self.fixture.evidence['zeroBuild']
        for override in zero['vmStartupOverrides']:
            Path(override['generated']).write_bytes(b'later unrelated generated candidate')
            (self.fixture.root / '.deps/openjdk17-bsd' / override['source']).write_bytes(b'later unrelated source')
        launch, component = self.fixture.receipts()
        self.assertEqual(launch['appVersion'], '1.23')
        self.assertEqual(component['outcomes']['lastDurableVmPhase'], 720)

    def test_123_exact_history_binding_rejects_an_older_folder_and_unreported_ce_code(self):
        directory = self.fixture.retained_run()
        launch, component = self.fixture.receipts(run_history_directory=directory)
        self.assertEqual(launch['runHistoryEvidence'], component['runHistoryEvidence'])
        self.assertEqual(launch['runHistoryEvidence']['folder'], '1.23-' + self.fixture.cap['runId'])
        path = directory / 'ftp-report.json'
        ftp = recorder.read_json(path)
        ftp['remoteDirectory'] = ftp['remoteDirectory'].replace('/1.23-', '/1.22-')
        save(path, ftp)
        with self.assertRaises(ValueError):
            self.fixture.receipts(run_history_directory=directory)
        with self.assertRaises(ValueError):
            self.fixture.receipts({**REVIEW_122, 'ceCodeTranscribed': 'CE-34878-0'})

    def test_123_immutable_outputs_preserve_122_receipts(self):
        output = self.fixture.root / 'output'
        output.mkdir()
        old = ('console-launch-1.22-crash.json', 'openjdk-zero-bootstrap-console-1.22.json')
        for name in old:
            (output / name).write_bytes(b'preserved historical1.22receipt')
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(output, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.23-crash.json',
                                                       'openjdk-zero-bootstrap-console-1.23.json'])
        self.assertTrue(all((output / name).read_bytes() == b'preserved historical1.22receipt' for name in old))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, launch, component)


class Zero124CrashReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero124-crash-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.24')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_metaspace_return_snapshot_lag_and_fatal_are_bound_without_vm_success(self):
        launch, component = self.fixture.receipts()
        outcomes, startup = component['outcomes'], component['vmStartupEvidence']
        self.assertEqual(outcomes['lastDurableVmPhase'], 138)
        self.assertEqual(outcomes['capabilitiesVmPhase'], 137)
        self.assertEqual(component['result']['vmPhase'], 137)
        self.assertTrue(startup['snapshotLagAccepted'])
        self.assertEqual(startup['unobservedReturnPhase']['phase'], 139)
        self.assertEqual([entry['phase'] for entry in startup['observedPhases']], list(recorder.PHASES_124))
        self.assertEqual(startup['observedPhaseCount'], 361)
        self.assertEqual(startup['markerInventoryCount'], 365)
        self.assertEqual(startup['upstreamOverrideCount'], 8)
        self.assertEqual(startup['traceSourceUnitCount'], 10)
        branches = startup['conditionalBranchEvidence']
        self.assertEqual(branches['chunkGetEntries'], 3)
        self.assertEqual(branches['chunkGetScopeReturns'], 3)
        self.assertEqual(branches['observedCommitBeginReturnPairs'], 2)
        for key in ('metaspaceGlobalInitializeReturned', 'universeInitReturned', 'initGlobalsReturned',
                    'vmThreadConstructReturned', 'vmThreadStartReturned'):
            self.assertTrue(outcomes[key])
        for key in ('vmInfoPropertyReturned', 'vmCreationConfirmed', 'jniCreateReturned',
                    'javaExecuted', 'javaGcExecutionConfirmed', 'nativePathResolutionConfirmed',
                    'faultingPcEstablished'):
            self.assertFalse(outcomes[key])
        for key in ('createReturnCode', 'destroyCode'):
            self.assertIsNone(component['result'][key])
        provenance = launch['crashProvenance']
        fatal = provenance['fatalReport']
        self.assertTrue(provenance['jvmErrorLogAvailable'])
        self.assertTrue(provenance['immediateFatalConditionEstablished'])
        self.assertFalse(provenance['underlyingErrnoCauseEstablished'])
        self.assertIsNone(provenance['ceCodeTranscribed'])
        self.assertEqual(fatal['sha256'], recorder.FATAL_124_SHA256)
        self.assertEqual(fatal['header']['pid'], 68)
        self.assertEqual(fatal['header']['sourceLine'], 45)
        self.assertEqual(fatal['header']['errnoName'], 'ENOSPC')
        self.assertEqual(fatal['header']['currentThreadKind'], 'VMThread')
        self.assertEqual(fatal['header']['time'], '2026-10-08T18:18:04+00:00')
        self.assertEqual(fatal['header']['elapsedSeconds'], 3.411158)
        self.assertFalse(fatal['belongsToRetainedRunFolder'])
        self.assertFalse(launch['runHistoryEvidence']['jvmErrorLogAvailable'])
        self.assertEqual(launch['runHistoryEvidence'], component['runHistoryEvidence'])
        self.assertFalse(component['javaExecuted'])

    def test_jni_success_native_path_and_wrong_snapshot_are_rejected(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        changes = (('vmPhase', 138), ('vmPhase', 136), ('createReturned', True),
            ('createReturnCode', 0), ('destroyCode', 0), ('destroyAttempted', True),
            ('vmPresent', True), ('envPresent', True), ('jniVmCreated', True),
            ('javaExecuted', True), ('gcCollectionProven', True), ('canonicalizerNativeCalls', 1),
            ('canonicalizerNativeSucceeded', True), ('canonicalizerNativeErrnoAvailable', True))
        for key, value in changes:
            with self.subTest(key=key), self.assertRaises(ValueError):
                recorder.validate_crash_result({**result, key: value}, log, '1.24')
        for key in ('vmPhase', 'vmPageBytes', 'createReturnCode', 'canonicalizerNativeReturned'):
            with self.subTest(missing=key), self.assertRaises(ValueError):
                recorder.validate_zero_result({k: v for k, v in result.items() if k != key}, '1.24')

    def test_observed_trace_cannot_skip_pairs_invent_conditional_branches_or_finish(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for phase in (900, 915, 965, 971, 936, 721, 461, 998, 1000, 1009, 129, 137, 138):
            changed = log.replace('stage=Zero VM phase ' + str(phase) + '\n', '', 1)
            with self.subTest(missing=phase), self.assertRaises(ValueError):
                recorder.validate_crash_result(result, changed, '1.24')
        for phase in (912, 916, 932, 999, 139):
            with self.subTest(invented=phase), self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log + 'stage=Zero VM phase ' + str(phase) + '\n', '1.24')
        for suffix in ('stage=Zero JNI_CreateJavaVM returned\n', 'stage=dashboard\n'):
            with self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log + suffix, '1.24')

    def test_fatal_hash_file_entry_and_pid_time_binding_fail_closed(self):
        fatal = self.fixture.hardware / 'hs_err_zero.log'
        original = fatal.read_bytes()
        fatal.write_bytes(original.replace(b'pid=68', b'pid=69'))
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'fatal file hash/bytes changed'):
            self.fixture.receipts()
        fatal.write_bytes(original)
        self.fixture.sync_ftp()
        identity = self.fixture.ftp['capabilityIdentity']
        entry = self.fixture.ftp['files'][4]
        for run in ('1791483478840-69-1473320', '1791383478840-68-1473320'):
            with self.subTest(run=run), self.assertRaises(ValueError):
                recorder.bind_fatal_report(self.fixture.hardware, entry, {**identity, 'runId': run}, '1.24')
        for bad in ({**entry, 'sha256': 'bad'}, {**entry, 'sha256': '0' * 64},
                    {**entry, 'bytes': entry['bytes'] + 1}, {**entry, 'bytes': True},
                    {'name': 'hs_err_zero.log', 'error': '550 Requested action not taken. File unavailable.'}):
            with self.subTest(entry=bad), self.assertRaises(ValueError):
                recorder.bind_fatal_report(self.fixture.hardware, bad, identity, '1.24')

    def test_canary_provenance_and_exact_run_fatal_ownership_fail_closed(self):
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = False
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'canary mismatch'):
            self.fixture.receipts()
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = True
        self.fixture.sync_ftp()
        for review in ({**REVIEW_122, 'ceCodeTranscribed': 'CE-34878-0'},
                       {**REVIEW_122, 'reviewedUserCrashReport': False},
                       {**REVIEW_122, 'screenshotFileSaved': True}):
            with self.assertRaises(ValueError):
                self.fixture.receipts(review)
        run_directory = self.fixture.retained_run()
        shutil.copyfile(self.fixture.hardware / 'hs_err_zero.log', run_directory / 'hs_err_zero.log')
        with self.assertRaisesRegex(ValueError, 'Retained-run missing error-log provenance'):
            self.fixture.receipts(run_history_directory=run_directory)
        (run_directory / 'hs_err_zero.log').unlink()
        ftp_path = run_directory / 'ftp-report.json'
        ftp = recorder.read_json(ftp_path)
        ftp['runHistory'] = '1.23-' + self.fixture.cap['runId']
        save(ftp_path, ftp)
        with self.assertRaisesRegex(ValueError, 'Exact retained run'):
            self.fixture.receipts(run_history_directory=run_directory)
        with self.assertRaisesRegex(ValueError, 'requires independent exact retained-run'):
            recorder.build_receipts(self.fixture.hardware, self.fixture.delivery_path, self.fixture.index_path,
                                    self.fixture.index_sha, REVIEW_122)

    def test_marker_inventory_hashes_labels_and_separate_execution_trace_are_required(self):
        zero = self.fixture.evidence['zeroBuild']
        history = recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, self.fixture.evidence['sha256'], '1.24')
        log = self.fixture.log.read_text(encoding='utf-8')
        changes = (lambda z: z['vmStartupOverrides'].pop(),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 138).update(name='vm_created'),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 1009).update(source='zero-native-realpath.cpp'),
            lambda z: next(p for p in z['vmStartupTracePhases'] if p['phase'] == 965).update(function='JNI_CreateJavaVM'),
            lambda z: next(o for o in z['vmStartupOverrides'] if o['source'].endswith('chunkManager.cpp')).update(originalSha256='0' * 64),
            lambda z: z['vmStartupTracePhases'].pop())
        for change in changes:
            altered = copy.deepcopy(zero)
            change(altered)
            with self.assertRaises(ValueError):
                recorder.bind_vm_startup(altered, history, '1.24', log)
        with self.assertRaisesRegex(ValueError, 'trace required separately'):
            recorder.bind_vm_startup(zero, history, '1.24')
        with self.assertRaisesRegex(ValueError, 'conditional branches'):
            recorder.bind_vm_startup(zero, history, '1.24', log.replace('stage=Zero VM phase 936\n', ''))

    def test_124_outputs_preserve_every_older_receipt_byte(self):
        output = self.fixture.root / 'output'
        output.mkdir()
        older = ('console-launch-1.20-crash.json', 'openjdk-zero-bootstrap-console.json',
                 'console-launch-1.21-crash.json', 'openjdk-zero-bootstrap-console-1.21.json',
                 'console-launch-1.22-crash.json', 'openjdk-zero-bootstrap-console-1.22.json',
                 'console-launch-1.23-crash.json', 'openjdk-zero-bootstrap-console-1.23.json')
        for name in older:
            (output / name).write_bytes(b'preserved older console evidence\n')
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(output, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.24-crash.json',
                                                       'openjdk-zero-bootstrap-console-1.24.json'])
        self.assertTrue(all((output / name).read_bytes() == b'preserved older console evidence\n' for name in older))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, launch, component)


class Zero125CrashReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero125-crash-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.25')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_native_semaphore_cases_and_internal_bootstrap_frames_are_separate_from_user_java(self):
        launch, component = self.fixture.receipts()
        outcomes, startup = component['outcomes'], component['vmStartupEvidence']
        self.assertEqual(outcomes['lastDurableVmPhase'], 140)
        self.assertEqual(outcomes['capabilitiesVmPhase'], 140)
        self.assertEqual(component['result']['vmPhase'], 140)
        self.assertFalse(startup['snapshotLagAccepted'])
        self.assertEqual(startup['unobservedReturnPhase']['phase'], 141)
        self.assertEqual(startup['observedPhaseCount'], 363)
        self.assertEqual(startup['markerInventoryCount'], 365)
        self.assertEqual(startup['upstreamOverrideCount'], 8)
        self.assertEqual(startup['traceSourceUnitCount'], 10)
        self.assertEqual([row['phase'] for row in startup['observedPhases']], list(recorder.PHASES_125))
        semaphore = launch['semaphorePreflightEvidence']
        self.assertEqual(semaphore, component['semaphorePreflightEvidence'])
        self.assertTrue(semaphore['consoleTested'])
        self.assertEqual(semaphore['completedCases'], 8)
        self.assertEqual([case['name'] for case in semaphore['cases']], list(recorder.SEMAPHORE_CASES_125))
        self.assertEqual(semaphore['productionAdapter'], component['zeroBuild']['semaphoreAdapter'])
        self.assertTrue(semaphore['preJniFailureGateVerified'])
        self.assertFalse(semaphore['javaExecuted'])
        self.assertEqual(len(component['zeroAddedReferences']), 5)
        fatal = launch['crashProvenance']['fatalReport']
        self.assertEqual(fatal['sha256'], recorder.FATAL_125_SHA256)
        self.assertEqual(fatal['header']['pid'], 73)
        self.assertEqual(fatal['header']['sourceLine'], 427)
        self.assertEqual(fatal['header']['message'], 'JNU_NewStringPlatform missing')
        self.assertEqual(fatal['header']['currentThreadKind'], 'JavaThread')
        self.assertEqual(fatal['header']['currentThreadName'], 'main')
        self.assertEqual(fatal['header']['time'], '2026-10-08T18:48:13+00:00')
        self.assertEqual(fatal['header']['elapsedSeconds'], 3.350987)
        self.assertTrue(fatal['bootstrapInternalJavaFramesObserved'])
        self.assertEqual(len(fatal['bootstrapInternalJavaFrames']), 4)
        self.assertIn('jdk.internal.util.SystemProps$Raw.vmProperties()[Ljava/lang/String;', fatal['bootstrapInternalJavaFrames'])
        for data in (outcomes, fatal):
            self.assertFalse(data['userJavaProbeExecuted'])
            self.assertFalse(data['fullJavaCompatibilityEstablished'])
        self.assertFalse(outcomes['javaExecuted'])
        self.assertFalse(outcomes['jniCreateReturned'])
        self.assertFalse(outcomes['vmCreationConfirmed'])
        self.assertFalse(component['result']['envPresent'])
        self.assertIsNone(component['result']['createReturnCode'])
        self.assertIsNone(component['result']['destroyCode'])
        self.assertFalse(launch['runHistoryEvidence']['jvmErrorLogAvailable'])
        self.assertIsNone(launch['crashProvenance']['ceCodeTranscribed'])

    def test_pre_jni_sem_cases_and_new_phase_pairs_cannot_be_skipped_reordered_or_finished(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        for stage in recorder.SEMAPHORE_STAGES_125:
            with self.subTest(missing=stage), self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log.replace('stage=Zero ' + stage + '\n', '', 1), '1.25')
        for phase in (137, 138, 139, 140, 1009):
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log.replace('stage=Zero VM phase ' + str(phase) + '\n', '', 1), '1.25')
        for suffix in ('stage=Zero VM phase 141\n', 'stage=Zero JNI_CreateJavaVM returned\n', 'stage=dashboard\n'):
            with self.assertRaises(ValueError):
                recorder.validate_crash_result(result, log + suffix, '1.25')
        second = 'stage=Zero native semaphore case 2 empty trywait passed\n'
        third = 'stage=Zero native semaphore case 3 post and wait passed\n'
        reordered = log.replace(second + third, third + second)
        self.assertNotEqual(reordered, log)
        with self.assertRaises(ValueError):
            recorder.validate_crash_result(result, reordered, '1.25')
        for key, value in (('vmPhase', 139), ('vmPhase', 141), ('configurationCode', 5),
            ('createReturnCode', 0), ('createReturned', True), ('vmPresent', True), ('envPresent', True),
            ('jniVmCreated', True), ('javaExecuted', True), ('gcCollectionProven', True), ('arithmeticResult', 42)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                recorder.validate_crash_result({**result, key: value}, log, '1.25')

    def test_production_sem_objects_headers_and_references_are_bound(self):
        original = self.fixture.evidence
        history = recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, original['sha256'], '1.25')
        source = Path(original['zeroInputs']['source']).read_text(encoding='utf-8')
        log = self.fixture.log.read_text(encoding='utf-8')
        changes = (lambda b: b['zeroBuild']['semaphoreAdapter'].update(pinnedControlFlowPreserved=False),
            lambda b: b['zeroBuild']['semaphoreAdapter'].update(consoleTested=True),
            lambda b: b['zeroBuild']['semaphoreAdapter']['redirectedCalls'].pop(),
            lambda b: b['zeroBuild']['semaphoreAdapter'].update(generatedObject=b['zeroBuild']['semaphoreAdapter']['object']),
            lambda b: b['zeroInputs'].pop('clockHeaderSha256'),
            lambda b: b['zeroInputs'].update(semaphoreHeaderSha256='0' * 64),
            lambda b: b['zeroAddedReferences'].pop(),
            lambda b: b['zeroBuild']['requiredLinkedSymbols'].remove('ps4jvm_orbis_sem_timedwait'))
        for change in changes:
            altered = copy.deepcopy(original)
            change(altered)
            with self.assertRaises(ValueError):
                recorder.bind_semaphore_preflight(altered, history, source, log)
        for before, after in (('r->configuration_code=semaphore_preflight();', 'r->configuration_code=0;'),
            ('if(r->configuration_code)return r->code=r->configuration_code;', 'if(false)return r->code=r->configuration_code;'),
            ('case 4 bounded timeout passed', 'case 4 bounded timeout failed')):
            with self.assertRaises(ValueError):
                recorder.bind_semaphore_preflight(original, history, source.replace(before, after), log)

    def test_pc_reference_claims_fail_even_with_consistent_synthetic_hash_bindings(self):
        def change_reference(number, change):
            reference = self.fixture.evidence['zeroAddedReferences'][number]
            original = Path(reference['path'])
            value = recorder.read_json(original)
            change(value)
            save(original, value)
            reference['sha256'] = recorder.digest(original)
            row = next(row for row in self.fixture.index['files'] if row['originalPath'] == str(original))
            preserved = Path(row['preservedPath'])
            shutil.copyfile(original, preserved)
            row.update(expectedSha256=reference['sha256'], preservedSha256=reference['sha256'], bytes=preserved.stat().st_size)
            self.fixture.sync_build()
        change_reference(3, lambda pc: pc.update(nativeSyscallsExecuted=True))
        with self.assertRaisesRegex(ValueError, 'PC semaphore production integration'):
            self.fixture.receipts()
        change_reference(3, lambda pc: pc.update(nativeSyscallsExecuted=False))
        change_reference(4, lambda pc: pc.update(preJniFailureGateVerified=False))
        with self.assertRaisesRegex(ValueError, 'PC pre-JNI failure-gate'):
            self.fixture.receipts()

    def test_fatal_report_and_retained_run_cannot_borrow_124_or_invent_provenance(self):
        entry, identity = self.fixture.ftp['files'][4], self.fixture.ftp['capabilityIdentity']
        for bad in ({**entry, 'sha256': recorder.FATAL_124_SHA256}, {**entry, 'bytes': entry['bytes'] + 1},
                    {**entry, 'sha256': 'bad'}):
            with self.assertRaises(ValueError):
                recorder.bind_fatal_report(self.fixture.hardware, bad, identity, '1.25')
        for run in ('1791485288191-68-1827376', '1791385288191-73-1827376'):
            with self.assertRaises(ValueError):
                recorder.bind_fatal_report(self.fixture.hardware, entry, {**identity, 'runId': run}, '1.25')
        fatal = self.fixture.hardware / 'hs_err_zero.log'
        fatal.write_bytes(fatal.read_bytes().replace(b'JNU_NewStringPlatform missing', b'JNU_NewStringPlatform present'))
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'fatal file hash/bytes changed'):
            self.fixture.receipts()
        shutil.copyfile(ROOT / 'artifacts/console-ftp-20261008-204859-844087/hs_err_zero.log', fatal)
        self.fixture.sync_ftp()
        for review in ({**REVIEW_122, 'ceCodeTranscribed': 'CE-34878-0'},
                       {**REVIEW_122, 'screenshotFileSaved': True}):
            with self.assertRaises(ValueError):
                self.fixture.receipts(review)
        directory = self.fixture.retained_run()
        shutil.copyfile(fatal, directory / 'hs_err_zero.log')
        with self.assertRaisesRegex(ValueError, 'Retained-run missing error-log provenance'):
            self.fixture.receipts(run_history_directory=directory)

    def test_canary_and_frozen_candidate_mutations_fail_and_125_preserves_124(self):
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = False
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'canary mismatch'):
            self.fixture.receipts()
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = True
        self.fixture.sync_ftp()
        adapter = self.fixture.evidence['zeroBuild']['semaphoreAdapter']
        row = next(row for row in self.fixture.index['files'] if row['originalPath'] == adapter['generatedSource'])
        saved = Path(row['preservedPath'])
        before = saved.read_bytes()
        saved.write_bytes(before.replace(b'ps4jvm_orbis_sem_init(', b'sem_init('))
        with self.assertRaises(ValueError):
            self.fixture.receipts()
        saved.write_bytes(before)
        Path(adapter['source']).write_bytes(b'later unrelated 1.26 adapter source')
        Path(self.fixture.evidence['zeroInputs']['source']).write_bytes(b'later 1.26 probe source')
        launch, component = self.fixture.receipts()
        output = self.fixture.root / 'output'
        output.mkdir()
        older = ('console-launch-1.24-crash.json', 'openjdk-zero-bootstrap-console-1.24.json')
        for name in older:
            (output / name).write_bytes(b'preserved1.24receipt')
        paths = recorder.write_receipts(output, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.25-crash.json',
                                                       'openjdk-zero-bootstrap-console-1.25.json'])
        self.assertTrue(all((output / name).read_bytes() == b'preserved1.24receipt' for name in older))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, launch, component)


class Zero126SuccessReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero126-success-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.26')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def test_actual_jni_java_shutdown_and_user_exit_requirements(self):
        launch, component = self.fixture.receipts()
        outcomes = component['outcomes']
        self.assertEqual(launch['status'], 'passed_jni_java_and_clean_exit')
        self.assertTrue(launch['jniInvocationReturned'])
        self.assertTrue(launch['jniVmCreated'])
        self.assertTrue(launch['javaExecuted'])
        self.assertTrue(launch['reviewedCleanExit'])
        self.assertEqual(launch['successProvenance'], REVIEW_126)
        self.assertNotIn('crashProvenance', launch)
        self.assertEqual(outcomes['jniCreateReturnCode'], 0)
        self.assertEqual(outcomes['destroyReturnCode'], 0)
        self.assertEqual(outcomes['arithmeticResult'], 229509137)
        self.assertEqual(outcomes['callbackResult'], 81985529216487020)
        self.assertEqual(outcomes['callbackCalls'], 1)
        self.assertEqual(outcomes['allocatedBytes'], 524288)
        self.assertEqual(outcomes['fileBytes'], 8)
        for key in ('vmCreationConfirmed', 'envPresentConfirmed', 'userJavaProbeExecuted',
                    'dashboardReached', 'shellExitRequested', 'userConfirmedCleanExit'):
            self.assertTrue(outcomes[key])
        for key in ('gcCollectionProven', 'javaGcExecutionConfirmed', 'nativePathResolutionConfirmed',
                    'nativePlay', 'fullJavaCompatibilityEstablished', 'minecraftCompatible'):
            self.assertFalse(outcomes[key])
        self.assertFalse(launch['nativePlay'])
        self.assertEqual(launch['diagnostics']['dashboard'], 'reached')
        self.assertEqual(launch['diagnostics']['usbExport'], 'passed')
        startup = component['vmStartupEvidence']
        self.assertTrue(startup['startupReturned'])
        self.assertEqual(startup['lastStartupPhase']['phase'], 168)
        self.assertEqual(startup['lastPhase']['phase'], 1009)
        self.assertIsNone(startup['unobservedReturnPhase'])
        self.assertEqual(startup['observedPhaseCount'], 1006)
        self.assertEqual(startup['markerInventoryCount'], 365)
        self.assertEqual(component['helperExportsEvidence']['helperExports'], ['JNU_NewStringPlatform', 'GetStringPlatformChars'])
        self.assertEqual(len(component['zeroAddedReferences']), 6)
        self.assertEqual(launch['semaphorePreflightEvidence']['completedCases'], 8)

    def test_strict_result_types_values_returns_and_unsupported_features(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        changes = (('code', 78), ('createReturnCode', None), ('createReturnCode', False),
            ('destroyCode', None), ('destroyCode', -1), ('createReturned', False),
            ('destroyAttempted', False), ('destroyReturned', False), ('vmPresent', False),
            ('envPresent', False), ('jniVmCreated', False), ('javaExecuted', False),
            ('arithmeticResult', 229509136), ('callbackResult', 81985529216487021),
            ('callbackCalls', 2), ('allocatedBytes', 524287), ('fileBytes', 9),
            ('exceptionStage', 1), ('callbackCalls', True), ('vmPhase', 168),
            ('gcCollectionProven', True), ('canonicalizerNativeCalls', 1),
            ('canonicalizerResolveCode', 0), ('canonicalizerNativeErrnoAvailable', True),
            ('canonicalizerNativeSucceeded', True), ('imageSha256', 'invalid'))
        for key, value in changes:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                recorder.validate_success_result({**result, key: value}, log)
        for key in ('createReturnCode', 'destroyCode', 'vmPresent', 'callbackResult'):
            with self.subTest(missing=key), self.assertRaises(ValueError):
                recorder.validate_success_result({k: v for k, v in result.items() if k != key}, log)
        with self.assertRaisesRegex(ValueError, 'strict success outcome branch'):
            recorder.validate_crash_result(result, log, '1.26')

    def test_success_trace_cannot_skip_duplicate_reorder_or_fabricate_exit(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        markers = ('stage=Zero VM phase 141', 'stage=Zero VM phase 168', 'stage=Zero VM phase 1009',
            'stage=Zero JNI_CreateJavaVM returned', 'stage=Zero Java arithmetic',
            'stage=Zero JNI callback registration', 'stage=Zero Java thread and allocation',
            'stage=Zero Java file roundtrip', 'stage=Zero DestroyJavaVM returned',
            'stage=dashboard', 'USB export: 0', 'stage=shell-exit-request')
        for marker in markers:
            with self.subTest(missing=marker), self.assertRaises(ValueError):
                recorder.validate_success_result(result, log.replace(marker + '\n', '', 1))
            with self.subTest(duplicate=marker), self.assertRaises(ValueError):
                recorder.validate_success_result(result, log.replace(marker + '\n', (marker + '\n') * 2, 1))
        for changed in (log.replace('Zero JNI_CreateJavaVM returned: 0', 'Zero JNI_CreateJavaVM returned: -1'),
                        log.replace('USB export: 0', 'USB export: 5'), log + 'stage=dashboard\n'):
            with self.assertRaises(ValueError):
                recorder.validate_success_result(result, changed)

    def test_both_user_confirmations_and_run_identity_are_required(self):
        for review in ({**REVIEW_126, 'reviewedUserDashboard': False},
                       {**REVIEW_126, 'reviewedUserCleanExit': False},
                       {**REVIEW_126, 'reviewedUserCleanExit': 1}, REVIEW_122,
                       {**REVIEW_126, 'ceCodeTranscribed': 'CE-34878-0'}):
            with self.assertRaisesRegex(ValueError, 'success provenance'):
                self.fixture.receipts(review)
        self.fixture.cap['runId'] = '1791486454534-77-1464415'
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'mismatched 1.26 run identity'):
            self.fixture.receipts()

    def test_stale_125_fatal_is_verified_excluded_and_never_assigned_to_success_run(self):
        launch, component = self.fixture.receipts()
        stale = launch['staleFatalEvidence']
        self.assertEqual(stale, component['staleFatalEvidence'])
        self.assertTrue(stale['excludedFromCurrentOutcome'])
        self.assertEqual(stale['sha256'], recorder.FATAL_125_SHA256)
        self.assertEqual(stale['reportedPid'], 73)
        self.assertEqual(stale['associatedPriorAppVersion'], '1.25')
        self.assertEqual(stale['associatedPriorRunId'], '1791485288191-73-1827376')
        self.assertEqual(stale['currentRunId'], self.fixture.cap['runId'])
        self.assertFalse(launch['runHistoryEvidence']['jvmErrorLogAvailable'])
        fatal = self.fixture.hardware / 'hs_err_zero.log'
        fatal.write_bytes(fatal.read_bytes().replace(b'pid=73', b'pid=78'))
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'fatal file hash/bytes changed'):
            self.fixture.receipts()

    def test_capabilities_canary_runtime_hash_helper_and_retained_run_tampering_fail(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        original_hash = result['imageSha256']
        result['imageSha256'] = '0' * 64
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'Hardware input hash/bytes mismatch'):
            self.fixture.receipts()
        result['imageSha256'] = original_hash
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = False
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'canary mismatch'):
            self.fixture.receipts()
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = True
        self.fixture.sync_ftp()
        original = self.fixture.evidence
        history = recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, original['sha256'], '1.26')
        changed = copy.deepcopy(original)
        changed['zeroBuild']['builtinRegistry']['auxiliaryExports'].pop()
        with self.assertRaisesRegex(ValueError, 'helper export production'):
            recorder.bind_helper_exports(changed, history)
        directory = self.fixture.retained_run()
        ftp_path = directory / 'ftp-report.json'
        ftp = recorder.read_json(ftp_path)
        ftp['lastUsbExportCode'] = None
        save(ftp_path, ftp)
        with self.assertRaisesRegex(ValueError, 'Exact retained run'):
            self.fixture.receipts(run_history_directory=directory)
        for code in (True, False, 0.0, None):
            self.fixture.ftp['lastUsbExportCode'] = code
            self.fixture.sync_ftp()
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.fixture.receipts()

    def test_success_output_is_exclusive_and_preserves_all_prior_crash_receipts(self):
        output = self.fixture.root / 'output'
        output.mkdir()
        names = ['console-launch-' + version + '-crash.json' for version in recorder.VERSIONS if version != '1.26']
        names += ['openjdk-zero-bootstrap-console.json']
        names += ['openjdk-zero-bootstrap-console-' + version + '.json' for version in recorder.VERSIONS if version not in ('1.20', '1.26')]
        for name in names:
            (output / name).write_bytes(b'preserved historical crash bytes\n')
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(output, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.26-success.json', 'openjdk-zero-bootstrap-console-1.26.json'])
        self.assertTrue(all((output / name).read_bytes() == b'preserved historical crash bytes\n' for name in names))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, launch, component)


class Zero127SuccessReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-zero127-success-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name), '1.27')
        old_root = recorder.ROOT
        recorder.ROOT = self.fixture.root
        self.addCleanup(setattr, recorder, 'ROOT', old_root)

    def history(self):
        return recorder.HistoricalInputs(self.fixture.index_path, self.fixture.index_sha,
            self.fixture.build_path, self.fixture.evidence['sha256'], '1.27')

    def test_actual_gc_and_serialized_stress_have_independent_scoped_proofs(self):
        launch, component = self.fixture.receipts()
        outcomes = component['outcomes']
        self.assertEqual(launch['status'], 'passed_jni_java_and_clean_exit')
        for key in ('jniInvocationReturned', 'jniVmCreated', 'javaExecuted', 'gcCollectionProven',
                    'stressSynchronizationProven', 'reviewedCleanExit'):
            self.assertTrue(launch[key])
        for key in ('gcAttempted', 'gcReturned', 'gcReferenceDequeued', 'gcReferentCleared',
                    'gcStrongSentinelPreserved', 'gcCollectionProven', 'javaGcExecutionConfirmed',
                    'stressAttempted', 'stressReturned', 'stressSynchronizationProven'):
            self.assertTrue(outcomes[key])
        for key, value in {'gcReturnCode': 0, 'gcResult': 7, 'stressReturnCode': 0,
                'stressResult': 1108823318528, 'stressCallbackCalls': 256,
                'stressCallbackThreadMask': 15, 'stressCallbackErrors': 0,
                'callbackResult': 81985529216487020, 'destroyReturnCode': 0}.items():
            self.assertEqual(outcomes[key], value)
        for key in ('fullJavaCompatibilityEstablished', 'minecraftCompatible', 'nativePlay', 'nativePathResolutionConfirmed'):
            self.assertFalse(outcomes[key])
        self.assertEqual(component['vmStartupEvidence']['observedPhaseCount'], 1206)
        self.assertEqual(component['vmStartupEvidence']['observedPhaseSequenceSha256'], recorder.PHASES_127_SHA256)
        self.assertEqual(len(component['zeroAddedReferences']), 7)
        evidence = component['gcStressEvidence']
        self.assertEqual(evidence, launch['gcStressEvidence'])
        self.assertEqual(evidence['gcProofPolicy'], recorder.GC_PROOF_POLICY)
        self.assertEqual(evidence['synchronizationStressPolicy'], recorder.STRESS_POLICY)
        self.assertEqual(evidence['observedResult']['stressCallbackCalls'], 256)
        self.assertIn('Requested and observed', evidence['scope'])
        self.assertIn('serialized', evidence['scope'])
        self.assertTrue(launch['staleFatalEvidence']['excludedFromCurrentOutcome'])
        self.assertEqual(launch['staleFatalEvidence']['currentRunId'], '1791488558385-82-1480282')
        self.assertNotIn('crashProvenance', launch)

    def test_every_gc_stress_boolean_code_count_and_return_is_strictly_typed(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        changes = [(key, bad) for key in (*recorder.GC_STRESS_BOOLS, 'gcCollectionProven') for bad in (False, 1, None)]
        changes += [(key, bad) for key in (*recorder.GC_STRESS_CODES, 'createReturnCode', 'destroyCode')
                    for bad in (None, False, 0.0, 1)]
        changes += [('gcResult', 3), ('gcResult', 7.0), ('stressResult', 1108823318529),
                    ('stressResult', float(1108823318528)), ('stressCallbackCalls', 255),
                    ('stressCallbackCalls', True), ('stressCallbackThreadMask', 7), ('stressCallbackErrors', 1),
                    ('exceptionStage', 17), ('vmPresent', False), ('javaExecuted', False)]
        for key, bad in changes:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                recorder.validate_success_result({**result, key: bad}, log, '1.27')
        for key in (*recorder.GC_STRESS_BOOLS, *recorder.GC_STRESS_CODES, *recorder.GC_STRESS_COUNTS):
            with self.subTest(missing=key), self.assertRaises(ValueError):
                recorder.validate_success_result({k: v for k, v in result.items() if k != key}, log, '1.27')
        with self.assertRaisesRegex(ValueError, 'strict success outcome branch'):
            recorder.validate_crash_result(result, log, '1.27')
        with self.assertRaises(ValueError):
            recorder.validate_success_result(result, log, '1.26')

    def test_gc_stress_trace_requires_stage_order_codes_and_exact_phase_sequence(self):
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        log = self.fixture.log.read_text(encoding='utf-8')
        markers = ('stage=Zero Java GC collection proof', 'stage=Zero JNI stress callback registration',
                   'stage=Zero Java synchronization and JNI stress', 'Zero Java GC proof code: 0',
                   'Zero Java synchronization stress code: 0', 'stage=Zero DestroyJavaVM returned',
                   'stage=dashboard', 'stage=shell-exit-request', 'stage=Zero VM phase 1009')
        for marker in markers:
            for duplicate in (False, True):
                altered = log.replace(marker + '\n', (marker + '\n') * 2 if duplicate else '', 1)
                with self.subTest(marker=marker, duplicate=duplicate), self.assertRaises(ValueError):
                    recorder.validate_success_result(result, altered, '1.27')
        gc, stress = 'stage=Zero Java GC collection proof', 'stage=Zero Java synchronization and JNI stress'
        changed = log.replace(gc, 'temporary').replace(stress, gc).replace('temporary', stress)
        with self.assertRaises(ValueError):
            recorder.validate_success_result(result, changed, '1.27')

    def test_frozen_source_bytecode_policy_hash_and_native_stage_contract_tampering_fail(self):
        original, result = self.fixture.evidence, self.fixture.cap['probes']['jvmZeroBootstrap']
        source = self.history().verify(original['zeroInputs']['source'], original['zeroInputs']['sourceSha256']).read_text()
        mutations = (
            lambda b: b['probeBytecode']['gcProofPolicy'].update(manualReferenceClearOrEnqueue=True),
            lambda b: b['probeBytecode']['gcProofPolicy'].update(deadlineMillis=6001),
            lambda b: b['probeBytecode']['synchronizationStressPolicy'].update(daemonWorkers=False),
            lambda b: b['probeBytecode']['synchronizationStressPolicy'].update(workers=3),
            lambda b: b['probeBytecode']['methods'].update(nativeStressRoundTrip='(IJ[B)J'),
            lambda b: b['probeBytecode']['archive'].update(sha256='0' * 64),
            lambda b: b['zeroInputs'].update(headerSha256='0' * 64),
            lambda b: b['probeBytecode'].update(expectedStressCallbackCalls=True))
        for mutate in mutations:
            changed = copy.deepcopy(original)
            mutate(changed)
            with self.assertRaises(ValueError):
                recorder.bind_gc_stress(changed, self.history(), result, source)
        with self.assertRaisesRegex(ValueError, 'native per-stage'):
            recorder.bind_gc_stress(original, self.history(), result,
                source.replace('r->gc_result!=7?EPROTO:0', 'r->gc_result!=3?EPROTO:0'))

    def test_pc_reference_cannot_fake_cases_production_identity_or_cleanup(self):
        original = self.fixture.evidence
        pc = recorder.read_json(original['zeroAddedReferences'][6]['path'])
        source = self.history().verify(original['zeroInputs']['source'], original['zeroInputs']['sourceSha256']).read_text()
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        mutations = (
            lambda p: p.update(consoleTested=True), lambda p: p.update(failureCasesPassed=8),
            lambda p: p.update(coordinatorCancellationDuringNativeCallbackVerified=False),
            lambda p: p['nativeProbeSource'].update(sha256='0' * 64),
            lambda p: p['cases'].pop('held_monitor_regression'),
            lambda p: p['cases']['success']['jvmZeroBootstrap'].update(stressCallbackCalls=192),
            lambda p: p['cases']['native_callback_stall'].update(stalledCallbackCoordinatorInterruptObserved=False),
            lambda p: p['cases']['stress_timeout'].update(liveStressWorkersBeforeDestroy=1),
            lambda p: p['cases']['gc_bad_result']['jvmZeroBootstrap'].update(stressSynchronizationProven=True),
            lambda p: p['inputs'].pop(1))
        for number, mutate in enumerate(mutations):
            changed, altered = copy.deepcopy(original), copy.deepcopy(pc)
            mutate(altered)
            path = self.fixture.root / ('pc-tamper-' + str(number)) / 'openjdk-zero-java-stress-reference.json'
            save(path, altered)
            changed['zeroAddedReferences'][6] = {'path': str(path), 'sha256': recorder.digest(path)}
            with self.subTest(number=number), self.assertRaises(ValueError):
                recorder.bind_gc_stress(changed, self.history(), result, source)

    def test_user_review_identity_hash_canary_stale_fatal_and_exact_run_requirements(self):
        for review in ({**REVIEW_126, 'reviewedUserDashboard': False}, {**REVIEW_126, 'reviewedUserCleanExit': 1}, REVIEW_122):
            with self.assertRaisesRegex(ValueError, 'success provenance'):
                self.fixture.receipts(review)
        original = self.fixture.cap['runId']
        self.fixture.cap['runId'] = '1791488558385-81-1480282'
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'mismatched 1.27 run identity'):
            self.fixture.receipts()
        self.fixture.cap['runId'] = original
        result = self.fixture.cap['probes']['jvmZeroBootstrap']
        original_hash = result['classSha256']
        result['classSha256'] = '0' * 64
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'Hardware input hash/bytes mismatch'):
            self.fixture.receipts()
        result['classSha256'] = original_hash
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = False
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'canary mismatch'):
            self.fixture.receipts()
        self.fixture.cap['probes']['jvmSynchronization']['canariesIntact'] = True
        self.fixture.sync_ftp()
        fatal = self.fixture.hardware / 'hs_err_zero.log'
        old_fatal = fatal.read_bytes()
        fatal.write_bytes(old_fatal.replace(b'pid=73', b'pid=82'))
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'fatal file hash/bytes changed'):
            self.fixture.receipts()
        fatal.write_bytes(old_fatal)
        self.fixture.sync_ftp()
        retained = self.fixture.retained_run()
        ftp = recorder.read_json(retained / 'ftp-report.json')
        ftp['lastUsbExportCode'] = False
        save(retained / 'ftp-report.json', ftp)
        with self.assertRaisesRegex(ValueError, 'Exact retained run'):
            self.fixture.receipts(run_history_directory=retained)

    def test_emulator_guard_cannot_claim_gc_or_stress(self):
        result = self.fixture.emu_cap['probes']['jvmZeroBootstrap']
        for key, bad in (('gcAttempted', True), ('stressReturned', True), ('gcCode', 0), ('stressCallbackCalls', 1)):
            original = result[key]
            result[key] = bad
            save(self.fixture.emu_cap_path, self.fixture.emu_cap)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'Emulator gate rejection|Stress return without invocation'):
                self.fixture.receipts()
            result[key] = original

    def test_historical_source_remains_valid_and_output_preserves_all_prior_receipts(self):
        Path(self.fixture.evidence['probeBytecode']['source']['path']).write_bytes(b'later unrelated source')
        Path(self.fixture.evidence['zeroInputs']['source']).write_bytes(b'later unrelated native source')
        launch, component = self.fixture.receipts()
        output = self.fixture.root / 'output'
        output.mkdir()
        names = ['console-launch-' + version + ('-success' if version in recorder.SUCCESS_VERSIONS else '-crash') + '.json'
                 for version in recorder.VERSIONS if version != '1.27']
        names += ['openjdk-zero-bootstrap-console' + ('-' + version if version != '1.20' else '') + '.json'
                  for version in recorder.VERSIONS if version != '1.27']
        for name in names:
            (output / name).write_bytes(b'preserved historical receipt bytes\n')
        paths = recorder.write_receipts(output, launch, component)
        self.assertEqual([path.name for path in paths], ['console-launch-1.27-success.json', 'openjdk-zero-bootstrap-console-1.27.json'])
        self.assertTrue(all((output / name).read_bytes() == b'preserved historical receipt bytes\n' for name in names))
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, launch, component)


if __name__ == '__main__':
    unittest.main(verbosity=2)
