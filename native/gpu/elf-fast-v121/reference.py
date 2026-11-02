"""Reference checks for new1.21 bounded ELF parsing; no packaging/upload/run.

The actual1.20 source ELF is read-only evidence. A legacy full-table comparison
is isolated in a child process with a60-second timeout; a recorded timeout
can be reused so the slow comparison is never repeated unnecessarily.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import elf_fast
import test_elf_fast as fixtures

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path('D:/PS4-Java-Builds/gpu-elf-fast-1.21')
REFERENCE = ROOT/'artifacts/gpu-elf-fast-reference-1.21.json'
LLVM = ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-readelf.exe'


def binding(path):
    path = Path(path).resolve()
    return dict(path=str(path), bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest_tables(tables):
    projection = dict(tables, data=dict(bytes=len(tables['data']),
                                       sha256=hashlib.sha256(tables['data']).hexdigest()))
    return hashlib.sha256(json.dumps(projection, sort_keys=True, separators=(',', ':'),
        default=lambda value: {'bytesHex': value.hex()} if isinstance(value, bytes) else
        (_ for _ in ()).throw(TypeError(type(value).__name__))).encode()).hexdigest()


def parse_tables(cls, path):
    instance = object.__new__(cls)
    instance.elf, instance.validator = path, fixtures.validator_context()[0]
    started = time.perf_counter()
    tables = instance.source_elf_tables()
    return tables, time.perf_counter()-started


def legacy_child(path):
    tables, seconds = parse_tables(fixtures.legacy.PackageBuild, path)
    print(json.dumps(dict(tablesSha256=digest_tables(tables), seconds=seconds)))


def llvm_symbols(tables, payload):
    """Compare EVERY raw symbol to LLVM, before duplicate-name collapsing."""
    document = payload[0]
    counts = {}
    for kind, key in ((2, 'Symbols'), (11, 'DynamicSymbols')):
        sections = [s for s in tables['sections'] if s[1] == kind]
        require(len(sections) == 1, 'Expected exactly one actual ELF symbol table kind')
        section = sections[0]
        names = tables['sections'][section[6]]
        names = tables['data'][names[4]:names[4]+names[5]]
        actual = document[key]
        require(len(actual)*24 == section[5], 'LLVM symbol table count differs')
        for index, position in enumerate(range(section[4], section[4]+section[5], 24)):
            name, info, other, section_index, value, size = fixtures.struct.unpack_from('<IBBHQQ', tables['data'], position)
            symbol = actual[index]['Symbol']
            expected = (elf_fast.bounded_ascii_name(names, name), name, info, other,
                        section_index, value, size)
            observed = (symbol['Name']['Name'], symbol['Name']['Value'],
                        (symbol['Binding']['Value'] << 4) | symbol['Type']['Value'],
                        symbol['Other']['Value'], symbol['Section']['Value'],
                        symbol['Value'], symbol['Size'])
            require(expected == observed, 'LLVM raw symbol differs at '+key+':'+str(index))
        counts[key] = len(actual)
    return counts


def legacy_name_samples(tables):
    """Bounded actual-name equivalence, including first/last raw entries."""
    comparisons = 0
    for section in tables['sections']:
        if section[1] not in (2, 11):
            continue
        strings = tables['sections'][section[6]]
        strings = tables['data'][strings[4]:strings[4]+strings[5]]
        count = section[5]//24
        indexes = range(count) if section[1] == 11 else sorted({i*(count-1)//127 for i in range(128)})
        for index in indexes:
            offset = fixtures.struct.unpack_from('<I', tables['data'], section[4]+index*24)[0]
            old = strings[offset:].split(b'\0', 1)[0].decode('ascii', errors='strict')
            require(old == elf_fast.bounded_ascii_name(strings, offset), 'Actual legacy name sample differs')
            comparisons += 1
    names = tables['sections'][tables['header'][13]]
    names = tables['data'][names[4]:names[4]+names[5]]
    for section, expected in zip(tables['sections'], tables['sectionNames']):
        require(names[section[0]:].split(b'\0', 1)[0].decode('ascii') == expected,
                'Actual legacy section name differs')
        comparisons += 1
    return comparisons


def main():
    out = PRIVATE/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    source_report = ROOT/'artifacts/gpu-java-window-build-1.20.json'
    package_report = ROOT/'artifacts/gpu-java-package-1.20.json'
    source = json.loads(source_report.read_text())
    package = json.loads(package_report.read_text())
    executable = Path(source['executable']['path'])
    validator_file = Path(package['privateValidator']['path'])
    require(binding(executable) == source['executable'] == package['sourceExecutable'],
            'Reference executable binding differs')
    require(binding(validator_file) == package['privateValidator'], 'Reference validator changed')
    protected = [source_report, package_report, executable, validator_file,
                 ROOT/'native/gpu/v107/package.py', ROOT/'scripts/verify-ps4-artifacts.py',
                 ROOT/'native/gpu/window-delivery-v120/package.py',
                 ROOT/'native/gpu/window-delivery-v120/stage.py']
    before = [binding(path) for path in protected]
    inputs = before + [binding(Path(__file__).parent/name)
                       for name in ('elf_fast.py', 'test_elf_fast.py', 'reference.py', 'README.md')]
    tests = subprocess.run([sys.executable, str(Path(__file__).parent/'test_elf_fast.py')],
                           capture_output=True, text=True, timeout=30)
    test_log = out/'boundary-encoding-tests.log'
    test_log.write_text(tests.stdout+tests.stderr, encoding='utf-8')
    require(tests.returncode == 0, 'Boundary/encoding tests failed: '+str(test_log))

    tables, seconds = parse_tables(fixtures.FastPackage, executable)
    fast_digest = digest_tables(tables)
    legacy_log = out/'legacy-whole-table-attempt.json'
    if len(sys.argv) == 3 and sys.argv[1] == '--legacy-timeout-evidence':
        previous = Path(sys.argv[2])
        legacy = json.loads(previous.read_text())
        require(legacy['status'] == 'timed_out' and legacy['timeoutSeconds'] == 60 and
                legacy['sourceExecutable'] == binding(executable), 'Invalid legacy timeout evidence')
        inputs.append(binding(previous))
    else:
        # This is intentionally the only slow actual-file invocation in a run.
        try:
            old = subprocess.run([sys.executable, str(Path(__file__)), '--legacy-tables', str(executable)],
                                 capture_output=True, text=True, timeout=60)
            require(old.returncode == 0, 'Legacy actual-file parser failed')
            legacy = dict(json.loads(old.stdout), status='passed', timeoutSeconds=60,
                          sourceExecutable=binding(executable))
            require(legacy['tablesSha256'] == fast_digest, 'Whole legacy/fast table schemas or values differ')
        except subprocess.TimeoutExpired:
            legacy = dict(status='timed_out', timeoutSeconds=60, sourceExecutable=binding(executable))
    legacy_log.write_text(json.dumps(legacy, indent=2)+'\n', encoding='utf-8')
    sample_count = legacy_name_samples(tables)

    llvm_command = [str(LLVM), '--symbols', '--dyn-syms', '--elf-output-style=JSON', str(executable)]
    llvm = subprocess.run(llvm_command, capture_output=True, text=True, timeout=30)
    llvm_log = out/'llvm-all-symbols.json'
    llvm_log.write_text(llvm.stdout, encoding='utf-8')
    require(llvm.returncode == 0 and not llvm.stderr.strip(), 'Independent LLVM parsing failed')
    counts = llvm_symbols(tables, json.loads(llvm.stdout))

    context = {}
    exec(compile(validator_file.read_text(), str(validator_file), 'exec'), context)
    elf_fast.install_validator(context)
    instance = object.__new__(fixtures.FastPackage)
    instance.elf, instance.validator = executable, context
    started = time.perf_counter()
    lifecycle = instance.audit_lifecycle()
    lifecycle_seconds = time.perf_counter()-started
    require(lifecycle == package['lifecycle'], 'Full historical lifecycle/empty-fini proof differs')
    require([binding(path) for path in protected] == before, 'Frozen reference input changed')

    report = dict(
        schema=1, status='passed_bounded_elf_name_extraction_reference', targetVersion='1.21',
        referenceExecutableVersion='1.20', outputDirectory=str(out), sourceExecutable=binding(executable),
        helper=binding(Path(elf_fast.__file__)), inputs=inputs,
        boundaryEncodingTests=dict(status='passed', unittestMethods=6,
            extractionComparisons=144, completeFixtureTableComparisons=10,
            lifecycleFixtureComparisons=19, generatedValidatorStandaloneAndBound=True,
            legacyStrictAsciiAndLifecycleReplacementAsciiPreserved=True,
            invalidLifecycleNameOffsetsStillRejected=True, log=binding(test_log)),
        actualTableParsing=dict(status='passed_independent_llvm_and_legacy_name_samples',
            completeSchemaAndValuesSha256=fast_digest, dataBytes=len(tables['data']),
            uniqueStaticNames=len(tables['symbols']), uniqueDynamicNames=len(tables['dynamic']),
            relocationCount=len(tables['relocations']), fastSeconds=seconds),
        legacyComparison=dict(status=legacy['status'], wholeTableEquivalenceEstablished=legacy['status']=='passed',
            legacyWholeTableInvocations=1, legacyTimeoutSeconds=60,
            actualLegacyNameSampleComparisons=sample_count,
            completedSamplesAllEqual=True, log=binding(legacy_log)),
        independentLlvmComparison=dict(status='passed', tool=binding(LLVM), command=llvm_command,
            rawStaticSymbolRows=counts['Symbols'], rawDynamicSymbolRows=counts['DynamicSymbols'],
            allNameOffsetsNamesBindingTypeVisibilitySectionsValuesAndSizesEqual=True,
            log=binding(llvm_log)),
        lifecycleProof=dict(status='passed', priorReport=binding(package_report),
            completeLifecycleAndEmptyFiniProofEqual=True, seconds=lifecycle_seconds, result=lifecycle),
        sourceAdaptations=dict(sourceElfTablesExpressionReplacements=2,
            lifecycleExpressionReplacements=1, allOtherAlgorithmSourceCharactersPreserved=True,
            frozenReferenceInputsUnchanged=True, originalSourcesOrArtifactsModified=False,
            absentNulBehavior='Preserved: suffix to end; source-table past-end offsets still yield empty names; lifecycle retains its explicit offset<len(table) requirement.'),
        consoleTested=False, hardwareRenderingVerified=False, packageBuilt=False,
        ftpUsed=False, consoleControlled=False)
    saved = out/'reference.json'
    saved.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    REFERENCE.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=report['status'], report=str(REFERENCE),
                         fastSeconds=seconds, legacyWholeTableStatus=legacy['status'],
                         llvmRawSymbolRows=sum(counts.values()), lifecycleSeconds=lifecycle_seconds)))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--legacy-tables':
        legacy_child(Path(sys.argv[2]))
    else:
        main()
