"""Inspect the actual TLS ELF and preserve accepted EC/process-DNS routes."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, subprocess

ROOT = Path(__file__).resolve().parents[2]
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=digest)

def main():
    target = ROOT / 'artifacts/phase-final-reference-v154.json'
    assert not target.exists()
    oldp = ROOT / 'artifacts/gpu-java-window-build-1.53.json'
    newp = ROOT / 'artifacts/gpu-java-window-build-1.54.json'
    old, new = [json.loads(p.read_text()) for p in (oldp, newp)]
    inputs = [binding(__file__), binding(oldp), binding(newp)]
    commands = []
    out = Path('D:/PS4-Java-Builds/tls-final-reference-v154') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)

    def run(command, name):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True, errors='strict', timeout=60)
        assert result.returncode == 0, result.stderr
        log = out / (name + '.log')
        log.write_text(result.stdout + result.stderr)
        inputs.append(binding(log))
        commands.append(dict(command=command, exitCode=0, log=binding(log)))
        return result.stdout

    imports = []
    for index, session in enumerate((old, new)):
        assert binding(session['executable']['path']) == session['executable']
        inputs.append(session['executable'])
        listing = run([LLVM / 'llvm-nm.exe', '--undefined-only', session['executable']['path']], 'imports-' + str(index))
        imports.append(set(re.findall(r'^\s*[Uw]\s+(\S+)$', listing, re.M)))
    assert imports[0] == imports[1]
    assert not any(name.startswith('sceNetSet') or name == 'sceNetTerm' for name in imports[1])
    routes = [
        ('Java_java_net_Inet4AddressImpl_lookupAllHostAddr', '__wrap_getaddrinfo'),
        ('__get_resolv_conf', '__wrap_sceNetGetDnsInfo'),
        ('__wrap_getaddrinfo', 'getaddrinfo'),
        ('__wrap_sceNetGetDnsInfo', 'sceNetGetDnsInfo'),
        ('ps4java_gpu_java_network_prerequisites', 'ps4java_dns_configure'),
        ('ps4jvm_zero_bootstrap_probe', 'ps4java_gpu_java_ec'),
        ('main', 'ps4java_gpu_java_ec_json'),
        ('ps4jvm_zero_bootstrap_probe', 'ps4java_gpu_java_tls'),
        ('main', 'ps4java_gpu_java_tls_json'),
        ('ps4java_gpu_java_stage', 'ps4java_phase_trace_keep'),
    ]
    observations = []
    for index, (caller, callee) in enumerate(routes):
        listing = run([LLVM / 'llvm-objdump.exe', '--disassemble-symbols=' + caller, new['executable']['path']], 'route-' + str(index))
        count = len(re.findall(r'\b(?:callq|jmpq?)\s+[^\n]*<' + re.escape(callee) + r'(?:@plt)?>', listing))
        assert count >= 1, (caller, callee)
        observations.append(dict(caller=caller, callee=callee, retainedTransfers=count))
    assert new['staticBindings'] == old['staticBindings'] == 4424
    for key in ('activeJvmArchive', 'runtimeImage', 'networkPrerequisiteObject', 'networkPrerequisitePayloads', 'ecSessionObject', 'ecPayloads', 'driverArchive'):
        assert new[key] == old[key], key
    for key in ('activeJvmArchive', 'runtimeImage'):
        assert binding(new[key]['path']) == new[key]
        inputs.append(new[key])
    for tool in ('llvm-nm.exe', 'llvm-objdump.exe'):
        inputs.append(binding(LLVM / tool))
    value = dict(schema=1, status='passed_actual_phase_observer_and_retained_tls_ec_dns_routes', session=binding(newp), previousSession=binding(oldp), sourceExecutable=new['executable'], newUndefinedImports=[], priorUndefinedImportsPreserved=True, vmAndImagePreserved=True, routes=observations, actualPhaseObserverCallVerified=True, actualTlsBootstrapCallVerified=True, actualTlsResultSerializationCallVerified=True, actualEcBootstrapCallVerified=True, actualEcResultSerializationCallVerified=True, registryBindings=4424, globalNetTermImported=False, systemDnsSetterImported=False, consoleTested=False, nativePlay=False, inputs=inputs, commands=commands, scope='Actual154 ELF with a separately tested diagnostic observer contains reachable TLS and retained EC invocations/JSON serialization plus all five accepted process-DNS routes. Existing VM, image, network/EC objects, registry and firmware imports are preserved. This static inspection does not execute target TLS, Internet HTTPS, authentication, Minecraft or JIT.')
    target.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(status=value['status'], routes=len(observations))))

if __name__ == '__main__':
    main()
