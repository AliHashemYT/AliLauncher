"""PC regression tests for malformed/tampered embedded console evidence.

Fixtures use the saved native serialization with tiny local build stand-ins.
No test accesses the console, FTP, UI, or a controller, or changes real receipts.
"""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from ps4_console_evidence import match_capabilities

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / 'artifacts/console-ftp-20261007-195520-212932'
spec = importlib.util.spec_from_file_location('embedded_console_recorder',
                                            ROOT / 'scripts/record-embedded-preflight-console.py')
recorder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recorder)


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def reviewed_cycle():
    return {'reviewedCycle': True, 'exitHomeScreenVisuallyVerified': True,
        'dashboardVersion': '1.19', 'exactPackageSelected':
        'PS4-Java-Diagnostics-1.19.pkg / PSJV00001 v1.19',
        'launchVisuallyVerified': True, 'exportVisuallyVerified': True, 'retestPerformed': True,
        'crossAcknowledgement': 'pressed_and_released', 'squareAcknowledgement': 'pressed_and_released',
        'circleAcknowledgement': 'pressed_and_released', 'releaseAcknowledgement': 'released',
        'disconnectAcknowledgement': 'disconnected', 'helperExitCode': 0,
        'dashboardObservation': 'edge-review-1791395530109',
        'crossAcknowledgementObservation': 'edge-review-1791395530109',
        'exportAcknowledgementObservation': 'edge-review-1791395583305',
        'exportObservation': 'edge-review-1791395632963',
        'homeObservation': 'edge-review-1791395692230',
        'homeObservedAt': '2026-10-07T17:54:52.230Z', 'homeVideoSeconds': 5926.603738}


