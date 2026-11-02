"""Check and freeze the GLFW package, upload/read back only; manual console use."""
import argparse
from datetime import datetime, timezone
from ftplib import FTP, error_perm
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('preserve', ROOT/'scripts/preserve-ps4-diagnostic.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def binding(path): return {'path':str(Path(path).resolve()), 'sha256':p.digest(path)}
def verify(row):
    p.require(binding(row['path'])['sha256'] == row['sha256'], 'Changed input '+row['path'])
    if 'bytes' in row:
        p.require(Path(row['path']).stat().st_size == row['bytes'], 'Changed fixture length')

def validate():
    candidate_path = ROOT/'artifacts/diagnostic-1.35-candidate.json'
    emulator_path = ROOT/'artifacts/diagnostic-1.35-emulator-reference.json'
    candidate, emulator = read(candidate_path), read(emulator_path)
    p.require(candidate['appVersion'] == '1.35' and candidate['status'] == 'built_and_structurally_validated' and
              emulator['status'] == 'passed_emulator_guard_checks' and emulator['checksPassed'] == 95 and
              emulator['packageCandidateReport'] == binding(candidate_path) and emulator['package'] == candidate['package'],
              'Package/emulator identity mismatch')
    for report in (candidate, emulator):
        for row in report['inputs']: verify(row)
    for key in ('runnerBuild','runnerReference','buildEvidence','runtimeCandidateBuild','runtimeImage','baselineCandidate','fixtureJar'):
        verify(candidate[key])
    runner = read(candidate['runnerBuild']['path'])
    reference = read(candidate['runnerReference']['path'])
    build = read(candidate['buildEvidence']['path'])
    runtime = read(candidate['runtimeCandidateBuild']['path'])
    baseline = read(candidate['baselineCandidate']['path'])
    p.require(reference['buildReport'] == candidate['runnerBuild'] and reference['status'] == 'passed_desktop_jni_glfw_runner' and
              reference['casesPassed'] == 7 and reference['checks'] >= 102 and reference['actualResult'] == 511 and
              reference['productionJavaGlfwWorkerExecuted'] is True and reference['realJniRunnerExecuted'] is True and
              reference['injectedSuccessJava'] is False and reference['actualCreateCode'] == 0 and reference['actualDestroyCode'] == 0,
              'Incomplete real Java/JNI GLFW reference')
    p.require(build['appVersion'] == '1.35' and build['glfwRunnerBuild'] == runner and build['glfwRunnerReference'] == reference and
              build['actualGlfwRuntimeBuild'] == runtime and runtime['staticBindings'] == 4054 and
              runtime['preservedVmMembers'] == 503 and runtime['baselineBindingsPreserved'] == 4050 and
              build['actualRuntimeImage'] == runtime['runtimeImage'] and
              build['mainInputs']['source'] == candidate['mainSource']['path'] and
              build['mainInputs']['sourceSha256'] == candidate['mainSource']['sha256'] and
              build['zeroInputs']['source'] == runner['generatedBootstrap']['path'] and
              build['zeroInputs']['sourceSha256'] == runner['generatedBootstrap']['sha256'],
              'Actual linked/compiled GLFW input mismatch')
    stage = Path(candidate['directory'])/'package'
    p.require(candidate['fixtureJar'] == runner['fixtureJar'], 'GLFW fixture source mismatch')
    for row, name in [(candidate['fixtureJar'],'lwjgl-orbis-glfw-3.3.1.jar'),
                      (baseline['coreJar'],'lwjgl-orbis-core-3.3.1.jar'),
                      (baseline['glJar'],'lwjgl-opengl-3.3.1.jar'),
                      (baseline['probeJar'],'ps4-java-opengl-probe.jar'),
                      (runtime['runtimeImage'],'lib/modules')]:
        verify(row)
        file = stage/'runtime'/name
        p.require(p.digest(file) == row['sha256'] and file.stat().st_size == row['bytes'], 'Staged fixture mismatch '+name)
    commands = [json.loads(line) for line in (Path(candidate['directory'])/'build-commands.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    link = next(row for row in reversed(commands) if row.get('program','').endswith('ld.lld.exe'))['arguments']
    for row in (runtime['hotspotArchive'],runtime['tableObject'],runtime['providerObject'],runtime['inputObject'],
                runtime['nativeGlfwArchive'],*runner['objects'][:2]):
        p.require(link.count(row['path']) == 1, 'Actual GLFW link input missing/duplicated: '+row['path'])
        verify(row)
    verify(emulator['runReport'])
    run = read(emulator['runReport']['path'])
    p.require(run['status'] == 'passed' and len(run['checks']) == 95 and all(v is True for v in run['checks'].values()) and
              run['naturalExit'] is True and run['exitCode'] == 0, 'Incomplete emulator gate')
    for report in (candidate, runner, runtime, reference):
        p.require(report['consoleTested'] is False and report['javaGlfwVerified'] is False and report['nativePlay'] is False,
                  'Premature hardware/gameplay claim')
    p.require(build['controllerEventsVerified'] is False, 'Premature physical controller claim')
    package = Path(candidate['package']['path'])
    verify(candidate['package'])
    p.require(package.stat().st_size == candidate['packageBytes'], 'Package length mismatch')
    return candidate, emulator, package

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',default='192.168.1.18')
    parser.add_argument('--port',type=int,default=2121)
    parser.add_argument('--validate-only',action='store_true')
    args = parser.parse_args()
    candidate, emulator, package = validate()
    if args.validate_only:
        print('JAVA_GLFW_CONSOLE_CANDIDATE_VALID'); return
    remote = '/data/pkg/PS4-Java-Diagnostics-1.35.pkg'
    target = ROOT/'artifacts/diagnostic-1.35-delivery.json'
    if target.exists(): raise ValueError('Delivery already recorded')
    receipt = {'schema':1,'appVersion':'1.35','endpoint':args.host+':'+str(args.port),'local':str(package),'remote':remote,
               'sha256':candidate['package']['sha256'],'bytes':candidate['packageBytes'],
               'scope':'Own package upload/readback only; manual install/launch','consoleStartupVerified':False}
    with FTP(timeout=20) as ftp:
        ftp.connect(args.host,args.port); ftp.login(); ftp.voidcmd('TYPE I'); ftp.cwd('/data/pkg')
        name = Path(remote).name
        if name in {Path(item).name for item in ftp.nlst()}: raise ValueError('Refusing to overwrite '+remote)
        try: existing = ftp.size(name)
        except error_perm as error:
            if not str(error).startswith('550'): raise
            existing = None
        if existing is not None: raise ValueError('Refusing to overwrite '+remote)
        with package.open('rb') as stream: ftp.storbinary('STOR '+name,stream,blocksize=65536)
        digest = hashlib.sha256(); received = 0
        def consume(chunk):
            nonlocal received
            received += len(chunk)
            if received > receipt['bytes']: raise ValueError('Oversized readback')
            digest.update(chunk)
        ftp.retrbinary('RETR '+name,consume,blocksize=65536)
        p.require(received == receipt['bytes'] and digest.hexdigest() == receipt['sha256'], 'Upload/readback mismatch')
        receipt['status'] = 'uploaded_and_readback_verified'
    upload = ROOT/'artifacts'/('ftp-package-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'-1.35.json')
    upload.write_text(json.dumps(receipt,indent=2)+'\n')
    delivery = {'schema':1,'appVersion':'1.35','package':str(package),'packageSha256':receipt['sha256'],
                'packageBytes':receipt['bytes'],'remote':remote,'transferVerified':True,'buildEvidence':candidate['buildEvidence'],
                'uploadReceipt':binding(upload),'emulatorReport':emulator['runReport'],
                'runnerBuild':candidate['runnerBuild'],'runnerReference':candidate['runnerReference'],
                'runtimeCandidateBuild':candidate['runtimeCandidateBuild'],'consoleStartupVerified':False,
                'javaExecutedOnPs4':False,'javaGlfwVerified':False,'nativePlay':False}
    target.write_text(json.dumps(delivery,indent=2)+'\n')
    inputs, index, destination = p.prepare(target,'1.35')
    for row in (candidate['runnerBuild'],candidate['runnerReference'],candidate['runtimeCandidateBuild'],
                binding(ROOT/'artifacts/diagnostic-1.35-candidate.json'),binding(ROOT/'artifacts/diagnostic-1.35-emulator-reference.json'),binding(__file__)):
        inputs.bind(row['path'],row['sha256'],expand=Path(row['path']).suffix == '.json')
    index_path = p.freeze(inputs,index,destination)
    print(json.dumps({'status':receipt['status'],'remote':remote,'sha256':receipt['sha256'],'preservationIndex':str(index_path)}))

if __name__ == '__main__': main()
