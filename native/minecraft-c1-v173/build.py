"""Additive correction of the 1.72 normal-mode worker handoff."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, re, shlex, subprocess, uuid
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK = ROOT / '.deps/jdk-17.0.16+8/bin'

def bind(path):
    path = Path(path).resolve()
    with path.open('rb') as stream: digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def checked(row):
    assert bind(row['path']) == row, 'Changed input: ' + row['path']
    return Path(row['path'])

def main():
    target = ROOT / 'artifacts/minecraft-c1-build-1.73-v1.json'
    assert not target.exists()
    baseline = ROOT / 'artifacts/minecraft-c1-build-1.72-v3.json'
    base = json.loads(baseline.read_text())
    previous = Path(base['outputDirectory'])
    out = Path('D:/PS4-Java-Builds/minecraft-c1-1.73') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    build = str(uuid.uuid4())
    commands, sources, replacement = [], [], {}
    objects = dict(base['objects'])
    env = dict(os.environ)
    env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
    def transform(text):
        return text.replace(base['buildId'], build).replace('v172', 'v173').replace('1.72', '1.73')
    def run(command, label):
        command = list(map(str, command))
        actual = command
        if '-pie' in command:
            args = [x.replace('\\', '/') for x in command[1:]]
            rsp = out / (label + '.rsp')
            rsp.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args) + '\n')
            assert shlex.split(rsp.read_text()) == args
            actual = [command[0], '@' + str(rsp)]
        result = subprocess.run(actual, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
        log = out / (label + '.log'); log.write_text(result.stdout + result.stderr)
        commands.append(dict(command=command, exitCode=result.returncode, log=bind(log)))
        assert not result.returncode, str(log)
        print(label + ' passed', flush=True)
    for name in ('identity.h', 'minecraft_inputs.h', 'zero_probe_inputs.h', 'gpu_stb_core_inputs.h'):
        (out / name).write_text(transform((previous / name).read_text()))
    # Keep all actual VM, heap, native GPU, input and audio machine code intact.
    # Only version-bearing harness units and the worker control flow change.
    for row in base['sources']:
        source = checked(row)
        if source.suffix not in ('.c', '.cpp'): continue
        text = source.read_text()
        if not any(value in text for value in ('identity.h', 'v172', '1.72', base['buildId'])):
            sources.append(row); continue
        text = transform(text)
        if source.name == 'main.c':
            needle = 'else {if(ps4java_developer_mode()){worker_code=ps4java_gpu_probe(&native_result);'
            assert text.count(needle) == 1
            text = text.replace(needle, '''else {
        /* ECANCELED means not started. Entering either validated startup mode
         * must leave that sentinel before the optional developer workload. */
        worker_code=0;
        ps4java_startup_marker("worker_startup_entered");
        ps4java_gpu_trace("worker-startup-mode",ps4java_developer_mode()?1:0,0);
        if(ps4java_developer_mode()){worker_code=ps4java_gpu_probe(&native_result);''')
            text = text.replace('if(!worker_code)worker_code=ps4java_c1_codecache_preflight();',
                'if(!worker_code){worker_code=ps4java_c1_codecache_preflight();ps4java_gpu_trace("c1-codecache-preflight",0,worker_code);}')
            text = text.replace('if(!worker_code)worker_code=ps4java_gpu_java_probe();}',
                'if(!worker_code){ps4java_startup_marker("java_bootstrap_entered");ps4java_gpu_trace("java-bootstrap-entered",0,0);worker_code=ps4java_gpu_java_probe();}}')
        generated = out / source.name
        assert not generated.exists(), 'Duplicate source basename ' + source.name
        generated.write_text(text)
        command = list(next(c['command'] for c in base['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c') + 1] == str(source)))
        command[1:1] = ['-I', str(out)]
        command[command.index('-c') + 1] = str(generated)
        old_object = command[command.index('-o') + 1]
        obj = out / Path(old_object).name
        command[command.index('-o') + 1] = str(obj)
        run(command, 'compile-' + source.stem)
        replacement[old_object] = str(obj)
        keys = [key for key, value in objects.items() if value['path'] == old_object]
        assert len(keys) == 1, (old_object, keys)
        objects[keys[0]] = bind(obj)
        sources.append(bind(generated))
    # Retain source/header receipts needed by the unchanged VM object archive.
    sources += [row for row in base['sources'] if Path(row['path']).suffix == '.h']
    link = list(next(c['command'] for c in base['commands'] if '-pie' in c['command']))
    for old, new in replacement.items():
        assert link.count(old) == 1, old
        link[link.index(old)] = new
    link = [x for x in link if not x.startswith('--Map=')]
    elf = out / 'minecraft-c1.elf'
    link[link.index('-o') + 1] = str(elf)
    link.append('--Map=' + str(out / 'link.map'))
    run(link, 'strict-corrected-gameplay-link')
    assert bind(base['activeJvmArchive']['path']) == base['activeJvmArchive']
    for row in base['minecraftLaunchPayloads'].values(): checked(row)
    result = dict(base)
    result.update(status='normal_gameplay_worker_handoff_corrected_console_pending', appVersion='1.73',
        buildId=build, baseline=bind(baseline), outputDirectory=str(out), executable=bind(elf),
        objects=objects, metadataSource=bind(out / 'game_status.cpp'), metadataObject=objects['game_status'],
        sources=sources + [bind(__file__)], commands=commands, linkMap=bind(out / 'link.map'),
        parentCommandsRetainedInBaseline=True, archiveMemberCount=568, changedArchiveMembers=[],
        retainedMembersByteIdentical=base['retainedMembersByteIdentical'] + base['changedArchiveMembers'],
        prior172ResourceAudioAndRuntimeCodePreserved=True, originalSignedJarModified=False,
        workerHandoffFix=True, consoleTested=False, playableWorldVerifiedInThisCandidate=False)
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(report=str(target), buildId=build, elf=str(elf))))

if __name__ == '__main__': main()
