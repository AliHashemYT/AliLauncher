"""Append genuine STB JNI to the verified frame runtime in a private archive."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

b = module('stb_runtime_tools', ROOT / 'native/libnio/build.py')
a = module('stb_archive_tools', ROOT / 'native/libnio/build-runtime-candidate.py')

def main():
    out = Path('D:/PS4-Java-Builds/zero-stb-candidate') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []
    def bind(path, sha=None):
        key = str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256'] != sha:
                raise ValueError('Conflicting input binding: ' + key)
            return inputs[key]
        row = b.binding(path, sha)
        inputs[key] = row
        return row
    def read(path):
        bind(path)
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command, name):
        command = list(map(str, command))
        bind(command[0])
        p = subprocess.run(command, capture_output=True, text=True, timeout=180)
        log = out / (name + '.log')
        log.write_text(p.stdout + p.stderr)
        commands.append({'command': command, 'exitCode': p.returncode, 'log': str(log)})
        if p.returncode:
            raise ValueError('STB runtime build failed: ' + str(log))
        return p.stdout

    bind(__file__)
    prior_path = ROOT / 'artifacts/openjdk-zero-java-frame-candidate.json'
    registry_path = ROOT / 'artifacts/openjdk-zero-glfw-candidate.json'
    native_path = ROOT / 'artifacts/stb-native-build.json'
    prior, registry_base, native = read(prior_path), read(registry_path), read(native_path)
    if prior['staticBindings'] != 4060 or native['status'] != 'compiled_and_strict_linked_stb_bindings':
        raise ValueError('Unexpected preserved runtime or native STB build')
    for report in (prior, registry_base, native):
        for row in report['inputs']:
            bind(row['path'], row['sha256'])
    bind(registry_base['registrySource']['path'], registry_base['registrySource']['sha256'])
    text = Path(registry_base['registrySource']['path']).read_text()
    limit, allow = 'count > 4096', ' && strcmp(name, "JNI_OnLoad_lwjgl_glfw")'
    if text.count(limit) != 1 or text.count(allow) != 1:
        raise ValueError('Unexpected registry limit or allowlist')
    registry = out / 'zero-builtin-registry.cpp'
    registry.write_text(text.replace(limit, 'count > 8192').replace(allow, allow + ' && strcmp(name, "JNI_OnLoad_lwjgl_stb")'))
    registry_obj = out / 'zero-builtin-registry.o'
    command = list(next(row['command'] for row in registry_base['commands'] if Path(row['log']).stem == 'compile-registry'))
    command[command.index('-c') + 1], command[command.index('-o') + 1] = str(registry), str(registry_obj)
    run(command, 'compile-registry')

    prefix, rest = Path(prior['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n', 1)
    rows, suffix = rest.split('};\n', 1)
    names = dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},', rows))
    baseline = dict(names)
    additions = sorted(native['newBindings'])
    if len(names) != 4060 or len(additions) != 216 or len(set(additions)) != 216 or set(additions) & set(names):
        raise ValueError('Unexpected STB or baseline JNI surface')
    if set(additions) != set(native['exports']) | {'JNI_OnLoad_lwjgl_stb'}:
        raise ValueError('Native STB table differs from compiled JNI exports')
    for i, name in enumerate(additions):
        if name.startswith('Java_'):
            alias = 'stb_builtin_symbol_' + str(i)
            prefix += 'extern "C" void ' + alias + '(void) __asm__("' + name + '");\n'
        elif name == 'JNI_OnLoad_lwjgl_stb':
            alias = name
            prefix += 'extern "C" JNIEXPORT jint JNICALL ' + name + '(JavaVM*,void*);\n'
        else:
            raise ValueError('Unsupported STB native name: ' + name)
        names[name] = 'reinterpret_cast<Ps4jvmBuiltinFunction>(&' + alias + ')'
    if any(names[name] != value for name, value in baseline.items()):
        raise ValueError('Historical JNI table entry changed')
    table, table_obj = out / 'zero-builtin-table.cpp', out / 'zero-builtin-table.o'
    table.write_text(prefix + 'static const Ps4jvmBuiltinSymbol table[] = {\n' + ''.join('  {"' + name + '", ' + names[name] + '},\n' for name in sorted(names)) + '};\n' + suffix)
    command = list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem == 'compile-table'))
    command[command.index('-c') + 1], command[command.index('-o') + 1] = str(table), str(table_obj)
    run(command, 'compile-table')

    archive = out / 'libhotspot-zero-stb.a'
    shutil.copyfile(prior['hotspotArchive']['path'], archive)
    before = a.ar_members(archive)
    run([b.LLVM / 'llvm-ar.exe', 'r', archive, registry_obj], 'replace-private-registry')
    after = a.ar_members(archive)
    if len(before) != 504 or set(before) != set(after) or any(before[k] != after[k] for k in before if k != 'zero-builtin-registry.o'):
        raise ValueError('Unrelated HotSpot archive member changed')
    if before['zero-builtin-registry.o'] == after['zero-builtin-registry.o']:
        raise ValueError('Required registry replacement did not occur')
    package = read(ROOT / 'artifacts/diagnostic-1.39-candidate.json')
    record = Path(package['directory']) / 'build-commands.jsonl'
    bind(record)
    old = next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
    command = [old['program'], *old['arguments']]
    linked = out / 'stb-jvm-full-link.elf'
    command[command.index('-o') + 1] = str(linked)
    for old_path, new_path in ((prior['hotspotArchive']['path'], archive), (prior['tableObject']['path'], table_obj)):
        if command.count(old_path) != 1:
            raise ValueError('Expected verified frame link input missing: ' + old_path)
        command[command.index(old_path)] = str(new_path)
    command.insert(command.index('--end-group'), native['archive']['path'])
    for value in command:
        if Path(value).is_file():
            bind(value)
    run(command, 'strict-package-layout-link')
    symbols = run([b.LLVM / 'llvm-nm.exe', '--extern-only', '--defined-only', linked], 'linked-symbols')
    defined = {line.split()[-1] for line in symbols.splitlines() if len(line.split()) >= 3}
    if not set(names) <= defined:
        raise ValueError('Actual combined link omitted JNI bindings: ' + repr(sorted(set(names) - defined)))
    for path in (registry, registry_obj, table, table_obj, archive, linked):
        bind(path)
    for row in inputs.values():
        b.binding(row['path'], row['sha256'])
    report = {
        'schema': 1, 'status': 'compiled_and_strict_linked_stb_runtime', 'outputDirectory': str(out),
        'inputs': list(inputs.values()), 'commands': commands, 'baselineRuntime': b.binding(prior_path),
        'nativeBuild': b.binding(native_path), 'registrySource': b.binding(registry), 'registryObject': b.binding(registry_obj),
        'tableSource': b.binding(table), 'tableObject': b.binding(table_obj), 'hotspotArchive': b.binding(archive),
        'strictLink': b.binding(linked), 'nativeStbArchive': native['archive'], 'staticBindings': len(names),
        'baselineBindingsPreserved': len(baseline), 'addedBindings': additions, 'registryCapacity': 8192,
        'preservedVmMembers': 503, 'preservedVmMemberHashes': {k: v for k, v in before.items() if k != 'zero-builtin-registry.o'},
        'runtimeImage': prior['runtimeImage'], 'providerObject': prior['providerObject'], 'inputObject': prior['inputObject'],
        'nativeGlfwArchive': prior['nativeGlfwArchive'], 'objects': prior['objects'], 'fixtureJar': prior['fixtureJar'],
        'consoleTested': False, 'javaStbVerified': False, 'nativePlay': False,
        'scope': 'Actual STB JNI linked with the verified frame runtime; all 4060 baseline bindings and 503 non-registry VM members preserved. Registry capacity expanded and STB OnLoad explicitly allowed. Java and console execution are separate checks.'
    }
    data = json.dumps(report, indent=2) + '\n'
    (out / 'build-report.json').write_text(data)
    target = ROOT / 'artifacts/openjdk-zero-stb-candidate.json'
    target.write_text(data)
    print(json.dumps({'status': report['status'], 'bindings': len(names), 'report': str(target)}))

if __name__ == '__main__':
    main()
