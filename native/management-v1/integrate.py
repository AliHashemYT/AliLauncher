"""Strict-link java.management natives into a private copy of GPU1.25 runtime.

The delivered1.25 package/image remains immutable. This link is a development
candidate: the entry point still runs the old probe and is not packaged.
"""
from datetime import datetime, timezone
import importlib.util, json, os, re, shutil, struct, subprocess
from pathlib import Path
from build import binding, ROOT, HERE, LLVM

REPORT = ROOT / 'artifacts/java-management-runtime-v1.json'
ANCHOR = 'static const Ps4jvmBuiltinSymbol table[] = {\n'

def main():
    assert not REPORT.exists(), 'Refusing to replace completed candidate'
    out = Path('D:/PS4-Java-Builds/java-management-runtime-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True); inputs, commands = {}, []
    def bind(path, expected=None):
        key = str(Path(path).resolve())
        if key not in inputs: inputs[key] = binding(path)
        row = inputs[key]
        if expected:
            assert row['sha256'] == expected['sha256'] and (not 'bytes' in expected or row['bytes'] == expected['bytes']), str(path)
        return row
    def read(path, expected=None):
        bind(path, expected); return json.loads(Path(path).read_text())
    def run(command, name):
        command = list(map(str, command)); bind(command[0]); execution = command
        if '-pie' in command:
            rsp = out / (name + '.rsp')
            rsp.write_text('\n'.join(subprocess.list2cmdline([x.replace('\\', '/')]) for x in command[1:]) + '\n')
            bind(rsp); execution = [command[0], '@' + str(rsp)]
        env = dict(os.environ); env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
        result = subprocess.run(execution, capture_output=True, text=True, errors='replace', timeout=180, env=env)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr)
        commands.append(dict(name=name, command=command, executionCommand=execution, exitCode=result.returncode, log=bind(log)))
        assert result.returncode == 0, str(log)
        if '-H' in command:
            for line in result.stderr.splitlines():
                match = re.fullmatch(r'\.+ (.+)', line)
                if match: bind(match[1])
        return result.stdout
    bind(__file__); bind(HERE / 'build.py')
    success = read(ROOT / 'artifacts/gpu-window-console-1.25-success.json')
    receipt = read(success['consoleReceipt']['path'], success['consoleReceipt'])
    assert receipt['status'] == 'passed_java_gpu_window_correctness' and receipt['gpuInputLifecycleVerified'] and receipt['cleanExitUserConfirmed']
    assert receipt['runId'] == '2104232' and receipt['packageSha256'] == 'be5e166c7d9cc579c6a249ebd55358b82db3f6bbccce0eaa77a56b409f1c9ff2'
    for row in receipt['files']: bind(row['path'], row)
    session = read(success['nativeBuild']['path'], success['nativeBuild'])
    actual = read(session['actualAudioRuntimeBuild']['path'], session['actualAudioRuntimeBuild'])
    assert session['preservedJvmArchive'] == actual['hotspotArchive'] and session['staticBindings'] == actual['staticBindings'] == 4273
    management = read(ROOT / 'artifacts/java-management-build-v1.json')
    assert management['status'] == 'built_source_management_image_and_orbis_natives' and not management['hostClassesCopied']
    for row in management['inputs']: bind(row['path'], row)
    for key in ('archive', 'runtimeImage', 'managementJmod'): bind(management[key]['path'], management[key])
    template = read(ROOT / 'artifacts/openjdk-zero-glfw-candidate.json')
    for key in ('registrySource', 'registryObject', 'tableSource', 'tableObject', 'hotspotArchive'): bind(actual[key]['path'], actual[key])
    text = Path(actual['registrySource']['path']).read_text()
    gate = ' && strcmp(name, "JNI_OnLoad_lwjgl_stb")'
    assert text.count(gate) == 1 and 'JNI_OnLoad_management' not in text
    registry, registry_obj = out / 'zero-builtin-registry.cpp', out / 'zero-builtin-registry.o'
    registry.write_text(text.replace(gate, gate + ' && strcmp(name, "JNI_OnLoad_management")')); bind(registry)
    text = Path(actual['tableSource']['path']).read_text()
    assert text.count(ANCHOR) == 1
    prefix, rest = text.split(ANCHOR); rows, suffix = rest.split('};\n', 1)
    pairs = re.findall(r'^  \{"([^"\n]+)", ([^\n]+)\},$', rows, re.M)
    names = dict(pairs); old_names = dict(names)
    assert len(pairs) == len(rows.splitlines()) == len(names) == 4273 and list(names) == sorted(names)
    additions = management['nativeBindings']; assert len(additions) == len(set(additions)) and not set(additions) & set(names)
    for index, name in enumerate(additions):
        assert name.startswith('Java_sun_management_') or name == 'JNI_OnLoad_management'
        alias = 'management_builtin_' + str(index)
        prefix += 'extern "C" void ' + alias + '(void) __asm__("' + name + '");\n'
        names[name] = 'reinterpret_cast<Ps4jvmBuiltinFunction>(&' + alias + ')'
    assert len(names) <= 8192 and all(names[k] == v for k, v in old_names.items())
    table, table_obj = out / 'zero-builtin-table.cpp', out / 'zero-builtin-table.o'
    table.write_text(prefix + ANCHOR + ''.join('  {"' + name + '", ' + names[name] + '},\n' for name in sorted(names)) + '};\n' + suffix); bind(table)
    for label, source, obj in (('registry', registry, registry_obj), ('table', table, table_obj)):
        command = list(next(c['command'] for c in template['commands'] if Path(c['log']).stem == 'compile-' + label))
        command[command.index('-c') + 1] = str(source); command[command.index('-o') + 1] = str(obj)
        command.insert(1, '-H'); run(command, 'compile-' + label); bind(obj)
    helper = ROOT / 'native/libnio/build-runtime-candidate.py'; bind(helper)
    spec = importlib.util.spec_from_file_location('management_archive_parser', helper)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    # Independent shared-library sources both own a global named `jvm`.
    # Static integration must keep their storage separate. Rename only the
    # management translation unit's private state; no duplicate suppression.
    management_obj = out / 'management.o'
    command = list(next(c['command'] for c in management['commands'] if c['name'] == 'compile-native-management'))
    command.insert(1, '-Djvm=ps4java_management_vm_state')
    command[command.index('-o') + 1] = str(management_obj)
    run(command, 'compile-private-management-state'); bind(management_obj)
    management_archive = out / 'libmanagement-orbis-private.a'
    shutil.copyfile(management['archive']['path'], management_archive)
    management_before = module.ar_members(management_archive)
    run([LLVM / 'llvm-ar.exe', 'r', management_archive, management_obj], 'replace-private-management-state')
    management_after = module.ar_members(management_archive)
    assert set(management_before) == set(management_after) and len(management_before) == 9
    assert [name for name in management_before if management_before[name] != management_after[name]] == ['management.o']
    private_symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', '--format=posix', management_archive], 'private-management-symbols')
    private_names = {line.split()[0] for line in private_symbols.splitlines() if len(line.split()) >= 2}
    assert 'jvm' not in private_names and 'ps4java_management_vm_state' in private_names
    bind(management_archive)
    archive = out / 'libhotspot-zero-glfw-openal-stb-management.a'
    shutil.copyfile(actual['hotspotArchive']['path'], archive)
    before = module.ar_members(archive)
    run([LLVM / 'llvm-ar.exe', 'r', archive, registry_obj], 'replace-private-registry')
    after = module.ar_members(archive)
    assert set(before) == set(after) and len(before) == 504
    assert [name for name in before if before[name] != after[name]] == ['zero-builtin-registry.o']
    manifest = out / 'preserved-vm-members.json'
    manifest.write_text(json.dumps({name: sha for name, sha in before.items() if name != 'zero-builtin-registry.o'}, indent=2) + '\n'); bind(manifest)
    elf = out / 'java-management-layout.elf'
    command = list(next(c['command'] for c in session['commands'] if '-pie' in c['command']))
    assert '--no-undefined' in command and '--allow-multiple-definition' not in command
    replacements = {actual['hotspotArchive']['path']: str(archive), actual['tableObject']['path']: str(table_obj), session['executable']['path']: str(elf)}
    for old, new in replacements.items():
        assert command.count(old) == 1, old
        command[command.index(old)] = new
    assert command.count('--end-group') == 1
    command.insert(command.index('--end-group'), str(management_archive))
    for arg in command:
        if Path(arg).is_file(): bind(arg)
    run(command, 'strict-management-gpu-link')
    symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', '--format=posix', elf], 'linked-symbols')
    defined = {line.split()[0] for line in symbols.splitlines() if len(line.split()) >= 2}
    assert set(names) <= defined and 'JVM_GetManagement' in defined and set(session['nativeEntrypointRetention']['symbols']) <= defined
    raw = elf.read_bytes(); header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    tls = [struct.unpack_from('<IIQQQQQQ', raw, header[5] + i * header[9]) for i in range(header[10]) if struct.unpack_from('<I', raw, header[5] + i * header[9])[0] == 7]
    assert len(tls) == 1 and tls[0][5] == tls[0][6] == 4608 and tls[0][7] == 32
    dynamic = run([LLVM / 'llvm-readelf.exe', '-d', elf], 'linked-imports')
    needed = re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]', dynamic)
    expected = {'libkernel.so', *['libSce' + name + '.so' for name in ('GnmDriver', 'VideoOut', 'SystemService', 'Sysmodule', 'Pad', 'UserService', 'AudioOut', 'Keyboard', 'Mouse')]}
    assert len(needed) == len(expected) and set(needed) == expected
    report = dict(schema=1, status='strict_linked_management_gpu_runtime_candidate', outputDirectory=str(out),
        baselineConsoleReceipt=success['consoleReceipt'], baselineRunId=receipt['runId'], baselineNativeBuild=success['nativeBuild'],
        baselineRuntime=session['actualAudioRuntimeBuild'], moduleBuild=binding(ROOT / 'artifacts/java-management-build-v1.json'),
        registrySource=bind(registry), registryObject=bind(registry_obj), tableSource=bind(table), tableObject=bind(table_obj),
        hotspotArchive=bind(archive), managementArchive=bind(management_archive), originalManagementArchive=management['archive'],
        managementPrivateStateSymbol='ps4java_management_vm_state', preservedManagementMembers=8,
        managementSourceBodyUnchanged=True, runtimeImage=management['runtimeImage'],
        strictLink=bind(elf), addedBindings=additions, staticBindings=len(names), baselineBindingsPreserved=True,
        preservedVmMembers=503, preservedVmMemberHashes=bind(manifest), nativeEntrypointRetention=session['nativeEntrypointRetention'],
        tls=dict(bytes=4608, alignment=32), neededModules=needed, inputs=list(inputs.values()), commands=commands,
        consoleTested=False, packaged=False, nativePlay=False,
        scope='Private actual GPU1.25 VM archive with only the registry member replaced; all prior4273 bindings preserved, pinned OpenJDK management natives linked to real JVM_GetManagement. Three-module Java image built separately. Existing entry point remains unchanged; this is not a console execution or delivered package.')
    REPORT.write_text(json.dumps(report, indent=2) + '\n'); (out / 'report.json').write_bytes(REPORT.read_bytes())
    print(json.dumps(dict(status=report['status'], staticBindings=len(names), addedBindings=len(additions), report=str(REPORT))))

if __name__ == '__main__': main()
