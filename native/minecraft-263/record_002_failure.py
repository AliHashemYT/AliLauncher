"""Preserve the actual0.02 failure before any successor receipts are written."""
from common import *
out=output('java25-portcheck-002-evidence');copied=[]
import shutil
for name in ['java25-bootstrap-support-v1.json','java25-bootstrap-link-v2.json','java25-console-smoke-build-v1.json',
    'java25-console-smoke-package-v1.json','java25-console-smoke-delivery-v1.json','minecraft263-console-collection-latest.json']:
    p=ROOT/'artifacts'/name;dest=out/name;shutil.copyfile(p,dest);copied.append(dict(original=bind(p),snapshot=bind(dest)))
collection=json.loads((out/'minecraft263-console-collection-latest.json').read_text(encoding='utf8'))
logs=[row for row in collection['files'] if 'j25-1694411-' in row['remote']]
assert len(logs)==3 and all(row['stable'] and bind(row['local']['path'])==row['local'] for row in logs)
build=json.loads((out/'java25-console-smoke-build-v1.json').read_text(encoding='utf8'))
trace=next(Path(row['local']['path']) for row in logs if row['remote'].endswith('trace.jsonl'))
error=next(Path(row['local']['path']) for row in logs if row['remote'].endswith('hs-error.log'))
rows=[json.loads(x) for x in trace.read_text(encoding='utf8').splitlines()]
assert rows[0]['buildId']==build['buildId']=='alilauncher-java25-ed1e8bac5eb94c6d'
assert 'guarantee(name != nullptr) failed: jimage file name is null' in error.read_text(encoding='utf8')
assert any(x.get('stage')=='vm-gate-stage' and x.get('value')==10 for x in rows)
assert not any(x.get('stage')=='JNI-CreateJavaVM-return' for x in rows)
r=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=realpath',build['executable']['path']],out,'linked-SDK-realpath-route')
assert not r['exitCode'];assembly=Path(r['log']['path']).read_text(encoding='utf8')
assert '<__procfdname>' in assembly and '<readlink>' in assembly and '<open64>' in assembly
report('java25-console-failure-0.02.json',dict(schema=1,status='physical_PS4_bootstrap_canonicalization_fatal_error',
    runId='1694411',buildId=build['buildId'],archive=str(out),snapshots=copied,consoleLogs=logs,
    fatal='classLoader.cpp:395 guarantee(name != nullptr): jimage file name is null',
    firstFailure='JDK_Canonicalize returned a negative result; get_canonical_path returned null for the bootstrap image',
    dependency='Unadapted statically linked SDK realpath uses a Linux proc-fd/readlink route instead of the established Orbis native resolver',
    sdkResolverDisassembly=r['log'],nativeErrnoCaptured=False,exactKernelFailureCodeKnown=False,
    imageAndProbeHashesPassed=True,boundedMappingAndSignalJumpGatesCompleted=True,
    vmCreationReturned=False,javaBytecodeExecuted=False,c1MethodVerified=False,
    oomEvidence=False,watchdogExpired=False,stableLauncherTouched=False))
