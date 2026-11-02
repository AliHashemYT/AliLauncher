"""Correct only the native AudioOut route in a private 1.40 derivative."""
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('audio_package_tools', ROOT / 'native/libnio/build.py')
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
def quote(value): return "'"+str(value).replace("'", "''")+"'"
def once(text, old, new):
    if text.count(old) != 1: raise ValueError('Unexpected audio package anchor: '+old)
    return text.replace(old, new)

def main():
    out = Path('D:/PS4-Java-Builds/diagnostics-1.41')
    if out.exists(): raise ValueError('Preserve existing1.41 build')
    inputs = {}
    def bind(path, sha=None):
        key = str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256'] != sha: raise ValueError('Conflicting package binding '+key)
            return inputs[key]
        row = b.binding(path, sha); inputs[key] = row; return row
    def read(path): bind(path); return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    bind(__file__)
    prior_path = ROOT / 'artifacts/diagnostic-1.40-candidate.json'
    prior = read(prior_path)
    old_audio = read(prior['audioReference']['path'])
    audio_path = ROOT / 'artifacts/audio-pcm-reference-1.41.json'
    audio = read(audio_path)
    audio_source_path = ROOT / 'artifacts/audio-source-reference-1.41.json'
    audio_source = read(audio_source_path)
    if audio['status'] != 'passed_typed_sdk_pcm_reference_and_strict_linked_orbis' or audio['checks'] < 2149 or len(audio['objects']) != 2:
        raise ValueError('New typed audio reference missing')
    for report in (prior, audio, audio_source):
        for row in report['inputs']: bind(row['path'], row['sha256'])
    frozen_path = Path(prior['directory']) / 'preserved-inputs/index.json'
    frozen = read(frozen_path)
    if frozen['packageSha256'] != prior['package']['sha256']: raise ValueError('Missing1.40 preservation')
    partial_path = ROOT / 'artifacts/console-launch-1.40-stb-pass-audio-failed.json'
    partial = read(partial_path)
    if partial['status'] != 'passed_console_java_stb_audio_open_failed' or partial['stbResult'] != 255 or partial['audioOpenCode'] != -2137325567 or partial['cleanExitUserConfirmed'] is not True:
        raise ValueError('Exact observed console audio failure missing')
    bind(prior['mainSource']['path'], prior['mainSource']['sha256'])
    main = Path(prior['mainSource']['path']).read_text()
    main = once(main, '#define PS4JAVA_APP_VERSION "1.40"', '#define PS4JAVA_APP_VERSION "1.41"')
    source = out / 'main_java_stb_audio.cpp'
    bind(prior['generatedBuilder']['path'], prior['generatedBuilder']['sha256'])
    script = Path(prior['generatedBuilder']['path']).read_text().replace(quote(prior['mainSource']['path']), quote(source))
    script = once(script, "'-I',"+quote(ROOT / 'native/audio'), "'-I',"+quote(ROOT / 'native/audio/v141'))
    for old, new in zip(old_audio['objects'], audio['objects']): script = once(script, quote(old['path']), quote(new['path']))
    script = once(script, quote(prior['audioReference']['path']), quote(audio_path))
    script = once(script, quote(prior['audioSourceReference']['path']), quote(audio_source_path))
    script = once(script, "if($NioMetadataProbe) { $appVersion='1.40' }", "if($NioMetadataProbe) { $appVersion='1.41' }")
    script = once(script, quote(Path(prior['directory']) / 'build-commands.jsonl'), quote(out / 'build-commands.jsonl'))
    old_verifier = Path(prior['directory']) / 'verify-ps4-artifacts-1.40.py'
    bind(old_verifier)
    text = old_verifier.read_text().replace("'1.40'", "'1.40','1.41'").replace("'01.40'", "'01.40','01.41'")
    text = text.replace("if sfo['APP_VER'] == '01.40','01.41':", "if sfo['APP_VER'] in ('01.40','01.41'):")
    verifier = out / 'verify-ps4-artifacts-1.41.py'
    script = once(script, quote(old_verifier), quote(verifier))
    scope = next(line for line in script.splitlines() if "$report['derivativeScope']=" in line)
    script = once(script, scope, "    $report['derivativeScope']='1.41 corrects only the native AudioOut user route based on1.40 hardware failure. Java/STB/software frame and previousUSB probes stay preserved; no keyboard/mouse exercise. System-user PCM output awaits hardware evidence. OpenAL/GPU/gameplay remain unavailable.'")
    script = once(script, "    $report['javaOpenALVerified']=$false", "    $report['javaOpenALVerified']=$false\n    $report['priorAudioFailure']=Get-Content -LiteralPath "+quote(partial_path)+' -Raw | ConvertFrom-Json')
    builder = out / 'build-console-1.41.ps1'
    compile(text, str(verifier), 'exec')
    out.mkdir(); source.write_text(main); verifier.write_text(text); builder.write_text(script)
    for path in (source, verifier, builder): bind(path)
    proc = subprocess.run(['pwsh', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(builder), '-NioMetadataProbe', '-OutputDirectory', str(out)], capture_output=True, text=True, errors='replace', timeout=600)
    (out / 'build.log').write_text(proc.stdout+proc.stderr)
    if proc.returncode: raise ValueError('1.41 build failed: '+str(out / 'build.log'))
    evidence_path = out / 'build-evidence.json'; evidence = read(evidence_path)
    if evidence['appVersion'] != '1.41' or evidence['packageValidation'] != 'passed': raise ValueError('1.41 structural validation failed')
    package = out / evidence['pkg']; bind(package, evidence['sha256']); bind(out / 'build-commands.jsonl')
    for row in inputs.values(): b.binding(row['path'], row['sha256'])
    report = {**prior, 'appVersion': '1.41', 'directory': str(out), 'inputs': list(inputs.values()),
              'package': b.binding(package), 'packageBytes': package.stat().st_size, 'buildEvidence': b.binding(evidence_path),
              'mainSource': b.binding(source), 'generatedBuilder': b.binding(builder), 'baselineCandidate': b.binding(prior_path),
              'baselinePreservationIndex': b.binding(frozen_path), 'previousAudioReference': prior['audioReference'],
              'audioReference': b.binding(audio_path), 'audioSourceReference': b.binding(audio_source_path),
              'previousAudioSourceReference': prior['audioSourceReference'], 'priorAudioFailure': b.binding(partial_path),
              'audioOutPcmSubmitted': False, 'javaOpenALVerified': False, 'physicalInputRetested': False}
    data = json.dumps(report, indent=2)+'\n'; (out / 'candidate-package-report.json').write_text(data)
    (ROOT / 'artifacts/diagnostic-1.41-candidate.json').write_text(data)
    print(json.dumps({'status': report['status'], 'sha256': evidence['sha256'], 'package': str(package)}))

if __name__ == '__main__': main()
