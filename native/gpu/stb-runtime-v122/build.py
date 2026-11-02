"""Append real STB bindings to the actual GPU 1.21/OpenAL Zero runtime.

The old STB/software-frame JVM is deliberately not an input. New files are
private; the strict-link ELF retains the 1.21 entry point and is not a package.
"""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
REPORT = ROOT / 'artifacts/gpu-stb-runtime-build-1.22.json'
PIN = 'ad602750ad87939276d1889b28a757061e90715b'
BASELINE_RECEIPT = Path('D:/PS4-Java-Builds/gpu-window-console-1.21/run-20261016T035925630328Z/console-receipt.json')
TABLE_ANCHOR = 'static const Ps4jvmBuiltinSymbol table[] = {\n'


def require(value, message):
    if not value:
        raise ValueError(message)


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha}


def table_parts(text):
    require(text.count(TABLE_ANCHOR) == 1, 'Ambiguous JNI table')
    prefix, rest = text.split(TABLE_ANCHOR)
    rows, suffix = rest.split('};\n', 1)
    entries = re.findall(r'^  \{"([^"\n]+)", ([^\n]+)\},$', rows, re.M)
    require(len(entries) == len(rows.splitlines()), 'Unparsed JNI table row')
    names = [name for name, _ in entries]
    require(names == sorted(set(names)), 'Unsorted/duplicate JNI table')
    return prefix, dict(entries), suffix


def extend_registry(text):
    limit = 'count > 4096'
    anchor = ' && strcmp(name, "JNI_OnLoad_lwjgl_openal")'
    require(text.count(limit) == text.count(anchor) == 1, 'Unexpected actual audio registry')
    require('JNI_OnLoad_lwjgl_stb' not in text, 'STB already present')
    return text.replace(limit, 'count > 8192').replace(anchor, anchor + ' && strcmp(name, "JNI_OnLoad_lwjgl_stb")')


def jar_entries(path):
    with zipfile.ZipFile(path) as jar:
        files = [info.filename for info in jar.infolist() if not info.is_dir()]
        require(len(files) == len(set(files)), 'Duplicate JAR entries')
        return {name: jar.read(name) for name in files}


def core_delta(old, new):
    require(set(old) == set(new), 'Core JAR entry set changed')
    changed = [name for name in sorted(old) if old[name] != new[name]]
    require(changed == ['org/lwjgl/system/Library.class'], 'Unexpected core JAR changes')
    return [{'name': name, 'oldSha256': hashlib.sha256(old[name]).hexdigest(),
             'newSha256': hashlib.sha256(new[name]).hexdigest(),
             'oldBytes': len(old[name]), 'newBytes': len(new[name]),
             'preserved': old[name] == new[name]} for name in sorted(old)]


