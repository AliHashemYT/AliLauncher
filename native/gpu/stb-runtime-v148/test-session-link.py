"""Inspect the actual new GPU/STB/audio ELF and compiled session boundaries.

This executes no PS4 code and does not rerun historical fixtures. The older ELF
name-helper proof is used only behind exact normalized source equality.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess

HERE = Path(__file__).parent
ROOT = HERE.parents[2]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


b = module('gpu_stb_session_tools', ROOT / 'native/gpu/stb-runtime-v122/build.py')


def instructions(disassembly, symbol):
    marker = '<' + symbol + '>:'
    b.require(disassembly.count(marker) == 1, 'Missing/ambiguous disassembly symbol: ' + symbol)
    body = disassembly.split(marker, 1)[1].split('\n\n', 1)[0]
    result = []
    for line in body.splitlines():
        match = re.match(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+\s*([a-z][a-z0-9]*)\s*(.*)$', line)
        if match:
            result.append({'address': int(match[1], 16), 'opcode': match[2], 'operands': match[3], 'line': line})
    b.require(result, 'No instructions: ' + symbol)
    return result


def session_order(ops):
    """Explore the actual intraprocedural CFG; calls have normal fallthrough."""
    addresses = {row['address']: i for i, row in enumerate(ops)}
    expected = ['ps4java_gpu_java_management', 'ps4java_gpu_java_minecraft_libraries', 'ps4java_gpu_java_minecraft_support', 'ps4java_gpu_java_window', 'ps4java_gpu_java_stb', 'ps4java_gpu_java_audio', 'ps4java_gpu_java_nio_filesystem', 'ps4java_gpu_java_xml', 'ps4java_gpu_java_selector', 'ps4java_gpu_java_tcp', 'ps4java_gpu_java_options', 'ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs','ps4java_gpu_java_minecraft_entry','ps4java_gpu_java_network_prerequisites']
    events = {}
    for row in ops:
        if not row['opcode'].startswith('call'):
            continue
        for i, name in enumerate(expected):
            if '<' + name + '>' in row['operands']:
                b.require(row['address'] not in events, 'Ambiguous session call')
                events[row['address']] = i
        if re.search(r'\*0x18\(%r[a-z0-9]+\)', row['operands']):
            b.require(row['address'] not in events, 'Ambiguous DestroyJavaVM call')
            events[row['address']] = len(expected)
    b.require(sorted(events.values()) == list(range(len(expected)+1)), 'Missing/repeated session or VM-destruction call')
    todo, seen, destruction = [(0, 0)], set(), set()
    while todo:
        index, progress = todo.pop()
        if (index, progress) in seen:
            continue
        seen.add((index, progress))
        row = ops[index]
        if row['address'] in events:
            event = events[row['address']]
            if event == len(expected):
                destruction.add(progress)
            elif event >= expected.index('ps4java_gpu_java_nio_filesystem'):
                # New independent NIO observation can follow an earlier EPROTO.
                # It only advances the complete-success state after every old
                # stage. Old stage ordering remains mandatory, and the console
                # receiver still requires every old stage's successful result.
                # XML is guarded by the resulting error code. This CFG walk
                # does not track register values, so it also admits a skipped
                # prefix without counting it as a complete-success path. The
                # exact source gate and receiver require all earlier successes.
                b.require(progress <= event, 'Repeated/reordered NIO/XML/selector observation')
                if progress == event:
                    progress += 1
            else:
                b.require(progress == event, 'Compiled session bypassed/reordered a prior session')
                progress += 1
        opcode = row['opcode']
        if opcode.startswith('ret') or opcode in ('ud2', 'int3'):
            continue
        next_indices = []
        if opcode.startswith('j'):
            target = re.match(r'0x([0-9a-f]+)\s', row['operands'])
            b.require(target is not None, 'Unsupported indirect branch in bootstrap')
            target = int(target[1], 16)
            if target in addresses:
                next_indices.append(addresses[target])
            else:
                b.require(opcode in ('jmp', 'jmpq'), 'Conditional jump escaped bootstrap')
            if opcode not in ('jmp', 'jmpq') and index + 1 < len(ops):
                next_indices.append(index + 1)
        elif index + 1 < len(ops):
            next_indices.append(index + 1)
        todo.extend((following, progress) for following in next_indices)
    b.require(len(expected) in destruction, 'No actual CFG path completes all sessions before VM destruction')
    return {'semanticExecutionOrder': [*expected, 'DestroyJavaVM'],
            'sessionCalls': [{'name': expected[event] if event < len(expected) else 'DestroyJavaVM via JNIInvokeInterface slot3',
                              'address': address} for address, event in sorted(events.items(), key=lambda item: item[1])],
            'reachableInstructionStates': len(seen), 'destroyProgressStates': sorted(destruction)}


def main():
    inputs, checks = {}, 0

    def bind(path, expected=None):
        row = b.binding(path)
        b.require(expected is None or row == expected, 'Changed session inspection input: ' + str(path))
        inputs[row['path']] = row
        return row

    def check(value, message):
        nonlocal checks
        b.require(value, message)
        checks += 1

    def read(path, expected=None):
        bind(path, expected)
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))

    bind(__file__)
    bind(ROOT / 'native/gpu/stb-runtime-v122/build.py')
    session_path = ROOT / 'artifacts/gpu-java-window-build-1.48.json'
    session = read(session_path)
    runtime = read(session['actualAudioRuntimeBuild']['path'], session['actualAudioRuntimeBuild'])
    baseline = read(session['baselineSession']['path'], session['baselineSession'])
    java = read(session['stbJavaBuild']['path'], session['stbJavaBuild'])
    check(session['appVersion'] == '1.48' and session['staticBindings'] == 4424 and runtime['staticBindings'] == 4424 and
          runtime['baselineBindingsPreserved'] == 4423 and len(runtime['addedManagementBindings']) == 67, 'Unexpected actual session/runtime')
    check(session['actualGlfwRuntimeBuild'] == session['actualAudioRuntimeBuild'] == session['actualAudioRuntimeBuild'] and
          session['preservedJvmArchive'] == runtime['hotspotArchive'], 'Session uses a different actual JVM')
    elf = Path(session['executable']['path']); bind(elf, session['executable'])
    for key in ('tableSource', 'tableObject', 'hotspotArchive', 'nativeStbArchive', 'coreJar', 'stbJar'):
        bind(runtime[key]['path'], runtime[key])
    for key in ('driverArchive', 'audioOutArchive', 'audioProviderObject', 'audioCallObserverObject', 'pcmObject', 'compatArchive', 'javaAudioJar', 'javaAudioSessionJar'):
        check(session[key] == baseline[key], 'Changed verified GPU/OpenAL baseline component: ' + key)
        bind(session[key]['path'], session[key])
    polling=read(session['inputPollingBuild']['path'],session['inputPollingBuild'])
    check(polling['status']=='compiled_and_inspected_actual_java_gpu_input_polling' and polling['dataWorkerAndResourcesUnchanged'] is True,'Missing actual compiled polling fixture')
    for key in ('javaWindowJar','javaStbSessionJar'):
        check(session[key]==polling['jars'][key] and polling['compiledPolling'][key]['pollAfterWindowCreation'] is True and polling['compiledPolling'][key]['pollInsideCompiledFrameLoop'] is True,'Wrong polling fixture '+key)
        bind(session[key]['path'],session[key])
    check(session['coreJar'] == runtime['coreJar'] and session['javaStbJar'] == runtime['stbJar'] and
          session['javaStbSessionJar']['sha256'] == java['workerJar']['sha256'], 'Session JAR identity mismatch')
    for key in ('coreJar', 'javaStbJar', 'javaStbSessionJar'):
        bind(session[key]['path'], session[key])
    link = [row for row in session['commands'] if '-pie' in row['command']]
    check(len(link) == 1 and link[0]['exitCode'] == 0, 'Actual session strict link absent')
    command = link[0]['command']
    check('--no-undefined' in command and '--allow-multiple-definition' not in command and '--no-inhibit-exec' not in command, 'Permissive session link')
    check(all(command.count(runtime[key]['path']) == 1 for key in ('hotspotArchive', 'tableObject', 'nativeStbArchive')), 'Combined native runtime not linked exactly once')
    check(all(command.count(row['path']) == 1 for row in session['eglArchives']) and
          not any('softpipe' in arg.lower() or 'libosmesa' in arg.lower() or 'osmesa_bridge' in arg.lower() for arg in command), 'GPU driver closure/software policy changed')

    bootstrap_path = Path(session['bootstrapSource']['path']); bind(bootstrap_path, session['bootstrapSource'])
    bootstrap = bootstrap_path.read_text()
    check('#include "gpu_stb_core_inputs.h"' in bootstrap and '#include "lwjgl_java_inputs.h"' not in bootstrap, 'Bootstrap uses stale core identity header')
    header_path = Path(session['outputDirectory']) / 'gpu_stb_core_inputs.h'
    header = header_path.read_text(); bind(header_path)
    original_header = next(Path(row['path']) for row in baseline['inputs'] if Path(row['path']).name == 'lwjgl_java_inputs.h' and 'lwjgl-opengl-runner' in row['path'])
    bind(original_header)
    original_core=runtime['baselineCoreJar']
    expected_header = original_header.read_text().replace(original_core['sha256'], runtime['coreJar']['sha256']).replace(str(original_core['bytes']) + 'ULL', str(runtime['coreJar']['bytes']) + 'ULL')
    check(header == expected_header and header.count(runtime['coreJar']['sha256']) == 2 and
          header.count(str(runtime['coreJar']['bytes']) + 'ULL') == 2 and original_core['sha256'] not in header, 'Core and GL runner expectations differ from packaged core')
    compile_row = next(row for row in session['commands'] if '-c' in row['command'] and row['command'][row['command'].index('-c') + 1] == str(bootstrap_path))
    check(compile_row['exitCode'] == 0 and bind(header_path) in session['inputs'], 'Compiled bootstrap header is not SHA bound')
    order_text = ['ps4java_gpu_java_window(env)', 'ps4java_gpu_java_stb(env)', 'ps4java_gpu_java_audio(env)', 'vm->DestroyJavaVM()']
    check(all(bootstrap.count(text) == 1 for text in order_text) and [bootstrap.index(text) for text in order_text] == sorted(bootstrap.index(text) for text in order_text), 'Bootstrap source session/destruction order changed')
    for jar, row in [('lwjgl-orbis-stb-3.3.1.jar', session['javaStbJar']), ('ps4-java-gpu-stb.jar', session['javaStbSessionJar'])]:
        check('check_file("/app0/runtime/' + jar + '",' + str(row['bytes']) + ',"' + row['sha256'] + '"' in bootstrap and
              ':/app0/runtime/' + jar in bootstrap, 'Missing STB classpath/hash/length preflight: ' + jar)

    old_helper, new_helper = ROOT / 'native/gpu/elf-fast-v121/elf_fast.py', ROOT / 'native/gpu/elf-fast-v148/elf_fast.py'
    old_fast = read(ROOT / 'artifacts/gpu-elf-fast-reference-1.21.json')
    bind(old_helper, old_fast['helper']); bind(new_helper)
    normalized = new_helper.read_text().replace('1.48', '1.21').replace('v148', 'v121').replace('elf_fast_122', 'elf_fast_121')
    check(normalized == old_helper.read_text() and old_fast['status'] == 'passed_bounded_elf_name_extraction_reference', 'New ELF helper differs beyond opt-in version identities')
    packager_path = ROOT / 'native/gpu/window-delivery-v148/package.py'; bind(packager_path)
    parser_path = ROOT / 'scripts/verify-ps4-artifacts.py'; bind(parser_path)
    packager = module('gpu_stb_inspection_package', packager_path)
    parser = module('gpu_stb_inspection_elf_contract', parser_path)
    instance = object.__new__(packager.PackageBuild); instance.elf = elf; instance.validator = dict(vars(parser))
    tables = instance.source_elf_tables()
    symbols = tables['symbols']
    check(len(tables['sectionNames']) > 20 and len(symbols) > 10000, 'New helper did not parse actual complete ELF tables')
    llvm = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    nm_tool, dump_tool = llvm / 'llvm-nm.exe', llvm / 'llvm-objdump.exe'
    bind(nm_tool); bind(dump_tool)
    out = Path('D:/PS4-Java-Builds/gpu-stb-session-link-reference-1.48') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    nm = subprocess.check_output([str(nm_tool), '--defined-only', '--format=posix', str(elf)], text=True)
    nm_log = out / 'actual-defined-symbols.txt'; nm_log.write_text(nm); bind(nm_log)
    llvm_symbols, llvm_rows = {}, []
    for line in nm.splitlines():
        fields = line.split()
        if len(fields) >= 3:
            llvm_symbols.setdefault(fields[0], set()).add(int(fields[2], 16))
            llvm_rows.append({'name': fields[0], 'type': fields[1], 'value': int(fields[2], 16),
                              'size': int(fields[3], 16) if len(fields) > 3 else 0})
    compared = 0
    for name, row in symbols.items():
        if name and row['section'] != 0 and row['info'] & 15 != 4:  # llvm-nm omits STT_FILE metadata.
            check(row['value'] in llvm_symbols.get(name, set()), 'New ELF helper/LLVM definition differs: ' + name)
            compared += 1

    _, names, _ = b.table_parts(Path(runtime['tableSource']['path']).read_text())
    check(len(names) == 4424 and all(name in symbols and symbols[name]['section'] != 0 and symbols[name]['info'] >> 4 == 1 for name in names), 'Actual JNI definition absent/weak')
    table = symbols['_ZL5table']
    check(table['size'] == 4424 * 16, 'Wrong actual compiled JNI table size')
    begin, end = table['value'], table['value'] + table['size']
    relocations = {offset: (info, addend) for offset, info, addend in tables['relocations'] if begin <= offset < end}
    check(len(relocations) == 4424 * 2 and all(info == 8 for info, _ in relocations.values()), 'JNI table pointers are not complete relative relocations')

    def virtual(address, size):
        programs = [row for row in tables['programs'] if row['type'] == 1 and row['vaddr'] <= address and address + size <= row['vaddr'] + row['filesz']]
        b.require(len(programs) == 1, 'Virtual bytes are not uniquely file-backed')
        program = programs[0]; offset = program['offset'] + address - program['vaddr']
        return tables['data'][offset:offset + size]

    for i, name in enumerate(names):
        offset = begin + i * 16
        name_address, function_address = relocations[offset][1], relocations[offset + 8][1]
        raw = virtual(name_address, 512); stop = raw.find(b'\0')
        check(stop >= 0 and raw[:stop].decode('ascii') == name and function_address == symbols[name]['value'], 'Actual JNI name/function relocation differs: ' + name)
    providers = ['JNI_OnLoad_lwjgl_openal', 'Java_org_lwjgl_openal_OrbisOpenALLibrary_moduleHandle', 'Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup']
    entries = ['ps4java_gpu_java_stb', 'ps4java_gpu_java_stb_verified', 'ps4java_gpu_java_stb_json']
    check(all(symbols[name]['info'] >> 4 == 1 and symbols[name]['section'] != 0 for name in providers + entries), 'New STB/retained OpenAL entrypoint is not strong')
    observer_rows = [row for row in llvm_rows if row['name'].startswith('_ZL7observe')]
    stb_object = next(row for row in session['sessionObjects'] if Path(row['path']).stem == 'stb_session')
    check(len(observer_rows) >= 1 and Path(java['nativeSource']['path']).name == 'stb_session.cpp', 'Actual STB native observer missing')
    bind(stb_object['path'], stb_object); bind(java['nativeSource']['path'], java['nativeSource'])
    native_source = Path(java['nativeSource']['path']).read_text()
    check('env->RegisterNatives(type,&method,1)' in native_source and 'reinterpret_cast<void*>(&observe)' in native_source and
          'phase!=report.phase+1' in native_source and 'report.result==511&&report.phase==4&&report.frames==2' in native_source, 'Changed STB observer registration/phase completion source')
    requested = ['ps4jvm_zero_bootstrap_probe', 'ps4java_gpu_java_verified', *entries]
    disassembly = subprocess.check_output([str(dump_tool), '--disassemble-symbols=' + ','.join(requested), str(elf)], text=True)
    dump_log = out / 'session-disassembly.txt'; dump_log.write_text(disassembly); bind(dump_log)
    order = session_order(instructions(disassembly, 'ps4jvm_zero_bootstrap_probe'))
    verified_ops = instructions(disassembly, 'ps4java_gpu_java_verified')
    check(any('<ps4java_gpu_java_stb_verified>' in row['operands'] for row in verified_ops), 'Actual GPU success does not require STB success')
    stb_ops = instructions(disassembly, 'ps4java_gpu_java_stb')
    references = [re.search(r'#\s*0x([0-9a-f]+)\s', row['operands']) for row in stb_ops]
    references = {int(match[1], 16) for match in references if match}
    all_relative = {offset: addend for offset, info, addend in tables['relocations'] if info == 8}
    observer_addresses = {row['value']: row['name'] for row in observer_rows}
    methods = []
    for offset, callback in all_relative.items():
        if callback not in observer_addresses:
            continue
        base = offset - 16
        if base in all_relative and base + 8 in all_relative and {base, base + 16} <= references:
            name_bytes = virtual(all_relative[base], 8).split(b'\0', 1)[0]
            sig_bytes = virtual(all_relative[base + 8], 64).split(b'\0', 1)[0]
            if name_bytes == b'observe' and sig_bytes == b'(ILjava/nio/ByteBuffer;)I':
                methods.append((base, callback, observer_addresses[callback]))
    check(len(methods) == 1 and any(re.search(r'\*0x6b8\(%r[a-z0-9]+\)', row['operands']) for row in stb_ops if row['opcode'].startswith('call')), 'Actual RegisterNatives/callback method constant not linked')
    method_address, callback_address, callback_name = methods[0]
    callbacks = [row for row in observer_rows if row['value'] == callback_address and row['name'] == callback_name]
    check(len(callbacks) == 1 and callbacks[0]['size'] > 0, 'Registered callback does not resolve to actual observer code')
    # GLFW and STB translation units both use static observe functions with the
    # same mangled name. Inspect the registered address, not a name-only lookup.
    callback_dump = subprocess.check_output([str(dump_tool), '--disassemble', '--start-address=' + hex(callback_address),
                                            '--stop-address=' + hex(callback_address + callbacks[0]['size']), str(elf)], text=True)
    callback_log = out / 'registered-observer-disassembly.txt'; callback_log.write_text(callback_dump); bind(callback_log)
    callback_ops = instructions(callback_dump, callback_name)
    required_observer_calls = ['ps4java_gpu_trace', 'ps4java_gpu_video_wait', 'ps4java_gpu_video_stats', 'ps4java_gpu_glfw_quarantined', 'eglGetCurrentContext']
    check(all(any('<' + name + '>' in row['operands'] for row in callback_ops) for name in required_observer_calls), 'STB observer did not retain real phase/video/context checks')
    tls = b.tls_shape(elf)
    check(tls == runtime['linkedTls'] and tls['memoryBytes'] == session['compiledTlsBytes'] == 4608 and tls['alignment'] == 32, 'Actual session TLS differs from extended native runtime')
    result = {'schema': 1, 'status': 'passed_actual_gpu_stb_session_link_inspection', 'appVersion': '1.48',
              'sourceExecutable': session['executable'], 'sessionBuild': b.binding(session_path), 'runtimeBuild': session['actualAudioRuntimeBuild'],
              'inputs': list(inputs.values()), 'checks': checks, 'actualJniMappingsVerified': 4424,
              'actualJniPointerRelocationsVerified': 8848, 'strongOpenalProviderEntrypoints': providers, 'strongStbSessionEntrypoints': entries,
              'compiledCoreAndGlExpectationsMatch': True, 'compiledSessionOrder': order,
              'registeredObserver': callbacks[0], 'registeredMethodConstantAddress': method_address, 'actualJniRegisterNativesOffset': 1720,
              'elfFastHelperNormalizedSourceEqual': True, 'elfFastPriorReference': b.binding(ROOT / 'artifacts/gpu-elf-fast-reference-1.21.json'),
              'elfFastActualNamedSymbolsComparedWithLlvm': compared, 'actualTls': tls,
              'actualTargetCodeExecuted': False, 'consoleTested': False, 'javaStbVerified': False, 'nativePlay': False,
              'scope': 'Actual ELF symbol/relocation/assembly and SHA-bound compilation inputs, preserving GPU/OpenAL providers and requiring window then STB then audio before VM destruction on the complete path. Exact normalized helper reuse and new-ELF name parsing checked against LLVM; no historical fixture rerun, console execution or gameplay claim.'}
    target = ROOT / 'artifacts/gpu-stb-session-link-reference-1.48.json'
    target.write_text(json.dumps(result, indent=2) + '\n'); (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps({'status': result['status'], 'checks': checks, 'actualJniMappings': 4424, 'report': str(target)}))


if __name__ == '__main__':
    main()
