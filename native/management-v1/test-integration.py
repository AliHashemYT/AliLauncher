"""Validate real management registry execution, image rejection and ELF pointers."""
from datetime import datetime, timezone
import importlib.util, json, os, re, shutil, subprocess
from pathlib import Path
from build import ROOT, HERE, JDK, LLVM, SOURCE, binding

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result

def main():
    target = ROOT / 'artifacts/java-management-integration-reference-v1.json'; assert not target.exists()
    out = Path('D:/PS4-Java-Builds/java-management-integration-reference-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); inputs, commands = {}, []
    def bind(path, expected=None):
        row = binding(path)
        if expected: assert row['sha256'] == expected['sha256'], str(path)
        inputs[row['path']] = row; return row
    def run(command, name, rejected=False):
        command = list(map(str, command)); bind(command[0]); env = dict(os.environ)
        env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
        for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'): env.pop(key, None)
        result = subprocess.run(command, capture_output=True, text=True, errors='replace', env=env, timeout=120)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr)
        commands.append(dict(name=name, command=command, exitCode=result.returncode, log=bind(log)))
        assert (result.returncode != 0) if rejected else (result.returncode == 0), str(log)
        return result.stdout
    bind(__file__)
    runtime_path = ROOT / 'artifacts/java-management-runtime-v1.json'; bind(runtime_path); runtime = json.loads(runtime_path.read_text())
    build_path = ROOT / 'artifacts/java-management-build-v1.json'; bind(build_path); build = json.loads(build_path.read_text())
    for row in runtime['inputs']: bind(row['path'], row)
    for field in ('strictLink', 'registrySource', 'tableSource', 'tableObject', 'hotspotArchive'): bind(runtime[field]['path'], runtime[field])
    original = ROOT / 'native/lwjgl/openal/embedded/registry_reference.cpp'; bind(original)
    reference = out / 'registry_reference.cpp'
    reference.write_text(original.read_text().replace('"JNI_OnLoad_openal"', '"JNI_OnLoad_management_wrong"').replace('lwjgl_openal', 'management').replace('openal', 'management').replace('OPENAL', 'MANAGEMENT')); bind(reference)
    includes = [ROOT / 'native/openjdk', JDK / 'include', JDK / 'include/win32', SOURCE / 'src/java.base/share/native/libjava', SOURCE / 'src/java.base/windows/native/libjava', SOURCE / 'src/hotspot/share/include', SOURCE / 'src/hotspot/os/windows/include']
    exe = out / 'registry-reference.exe'
    run([LLVM / 'clang++.exe', '-std=c++17', '-O2', '-static', *[arg for path in includes for arg in ('-I', path)],
        runtime['registrySource']['path'], reference, '-lwinpthread', '-o', exe], 'compile-production-registry')
    cases = []
    for count in (3, 4096, 4340, 8192):
        text = run([exe, count], 'registry-' + str(count))
        match = re.fullmatch(r'MANAGEMENT_REGISTRY_REFERENCE_PASS entries=(\d+) checks=(\d+) concurrentLookups=(\d+)\n?', text)
        assert match and int(match[1]) == count
        cases.append(dict(entries=count, checks=int(match[2]), concurrentLookups=int(match[3])))
    bind(exe)
    # The structural verifier must reject class-set or byte mismatches.
    directory = Path(build['outputDirectory']); classes = directory / 'classes/java.management'
    changed = out / 'changed-classes'; shutil.copytree(classes, changed)
    victim = changed / 'sun/management/RuntimeImpl.class'; original_bytes = victim.read_bytes()
    command = [JDK / 'bin/java.exe', '--add-exports', 'java.base/jdk.internal.jimage=ALL-UNNAMED', '-cp', directory / 'tools',
        'ManagementImageVerifier', build['runtimeImage']['path'], build['baselineImage']['path'], changed]
    victim.write_bytes(original_bytes[:-1] + bytes([original_bytes[-1] ^ 1]))
    run(command, 'reject-changed-source-class', rejected=True)
    victim.write_bytes(original_bytes); victim.unlink()
    run(command, 'reject-missing-source-class', rejected=True)
    victim.write_bytes(original_bytes); (changed / 'Unexpected.class').write_bytes(original_bytes)
    run(command, 'reject-extra-source-class', rejected=True)
    # Reuse the existing complete ELF parser and its version-bound bounded-name
    # optimization. Inspect every actual table pointer in the new linked ELF.
    package_path = ROOT / 'native/gpu/window-delivery-v125/package.py'; parser_path = ROOT / 'scripts/verify-ps4-artifacts.py'
    bind(package_path); bind(parser_path); bind(ROOT / 'native/gpu/elf-fast-v125/elf_fast.py')
    package = module('management_elf_package', package_path); parser = module('management_elf_validator', parser_path)
    instance = object.__new__(package.PackageBuild); instance.elf = Path(runtime['strictLink']['path']); instance.validator = dict(vars(parser))
    tables = instance.source_elf_tables(); symbols = tables['symbols']
    names = re.findall(r'^  \{"([^"\n]+)", [^\n]+\},$', Path(runtime['tableSource']['path']).read_text(), re.M)
    assert len(names) == len(set(names)) == 4340 and names == sorted(names)
    table = symbols['_ZL5table']; assert table['size'] == len(names) * 16
    start, end = table['value'], table['value'] + table['size']
    relocs = {offset: (info, addend) for offset, info, addend in tables['relocations'] if start <= offset < end}
    assert len(relocs) == len(names) * 2 and all(info == 8 for info, _ in relocs.values())
    def virtual(address, size):
        programs = [p for p in tables['programs'] if p['type'] == 1 and p['vaddr'] <= address and address + size <= p['vaddr'] + p['filesz']]
        assert len(programs) == 1
        offset = programs[0]['offset'] + address - programs[0]['vaddr']; return tables['data'][offset:offset + size]
    for i, name in enumerate(names):
        string = virtual(relocs[start + i * 16][1], 512).split(b'\0', 1)[0].decode('ascii')
        assert string == name and relocs[start + i * 16 + 8][1] == symbols[name]['value'] and symbols[name]['info'] >> 4 == 1 and symbols[name]['section'] != 0
    assert symbols['jvm']['value'] != symbols['ps4java_management_vm_state']['value'], 'Management and LWJGL VM storage aliases'
    report = dict(schema=1, status='passed_management_registry_image_and_compiled_table_checks', outputDirectory=str(out),
        runtimeCandidate=binding(runtime_path), moduleBuild=binding(build_path), registryCases=cases,
        registryChecks=sum(c['checks'] for c in cases), malformedImageCasesRejected=3, actualJniPointersVerified=4340,
        actualRelativeRelocationsVerified=8680, separateVmStateStorageVerified=True,
        inputs=list(inputs.values()), commands=commands, consoleTested=False, nativePlay=False,
        scope='Real new production registry executed on PC with capacity/name/publication/concurrent lookup checks; addresses injected, not called. Three actual image-verifier rejection cases. All4340 final ELF JNI names/functions resolved through8680 real relative relocations, separate VM globals. No target execution.')
    target.write_text(json.dumps(report, indent=2) + '\n'); (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], registryChecks=report['registryChecks'], compiledJniPointers=4340, rejectedImages=3, report=str(target))))

if __name__ == '__main__': main()