class Fixture:
    def __init__(self, root):
        self.root = root
        self.hardware, self.build, self.emu, self.uploads = [root / name for name in
                                                          ('hardware', 'build', 'emulator', 'uploads')]
        for directory in (self.hardware, self.build, self.emu, self.uploads):
            directory.mkdir()
        self.cap = recorder.read_json(REAL / 'capabilities.json')
        for name in ('diagnostic.log', 'boot-probe.log', 'mesa-probe.ppm'):
            (self.hardware / name).write_bytes((REAL / name).read_bytes())
        self.log = self.hardware / 'diagnostic.log'
        self.ftp = recorder.read_json(REAL / 'ftp-report.json')
        self.sync_ftp()
        self.counter = 0
        objects = [self.unit(name) for name in
                   ('embedded-os_posix.cpp', 'embedded-os.cpp', 'orbis_builtin_java.cpp')]
        builtin = self.unit('builtin-java-table.cpp')
        builtin.update(symbols=list(recorder.STATIC_SYMBOLS), symbolCount=4)
        memory, signals, preflight = [self.unit(name) for name in
                                     ('orbis_memory_audit.cpp', 'orbis_zero_signals.cpp',
                                      'embedded_preflight_probe.cpp')]
        jump = {name: [self.path_hash(name + '.o')] for name in
                ('jumpInputs', 'jumpObjects', 'zeroInputs')}
        self.evidence = {'schema': 1, 'appVersion': '1.19', 'titleId': 'PSJV00001',
            'firmwareTarget': '11.00', 'target': 'ps4', 'probe': 'diagnostic',
            'packageValidation': 'passed', 'embeddedPreflight': True,
            'jniExecuted': False, 'javaExecuted': False,
            'pkg': 'IV0000-PSJV00001_00-PS4JAVAPROBE0000.pkg',
            'embeddedBuild': {'status': 'compiled_and_strict_linked',
                'strictLink': {'exitCode': 0}, 'jniVmCreated': False, 'javaExecuted': False,
                'objects': objects, 'builtinTable': builtin},
            'embeddedInputs': [*objects, builtin, memory, signals, preflight, jump]}
        archive = self.path_hash('libhotspot-embedded.a')
        self.evidence['embeddedBuild'].update(archive=archive['path'], archiveSha256=archive['sha256'])
        self.evidence['embeddedBuild']['libjavaArchive'] = self.path_hash('libjava.a')
        self.package = self.build / self.evidence['pkg']
        self.package.write_bytes(b'PC fixture: package bytes, never console executable')
        self.evidence['sha256'] = recorder.digest(self.package)
        self.save_build()
        production = self.build / 'package/eboot.bin'
        production.parent.mkdir()
        production.write_bytes(b'PC fixture: production executable')
        target = self.emu / 'target/package/eboot.bin'
        target.parent.mkdir(parents=True)
        target.write_bytes(b'PC fixture: emulator smoke executable')
        emu_data = self.emu / 'user/data/ps4java'
        emu_data.mkdir(parents=True)
        emu_cap = copy.deepcopy(self.cap)
        emu_cap['evidence'] = 'emulator-only'
        emu_cap['runId'] = 'fixture-emulator-run'
        save(emu_data / 'capabilities.json', emu_cap)
        (emu_data / 'diagnostic.log').write_text(
            'stage=main-entry diagnostic 1.19\nstage=run-id=fixture-emulator-run\n', encoding='utf-8')
        self.emu_report = {'schema': 1, 'evidence': 'emulator-only', 'consoleValidated': False,
            'status': 'passed', 'naturalExit': True, 'exitCode': 0, 'embeddedPreflight': True,
            'runDirectory': str(self.emu), 'targetSha256': recorder.digest(target),
            'productionTargetSha256': recorder.digest(production),
            'checks': {name: True for name in ('report_identity_matches_log',
                'embedded_static_symbols_bound', 'embedded_mapping_contract',
                'embedded_numeric_stub_rejected', 'embedded_signal_context_stub_rejected',
                'embedded_owned_jump_pair', 'embedded_java_not_claimed',
                'shell_exit_requested', 'emulator_closed_successfully')}}
        self.emu_report_path = self.emu / 'run-report.json'
        save(self.emu_report_path, self.emu_report)
        self.upload = {'schema': 1, 'appVersion': '1.19',
            'status': 'uploaded_and_readback_verified', 'sha256': self.evidence['sha256'],
            'local': str(self.package), 'remote': '/data/pkg/PS4-Java-Diagnostics-1.19.pkg',
            'bytes': self.package.stat().st_size, 'endpoint': self.ftp['endpoint']}
        self.upload_path = self.uploads / 'ftp-package-20261007-193154.json'
        save(self.upload_path, self.upload)

    def path_hash(self, name):
        self.counter += 1
        path = self.build / (str(self.counter) + '-' + name)
        path.write_bytes(('PC fixture input ' + str(self.counter)).encode())
        return {'path': str(path), 'sha256': recorder.digest(path)}

    def unit(self, name):
        # Each source retains its expected filename, while separate object bytes
        # let the tests independently tamper with source and compiled evidence.
        source_dir = self.build / str(self.counter)
        source_dir.mkdir()
        result = {}
        for key, filename in (('source', name), ('header', name + '.h'), ('object', name + '.o')):
            path = source_dir / filename
            path.write_bytes(('PC fixture ' + key + ' ' + name).encode())
            result[key] = str(path)
            result[key + 'Sha256'] = recorder.digest(path)
        self.counter += 1
        return result

    def save_build(self):
        save(self.build / 'build-evidence.json', self.evidence)

    def sync_ftp(self):
        save(self.hardware / 'capabilities.json', self.cap)
        self.ftp['capabilityIdentity'] = match_capabilities(self.log.read_text(encoding='utf-8'), self.cap)
        self.ftp['probes'] = copy.deepcopy(self.cap['probes'])
        self.ftp['files'] = [{'name': name, 'bytes': (self.hardware / name).stat().st_size,
                            'sha256': recorder.digest(self.hardware / name)} for name in
                            ('diagnostic.log', 'capabilities.json', 'boot-probe.log', 'mesa-probe.ppm')]
        save(self.hardware / 'ftp-report.json', self.ftp)

    def receipts(self, review=None):
        return recorder.build_receipts(self.hardware, self.build, self.emu_report_path,
                                       self.uploads, reviewed_cycle() if review is None else review)


class EmbeddedReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ps4-embedded-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.fixture = Fixture(Path(self.temp.name))

    def test_saved_native_serialization_and_separate_unavailable_numeric(self):
        launch, result = self.fixture.receipts()
        self.assertEqual(result['outcomes']['nativePreflight'], 'passed')
        self.assertEqual(result['outcomes']['numericMemory'], 'unavailable')
        self.assertFalse(result['outcomes']['physicalMemoryMeasured'])
        self.assertEqual(result['result']['numericCode'], 2)
        self.assertEqual(result['result']['numeric'][1]['value'], 0)
        self.assertEqual(result['result']['mapping'][0]['finalCode'], 9)
        self.assertFalse(result['jniVmCreated'])
        self.assertFalse(result['javaExecuted'])
        self.assertFalse(launch['nativePlay'])
        self.assertEqual(result['emulatorEvidence']['evidence'], 'emulator-only')
        self.assertNotEqual(result['emulatorEvidence']['runId'], result['runId'])

    def test_actual_failed_results_are_recorded_failed(self):
        result = self.fixture.cap['probes']['jvmEmbeddedPreflight']
        result['mappingCode'] = result['mapping'][1]['finalCode'] = 5
        result['mapping'][1]['resetZeroPassed'] = 0
        result['mapping'][1]['resetVerifiedBytes'] = 123
        result['signalCode'] = result['signals']['restoredCode'] = 92
        result['jumpCode'] = result['jump']['cleanupCode'] = 5
        result['builtinCode'], result['symbolsChecked'] = 2, 3
        log = self.fixture.log.read_text(encoding='utf-8')
        for before, after in (('embedded bounded mapping: 0', 'embedded bounded mapping: 5'),
                              ('embedded Zero signals: 0', 'embedded Zero signals: 92'),
                              ('embedded static JNI symbols: 0', 'embedded static JNI symbols: 2')):
            log = log.replace(before, after)
        self.fixture.log.write_text(log, encoding='utf-8')
        self.fixture.sync_ftp()
        launch, component = self.fixture.receipts()
        for name in ('mapping', 'signals', 'jump', 'builtinSymbols', 'nativePreflight'):
            self.assertEqual(component['outcomes'][name], 'failed')
        self.assertTrue(component['consoleTested'])
        self.assertEqual(component['result'], result)
        self.assertEqual(launch['diagnostics']['embeddedPreflight'], component['outcomes'])
        output = self.fixture.root / 'failed-receipts'
        recorder.write_receipts(output, launch, component)
        self.assertEqual(recorder.read_json(output / 'openjdk-embedded-preflight-console.json')['outcomes']['jump'], 'failed')

    def test_zero_codes_do_not_override_missing_observations(self):
        base = self.fixture.cap['probes']['jvmEmbeddedPreflight']
        for area, key, value, outcome in (
                ('mapping', 'verifiedBytes', 12, 'mapping'),
                ('mapping', 'released', 0, 'mapping'),
                ('signals', 'canariesIntact', 0, 'signals'),
                ('signals', 'deliveredSignal', 30, 'signals'),
                ('signals', 'savedPc', 0, 'signals'),
                ('signals', 'handlerRetained', 1, 'signals'),
                ('jump', 'maskRestored', 0, 'jump'),
                ('jump', 'casesCompleted', 1, 'jump')):
            with self.subTest(area=area, key=key):
                result = copy.deepcopy(base)
                (result[area][1] if area == 'mapping' else result[area])[key] = value
                outcomes = recorder.validate_embedded_result(result)
                self.assertEqual(outcomes[outcome], 'failed')
                self.assertEqual(outcomes['nativePreflight'], 'failed')

    def test_malformed_native_fields_rejected(self):
        base = self.fixture.cap['probes']['jvmEmbeddedPreflight']
        changes = [lambda r: r.pop('jump'),
                   lambda r: r['signals'].pop('restoreMaskCode'),
                   lambda r: r['signals'].update(queryCodes=[0] * 6),
                   lambda r: r['signals'].update(canariesIntact=True),
                   lambda r: r['jump'].update(resumedValue='7'),
                   lambda r: r['jump'].update(pairMaskError=-1),
                   lambda r: r['mapping'][1].update(verifiedBytes=33554432.0),
                   lambda r: r['mapping'][1].update(anonymousFlag=32),
                   lambda r: r.update(mapping=[r['mapping'][1]]),
                   lambda r: r['numeric'][1].update(value=8589934592),
                   lambda r: r['numeric'][0].update(width=3),
                   lambda r: r['numeric'][0].update(mib=[6, True]),
                   lambda r: r.update(symbolsChecked=5),
                   lambda r: r.update(mappingCode=False),
                   lambda r: r.update(javaExecuted=True),
                   lambda r: r.update(jniVmCreated=True),
                   lambda r: r.update(status='passed')]
        for index, change in enumerate(changes):
            with self.subTest(case=index):
                altered = copy.deepcopy(base)
                change(altered)
                with self.assertRaises(ValueError):
                    recorder.validate_embedded_result(altered)

    def test_malformed_hash_bound_report_rejected(self):
        self.fixture.cap['probes']['jvmEmbeddedPreflight']['signals']['queriedSignals'] = '7'
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'Invalid integer'):
            self.fixture.receipts()

    def test_duplicate_json_keys_are_rejected(self):
        path = self.fixture.hardware / 'capabilities.json'
        path.write_text('{"appVersion":"1.19","appVersion":"1.18"}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON key'):
            self.fixture.receipts()

    def test_source_object_and_archive_tampering_rejected(self):
        targets = [self.fixture.evidence['embeddedInputs'][6]['source'],
                   self.fixture.evidence['embeddedInputs'][6]['object'],
                   self.fixture.evidence['embeddedBuild']['archive'],
                   self.fixture.evidence['embeddedBuild']['libjavaArchive']['path']]
        for target in targets:
            with self.subTest(target=Path(target).name):
                path = Path(target)
                original = path.read_bytes()
                path.write_bytes(original + b'tampered')
                try:
                    with self.assertRaisesRegex(ValueError, 'Frozen input changed'):
                        self.fixture.receipts()
                finally:
                    path.write_bytes(original)

    def test_package_tampering_rejected(self):
        self.fixture.package.write_bytes(b'changed package')
        with self.assertRaisesRegex(ValueError, 'Frozen package changed'):
            self.fixture.receipts()

    def test_ftp_content_tampering_rejected(self):
        self.fixture.log.write_text(self.fixture.log.read_text(encoding='utf-8') + 'tamper\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'FTP file changed'):
            self.fixture.receipts()

    def test_version_title_run_and_ftp_bindings_rejected(self):
        for area, key, value in (('build', 'appVersion', '1.18'), ('build', 'titleId', 'FAKE00001'),
                                 ('cap', 'runId', 'stale-run'), ('cap', 'evidence', 'emulator-only'),
                                 ('cap', 'nativePlay', True), ('ftp', 'diagnosticsAppVersion', '1.18')):
            with self.subTest(area=area, key=key):
                values = {'build': self.fixture.evidence, 'cap': self.fixture.cap, 'ftp': self.fixture.ftp}
                original = copy.deepcopy(values[area])
                values[area][key] = value
                self.fixture.save_build()
                self.fixture.sync_ftp()
                try:
                    with self.assertRaises(ValueError):
                        self.fixture.receipts()
                finally:
                    values[area].clear()
                    values[area].update(original)
                    self.fixture.save_build()
                    self.fixture.sync_ftp()

    def test_ftp_unsafe_or_incomplete_files_rejected(self):
        for files in ([*self.fixture.ftp['files'][:-1]],
                      [{**self.fixture.ftp['files'][0], 'name': '../diagnostic.log'},
                       *self.fixture.ftp['files'][1:]]):
            with self.subTest(files=len(files)):
                altered = copy.deepcopy(self.fixture.ftp)
                altered['files'] = files
                save(self.fixture.hardware / 'ftp-report.json', altered)
                with self.assertRaises(ValueError):
                    self.fixture.receipts()

    def test_ftp_boolean_is_not_an_equivalent_native_counter(self):
        altered = copy.deepcopy(self.fixture.ftp)
        altered['probes']['jvmEmbeddedPreflight']['signals']['canariesIntact'] = True
        save(self.fixture.hardware / 'ftp-report.json', altered)
        with self.assertRaisesRegex(ValueError, 'FTP report version/run/probe binding mismatch'):
            self.fixture.receipts()

    def test_ambiguous_hardware_log_identity_rejected(self):
        text = self.fixture.log.read_text(encoding='utf-8')
        self.fixture.log.write_text(text + 'stage=run-id=another-run\n', encoding='utf-8')
        self.fixture.sync_ftp()
        with self.assertRaisesRegex(ValueError, 'Ambiguous or repeated hardware run identity'):
            self.fixture.receipts()

    def test_upload_hash_version_path_and_readback_bindings_rejected(self):
        for key, value in (('sha256', '0' * 64), ('appVersion', '1.18'), ('schema', True),
                            ('remote', '/data/pkg/unrelated.pkg'), ('local', str(self.fixture.build / 'different.pkg')),
                            ('status', 'uploaded'), ('bytes', 1), ('endpoint', 'wrong-console:2121')):
            with self.subTest(key=key):
                altered = {**self.fixture.upload, key: value}
                save(self.fixture.upload_path, altered)
                with self.assertRaises(ValueError):
                    self.fixture.receipts()
        save(self.fixture.upload_path, self.fixture.upload)
        save(self.fixture.uploads / 'ftp-package-20261007-200000.json',
             {**self.fixture.upload, 'status': 'uploaded'})
        with self.assertRaisesRegex(ValueError, 'upload/readback binding mismatch'):
            self.fixture.receipts()

    def test_emulator_hash_and_hardware_separation_rejected(self):
        for key, value in (('productionTargetSha256', '0' * 64), ('targetSha256', '0' * 64),
                            ('evidence', 'console-diagnostic'), ('consoleValidated', True),
                            ('naturalExit', False), ('exitCode', 1), ('runDirectory', 'elsewhere')):
            with self.subTest(key=key):
                save(self.fixture.emu_report_path, {**self.fixture.emu_report, key: value})
                with self.assertRaises(ValueError):
                    self.fixture.receipts()

    def test_explicit_clean_exit_and_acknowledgements_required(self):
        for key, value in (('exitHomeScreenVisuallyVerified', False), ('reviewedCycle', False),
                            ('helperExitCode', 1), ('disconnectAcknowledgement', 'connected'),
                            ('circleAcknowledgement', 'pressed'), ('homeObservedAt', '2026-10-07T17:55:52.230Z'),
                            ('homeVideoSeconds', float('nan')), ('dashboardVersion', '1.18'),
                            ('crossAcknowledgementObservation', 'edge-review-1791395583305')):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    self.fixture.receipts({**reviewed_cycle(), key: value})

    def test_receipts_created_exclusively_and_118_history_preserved(self):
        output = self.fixture.root / 'receipts'
        output.mkdir()
        historical = output / 'console-launch-1.18.json'
        historical.write_bytes(b'historical evidence preserved byte for byte\n')
        original_history = historical.read_bytes()
        launch, component = self.fixture.receipts()
        paths = recorder.write_receipts(output, launch, component)
        originals = [path.read_bytes() for path in paths]
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(output, {**launch, 'runId': 'replacement'}, component)
        self.assertEqual([path.read_bytes() for path in paths], originals)
        self.assertEqual(historical.read_bytes(), original_history)
        # A preexisting component alone must also prevent partial creation.
        other = self.fixture.root / 'blocked-receipts'
        other.mkdir()
        (other / 'openjdk-embedded-preflight-console.json').write_bytes(b'existing')
        with self.assertRaises(FileExistsError):
            recorder.write_receipts(other, launch, component)
        self.assertFalse((other / 'console-launch-1.19.json').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
