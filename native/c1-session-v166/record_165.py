"""Bind actual console rejection to its precise inherited heap policy."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
p=Path('D:/PS4-Java-Builds/c1-console-1.65/run-20261022T013750080422Z/receipt.json');r=json.loads(p.read_text(encoding='utf-8'))
assert r['runId']=='1694309' and r['buildId']=='4b1bd6d3-66b5-4987-93f5-b3ec75a58012'
for row in r['files']:assert bind(row['path'])==row
cache=r['codecache'];boot=r['bootstrap']['jvmZeroBootstrap'];assert cache['code']==0 and cache['observedModes']==[7,7] and cache['restoreCode']==cache['releaseCode']==0
assert boot['runtimeStage']==2 and boot['createReturned'] and boot['createReturnCode']==-1 and not boot['vmPresent'] and not boot['javaExecuted'] and not r['validation']
assert r['workerJoined'] and not r['actualCompiledJavaIntegerMethodVerified']
trace=next(Path(x['path']) for x in r['files'] if x['path'].endswith('-trace.jsonl'));rows=[json.loads(l) for l in trace.read_text(encoding='utf-8').splitlines()];assert rows[-1]==dict(operation='shell-exit-request',stage=0,code=-1)
assert next(Path(x['path']) for x in r['files'] if x['path'].endswith('-fault.json')).stat().st_size==0
sessionpath=ROOT/'artifacts/c1-standalone-build-1.65-v5.json';s=json.loads(sessionpath.read_text(encoding='utf-8'))
source=Path(s['outputDirectory'])/'zero_bootstrap_gpu.cpp';sourcebind=next(x for x in s['sources'] if x['path']==str(source));assert bind(source)==sourcebind
text=source.read_text(encoding='utf-8');assert '"-Xmx64m"' in text and '"-XX:MaxRAM=2048m"' in text and '"-XX:MaxMetaspaceSize=128m"' in text
policy=ROOT/'artifacts/c1-policy-reference-1.66-v1.json';tests=json.loads(policy.read_text(encoding='utf-8'));assert tests['tests'][0]['exactPredicateChecks']==19
target=ROOT/'artifacts/c1-console-1.65-policy-refusal-v1.json';assert not target.exists()
result=dict(schema=1,status='codecache_permissions_passed_vm_declined_exact_heap_policy_before_Java',receipt=bind(p),buildId=r['buildId'],runId=r['runId'],packageSha256=r['packageSha256'],rawFiles=r['files'],bootstrapSource=sourcebind,oldPrimitives=tests['oldPrimitives'],policyReference=bind(policy),requestedHeapMiB=64,requiredInheritedHeapMiB=1024,codecacheMiB=16,codecacheObservedModes=[7,7],exitReason='JNI_CreateJavaVM returned JNI_ERR at runtime gate2; worker joined, controlled shell exit requested with error -1.',nativeFaultRecorded=False,javaExecuted=False,c1CompiledJavaVerified=False,userReportedReturnedHome=True,gameplayVerified=False,correction='Separate bounded 64MiB anonymous heap policy/audit; keep original Minecraft policy/archive unchanged; retain validation and capture bounded real VM diagnostics.',scope='Gate2 source and exact boot options, plus same-predicate host reproduction establish the configuration mismatch. No claim that later C1 initialization, generated Java, safepoints or game performance work.')
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),status=result['status'])))
