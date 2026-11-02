"""Typed-SDK PCM lifecycle/error tests and strict Orbis link; no hardware audio."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('native_build', ROOT/'native/libnio/build.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def main():
    out = Path('D:/PS4-Java-Builds/audio-pcm')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    here = Path(__file__).parent
    inputs, commands = {}, []
    env = dict(os.environ)

    def bind(path):
        path = Path(path).resolve()
        key = str(path)
        if key not in inputs:
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            inputs[key] = {'path': key, 'sha256': digest}
        return inputs[key]

    def run(command, name):
        command = list(map(str, command))
        bind(command[0])
        result = subprocess.run(command, env=env, capture_output=True, text=True, errors='replace', timeout=90)
        log = out/(name+'.log')
        log.write_text(result.stdout+result.stderr)
        commands.append({'name': name, 'command': command, 'exitCode': result.returncode, 'log': str(log)})
        if result.returncode:
            raise RuntimeError(name+' failed: '+str(log))
        return result.stdout

    bind(__file__)
    for name in ('orbis_pcm.h', 'orbis_pcm.c', 'audio_probe.h', 'audio_probe.cpp', 'audio_reference.cpp'):
        bind(here/name)
    objects = []
    for name in ('orbis_pcm.c', 'audio_probe.cpp'):
        source = here/name
        cpp = source.suffix == '.cpp'
        obj, dep = out/(source.stem+'-orbis.o'), out/(source.stem+'-orbis.d')
        flags = ['--target=x86_64-pc-freebsd12-elf', '-std='+('c++17' if cpp else 'gnu11'), '-O2', '-g', '-fPIC',
                 '-fno-stack-protector', '-ffunction-sections', '-fdata-sections', '-D__ORBIS__=1',
                 '-isysroot', b.SDK, '-isystem', b.SDK/'include', '-I', here]
        if cpp:
            flags += ['-fno-exceptions', '-fno-rtti']
        run([b.LLVM/('clang++.exe' if cpp else 'clang.exe'), *flags, '-MD', '-MF', dep, '-c', source, '-o', obj],
            'compile-orbis-'+source.stem)
        raw = obj.read_bytes()
        if raw[:6] != b'\x7fELF\x02\x01' or int.from_bytes(raw[18:20], 'little') != 62:
            raise ValueError('Wrong native ELF architecture')
        for token in re.split(r'(?<!\\)\s+', dep.read_text().replace('\\\n', ' ').split(': ', 1)[1].strip()):
            path = Path(token.replace('\\ ', ' '))
            if path.is_file():
                bind(path)
        objects.append(bind(obj))
    strict = out/'audio-pcm-strict-orbis.so'
    libs = [b.SDK/'lib/libc.a', b.SDK/'lib/libkernel.so', b.SDK/'lib/libSceAudioOut.so',
            b.SDK/'lib/libSceSysmodule.so', b.SDK/'lib/libclang_rt.builtins-x86_64.a']
    for library in libs:
        bind(library)
    run([b.LLVM/'ld.lld.exe', '-m', 'elf_x86_64', '-shared', '--no-undefined', '--error-limit=0',
         *[row['path'] for row in objects], '-L'+str(b.SDK/'lib'), '-lc', '-lkernel', '-lSceAudioOut', '-lSceSysmodule',
         b.SDK/'lib/libclang_rt.builtins-x86_64.a', '-o', strict], 'strict-orbis-audio-link')
    strict_row = bind(strict)
    imports = run([b.LLVM/'llvm-readelf.exe', '-d', strict], 'native-imports')
    if 'libSceAudioOut' not in imports or 'libSceSysmodule' not in imports:
        raise ValueError('Missing genuine firmware import dependency')
    host_objects = []
    for name in ('orbis_pcm.c', 'audio_probe.cpp'):
        source = here/name
        cpp = source.suffix == '.cpp'
        obj = out/(source.stem+'-reference.o')
        run([b.LLVM/('clang++.exe' if cpp else 'clang.exe'), '-std='+('c++17' if cpp else 'gnu11'), '-O2',
             '-DPS4JAVA_AUDIO_REFERENCE=1', '-I', here, '-idirafter', b.SDK/'include', '-c', source, '-o', obj],
            'compile-reference-'+source.stem)
        host_objects.append(bind(obj))
    exe = out/'audio-reference.exe'
    run([b.LLVM/'clang++.exe', '-std=c++17', '-O2', '-I', here, '-idirafter', b.SDK/'include',
         here/'audio_reference.cpp', *[row['path'] for row in host_objects], '-static', '-lwinpthread', '-o', exe],
        'link-typed-sdk-audio-reference')
    bind(exe)
    output = run([exe], 'execute-audio-lifecycle-reference')
    match = re.search(r'AUDIO_PCM_REFERENCE_PASS checks=(\d+) hardware=0', output)
    if not match:
        raise ValueError('Missing actual reference execution marker')
    json_lines = [line for line in output.splitlines() if line.startswith('{')]
    if len(json_lines) != 1:
        raise ValueError('Unexpected reference JSON count')
    formatted = json.loads(json_lines[0])
    expected = {'hardwareSource': False, 'code': 0, 'completed': True, 'handleReleased': True, 'canariesValid': True,
                'toneBlocks': 96, 'toneFrames': 24576, 'submittedBlocks': 98, 'submittedFrames': 25088,
                'silenceBlocks': 2, 'drainCalls': 98, 'outputErrors': 0, 'audioOutPcmSubmitted': False,
                'audibleToneConfirmed': False, 'javaOpenALVerified': False, 'nativePlay': False}
    for key, value in expected.items():
        if type(formatted.get(key)) != type(value) or formatted[key] != value:
            raise ValueError('Reference output mismatch '+key)
    for row in inputs.values():
        with Path(row['path']).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != row['sha256']:
                raise ValueError('Input changed '+row['path'])
    report = {'schema': 1, 'status': 'passed_typed_sdk_pcm_reference_and_strict_linked_orbis', 'outputDirectory': str(out),
              'inputs': list(inputs.values()), 'commands': commands, 'checks': int(match[1]), 'objects': objects,
              'strictLink': strict_row, 'formattedReference': formatted,
              'productionPcmAdapterExecuted': True, 'typedSdkFirmwareResponsesSupplied': True,
              'realThreadOwnershipTested': True, 'canaryAndPendingBufferLifetimeTested': True,
              'failureAndCleanupTested': True, 'automaticToneGenerated': True, 'consoleTested': False,
              'audioOutPcmSubmitted': False, 'audibleToneConfirmed': False, 'javaOpenALVerified': False, 'nativePlay': False,
              'scope': 'Actual original PCM adapter/probe with supplied typed OpenOrbis firmware responses: S16 stereo48000Hz '
                       '256-frame copy/padding/silence, actual thread ownership, open/output/wait/close errors, pending buffer retention, '
                       'canaries, repeated lifecycle and bounded automatic tone. Orbis objects strictly link to public AudioOut/Sysmodule '
                       'imports. No console audio, audible tone, OpenAL Java or gameplay evidence.'}
    data = json.dumps(report, indent=2)+'\n'
    (out/'reference-report.json').write_text(data)
    target = ROOT/'artifacts/audio-pcm-reference.json'
    target.write_text(data)
    print(json.dumps({'status': report['status'], 'checks': report['checks'], 'report': str(target)}))


if __name__ == '__main__':
    main()
