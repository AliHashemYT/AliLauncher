"""Recheck captured audio-open failure and reject altered report fields."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('partial_receipt', Path(__file__).with_name('record-partial-1.40.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def main():
    cap_path = ROOT / 'artifacts/console-ftp-20261013-135726-529091/capabilities.json'
    cap = json.loads(cap_path.read_text())
    audio = cap['probes']['audioPcm']
    m.validate_audio_open_failure(audio)
    results = []
    for key, value in audio.items():
        for mode in ('missing', 'wrong_type', 'altered'):
            altered = dict(audio)
            if mode == 'missing':
                del altered[key]
            elif mode == 'wrong_type':
                altered[key] = int(value) if type(value) is bool else str(value)
            elif type(value) is bool:
                altered[key] = not value
            elif type(value) is int:
                altered[key] = value + 1
            else:
                altered[key] = value + '!'
            try:
                m.validate_audio_open_failure(altered)
            except (ValueError, TypeError, KeyError):
                results.append({'case': key+'-'+mode, 'rejected': True})
            else:
                raise ValueError('Malformed observed failure accepted: '+key+' '+mode)
    inputs = [m.binding(Path(__file__).resolve()), m.binding(Path(m.__file__).resolve()), m.binding(cap_path)]
    report = {'schema': 1, 'status': 'passed_observed_audio_failure_receipt_checks', 'inputs': inputs,
              'observedFailureAccepted': True, 'checks': len(results)+1, 'results': results,
              'newConsoleExecution': False, 'audioOutPcmSubmitted': False, 'nativePlay': False,
              'scope': 'Actual captured AudioOut-open failure accepted; every missing, wrong-type and altered field rejected. '
                       'No new hardware test and no fake audio-success record.'}
    (ROOT / 'artifacts/stb-pcm-partial-schema-reference-1.40.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'checks': report['checks']}))

if __name__ == '__main__':
    main()
