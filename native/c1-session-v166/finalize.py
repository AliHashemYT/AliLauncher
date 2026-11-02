"""Freeze additive 1.66 evidence and update the mutable continuation entrypoints."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
deliveryPath=ROOT/'artifacts/c1-standalone-delivery-1.66-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf-8'));assert delivery['transferVerified'] and delivery['package']['sha256']==delivery['packageReadback']['sha256']
sessionPath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json';session=json.loads(sessionPath.read_text(encoding='utf-8'))
packagePath=ROOT/'artifacts/c1-standalone-package-1.66-v1.json';package=json.loads(packagePath.read_text(encoding='utf-8'))
assert delivery['buildId']==session['buildId']==package['buildId'] and bind(package['package']['path'])==package['package']
reports=[deliveryPath,sessionPath,packagePath]+[ROOT/'artifacts'/n for n in ['c1-console-1.65-policy-refusal-v1.json','c1-policy-reference-1.66-v1.json','c1-archive-preservation-1.66-v1.json','c1-regressions-1.66-v1.json']]
files=set()
def paths(value):
 if isinstance(value,dict):
  if {'path','bytes','sha256'}<=value.keys():
   assert bind(value['path'])=={k:value[k] for k in ['path','bytes','sha256']},'Changed bound source '+value['path']
  for v in value.values():paths(v)
 elif isinstance(value,list):
  for v in value:paths(v)
for p in reports:paths(json.loads(p.read_text(encoding='utf-8')))
for folder in [HERE,Path(session['outputDirectory']),Path(package['outputDirectory']),Path(delivery['packageReadback']['path']).parent]:
 files|={p.resolve() for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
for p in reports:files.add(p.resolve())
doc=ROOT/'docs/native-hotspot-c1-1.65-outcome-and-1.66.md';files.add(doc.resolve())
console=Path('D:/PS4-Java-Builds/c1-console-1.65/run-20261022T013750080422Z');files|={p.resolve() for p in console.iterdir() if p.is_file()}
for name in ['c1-policy-reference-1.66-v1.json','c1-regressions-1.66-v1.json']:
 report=json.loads((ROOT/'artifacts'/name).read_text(encoding='utf-8'))
 for row in report['commands']:
  folder=Path(row['log']['path']).parent;files|={p.resolve() for p in folder.iterdir() if p.is_file()}
# Entry documents were deliberately mutable in the earlier preservation index.
oldIndex=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64/run-20261021T212804938839Z/preservation-index.json')
old=json.loads(oldIndex.read_text(encoding='utf-8'));strings=set()
def scan(v):
 if isinstance(v,str):strings.add(v.replace('\\','/').casefold())
 elif isinstance(v,dict):
  for x in v.values():scan(x)
 elif isinstance(v,list):
  for x in v:scan(x)
scan(old)
for p in [ROOT/'README.md',ROOT/'docs/agent-handoff.md']:
 assert str(p.resolve()).replace('\\','/').casefold() not in strings and p.resolve() not in files
out=Path(delivery['packageReadback']['path']).parent;index=out/'completed-output-index.json';assert not index.exists()
rows=[bind(p) for p in sorted(files)];index.write_text(json.dumps(dict(schema=1,files=rows,ancestor=bind(oldIndex),scope='Additive 1.65 console outcome, corrected 1.66 sources/builds/package/tests/receiver; previous working game/dependencies preserved.'),indent=2)+'\n',encoding='utf-8')
target=ROOT/'artifacts/c1-performance-handoff-1.66-v1.json';assert not target.exists()
result=dict(schema=1,status='verified_delivery_and_measured_heap_correction_ready_for_manual_test',createdUtc=datetime.now(timezone.utc).isoformat(),outcome165=bind(ROOT/'artifacts/c1-console-1.65-policy-refusal-v1.json'),delivery=bind(deliveryPath),buildId=delivery['buildId'],packageSha256=package['package']['sha256'],receiver=bind(HERE/'collect-v2.py'),predicate=bind(HERE/'evidence.py'),documentation=bind(doc),completedIndex=bind(index),regressions=bind(ROOT/'artifacts/c1-regressions-1.66-v1.json'),testPending=True,c1CompiledJavaVerifiedOnPs4=False,worldGameplayVerified=False,remoteControlUsed=False)
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
notice='''
## Current: 1.65 heap-policy refusal measured; corrected C1 1.66 delivered

Read docs/native-hotspot-c1-1.65-outcome-and-1.66.md and artifacts/c1-performance-handoff-1.66-v1.json.
Actual 1.65 run 1694309 passed the 16 MiB RWX code-cache query/restoration/release, then JNI_CreateJavaVM returned -1 at gate 2. Worker joined and requested shell exit with error -1; no Java/C1 execution or native fault recorded. Bound bootstrap requests 64 MiB while inherited policy requires 1024 MiB. Exact old/new predicate tests reproduce the mismatch. Return home is not a C1 pass.
1.66 separates the 64 MiB anonymous heap policy/audit from Minecraft's 1 GiB-only direct-memory audit, and captures bounded actual VM output plus explicit limits. 570 C1 archive members unchanged; one policy object changed. Strict link, package validation and complete FTP readback passed. Original game VM, menu, GPU/input fixes and saves preserved. C1 on PS4, compiled-frame GC/safepoints and world gameplay remain unverified.
Manual install /data/pkg/PS4-Java-C1-Test-1.66.pkg; launch PS4 Java C1 Test once, allow up to 3 minutes, no input exercise. No remote control. After the user's result, run python native/c1-session-v166/collect-v2.py, one FTP connection to 192.168.1.18:2121. Dedicated codecache, c1-bootstrap, c1-validation and vm-output records determine the result; old GPU counters describe unrun tests. Package SHA256 0271a7253aaa8506329b8f7a0d20bba8bfb60ff4e0a1ebd6c805dadab3046d07; build 844744df-ec64-4317-97fd-05a10fdc9c86.
19 policy checks, 8 output checks, 242 reader cases, 14 phase-analysis tests and preserved 19 JNI error/cleanup cases pass on PC; these do not prove target Java execution. Future successful C1 integer execution must precede wider semantics, GC and game integration. Preserve completed sources/outputs/.deps; new corrections get new revisions. No certificate, firmware, account or system DNS changes. All older Current sections below are historical.

'''
for p in [ROOT/'README.md',ROOT/'docs/agent-handoff.md']:
 text=p.read_text(encoding='utf-8');line,body=text.split('\n',1);p.write_text(line+'\n'+notice+body,encoding='utf-8')
for row in rows:os.chmod(row['path'],0o444)
for p in [index,target]:os.chmod(p,0o444)
print(json.dumps(dict(report=str(target),preservedFiles=len(rows),pendingManualTest=True)))
