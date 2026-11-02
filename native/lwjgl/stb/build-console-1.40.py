"""Derive a private STB/PCM diagnostic from the verified frame package."""
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('stb_package_tools', ROOT / 'native/libnio/build.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

def quote(value):
    return "'" + str(value).replace("'", "''") + "'"

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected 1.40 package anchor: ' + old)
    return text.replace(old, new)

def main():
    out = Path('D:/PS4-Java-Builds/diagnostics-1.40')
    if out.exists():
        raise ValueError('Preserve existing 1.40 output')
    inputs = {}
    def bind(path, sha=None):
        key = str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256'] != sha:
                raise ValueError('Conflicting package input: ' + key)
            return inputs[key]
        row = b.binding(path, sha)
        inputs[key] = row
        return row
    def read(path):
        bind(path)
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))

    bind(__file__)
    prior_path = ROOT / 'artifacts/diagnostic-1.39-candidate.json'
    prior = read(prior_path)
    old_runner = read(prior['javaFrameRunnerBuild']['path'])
    old_runtime = read(prior['javaFrameRuntimeBuild']['path'])
    reports = {}
    filenames = {
        'stbRunnerBuild': 'stb-java-runner-build.json', 'stbRunnerReference': 'stb-java-runner-reference.json',
        'stbRuntimeBuild': 'openjdk-zero-stb-candidate.json', 'stbRegistryReference': 'openjdk-zero-stb-registry-reference.json',
        'stbJavaBuild': 'stb-java-build.json', 'stbJavaReference': 'stb-java-reference.json',
        'stbNativeBuild': 'stb-native-build.json', 'audioReference': 'audio-pcm-reference.json',
        'audioSourceReference': 'audio-source-reference.json', 'stbSameVmReference': 'stb-same-vm-reference.json'
    }
    paths = {key: ROOT / 'artifacts' / name for key, name in filenames.items()}
    for key, path in paths.items():
        reports[key] = read(path)
    runner, ref, runtime, java = [reports[key] for key in ('stbRunnerBuild', 'stbRunnerReference', 'stbRuntimeBuild', 'stbJavaBuild')]
    audio, java_ref, registry = [reports[key] for key in ('audioReference', 'stbJavaReference', 'stbRegistryReference')]
    if (ref['buildReport'] != bind(paths['stbRunnerBuild']) or ref['actualResult'] != 255 or
            ref['actualCreateCode'] != 0 or ref['actualDestroyCode'] != 0 or ref['injectedSuccessJava'] is not False):
        raise ValueError('Actual STB JNI runner reference missing')
    if (java_ref['actualResult'] != 255 or java_ref['checks'] < 648 or java_ref['injectedSuccessJava'] is not False or
            runtime['staticBindings'] != 4276 or runtime['baselineBindingsPreserved'] != 4060 or
            runtime['preservedVmMembers'] != 503 or runtime['registryCapacity'] != 8192 or
            registry['staticBindingsVerified'] != 4276 or registry['checks'] < 16662 or
            registry['candidateBuildReport'] != bind(paths['stbRuntimeBuild']) or
            audio['checks'] < 2149 or audio['consoleTested'] is not False or audio['javaOpenALVerified'] is not False):
        raise ValueError('STB/runtime/PCM reference requirements missing')
    if (runner['fixtureJar']['sha256'] != java_ref['fixtureJar']['sha256'] or
            any(runner[key][field] != java[key][field] for key in ('coreJar','stbJar') for field in ('sha256','bytes')) or
            java['changedCoreEntries'] != ['org/lwjgl/system/Library.class'] or not java['baselineCoreEntriesPreserved']):
        raise ValueError('STB/core loader fixture identity mismatch')
    for report in (prior, *reports.values()):
        for row in report.get('inputs', []):
            bind(row['path'], row['sha256'])
    frozen_path = Path(prior['directory']) / 'preserved-inputs/index.json'
    frozen = read(frozen_path)
    if frozen['packageSha256'] != prior['package']['sha256']:
        raise ValueError('Baseline frame package preservation missing')
    bind(prior['mainSource']['path'], prior['mainSource']['sha256'])
    main = Path(prior['mainSource']['path']).read_text()
    main = once(main, '#define PS4JAVA_APP_VERSION "1.39"', '#define PS4JAVA_APP_VERSION "1.40"')
    main = once(main, '#include "java_frame_runner.h"', '#include "java_frame_runner.h"\n#include "stb_runner.h"\n#include "audio_probe.h"\nPs4JavaAudioProbeReport audioReport{};')
    anchor = '    char frameJavaJson[2500];'
    emitter = '''    char stbJavaJson[2600],audioJson[2600];
    if(!ps4jvm_java_stb_format(&ps4jvm_java_stb_report,zeroReport.destroy_returned && zeroReport.destroy_code==0 && zeroReport.code==0,stbJavaJson,sizeof(stbJavaJson)))
        fprintf(file,",\\\"javaStb\\\":%s",stbJavaJson);
    else fprintf(file,",\\\"javaStb\\\":{\\\"status\\\":\\\"pending\\\",\\\"javaStbVerified\\\":false,\\\"nativePlay\\\":false}");
    if(!ps4java_audio_probe_format(&audioReport,audioJson,sizeof(audioJson))) fprintf(file,",\\\"audioPcm\\\":%s",audioJson);
    else fprintf(file,",\\\"audioPcm\\\":{\\\"audioOutPcmSubmitted\\\":false,\\\"audibleToneConfirmed\\\":false,\\\"javaOpenALVerified\\\":false,\\\"nativePlay\\\":false}");
'''
    main = once(main, anchor, emitter + anchor)
    anchor = '#ifdef PS4JAVA_RUNTIME_DEPENDENCIES\n    stage("runtime dependency libffi calls");'
    audio_call = '''#ifndef PS4JAVA_EMULATOR_SMOKE
    stage("automatic native PCM probe");
    log("audioPcm",ps4java_audio_probe(user,&audioReport,stage));
    writeReport("/data/ps4java/capabilities.json");
#else
    audioReport.code=ENODEV;
    stage("Audio PCM requires hardware - emulator does not submit audio");
#endif
'''
    main = once(main, anchor, audio_call + anchor)
    main = once(main, '"MINECRAFT PLAY LOCKED - AUDIO AND GAME PENDING"', '"MINECRAFT PLAY LOCKED - OPENAL AND GAME PENDING"')
    # Reuse the automatically selected frame page to expose new results; no USB exercise.
    anchor = '            text(pixels,70,345,"PREVIOUS KEYBOARD AND MOUSE TEST PRESERVED",0xffa8b7ce,2);'
    main = once(main, anchor, '''            snprintf(line,sizeof(line),"STB JAVA %d / 255 - PCM CODE %d",ps4jvm_java_stb_report.result,audioReport.code);
            text(pixels,70,330,line,0xffedf5ff,3);
            text(pixels,70,365,"PREVIOUS KEYBOARD AND MOUSE TEST PRESERVED",0xffa8b7ce,2);''')

    bind(prior['generatedBuilder']['path'], prior['generatedBuilder']['sha256'])
    script = Path(prior['generatedBuilder']['path']).read_text()
    source = out / 'main_java_stb_audio.cpp'
    script = script.replace(quote(prior['mainSource']['path']), quote(source))
    script = once(script, '$zeroSource=' + quote(old_runner['generatedBootstrap']['path']), '$zeroSource=' + quote(runner['generatedBootstrap']['path']))
    # Put new checksum headers before every historical runner include directory.
    script = once(script, "'-I',$OutputDirectory,'-I',$zeroBuild.directory", "'-I'," + quote(ROOT / 'native/lwjgl/stb') + ",'-I'," + quote(runner['outputDirectory']) + ",'-I',$OutputDirectory,'-I',$zeroBuild.directory")
    main_compile = next(line for line in script.splitlines() if 'Run-Checked $clang (' in line and quote(source) in line)
    script = once(script, main_compile, main_compile.replace("'-c'," + quote(source), "'-I'," + quote(ROOT / 'native/lwjgl/stb') + ",' -I'," + quote(ROOT / 'native/audio') + ",' -c'," + quote(source)).replace("' -I'", "'-I'").replace("' -c'", "'-c'"))
    for old, new in ((old_runtime['hotspotArchive'], runtime['hotspotArchive']), (old_runtime['tableObject'], runtime['tableObject'])):
        script = once(script, quote(old['path']), quote(new['path']))
    anchor = "$dependencyObjects+=@($zeroTarget,$zeroBuild.builtinTable.object,'--start-group',"
    script = once(script, anchor, anchor + quote(runtime['nativeStbArchive']['path']) + ',')
    # Keep STB and the VM/native dependencies in one static link group.
    additions = [*runner['objects'][:2], *audio['objects']]
    script = once(script, "$linkFlags = @('--eh-frame-hdr')", '$dependencyObjects=@(' + ','.join(quote(row['path']) for row in additions) + ')+$dependencyObjects\n' + "$linkFlags = @('--eh-frame-hdr')")
    script = once(script, "'-lSceKeyboard','-lSceMouse'", "'-lSceAudioOut','-lSceKeyboard','-lSceMouse'")
    script = once(script, quote(java['baselineCoreJar']['path']), quote(java['coreJar']['path']))
    script = once(script, "if($NioMetadataProbe) { $appVersion='1.39' }", "if($NioMetadataProbe) { $appVersion='1.40' }")
    anchor = " -Destination (Join-Path $stage 'runtime/ps4-java-frame-probe.jar')"
    script = once(script, anchor, anchor + '\n    Copy-Item -LiteralPath ' + quote(java['stbJar']['path']) + " -Destination (Join-Path $stage 'runtime/lwjgl-orbis-stb-3.3.1.jar')\n    Copy-Item -LiteralPath " + quote(runner['fixtureJar']['path']) + " -Destination (Join-Path $stage 'runtime/ps4-java-stb-probe.jar')")
    script = once(script, "runtime/ps4-java-input-probe.jar runtime/ps4-java-frame-probe.jar'", "runtime/ps4-java-input-probe.jar runtime/ps4-java-frame-probe.jar runtime/lwjgl-orbis-stb-3.3.1.jar runtime/ps4-java-stb-probe.jar'")
    old_verifier = Path(prior['directory']) / 'verify-ps4-artifacts-1.39.py'
    bind(old_verifier)
    text = old_verifier.read_text().replace("'1.39'", "'1.39','1.40'").replace("'01.39'", "'01.39','01.40'")
    text = once(text, "require(set(needed) in (expected, shell_exit_modules, hid_modules),", "require(set(needed) in (expected, shell_exit_modules, hid_modules, hid_modules | {'libSceAudioOut.prx'}),")
    text = text.replace("if sfo['APP_VER'] == '01.39','01.40':", "if sfo['APP_VER'] in ('01.39','01.40'):")
    line = next(line for line in text.splitlines() if "required.add('runtime/ps4-java-frame-probe.jar')" in line)
    text = once(text, line, line + "\n    if sfo['APP_VER'] == '01.40': required.update(('runtime/lwjgl-orbis-stb-3.3.1.jar','runtime/ps4-java-stb-probe.jar'))")
    verifier = out / 'verify-ps4-artifacts-1.40.py'
    script = once(script, quote(old_verifier), quote(verifier))
    script = once(script, quote(Path(prior['directory']) / 'build-commands.jsonl'), quote(out / 'build-commands.jsonl'))
    anchor = "    $report['videoOutPresented']=$false"
    record_reports = ''.join("\n    $report['" + key + "']=Get-Content -LiteralPath " + quote(path) + ' -Raw | ConvertFrom-Json' for key, path in paths.items())
    script = once(script, anchor, anchor + record_reports + "\n    $report['actualStbRuntimeBuild']=$report.stbRuntimeBuild\n    $report['actualCoreJar']=$report.stbJavaBuild.coreJar\n    $report['javaStbVerified']=$false\n    $report['audioOutPcmSubmitted']=$false\n    $report['javaOpenALVerified']=$false")
    scope = next(line for line in script.splitlines() if "$report['derivativeScope']=" in line)
    script = once(script, scope, "    $report['derivativeScope']='1.40 preserves the verified software frame runtime and appends complete STB JNI, real Java image/resize/packing probes and an automatic native PCM tone. Historical USB proof remains in1.38 without another exercise. Java STB/PCM console results await verification; OpenAL, GPU acceleration and gameplay remain unavailable.'")
    builder = out / 'build-console-1.40.ps1'
    compile(text, str(verifier), 'exec')
    out.mkdir()
    source.write_text(main); verifier.write_text(text); builder.write_text(script)
    for path in (source, verifier, builder):
        bind(path)
    proc = subprocess.run(['pwsh', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(builder), '-NioMetadataProbe', '-OutputDirectory', str(out)], capture_output=True, text=True, errors='replace', timeout=600)
    (out / 'build.log').write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise ValueError('1.40 build failed: ' + str(out / 'build.log'))
    evidence_path = out / 'build-evidence.json'
    evidence = read(evidence_path)
    if evidence['appVersion'] != '1.40' or evidence['packageValidation'] != 'passed':
        raise ValueError('STB/audio package validation failed')
    pkg = out / evidence['pkg']
    bind(pkg, evidence['sha256']); bind(out / 'build-commands.jsonl')
    for row in list(inputs.values()):
        b.binding(row['path'], row['sha256'])
    report = {**prior, 'appVersion': '1.40', 'directory': str(out), 'inputs': list(inputs.values()),
              'package': b.binding(pkg), 'packageBytes': pkg.stat().st_size, 'buildEvidence': b.binding(evidence_path),
              'mainSource': b.binding(source), 'generatedBuilder': b.binding(builder), 'baselineCandidate': b.binding(prior_path),
              'baselinePreservationIndex': b.binding(frozen_path), **{key: b.binding(path) for key, path in paths.items()},
              'stbFixtureJar': runner['fixtureJar'], 'stbJavaJar': java['stbJar'], 'newCoreJar': java['coreJar'],
              'javaStbVerified': False, 'audioOutPcmSubmitted': False, 'javaOpenALVerified': False, 'physicalInputRetested': False}
    data = json.dumps(report, indent=2) + '\n'
    (out / 'candidate-package-report.json').write_text(data)
    (ROOT / 'artifacts/diagnostic-1.40-candidate.json').write_text(data)
    print(json.dumps({'status': report['status'], 'package': str(pkg), 'sha256': evidence['sha256']}))

if __name__ == '__main__':
    main()
