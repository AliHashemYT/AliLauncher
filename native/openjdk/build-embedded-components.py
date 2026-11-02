#!/usr/bin/env python3
"""Build static JNI integration separately from frozen diagnostic 1.18 inputs."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/openjdk-embedded-ps4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
SDK = ROOT / '.deps/openorbis-0.5.4'
SOURCE = ROOT / '.deps/openjdk17-bsd'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
spec = importlib.util.spec_from_file_location('overlay', ROOT / 'native/openjdk/prepare-source.py')
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    base = json.loads((ROOT / 'build/openjdk-ps4/compile-report.json').read_text())
    baseline = base['hotspotComponentArchive']
    if sha(baseline['archive']) != baseline['sha256']:
        raise ValueError('Baseline archive has changed')
    for item in base['forcedIncludeInputs']:
        if sha(item['path']) != item['sha256']:
            raise ValueError('Baseline ABI header has changed')
    records = []
    replacements = {}
    for suffix in ('os/posix/os_posix.cpp', 'share/runtime/os.cpp'):
        unit = next(x for x in base['hotspot'] if x['source'] == 'src/hotspot/' + suffix)
        source = Path(unit.get('overlay', {}).get('compiledSource', SOURCE / unit['source']))
        expected = unit.get('overlay', {}).get('compiledSourceSha256', unit['sourceSha256'])
        if sha(source) != expected:
            raise ValueError('Baseline compiled source changed: ' + str(source))
        text = source.read_text(encoding='utf-8')
        text = '#include "orbis_builtin_java.h"\n' + text
        if suffix.endswith('os_posix.cpp'):
            text = overlay.replace_function(text, 'void* os::get_default_process_handle()',
                '  void* builtin = ps4jvm_builtin_java_handle();\n  return builtin ? builtin : ps4jvm_bootstrap_module();')
            text = overlay.replace_function(text, 'void* os::dll_lookup(void* handle, const char* name)',
                '  void* address = NULL;\n  const int code = handle && handle == ps4jvm_builtin_java_handle()\n'
                '    ? ps4jvm_builtin_java_lookup(handle, name, &address) : ps4jvm_module_lookup(handle, name, &address);\n'
                '  if (code) { errno = code > 0 ? code : EIO; return NULL; }\n  return address;')
        else:
            anchor = 'void* os::native_java_library() {'
            if text.count(anchor) != 1:
                raise ValueError('Pinned native Java library anchor differs')
            text = text.replace(anchor, anchor + '\n  void* builtin = ps4jvm_builtin_java_handle();\n  if (builtin) return builtin;')
        generated = OUT / ('embedded-' + Path(suffix).name)
        generated.write_text(text, encoding='utf-8')
        obj = OUT / ('embedded-' + Path(suffix).stem + '.o')
        command = list(unit['command'])
        command[command.index('-c') + 1] = str(generated)
        command[command.index('-o') + 1] = str(obj)
        result = subprocess.run(command, capture_output=True, text=True)
        (OUT / (obj.stem + '.log')).write_text(result.stdout + result.stderr)
        if result.returncode:
            raise ValueError('Compile failed: ' + str(generated))
        replacements[unit['source']] = obj
        records.append({'original': str(source), 'originalSha256': expected, 'source': str(generated),
                        'sourceSha256': sha(generated), 'object': str(obj), 'objectSha256': sha(obj), 'command': command})
    registry = ROOT / 'native/openjdk/orbis_builtin_java.cpp'
    registry_obj = OUT / 'orbis_builtin_java.o'
    command = [LLVM / 'clang++.exe', '--target=x86_64-pc-freebsd12-elf', '-std=c++17', '-O2', '-g', '-fPIC',
        '-fno-exceptions', '-fno-rtti', '-D_GNU_SOURCE=1', '-nostdinc++', '-isysroot', SDK, '-isystem', SDK / 'include',
        '-isystem', SDK / 'include/c++/v1', '-c', registry, '-o', registry_obj]
    subprocess.run([str(x) for x in command], check=True)
    records.append({'source': str(registry), 'sourceSha256': sha(registry), 'header': str(registry.with_suffix('.h')),
                    'headerSha256': sha(registry.with_suffix('.h')), 'object': str(registry_obj), 'objectSha256': sha(registry_obj)})
    # Both component archives share the same real descriptor adapter. Retain
    # libjava's copy only, avoiding duplicate definitions under whole-archive.
    objects = [replacements.get(x['source'], Path(x['object'])) for x in base['hotspot']
               if x['compiled'] and x['source'] != 'native/libjava/orbis_io.cpp']
    objects.append(registry_obj)
    archive = OUT / 'libhotspot-embedded-components.a'
    # ar rcs keeps obsolete members; replace this builder's exact output only.
    archive.unlink(missing_ok=True)
    rsp = OUT / 'archive.rsp'
    rsp.write_text('\n'.join('"' + x.as_posix() + '"' for x in objects) + '\n')
    subprocess.run([str(LLVM / 'llvm-ar.exe'), 'rcs', str(archive), '@' + str(rsp)], check=True)
    table = json.loads((ROOT / 'artifacts/openjdk-builtin-java-build.json').read_text())
    libjava = json.loads((ROOT / 'artifacts/libjava-embedded-build.json').read_text())
    # All table addresses must resolve to real compiled JNI implementations.
    for path, expected in ((table['object'], table['objectSha256']), (libjava['archive'], libjava['archiveSha256'])):
        if sha(path) != expected:
            raise ValueError('JNI component hash changed: ' + path)
    old_link = json.loads((ROOT / 'build/openjdk-ps4/link-report.json').read_text())
    candidate = OUT / 'libjvm-embedded-link-attempt.so'
    link = list(old_link['strictSharedLibraryLink']['command'])
    link[link.index(str(Path(baseline['archive'])))] = str(archive)
    link[link.index('-o') + 1] = str(candidate)
    # Resolve libjava -> JVM callbacks and JVM -> libjava through a single group.
    index = link.index('--whole-archive')
    link[index:index] = ['--start-group', str(table['object']), str(libjava['archive']),
                        str(ROOT / 'build/openjdk-ps4/libfdlibm.a')]
    link[link.index('-o'):link.index('-o')] = ['--end-group']
    result = subprocess.run(link, capture_output=True, text=True)
    (OUT / 'embedded-strict-link.log').write_text(result.stdout + result.stderr)
    report = {'schema': 1, 'status': 'compiled_and_strict_linked' if result.returncode == 0 else 'link_failed',
        'sourceCommit': base['sourceCommit'], 'baselineArchive': baseline, 'objects': records,
        'archive': str(archive), 'archiveSha256': sha(archive), 'builtinTable': table,
        'libjavaArchive': {'path': libjava['archive'], 'sha256': libjava['archiveSha256']},
        'strictLink': {'exitCode': result.returncode, 'command': link, 'log': str(OUT / 'embedded-strict-link.log')},
        'candidate': str(candidate), 'candidateSha256': sha(candidate) if result.returncode == 0 else None,
        'consoleTested': False, 'jniVmCreated': False, 'javaExecuted': False,
        'startupPolicy': 'Existing init_2 gates remain closed; static lookup is integration only'}
    (OUT / 'build-evidence.json').write_text(json.dumps(report, indent=2) + '\n')
    (ROOT / 'artifacts/openjdk-embedded-components.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'staticSymbols': table['symbolCount'], 'javaExecuted': False}))
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
