#!/usr/bin/env python3
"""Build a separate jimage archive with a checked mapping-failure boundary."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '.deps/openjdk17-bsd'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('D:/PS4-Java-Builds/zero-jimage'))
    parser.add_argument('--report', type=Path, default=ROOT / 'artifacts/openjdk-zero-jimage-build.json')
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('zero_receipts', ROOT / 'native/openjdk/build-zero-runtime.py')
    receipts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(receipts)
    baseline_path = ROOT / 'build/jimage-ps4/build-evidence.json'
    baseline = json.loads(baseline_path.read_text(encoding='utf-8'))
    if baseline['status'] != 'compiled_and_strict_linked' or baseline['sourceCommit'] != PIN:
        raise ValueError('Pinned baseline jimage build is unavailable')
    inputs = [{'path': str(baseline_path), 'sha256': receipts.sha(baseline_path)}]
    baseline_archive = Path(baseline['archive'])
    inputs.append(receipts.verify(baseline_archive, baseline['archiveSha256']))
    members = receipts.archive_member_hashes(baseline_archive)
    for item in baseline['inputs']:
        path = Path(item['path'])
        if not path.is_absolute():
            path = SOURCE / path
        inputs.append(receipts.verify(path, item['sha256']))
    out = args.output.resolve() / ('run-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True)
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name + ' failed: ' + str(log))
        return result.stdout

    def pinned_input(relative):
        path = SOURCE / relative
        blob = subprocess.check_output(['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE),
                                        'show', PIN + ':' + relative])
        if path.read_bytes().replace(b'\r\n', b'\n') != blob.replace(b'\r\n', b'\n'):
            raise ValueError('Pinned jimage JNI input differs: ' + relative)
        inputs.append({'path': str(path), 'sha256': receipts.sha(path)})
        return path

    original = SOURCE / 'src/java.base/share/native/libjimage/imageFile.cpp'
    text = original.read_text(encoding='utf-8')
    anchor = '    assert(_index_data && "image file not memory mapped");'
    if text.count(anchor) != 1:
        raise ValueError('Pinned jimage mapping-check anchor differs')
    text = text.replace(anchor, '    // Orbis file-backed mapping can fail independently of anonymous mappings.\n'
                        '    // Close the image before any index pointer is computed or read.\n'
                        '    if (_index_data == NULL) {\n'
                        '        close();\n'
                        '        return false;\n'
                        '    }\n' + anchor)
    generated = out / 'imageFile.cpp'
    generated.write_text(text, encoding='utf-8')
    replacement = out / 'imageFile.o'
    compile_command = list(next(x for x in baseline['commands'] if x['name'] == 'compile-imageFile')['command'])
    compile_command[compile_command.index('-c') + 1] = str(generated)
    compile_command[compile_command.index('-o') + 1] = str(replacement)
    run(compile_command, 'compile-safe-imageFile')

    # The pinned jimage JNI source does not define an OnLoad marker. Instantiate
    # its exact upstream STATIC_BUILD macro, rather than writing a substitute
    # JNI implementation. NativeLibraries.findBuiltinLib requires this marker.
    jni_source = pinned_input('src/java.base/share/native/libjimage/NativeImageBuffer.cpp')
    pinned_input('src/java.base/share/native/libjava/jni_util.h')
    for relative in ('src/java.base/share/native/include/jni.h',
                     'src/java.base/unix/native/include/jni_md.h'):
        pinned_input(relative)
    pinned_input('src/java.base/share/classes/jdk/internal/jimage/NativeImageBuffer.java')
    generated_dir = out / 'generated'
    classes_dir = out / 'classes'
    generated_dir.mkdir()
    classes_dir.mkdir()
    header_command = list(next(x for x in baseline['commands'] if x['name'] == 'generate-jni-header')['command'])
    header_command[header_command.index('-h') + 1] = str(generated_dir)
    header_command[header_command.index('-d') + 1] = str(classes_dir)
    run(header_command, 'generate-pinned-jimage-jni-header')
    jni_header = generated_dir / 'jdk_internal_jimage_NativeImageBuffer.h'
    marker_header = generated_dir / 'jimage_static_onload.h'
    marker_header.write_text('#include "jni.h"\n#include "jni_util.h"\n'
                            '#if !defined(STATIC_BUILD) || !defined(LIBRARY_NAME)\n'
                            '#error "jimage static-library marker requires upstream static-build macros"\n'
                            '#endif\nextern "C" {\nDEF_STATIC_JNI_OnLoad\n}\n', encoding='utf-8')
    jni_object = out / 'NativeImageBuffer.o'
    jni_command = list(next(x for x in baseline['commands'] if x['name'] == 'compile-NativeImageBuffer')['command'])
    baseline_header_command = next(x for x in baseline['commands'] if x['name'] == 'generate-jni-header')['command']
    old_generated = baseline_header_command[baseline_header_command.index('-h') + 1]
    jni_command[jni_command.index(old_generated)] = str(generated_dir)
    jni_command[jni_command.index('-c') + 1] = str(jni_source)
    jni_command[jni_command.index('-o') + 1] = str(jni_object)
    jni_command[1:1] = ['-DSTATIC_BUILD=1', '-DLIBRARY_NAME=jimage', '-include', str(marker_header)]
    run(jni_command, 'compile-pinned-static-jimage-jni')
    archive_recipe = next(x for x in baseline['commands'] if x['name'] == 'archive')['command']
    objects = []
    reused = []
    for value in archive_recipe[3:]:
        obj = Path(value)
        inputs.append(receipts.verify(obj, members[obj.name]))
        if obj.name == 'imageFile.o':
            objects.append(replacement)
        elif obj.name == 'NativeImageBuffer.o':
            objects.append(jni_object)
        else:
            objects.append(obj)
            reused.append({'path': str(obj), 'sha256': members[obj.name]})
    if len(objects) != len(members) or objects.count(replacement) != 1 or objects.count(jni_object) != 1:
        raise ValueError('Unexpected baseline jimage archive membership')
    archive = out / 'libjimage-zero-safe.a'
    rsp = out / 'archive.rsp'
    rsp.write_text('\n'.join('"' + x.as_posix() + '"' for x in objects) + '\n', encoding='utf-8')
    run([LLVM / 'llvm-ar.exe', 'rcs', archive, '@' + str(rsp)], 'archive-safe-jimage')
    candidate = out / 'jimage-zero-safe-link-check.so'
    link = list(next(x for x in baseline['commands'] if x['name'] == 'strict-link')['command'])
    link[link.index(str(baseline_archive))] = str(archive)
    link[link.index('-o') + 1] = str(candidate)
    zlib = ROOT / 'build/zlib-ps4/libz.a'
    inputs.append(receipts.verify(zlib, baseline['zlibSha256']))
    run(link, 'safe-jimage-strict-link')
    observed = set(run([LLVM / 'llvm-nm.exe', '--defined-only', '--just-symbol-name', archive], 'audit-safe-jimage-exports').splitlines())
    jni_symbols = ['JNI_OnLoad_jimage', 'Java_jdk_internal_jimage_NativeImageBuffer_getNativeMap']
    required = ['JIMAGE_Open', 'JIMAGE_Close', 'JIMAGE_FindResource', 'JIMAGE_GetResource'] + jni_symbols
    if not set(required).issubset(observed):
        raise ValueError('Required safe jimage exports are missing')
    report = {'schema': 1, 'status': 'compiled_and_strict_linked', 'sourceCommit': PIN,
              'builder': {'path': str(Path(__file__).resolve()), 'sha256': receipts.sha(__file__)},
              'directory': str(out), 'inputs': inputs, 'commands': commands,
              'baselineArchive': {'path': str(baseline_archive), 'sha256': baseline['archiveSha256']},
              'archive': {'path': str(archive), 'sha256': receipts.sha(archive), 'members': len(objects)},
              'overlay': {'path': str(generated), 'sha256': receipts.sha(generated), 'original': str(original)},
              'object': {'path': str(replacement), 'sha256': receipts.sha(replacement)},
              'nativeJni': {'source': str(jni_source), 'sourceSha256': receipts.sha(jni_source),
                            'object': str(jni_object), 'objectSha256': receipts.sha(jni_object),
                            'generatedHeader': str(jni_header), 'generatedHeaderSha256': receipts.sha(jni_header),
                            'markerHeader': str(marker_header), 'markerHeaderSha256': receipts.sha(marker_header),
                            'symbols': jni_symbols, 'staticNative': True,
                            'onLoadOrigin': 'Exact pinned jni_util.h DEF_STATIC_JNI_OnLoad expansion with LIBRARY_NAME=jimage',
                            'compileCommand': jni_command},
              'reusedObjects': reused,
              'strictLink': commands[-2], 'candidate': {'path': str(candidate), 'sha256': receipts.sha(candidate)},
              'requiredExports': required, 'mappingFailureCheckedBeforeIndexAccess': True,
              'baselineArchivePreserved': receipts.sha(baseline_archive) == baseline['archiveSha256'],
              'consoleTested': False, 'javaExecuted': False, 'faultRecoveryTested': False}
    data = json.dumps(report, indent=2) + '\n'
    (out / 'build-evidence.json').write_text(data, encoding='utf-8')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(data, encoding='utf-8')
    print(json.dumps({'status': report['status'], 'archive': report['archive'], 'report': str(args.report)}))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
