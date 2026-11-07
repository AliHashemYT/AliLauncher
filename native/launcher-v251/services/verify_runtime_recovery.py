"""AliLauncher — created and maintained by AliHashemYT. Isolated service host/sparse-image tests."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, subprocess,sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).parent
JDK = ROOT / '.deps/jdk-17.0.16+8/bin'
sys.path.insert(0,str(ROOT/'native/runtime-next251'))
from dependencies import xz_jar,LOCK as RUNTIME_LOCK


def bind(path):
    p = Path(path).resolve()
    with p.open('rb') as stream:
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(p), bytes=p.stat().st_size, sha256=sha)


def main():
    out = Path('G:/OrbisCraft-Builds/runtime-recovery251') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    base = Path('G:/OrbisCraft-Builds/dev234/build-001/build.json')
    receipt = json.loads(base.read_text(encoding='utf-8'))
    jar = Path(receipt['observerJar']['path'])
    assert bind(jar) == receipt['observerJar']
    env = dict(os.environ)
    for key in ['JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH']:
        env.pop(key, None)
    commands = []

    def run(command, label):
        command = list(map(str, command))
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf8', errors='replace', timeout=120)
        log = out / (label + '.log')
        log.write_bytes((result.stdout + result.stderr).encode('utf8'))
        commands.append(dict(command=command, exitCode=result.returncode, log=bind(log)))
        print(label, result.returncode, flush=True)
        if result.returncode:
            print(result.stdout + result.stderr)
            raise SystemExit(result.returncode)
        return result.stdout

    sources = [HERE/name for name in ['CrashPreview.java','RuntimeCatalog.java','NativeRuntimeInstaller.java','SafeRuntimeTar.java']]
    reference = HERE / 'RuntimeRecoveryReference.java'
    run([JDK/'javac.exe', '-encoding', 'UTF-8', '-cp', str(jar)+';'+str(xz_jar()), '-d', out/'host', *sources, reference], 'compile-host')
    (out/'host/org/ps4java/services/native-runtimes.json').write_bytes(RUNTIME_LOCK.read_bytes())
    output = run([JDK/'java.exe', '-Xverify:all', '-Xmx128m', '-cp', str(out/'host')+';'+str(jar)+';'+str(xz_jar()), 'org.ps4java.services.RuntimeRecoveryReference', out/'fixtures'], 'execute-runtime-recovery-reference')
    summary = json.loads(output.strip().splitlines()[-1])
    assert summary['status'] == 'PC_REFERENCE_PASSED_NOT_PS4'
    image = json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf8'))
    run([JDK/'javac.exe', '-encoding', 'UTF-8', '--system', 'none', '--module-path', Path(image['outputDirectory'])/'jmods', '-cp', str(jar)+';'+str(xz_jar()), '-XDstringConcat=inline', '-d', out/'native', *sources], 'compile-actual-sparse-java17-image')
    target = ROOT/'artifacts/alilauncher-runtime-recovery251-reference-v1.json'
    target.write_bytes((json.dumps(dict(schema=1, status=summary['status'], summary=summary, outputDirectory=str(out), sources=[bind(p) for p in [*sources, reference, Path(__file__)]], baselineJar=bind(jar), commands=commands, physicalPS4Tested=False, runtimeDownloadsEnabled=True, networkSharingImplemented=False, limitations=['Local sanitized preview/export requires user review; arbitrary personal data cannot be guaranteed removed.', 'Downloaded native Java21/25 activation still requires native loader/JNI integration and physical verification.']), indent=2)+'\n').encode('utf8'))
    print(target)


if __name__ == '__main__':
    main()
