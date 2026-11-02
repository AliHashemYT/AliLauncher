"""Bind the corrected boot-loader module image to the consistent enabled VM.

Only the exact image-size gate is recompiled. The other508 enabled VM objects
are verified against v6; no feature-disabled object is introduced.
"""
from datetime import datetime, timezone
import hashlib, json, os, re, shlex, struct, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


def main():
    target = ROOT / 'artifacts/hotspot-logging-vm-v1.json'
    assert not target.exists(), 'Refusing to replace completed build'
    out = Path('D:/PS4-Java-Builds/hotspot-logging-vm-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []

    def bind(path, expected=None):
        key = str(Path(path).resolve())
        if key not in inputs:
            inputs[key] = binding(path)
        value = inputs[key]
        if expected:
            assert value == expected, 'Changed input: ' + str(path)
        return value

    def read(name):
        path = ROOT / 'artifacts' / name
        bind(path)
        return json.loads(path.read_text())

    bind(__file__)
    prior = read('hotspot-nio-init-v1.json')
    image = read('java-logging-image-v1.json')
    assert prior['status'] == 'strict_linked_consistent_management_vm_candidate'
    assert prior['selected'] == prior['compiled'] == 509
    assert prior['allVmMembersUseConsistentFeatures'] and not prior['oldFeatureDisabledVmObjectsRetained']
    assert image['runtimeImage']['sha256'] != prior['runtimeImage']['sha256']
    # Revalidate the accepted NIO/management VM closure once, including its sources.
    for row in prior['inputs']:
        bind(row['path'], row)
    for row in image['inputs']:
        bind(row['path'], row)
    bind(image['runtimeImage']['path'], image['runtimeImage'])
    units = [dict(unit) for unit in prior['units']]
    assert len(units) == 508
    for unit in units:
        assert '-DINCLUDE_MANAGEMENT=1' in unit['command'] and '-DINCLUDE_SERVICES=1' in unit['command']
        assert '-DINCLUDE_MANAGEMENT=0' not in unit['command'] and '-DINCLUDE_SERVICES=0' not in unit['command']
        bind(unit['object']['path'], unit['object'])
    forwarders = prior['extraCpuForwarders']
    bind(forwarders['object']['path'], forwarders['object'])
    primitive = next(unit for unit in units if unit['member'] == 'zero-hotspot-primitives.o')
    original = Path(primitive['source']['path'])
    bind(original, primitive['source'])
    text = original.read_text()
    old_line = 'const uint64_t pinned_image_bytes = ' + str(prior['imageGateBytes']) + 'ULL;'
    new_line = 'const uint64_t pinned_image_bytes = ' + str(image['runtimeImage']['bytes']) + 'ULL;'
    assert text.count(old_line) == 1
    source = out / 'zero-hotspot-primitives-logging-image.cpp'
    source.write_text(text.replace(old_line, new_line), encoding='utf-8')
    assert source.read_text().replace(new_line, old_line) == text
    bind(source)
    env = dict(os.environ)
    env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')

    def run(command, name):
        command = list(map(str, command))
        bind(command[0])
        execution, response = command, None
        if '-pie' in command or len(subprocess.list2cmdline(command)) > 24000:
            response = out / (name + '.rsp')
            args = [value.replace('\\', '/') for value in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([value]) for value in args) + '\n')
            assert shlex.split(response.read_text()) == args
            bind(response)
            execution = [command[0], '@' + str(response)]
        result = subprocess.run(execution, env=env, capture_output=True, text=True, errors='replace', timeout=180)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        dependencies = []
        for line in result.stderr.splitlines():
            match = re.fullmatch(r'\.+ (.+)', line)
            if match:
                dependencies.append(bind(match[1]))
        commands.append(dict(command=command, executionCommand=execution,
                             responseFile=bind(response) if response else None,
                             exitCode=result.returncode, log=bind(log)))
        assert result.returncode == 0, str(log)
        return result, dependencies

    obj = out / primitive['member']
    command = list(primitive['command'])
    command[command.index('-c') + 1] = str(source)
    command[command.index('-o') + 1] = str(obj)
    _, dependencies = run(command, 'compile-corrected-image-gate')
    primitive.update(source=bind(source), object=bind(obj), command=command,
                     exitCode=0, log=commands[-1]['log'], dependencies=dependencies,
                     reusedEnabledCompilation=False, ancestorBuild=bind(ROOT / 'artifacts/hotspot-nio-init-v1.json'))
    archive = out / 'libhotspot-zero-logging.a'
    run([LLVM / 'llvm-ar.exe', 'rcs', archive,
         *[unit['object']['path'] for unit in units], forwarders['object']['path']], 'archive-corrected-image-vm')
    session = read('gpu-java-window-build-1.29.json')
    command = list(next(row['command'] for row in session['commands'] if '-pie' in row['command']))
    assert command.count(session['activeJvmArchive']['path']) == 1
    command[command.index(session['activeJvmArchive']['path'])] = str(archive)
    elf = out / 'logging-image-candidate.elf'
    command[command.index('-o') + 1] = str(elf)
    assert '--no-undefined' in command and '--allow-multiple-definition' not in command
    for arg in command:
        if Path(arg).is_file():
            bind(arg)
    run(command, 'strict-corrected-image-vm-link')
    result, _ = run([LLVM / 'llvm-objdump.exe', '--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi', elf], 'real-jmm-interface')
    real_jmm = '20030000' in result.stdout.lower() and 'lea' in result.stdout
    assert real_jmm
    members = subprocess.check_output([str(LLVM / 'llvm-ar.exe'), 't', str(archive)], text=True).splitlines()
    assert len(members) == len(set(members)) == 509
    assert set(members) == {unit['member'] for unit in units} | {Path(forwarders['object']['path']).name}
    data = elf.read_bytes()
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', data)
    tls = [struct.unpack_from('<IIQQQQQQ', data, header[5] + i * header[9]) for i in range(header[10])
           if struct.unpack_from('<I', data, header[5] + i * header[9])[0] == 7]
    assert len(tls) == 1 and tls[0][5] == tls[0][6] == 4608 and tls[0][7] == 32
    report = dict(**{key:prior[key] for key in ('registrySource','registryObject','tableSource','tableObject','nativeInitializationBuild','nativeInitializationReference','nativeInitializationArchive','staticBindings','preservedBindings','addedBindings','registryCapacity')},schema=1, status='strict_linked_consistent_management_vm_candidate', outputDirectory=str(out),
                  ancestorBuild=bind(ROOT / 'artifacts/hotspot-nio-init-v1.json'), featureProfile=prior['featureProfile'],
                  units=units, extraCpuForwarders=forwarders, selected=509, compiled=509, reusedEnabledObjects=508,
                  allVmMembersUseConsistentFeatures=True, oldFeatureDisabledVmObjectsRetained=False,
                  hotspotArchive=bind(archive), strictLink=bind(elf), realJmmCodeInFinalElf=real_jmm,
                  tls=dict(fileBytes=4608, memoryBytes=4608, alignment=32),
                  runtimeImage=image['runtimeImage'], imageGateBytes=image['runtimeImage']['bytes'],
                  imageBuild=bind(ROOT / 'artifacts/java-logging-image-v1.json'),
                  onlyVmSourceChange='Exact pinned image byte-size constant; remaining508 enabled members unchanged',
                  attachMechanismAvailable=False, requiredVmOption=prior['requiredVmOption'],
                  threadCpuTimeSupported=False, unsupportedCpuTimeReturn=-1,
                  commands=commands, inputs=list(inputs.values()), packaged=False, consoleTested=False, nativePlay=False,
                  scope='Corrected four-module boot-loader image bound to the existing consistent management/services VM. Only image-size gate changed; no new signal handlers, fake metrics, or console success claim.')
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], report=str(target), imageBytes=report['imageGateBytes'], vmMembers=509)))


if __name__ == '__main__':
    main()
