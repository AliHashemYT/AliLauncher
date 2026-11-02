"""Negative-only receipt checks; no fabricated hardware success is accepted."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('stb_pcm_receipt', Path(__file__).with_name('record-console-1.41.py'))
r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)

def main():
    inputs, results = {}, []
    def bind(path):
        row = r.binding(path); inputs[row['path']] = row; return row
    bind(__file__)
    validator = bind(Path(__file__).with_name('record-console-1.41.py'))
    bind(ROOT / 'native/lwjgl/glfw/devices/record-console-1.39.py')
    bind(ROOT / 'native/libnio/record-console.py')
    bind(ROOT / 'scripts/preserve-ps4-diagnostic.py')
    runner_path = ROOT / 'artifacts/stb-java-runner-build.json'
    audio_path = ROOT / 'artifacts/audio-pcm-reference-1.41.json'
    runner_binding, audio_binding = bind(runner_path), bind(audio_path)
    runner, audio_ref = r.read(runner_path), r.read(audio_path)
    # The PCM template comes from the typed PC reference. Source flags below
    # construct rejection cases only. The complete template is never accepted.
    audio = deepcopy(audio_ref['formattedReference'])
    audio['hardwareSource'] = True; audio['audioOutPcmSubmitted'] = True
    stb = {'code': 0, 'stage': 6, 'exceptionStage': 0, 'exceptionType': '', 'inputVerified': True,
           'localFramePushed': True, 'localFramePopped': True, 'exceptionCleared': False,
           'callAttempted': True, 'callReturned': True, 'result': 255,
           'jarBytes': runner['fixtureJar']['bytes'], 'jarSha256': runner['fixtureJar']['sha256'],
           'javaStbVerified': True, 'truetypeGlyphRenderingVerified': False, 'controllerEventsVerified': False,
           'videoOutPresented': False, 'completeLwjglRuntime': False, 'nativePlay': False}
    def reject(name, callback):
        try:
            callback()
        except (ValueError, TypeError, KeyError, FileNotFoundError):
            results.append({'case': name, 'rejected': True})
            return
        raise ValueError('Malformed receipt accepted: '+name)
    for label, template, callback in (
            ('stb', stb, lambda value: r.validate_stb(value, runner)),
            ('pcm', audio, r.validate_audio)):
        reject(label+'-absent', lambda callback=callback: callback(None))
        reject(label+'-array', lambda callback=callback: callback([]))
        for key, value in template.items():
            altered = deepcopy(template); del altered[key]
            reject(label+'-missing-'+key, lambda v=altered, callback=callback: callback(v))
            altered = deepcopy(template); altered[key] = None
            reject(label+'-null-'+key, lambda v=altered, callback=callback: callback(v))
            altered = deepcopy(template)
            if type(value) is bool:
                altered[key] = not value
            elif type(value) is int:
                if key == 'requestedUserId': altered[key] = 1 << 31
                else: altered[key] = -1 if key in ('initCode','nativeHandleCode','writeCode','drainCode','nativeCloseCode') else value + 1
            else:
                altered[key] = value + 'INVALID'
            reject(label+'-altered-'+key, lambda v=altered, callback=callback: callback(v))
            if type(value) in (bool, int):
                altered = deepcopy(template); altered[key] = int(value) if type(value) is bool else bool(value)
                reject(label+'-wrong-type-'+key, lambda v=altered, callback=callback: callback(v))
    for code in (False, '0', 0x8026000E):
        altered = deepcopy(audio); altered['initCode'] = code
        reject('pcm-invalid-init-'+str(code), lambda v=altered: r.validate_audio(v))
    for value in (-2147483648, 2049, 65535):
        altered = deepcopy(audio); altered['peakSample'] = value
        reject('pcm-invalid-peak-'+str(value), lambda v=altered: r.validate_audio(v))
    if len(results) < 80:
        raise ValueError('Insufficient receipt rejection coverage')
    for row in inputs.values():
        if r.binding(row['path']) != row:
            raise ValueError('Changed receipt test input')
    report = {'schema': 1, 'status': 'passed_negative_only_stb_pcm_receipt_schema', 'inputs': list(inputs.values()),
              'validator': validator, 'runnerBuild': runner_binding, 'audioReference': audio_binding,
              'checks': len(results), 'results': results, 'hardwarePositiveAccepted': False,
              'newConsoleExecution': False, 'inputTestRepeated': False, 'consoleTested': False,
              'javaStbVerified': False, 'audioOutPcmSubmitted': False, 'javaOpenALVerified': False, 'nativePlay': False,
              'scope': 'Missing, malformed, type-confused, partial, failing and out-of-scope STB/PCM outputs rejected. '
                       'No fabricated full hardware output is accepted; real console evidence requires delivered frozen inputs and exact retained FTP run.'}
    target = ROOT / 'artifacts/stb-pcm-receipt-schema-reference-1.41.json'
    target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'checks': len(results)}))

if __name__ == '__main__':
    main()
