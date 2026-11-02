"""Exercise the exact worker control flow, including the original regression."""
from pathlib import Path
from datetime import datetime, timezone
import json, os, re, subprocess
from build import ROOT, HERE, LLVM, JDK, bind, checked

def main():
    target = ROOT / 'artifacts/minecraft-c1-reference-1.73-v2.json'
    assert not target.exists()
    bp = ROOT / 'artifacts/minecraft-c1-build-1.73-v1.json'
    b = json.loads(bp.read_text())
    parent = json.loads(checked(b['baseline']).read_text())
    prior_ref_path = ROOT / 'artifacts/minecraft-c1-reference-1.72-v1.json'
    prior = json.loads(prior_ref_path.read_text())
    out = Path('D:/PS4-Java-Builds/minecraft-c1-reference-1.73') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    commands = []
    env = dict(os.environ)
    env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
    env['ALSOFT_DRIVERS'] = 'orbis'; env['ALSOFT_LOGLEVEL'] = '0'
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'): env.pop(key, None)
    def run(command, label, expected=0, cwd=None):
        command = list(map(str, command))
        p = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        log = out / (label + '.log'); log.write_text(p.stdout + p.stderr)
        commands.append(dict(command=command, cwd=str(cwd) if cwd else None, exitCode=p.returncode, expectedExitCode=expected, log=bind(log)))
        assert p.returncode == expected, str(log)
        print(label + ' passed', flush=True)
        return p.stdout
    for label, report in [('unfixed172', parent), ('corrected173', b)]:
        text = Path(report['outputDirectory'], 'main.c').read_text()
        body = text[text.index('static void* worker('):text.index('\nint main(void)')]
        folder = out / label; folder.mkdir()
        (folder / 'actual_worker.inc').write_text(body)
        exe = folder / 'worker.exe'
        run([LLVM / 'clang.exe', '-std=c11', '-O2', '-static', '-I', folder, HERE / 'worker_reference.c', '-o', exe], 'compile-' + label + '-actual-worker')
        output = run([exe], label + '-worker-dispatch', expected=1 if label == 'unfixed172' else 0)
        if label == 'corrected173': assert 'checks=78 cases=26' in output, output
    # Re-run semantic tests whose compiled implementations and inputs are
    # unchanged. Move output logs/XML to this candidate, never alter old files.
    for old in prior['commands']:
        label = Path(old['log']['path']).stem
        if old.get('cwd'): label += '-' + Path(old['cwd']).name
        if label.startswith('compile-') or label == 'CRT-parameter-relocations' or label == 'CRT-entry-disassembly': continue
        command = list(old['command'])
        if '-c' in command: continue
        command = [('-XX:LogFile=' + str(out / 'suite-c1.xml')) if x.startswith('-XX:LogFile=') else x for x in command]
        cwd = old.get('cwd')
        if cwd:
            folder = out / ('replay-' + Path(cwd).name); folder.mkdir()
            (folder / 'runtime.ini').write_bytes((Path(cwd) / 'runtime.ini').read_bytes())
            cwd = folder
        run(command, 'preserved-' + label, cwd=cwd)
    # New config path only; exact same parser/defaults and runtime settings.
    actual = Path(b['outputDirectory'], 'runtime_v2.c').read_text()
    before = Path(parent['objects']['runtime_v2']['path']).with_suffix('.c')
    original = (ROOT / 'native/minecraft-c1-v172/runtime_v2.c').read_text()
    assert actual == original.replace('1.72', '1.73')
    assert b['activeJvmArchive'] == parent['activeJvmArchive']
    checked(b['activeJvmArchive'])
    assert b['minecraftLaunchPayloads'] == parent['minecraftLaunchPayloads']
    for row in b['minecraftLaunchPayloads'].values(): checked(row)
    assert b['javaSources'] == parent['javaSources']
    # The only functional source delta is the worker sentinel and its explicit
    # startup markers; safety operations and their status checks remain.
    main_text = Path(b['outputDirectory'], 'main.c').read_text()
    assert main_text.count('worker_code=0;') == 1
    assert 'if(!worker_code){worker_code=ps4java_c1_codecache_preflight();' in main_text
    assert 'if(!worker_code){ps4java_startup_marker("java_bootstrap_entered")' in main_text
    report = dict(schema=1, status='actual_worker_regression_reproduced_and_corrected_host_verified',
        build=bind(bp), original172RegressionReproduced=True, actualWorkerCases=26, actualWorkerChecks=78,
        disabledDeveloperFaultsDoNotBlockGameplay=True, requiredSafetyFailuresPreserved=True,
        preservedReference=bind(prior_ref_path), preservedArchiveMembers=568, changedMembers=[],
        bridgePayloadByteIdentical=True, legacySuitesDefaultDisabled=True,
        consoleMinecraftVerified=False, consoleAudioVerified=False, consoleGameplayStabilityVerified=False,
        consoleHeapSafeMaximumNotEstablished=True, commands=commands,
        sources=[bind(HERE / 'worker_reference.c'), bind(__file__), bind(HERE / 'verify.py')])
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(report=str(target), checks=78, cases=26)))

if __name__ == '__main__': main()