def tls_shape(path):
    raw = Path(path).read_bytes()
    require(raw[:6] == b'\x7fELF\x02\x01', 'Wrong link target')
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    tls = [struct.unpack_from('<IIQQQQQQ', raw, header[5] + i * header[9])
           for i in range(header[10])
           if struct.unpack_from('<I', raw, header[5] + i * header[9])[0] == 7]
    require(header[2] == 62 and len(tls) == 1, 'Wrong machine/TLS count')
    return {'fileBytes': tls[0][5], 'memoryBytes': tls[0][6], 'alignment': tls[0][7]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-receipt', type=Path, default=BASELINE_RECEIPT)
    args = parser.parse_args()
    require(not REPORT.exists(), 'Refusing to replace existing 1.22 runtime report')
    out = Path('D:/PS4-Java-Builds/gpu-stb-runtime-1.22') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []

    def bind(path, expected=None):
        key = str(Path(path).resolve())
        if key not in inputs:
            inputs[key] = binding(key)
        row = inputs[key]
        require(expected is None or row['sha256'] == expected['sha256'], 'Changed input: ' + key)
        require(expected is None or 'bytes' not in expected or row['bytes'] == expected['bytes'], 'Changed input size: ' + key)
        return row

    def read(path, expected=None):
        bind(path, expected)
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))

    def inherit(reports):
        pending = {}
        for report in reports:
            for row in report['inputs']:
                path = str(Path(row['path']).resolve())
                if path in inputs:
                    bind(path, row)
                elif path in pending:
                    require(pending[path]['sha256'] == row['sha256'], 'Conflicting inherited SHA: ' + path)
                else:
                    pending[path] = row
        with ThreadPoolExecutor(max_workers=4) as pool:
            for value in pool.map(binding, pending):
                expected = pending[value['path']]
                require(value['sha256'] == expected['sha256'], 'Changed inherited input: ' + value['path'])
                require('bytes' not in expected or value['bytes'] == expected['bytes'], 'Changed inherited size: ' + value['path'])
                inputs[value['path']] = value

    llvm = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    env = dict(os.environ)
    env['PATH'] = str(llvm) + os.pathsep + env.get('PATH', '')

    def run(command, name):
        command = list(map(str, command))
        bind(command[0])
        execution, response = command, None
        if name.startswith('strict'):
            response = out / (name + '.rsp')
            args = [arg.replace('\\', '/') for arg in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([arg]) for arg in args) + '\n')
            require(shlex.split(response.read_text()) == args, 'Link response-file quoting changed')
            execution = [command[0], '@' + str(response)]
        result = subprocess.run(execution, env=env, capture_output=True, text=True, errors='replace', timeout=180)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr)
        commands.append({'command': command, 'executionCommand': execution, 'exitCode': result.returncode,
                         'responseFile': binding(response) if response else None, 'log': binding(log)})
        require(result.returncode == 0, 'Build failed: ' + str(log))
        if name.startswith('compile'):
            for line in result.stderr.splitlines():
                match = re.fullmatch(r'\.+ (.+)', line)
                if match:
                    bind(match[1])
        return result.stdout

    bind(__file__)
    bind(HERE / 'README.md')
    session_path = ROOT / 'artifacts/gpu-java-window-build-1.21.json'
    session = read(session_path)
    require(session['appVersion'] == '1.21' and session['staticBindings'] == 4057, 'Unexpected GPU baseline')
    receipt = read(args.baseline_receipt)
    require(receipt['status'] == 'passed_java_gpu_window_correctness' and receipt['appVersion'] == '1.21' and
            receipt['runId'] == '1864729' and receipt['buildId'] == session['buildId'] and
            receipt['packageSha256'] == 'ae0f6c6d3fc650adf981cf4d4e2b26b7f6c8fb94d17d99a800fe38ef67291ba0',
            'Wrong formal GPU 1.21 success receipt')
    require(all(receipt[key] is True for key in ('javaGlfwWindowHandoffVerified', 'javaOpenALVerified', 'cleanExitUserConfirmed')) and
            receipt['userReportedCrash'] is False and receipt['nativePlay'] is False, 'Unsuccessful/overclaiming baseline receipt')
    delivery = read(receipt['delivery']['path'], receipt['delivery'])
    package = read(delivery['packageReport']['path'], delivery['packageReport'])
    require(delivery['package']['sha256'] == receipt['packageSha256'] and delivery['buildId'] == session['buildId'] and
            package['sessionReport']['sha256'] == binding(session_path)['sha256'] and package['actualAudioRuntimeBuild'] == session['actualAudioRuntimeBuild'],
            'Successful receipt does not bind actual GPU source/runtime')
    for row in receipt['files']:
        bind(row['path'], row)
    actual_row = session['actualAudioRuntimeBuild']
    actual = read(actual_row['path'], actual_row)
    require(actual_row == session['actualGlfwRuntimeBuild'], 'GPU has different active GLFW/audio runtime')
    require(actual['status'] == 'compiled_audio_glfw_registry_extension' and actual['staticBindings'] == 4057 and actual['registryCapacity'] == 4096, 'Wrong actual audio runtime')
    native_path, java_path = ROOT / 'artifacts/stb-native-build.json', ROOT / 'artifacts/stb-java-build.json'
    native, java = read(native_path), read(java_path)
    require(native['status'] == 'compiled_and_strict_linked_stb_bindings' and native['sourceCommit'] == java['sourceCommit'] == PIN, 'Wrong pinned STB')
    require(native['sourceFiles'] == 11 and native['exportCount'] == 215 and native['allocatorNamespaced'] is True and native['jniOnLoadVersion'] == '1.8', 'Wrong STB surface/allocator/JNI ABI')
    require(native['upstreamGeneratedSourcesUnchanged'] is True and java['baselineCoreEntriesPreserved'] is True, 'STB source preservation missing')
    inherit((session, actual, native, java))

    # Templates supply flags only; actual sources/table/archive come from 1.21.
    template_path = ROOT / 'artifacts/openjdk-zero-glfw-candidate.json'
    template_expected = next(row for row in actual['inputs'] if Path(row['path']).resolve() == template_path.resolve())
    template = read(template_path, template_expected)
    require(template['staticBindings'] == 4054, 'Unexpected compiler template')
    for key in ('registrySource', 'tableSource', 'tableObject', 'hotspotArchive'):
        bind(actual[key]['path'], actual[key])
    require(actual['hotspotArchive'] == session['preservedJvmArchive'], 'Linked GPU archive differs from actual registry')

    old_core, new_core, stb_jar = bind(session['coreJar']['path'], session['coreJar']), bind(java['coreJar']['path'], java['coreJar']), bind(java['stbJar']['path'], java['stbJar'])
    require(old_core['sha256'] == java['baselineCoreJar']['sha256'], 'STB core was derived from a different GPU core')
    old_entries, new_entries = jar_entries(old_core['path']), jar_entries(new_core['path'])
    entries = core_delta(old_entries, new_entries)
    entry_manifest = out / 'core-jar-entry-comparison.json'
    entry_manifest.write_text(json.dumps(entries, indent=2) + '\n')
    stb_entries = jar_entries(stb_jar['path'])
    licenses = []
    lwjgl_license = ROOT / '.deps/lwjgl3-3.3.1/LICENSE.md'
    bind(lwjgl_license)
    require(stb_entries['META-INF/LICENSE-LWJGL.txt'] == lwjgl_license.read_bytes(), 'LWJGL notice changed')
    for notice in java['licenses']:
        bind(notice['path'], notice)
        name = 'META-INF/' + Path(notice['path']).name
        # Upstream builder writes loose notices in host text mode (CRLF) and
        # embeds the same text encoded directly (LF). No text is omitted.
        require(stb_entries[name] == Path(notice['path']).read_bytes().replace(b'\r\n', b'\n'), 'STB license entry changed')
        licenses.append({'jarEntry': name, 'sourceNotice': notice, 'looseNoticeLineEndingsNormalizedToLf': True,
                         'embeddedSha256': hashlib.sha256(stb_entries[name]).hexdigest()})

    additions = sorted(native['newBindings'])
    require(len(additions) == len(set(additions)) == 216 and set(additions) == set(native['exports']) | {'JNI_OnLoad_lwjgl_stb'}, 'Unexpected STB additions')
    stb_archive = bind(native['archive']['path'], native['archive'])
    nm = run([llvm / 'llvm-nm.exe', '--extern-only', '--defined-only', '--format=posix', stb_archive['path']], 'stb-defined-symbols')
    stb_defined = {line.split()[0] for line in nm.splitlines() if len(line.split()) >= 2 and line.split()[1] == 'T'}
    actual_stb = {name for name in stb_defined if name.startswith('Java_org_lwjgl_stb_') or name == 'JNI_OnLoad_lwjgl_stb'}
    require(actual_stb == set(additions), 'STB archive exports differ from JNI manifest')
    registry = out / 'zero-builtin-registry.cpp'
    registry.write_text(extend_registry(Path(actual['registrySource']['path']).read_text()))
    registry_obj = out / 'zero-builtin-registry.o'
    prefix, names, suffix = table_parts(Path(actual['tableSource']['path']).read_text())
    baseline = dict(names)
    require(len(names) == 4057 and not set(additions) & set(names), 'Wrong/overlapping actual GPU table')
    for i, name in enumerate(additions):
        if name.startswith('Java_'):
            alias = 'gpu_stb_builtin_symbol_' + str(i)
            prefix += 'extern "C" void ' + alias + '(void) __asm__("' + name + '");\n'
        else:
            require(name == 'JNI_OnLoad_lwjgl_stb', 'Unexpected non-Java STB addition')
            alias = name
            prefix += 'extern "C" JNIEXPORT jint JNICALL ' + name + '(JavaVM*,void*);\n'
        names[name] = 'reinterpret_cast<Ps4jvmBuiltinFunction>(&' + alias + ')'
    require(len(names) == 4273 and all(names[name] == value for name, value in baseline.items()), 'GPU JNI preservation failed')
    table, table_obj = out / 'zero-builtin-table.cpp', out / 'zero-builtin-table.o'
    table.write_text(prefix + TABLE_ANCHOR + ''.join('  {"' + name + '", ' + names[name] + '},\n' for name in sorted(names)) + '};\n' + suffix)
    for label, source, obj in (('registry', registry, registry_obj), ('table', table, table_obj)):
        command = list(next(row['command'] for row in template['commands'] if Path(row['log']).stem == 'compile-' + label))
        command[command.index('-c') + 1], command[command.index('-o') + 1] = str(source), str(obj)
        command.insert(1, '-H')
        run(command, 'compile-' + label)
    ar_path = ROOT / 'native/libnio/build-runtime-candidate.py'
    bind(ar_path)
    spec = importlib.util.spec_from_file_location('gpu_stb_ar', ar_path)
    ar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ar)
    archive = out / 'libhotspot-zero-glfw-openal-stb.a'
    shutil.copyfile(actual['hotspotArchive']['path'], archive)
    before = ar.ar_members(archive)
    run([llvm / 'llvm-ar.exe', 'r', archive, registry_obj], 'replace-private-registry')
    after = ar.ar_members(archive)
    require(set(before) == set(after) and len(before) == 504, 'VM archive member set changed')
    require(before['zero-builtin-registry.o'] != after['zero-builtin-registry.o'], 'Registry member was not replaced')
    require(all(before[name] == after[name] for name in before if name != 'zero-builtin-registry.o'), 'Unrelated VM member changed')
    member_manifest = out / 'preserved-vm-members.json'
    member_manifest.write_text(json.dumps({name: value for name, value in before.items() if name != 'zero-builtin-registry.o'}, indent=2) + '\n')

    command = list(next(row['command'] for row in session['commands'] if '-pie' in row['command']))
    require('--no-undefined' in command and '--allow-multiple-definition' not in command and command.count('--end-group') == 1, 'Strict link policy changed')
    replacements = {actual['hotspotArchive']['path']: str(archive), actual['tableObject']['path']: str(table_obj)}
    elf = out / 'gpu-openal-stb-layout.elf'
    replacements[session['executable']['path']] = str(elf)
    for old, new in replacements.items():
        require(command.count(old) == 1, 'Actual GPU link input absent: ' + old)
        command[command.index(old)] = new
    command.insert(command.index('--end-group'), stb_archive['path'])
    for arg in command:
        if Path(arg).is_file():
            bind(arg)
    run(command, 'strict-gpu-openal-stb-link')
    nm = run([llvm / 'llvm-nm.exe', '--defined-only', '--format=posix', elf], 'linked-defined-symbols')
    defined = {line.split()[0] for line in nm.splitlines() if len(line.split()) >= 2}
    require(set(names) <= defined, 'Combined ELF omitted JNI definitions')
    require(set(session['nativeEntrypointRetention']['symbols']) <= defined, 'Combined ELF omitted GPU dispatch definitions')
    baseline_tls, linked_tls = tls_shape(session['executable']['path']), tls_shape(elf)
    # STBImage adds genuine thread-local decode/error state. Keep the GPU's
    # 32-byte loader contract while allowing its required storage to grow.
    require(linked_tls['alignment'] == baseline_tls['alignment'] == 32 and
            linked_tls['fileBytes'] == linked_tls['memoryBytes'] and
            linked_tls['memoryBytes'] >= baseline_tls['memoryBytes'] and
            linked_tls['memoryBytes'] % 32 == 0, 'GPU/STB TLS loader contract changed')
    for path in (registry, registry_obj, table, table_obj, archive, elf, entry_manifest, member_manifest):
        bind(path)
    # Verify the entire inherited SHA closure after compilation and linking.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for value in pool.map(binding, list(inputs)):
            require(value == inputs[value['path']], 'Input changed during build: ' + value['path'])
    closure = out / 'verified-inputs.json'
    closure.write_text(json.dumps(list(inputs.values()), indent=2) + '\n')
    report = {
        'schema': 1, 'status': 'compiled_and_strict_linked_gpu_openal_stb_runtime', 'appVersion': '1.22',
        'outputDirectory': str(out), 'baselineSession': binding(session_path), 'actualBaselineRuntime': binding(actual_row['path']),
        'baselineConsoleReceipt': binding(args.baseline_receipt), 'baselineConsoleRunId': receipt['runId'],
        'baselineConsolePackageSha256': receipt['packageSha256'], 'baselineConsoleSourceAssociationVerified': True,
        'nativeStbBuild': binding(native_path), 'javaStbBuild': binding(java_path), 'compilerTemplateBuild': binding(template_path),
        'inputs': [binding(__file__), binding(HERE / 'README.md'), binding(session_path), binding(actual_row['path']), binding(native_path), binding(java_path), binding(template_path), binding(closure)],
        'verifiedInputClosure': binding(closure), 'verifiedInputCount': len(inputs), 'commands': commands,
        'registrySource': binding(registry), 'registryObject': binding(registry_obj), 'tableSource': binding(table), 'tableObject': binding(table_obj),
        'hotspotArchive': binding(archive), 'nativeStbArchive': stb_archive, 'strictLink': binding(elf),
        'staticBindings': 4273, 'baselineBindingsPreserved': 4057, 'addedBindings': additions, 'registryCapacity': 8192,
        'preservedVmMembers': 503, 'preservedVmMemberHashesManifest': binding(member_manifest),
        'baselineHotspotArchive': actual['hotspotArchive'], 'baselineTableObject': actual['tableObject'],
        'baselineCoreJar': old_core, 'coreJar': new_core, 'stbJar': stb_jar,
        'changedCoreEntries': [row for row in entries if not row['preserved']],
        'baselineCoreEntriesPreserved': True, 'preservedCoreEntries': sum(row['preserved'] for row in entries),
        'coreJarEntryComparison': binding(entry_manifest), 'runtimeImage': session['runtimeImage'],
        'sourceVersion': native['sourceVersion'], 'sourceCommit': PIN, 'generatedNativeSourcesUnchanged': True,
        'allocatorNamespaced': True, 'jniOnLoadVersion': '1.8', 'licenses': licenses,
        'lwjglLicense': binding(lwjgl_license), 'baselineTls': baseline_tls, 'linkedTls': linked_tls,
        'additionalTlsBytes': linked_tls['memoryBytes'] - baseline_tls['memoryBytes'],
        'actualTargetJniExecuted': False, 'consoleTested': False, 'javaStbVerified': False,
        'nativePs4GlyphRenderingVerified': False, 'completeLwjglRuntime': False, 'nativePlay': False,
        'scope': 'Private actual 1.21 GPU/OpenAL registry plus 216 genuine STB bindings. Preserves all 4057 baseline mappings and 503 non-registry VM archive members. Strict full GPU/OpenAL link and exact core-JAR entry comparison; the layout ELF still has the original 1.21 bootstrap and is not an executable STB session or package. No console, Java STB-on-GPU, Minecraft or gameplay claim.'
    }
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    (out / 'build-report.json').write_bytes(REPORT.read_bytes())
    print(json.dumps({'status': report['status'], 'bindings': 4273, 'preservedInputs': len(inputs), 'report': str(REPORT), 'outputDirectory': str(out)}))


if __name__ == '__main__':
    main()
