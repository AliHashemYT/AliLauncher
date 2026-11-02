"""Finalize measured 1.67 failure and the verified native-code correction."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
deliveryPath=ROOT/'artifacts/c1-standalone-delivery-1.68-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf-8'))
assert delivery['transferVerified'] and delivery['package']['sha256']==delivery['packageReadback']['sha256']
buildPath=ROOT/'artifacts/c1-standalone-build-1.68-v1.json';build=json.loads(buildPath.read_text(encoding='utf-8'))
packagePath=ROOT/'artifacts/c1-standalone-package-1.68-v1.json';package=json.loads(packagePath.read_text(encoding='utf-8'))
fixPath=ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json';fix=json.loads(fixPath.read_text(encoding='utf-8'))
assert len(fix['changedArchiveMembers'])==2 and fix['unchangedArchiveMembers']==569
reader=json.loads((ROOT/'artifacts/c1-reader-reference-1.68-v1.json').read_text(encoding='utf-8'))
assert reader['tests']==13 and reader['evaluations']==3306
jni=json.loads((ROOT/'artifacts/c1-jni-error-reference-v8.json').read_text(encoding='utf-8'));assert jni['result']['cases']==228
assert build['buildId']==delivery['buildId']==package['buildId']=='165da5a4-0415-4061-8f22-849ac3717243'
assert build['archive']==fix['archive'] and build['expandedValidationHarnessChanged'] is False
reports=[ROOT/'artifacts'/n for n in ['c1-console-1.67-crash-v1.json','hotspot-c1-orbis-fpe-v9.json','hotspot-c1-orbis-fpe-v9-source-addendum.json','hotspot-c1-validation-v8.json','c1-jni-error-reference-v8.json','c1-reader-reference-1.68-v1.json','c1-standalone-build-1.68-v1.json','c1-standalone-package-1.68-v1.json','c1-standalone-delivery-1.68-v1.json']]
checked=set();files=set()
def validate(value):
 if isinstance(value,dict):
  if {'path','bytes','sha256'}<=value.keys():
   row={k:value[k] for k in ['path','bytes','sha256']};key=(row['path'],row['sha256'])
   if key not in checked:assert bind(row['path'])==row,'Changed bound input '+row['path'];checked.add(key)
  for item in value.values():validate(item)
 elif isinstance(value,list):
  for item in value:validate(item)
for report in reports:validate(json.loads(report.read_text(encoding='utf-8')))
out=Path(delivery['packageReadback']['path']).parent
folders=[ROOT/'native/c1-session-v168',ROOT/'native/c1-finalization-v168',ROOT/'native/hotspot-c1-orbis-v9',Path(build['outputDirectory']),Path(package['outputDirectory']),out,Path('D:/PS4-Java-Builds/c1-console-1.67/run-20261022T030521086384Z')]
for report in reports:
 value=json.loads(report.read_text(encoding='utf-8'))
 if value.get('outputDirectory'):folders.append(Path(value['outputDirectory']))
 if value.get('failedAttemptOutputDirectory'):folders.append(Path(value['failedAttemptOutputDirectory']))
 for cmd in value.get('commands',[]):
  if isinstance(cmd.get('log'),dict):folders.append(Path(cmd['log']['path']).parent)
for folder in folders:
 files|={p.resolve() for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
files|={p.resolve() for p in reports}
docs=[ROOT/'docs'/n for n in ['native-hotspot-c1-1.67-outcome.md','native-hotspot-c1-1.68-delivery.md']]
files|={p.resolve() for p in docs}
oldIndex=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64/run-20261021T212804938839Z/preservation-index.json');old=json.loads(oldIndex.read_text(encoding='utf-8'));strings=set()
def scan(value):
 if isinstance(value,str):strings.add(value.replace('\\','/').casefold())
 elif isinstance(value,dict):
  for item in value.values():scan(item)
 elif isinstance(value,list):
  for item in value:scan(item)
scan(old)
for p in [ROOT/'README.md',ROOT/'docs/agent-handoff.md']:
 assert p.resolve() not in files and str(p.resolve()).replace('\\','/').casefold() not in strings
rows=[bind(p) for p in sorted(files)];index=out/'completed-output-index.json';assert not index.exists()
index.write_text(json.dumps(dict(schema=1,files=rows,ancestor=bind(oldIndex),scope='Additive actual 1.67 fatal evidence, native FPE source/archive correction, unchanged expanded C1 suite, 1.68 build/package/readback and strict receiver; original game preserved.'),indent=2)+'\n',encoding='utf-8')
target=ROOT/'artifacts/c1-performance-handoff-1.68-v1.json';assert not target.exists()
result=dict(schema=1,status='confirmed_native_FPE_code_mismatch_fixed_same_expanded_suite_ready_for_manual_test',createdUtc=datetime.now(timezone.utc).isoformat(),outcome167=bind(ROOT/'artifacts/c1-console-1.67-crash-v1.json'),nativeSignalFix=bind(fixPath),sourceAddendum=bind(ROOT/'artifacts/hotspot-c1-orbis-fpe-v9-source-addendum.json'),delivery=bind(deliveryPath),buildId=delivery['buildId'],packageSha256=delivery['package']['sha256'],readerReference=bind(ROOT/'artifacts/c1-reader-reference-1.68-v1.json'),receiver=bind(ROOT/'native/c1-session-v168/collect.py'),predicate=bind(ROOT/'native/c1-session-v168/evidence.py'),completedIndex=bind(index),documentation=[bind(p) for p in docs],testPending=True,earlierPS4CompiledIntegerConfirmed=True,expandedC1SuiteOnPs4Verified=False,worldGameplayVerified=False,consoleRemoteControlUsed=False)
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
notice=f'''
## Current: 1.67 divide-by-zero signal mismatch confirmed; corrected 1.68 delivered

Read docs/native-hotspot-c1-1.67-outcome.md, docs/native-hotspot-c1-1.68-delivery.md and artifacts/c1-performance-handoff-1.68-v1.json.
Actual 1.67 run 1825369, build 22a5dccf-fe89-4c29-8f76-de84fb40f23e, passed 288 integer checks (144 after C1 inspection) and 496 long/float/double checks. It then crashed at compiledDiv(19,0), executing IDIV with divisor zero, after 1.480206 seconds. The raw SIGFPE code was 2. OpenOrbis defines Linux INTDIV=1/INTOVF=2, while native BSD uses INTDIV=2/INTOVF=1; the old diagnostic label was therefore misleading. GC, worker threads and benchmark phases never ran. No orderly shutdown occurred.
The v9 fix changes only the C1 OS handler and signal diagnostic unit; 569 archive members are unchanged. Target preprocessing, 87 classification/label checks, 97 context checks and strict linking passed. Native divide-zero code 2 is accepted; overflow code 1 and unrelated codes remain excluded. The completed v8 Java/JNI suite and runtime options are unchanged. Original Minecraft/Zero, GPU/input code and saves are preserved.
Final 1.68 build ID: {delivery['buildId']}. Package SHA256: {delivery['package']['sha256']}. Build/package/delivery receipts are c1-standalone-*-1.68-v1.json. Full payload extraction, cryptographic validation, ELF/SELF/TLS checks and FTP readback passed. The package carries exact fix sources and the public FreeBSD reference with its copyright/license. Historical private source-provenance qualifications remain.
The user manually installs /data/pkg/PS4-Java-C1-Test-1.68.pkg, launches PS4 Java C1 Test once and allows up to 3 minutes. No input exercise. Keep FTP at 192.168.1.18:2121; never remotely control the PS4. After the reply, run python native/c1-session-v168/collect.py. The strict v8 rules with 1.68 identity require all seven phases, fifteen actual C1 methods, GC/barrier/worker/TLS evidence and successful VM destruction, worker join and shell exit. All 13 reader tests (3,306 evaluations) passed; the previous 228 JNI failure cases remain unchanged. Returning home alone is not a pass. Preserve partial/fatal records and identify the first blocker.
The 1.66 compiled-integer milestone remains confirmed. Expanded C1/GC and game performance are pending; no FPS, Zero-speedup or gameplay claim. Preserve completed sources, artifacts and .deps; corrections use new revisions. No account, firmware, system DNS or certificate-validation changes. Older Current sections below are historical.

'''
for p in [ROOT/'README.md',ROOT/'docs/agent-handoff.md']:
 text=p.read_text(encoding='utf-8');title,body=text.split('\n',1);p.write_text(title+'\n'+notice+body,encoding='utf-8')
for row in rows:os.chmod(row['path'],0o444)
for p in [index,target]:os.chmod(p,0o444)
print(json.dumps(dict(report=str(target),preservedFiles=len(rows),pendingManualTest=True)))
