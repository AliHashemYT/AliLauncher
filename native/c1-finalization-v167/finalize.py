"""Preserve verified 1.66 evidence and the bundled 1.67 delivery and handoff."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
deliveryPath=ROOT/'artifacts/c1-standalone-delivery-1.67-v2.json';d=json.loads(deliveryPath.read_text(encoding='utf-8'))
assert d['transferVerified'] and d['package']['sha256']==d['packageReadback']['sha256']=='9bab73e12e2f473bd127df6edbe4c37a5a987074cc8f104f6e620c04fdfbc3be'
reports=[ROOT/'artifacts'/n for n in [
 'c1-console-1.66-success-v1.json','hotspot-c1-validation-v7.json','hotspot-c1-validation-v8.json',
 'c1-standalone-build-1.67-v1.json','c1-standalone-build-1.67-v2.json','c1-standalone-package-1.67-v2.json',
 'c1-standalone-delivery-1.67-v2.json','c1-reader-reference-1.67-v1.json','c1-reader-reference-1.67-v2.json','c1-jni-error-reference-v8.json']]
files=set();checked=set()
def bound(value):
 if isinstance(value,dict):
  if {'path','bytes','sha256'}<=value.keys():
   row={k:value[k] for k in ['path','bytes','sha256']};key=(row['path'],row['sha256'])
   if key not in checked:assert bind(row['path'])==row,'Changed input '+row['path'];checked.add(key)
  for v in value.values():bound(v)
 elif isinstance(value,list):
  for v in value:bound(v)
for p in reports:bound(json.loads(p.read_text(encoding='utf-8')))
session=json.loads((ROOT/'artifacts/c1-standalone-build-1.67-v2.json').read_text(encoding='utf-8'))
assert d['buildId']==session['buildId']=='22a5dccf-fe89-4c29-8f76-de84fb40f23e'
package=json.loads((ROOT/'artifacts/c1-standalone-package-1.67-v2.json').read_text(encoding='utf-8'))
negative=json.loads((ROOT/'artifacts/c1-jni-error-reference-v8.json').read_text(encoding='utf-8'))
assert negative['status']=='exact_v8_session_injected_JNI_guard_cleanup_and_durability_cases_passed'
assert negative['result']['cases']==228 and negative['result']['syntheticOnly'] is True and negative['result']['targetVmExecuted'] is False
reader=json.loads((ROOT/'artifacts/c1-reader-reference-1.67-v2.json').read_text(encoding='utf-8'))
assert reader['tests']==13 and reader['evaluations']==3352
out=Path(d['packageReadback']['path']).parent
folders=[ROOT/'native/c1-session-v167',HERE,ROOT/'native/hotspot-c1-validation-v7',ROOT/'native/hotspot-c1-validation-v8',ROOT/'native/hotspot-c1-negative-v8',Path(package['outputDirectory']),out,Path('D:/PS4-Java-Builds/c1-console-1.66/run-20261022T015945389039Z')]
for builddir in Path('D:/PS4-Java-Builds/c1-session-1.67').iterdir():
 if builddir.is_dir():folders.append(builddir)
for report in reports:
 r=json.loads(report.read_text(encoding='utf-8'))
 if r.get('outputDirectory'):folders.append(Path(r['outputDirectory']))
 for command in r.get('commands',[]):
  if isinstance(command.get('log'),dict):folders.append(Path(command['log']['path']).parent)
for folder in folders:
 files|={p.resolve() for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
files|={p.resolve() for p in reports}
docs=[ROOT/'docs'/n for n in ['native-hotspot-c1-1.66-outcome.md','native-hotspot-c1-1.67-audit.md','native-hotspot-c1-1.67-delivery.md']]
files|={p.resolve() for p in docs}
oldIndex=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64/run-20261021T212804938839Z/preservation-index.json');old=json.loads(oldIndex.read_text(encoding='utf-8'));strings=set()
def scan(value):
 if isinstance(value,str):strings.add(value.replace('\\','/').casefold())
 elif isinstance(value,dict):
  for v in value.values():scan(v)
 elif isinstance(value,list):
  for v in value:scan(v)
scan(old)
for p in [ROOT/'README.md',ROOT/'docs/agent-handoff.md']:
 assert p.resolve() not in files and str(p.resolve()).replace('\\','/').casefold() not in strings
rows=[bind(p) for p in sorted(files)];index=out/'completed-output-index.json';assert not index.exists()
index.write_text(json.dumps(dict(schema=1,files=rows,ancestor=bind(oldIndex),scope='Additive actual C1 1.66 evidence and completed expanded validation, builds, package/readback, malformed/JNI tests and receiver; earlier working game/dependencies preserved.'),indent=2)+'\n',encoding='utf-8')
target=ROOT/'artifacts/c1-performance-handoff-1.67-v2.json';assert not target.exists()
result=dict(schema=1,status='first_compiled_PS4_method_confirmed_expanded_suite_delivered_for_manual_test',createdUtc=datetime.now(timezone.utc).isoformat(),outcome166=bind(ROOT/'artifacts/c1-console-1.66-success-v1.json'),delivery=bind(deliveryPath),validation=bind(ROOT/'artifacts/hotspot-c1-validation-v8.json'),jniFailureTests=bind(ROOT/'artifacts/c1-jni-error-reference-v8.json'),readerTests=bind(ROOT/'artifacts/c1-reader-reference-1.67-v2.json'),receiver=bind(ROOT/'native/c1-session-v167/collect-v3.py'),predicate=bind(ROOT/'native/c1-session-v167/evidence-v2.py'),completedIndex=bind(index),documentation=[bind(p) for p in docs],buildId=d['buildId'],packageSha256=d['package']['sha256'],compiledIntegerOnPs4Confirmed=True,expandedC1SuiteOnPs4Verified=False,worldGameplayVerified=False,consoleTestPending=True,consoleRemoteControlUsed=False)
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
notice='''
## Current: real PS4 C1 method verified; bundled 1.67 delivered for manual testing

Read docs/native-hotspot-c1-1.66-outcome.md, docs/native-hotspot-c1-1.67-delivery.md and artifacts/c1-performance-handoff-1.67-v2.json.
Actual 1.66 run1716308/build844744df-ec64-4317-97fd-05a10fdc9c86 confirms an installed/in-use level1C1 integer nmethod, correct post-warmup checksum, VMcreate/destroy0, workerjoined and shell-exit0. Original144edgecases preceded compilation inspection; 32.199964ms includes interpreted outerdriver. No game/Zero speedup or compiledGC coverage inferred.
Final 1.67 uses validation-v8, build/package/delivery-v2, ID22a5dccf-fe89-4c29-8f76-de84fb40f23e, SHA2569bab73e12e2f473bd127df6edbe4c37a5a987074cc8f104f6e620c04fdfbc3be. Earlier1.67v1candidate is preserved and never delivered. Strict link, package extraction/crypto/SELF/TLS checks and fullFTPreadback passed. Same working1.66C1VMarchive, 64MiBheap/16MiBcache; expanded15methods/7stages test arithmetic/exceptions/objects/JNI/realyoung+fullGC/Java-only compiledworkerloops/TLSidentity/matchedsame-VMinterpreter-vs-C1loop. Nativewallclock coverscreate/validation/destroy. Hostnativeproof explicitlyskipped; targetproof pending. No Minecraft world opened.
User manually installs /data/pkg/PS4-Java-C1-Test-1.67.pkg, launches PS4 Java C1 Test once, allows up to3minutes, no input exercise, keepsFTP192.168.1.18:2121. Never remotely controlPS4/OBS/controller. After reply run python native/c1-session-v167/collect-v3.py. It requires finalv8evidence and delivery-v2; collect-v2/evidence.py describe olderdraft. Read dedicatedcache/bootstrap/validation/vmoutput; inheritedGPUsummaryfields are unrun. Fullsuitepass requires orderlyallphases, actualC1statuses, realGC/barrier/fullGCabsence, workersprogress/identity0, VMdestroy/join/shellexit0. Preservefailedpartialoutput/firstblocker; noautopromotefromreturnhome.
PCreferenceC1forall15methods, identicalcompiled/referencebytecode, finalreader13tests/3352evaluations and exactJNInegativefixtures passed; nottargetGC/gameplay proof. No fullgameFPS claim, shaders/Fabric/controllermods unverified. Preserved nativeexecutionprogress counters are notinthisstandalonepackage. Originalgame/menu/GPU/input/saves preserved. No accounts/firmware/systemDNS/HTTPSvalidation changes. Completedsources/outputs/.deps remainimmutable; fixes getnewrevisions. OlderCurrentsections below are historical.

'''
for p in [ROOT/'README.md',ROOT/'docs/agent-handoff.md']:
 text=p.read_text(encoding='utf-8');title,body=text.split('\n',1);p.write_text(title+'\n'+notice+body,encoding='utf-8')
for row in rows:os.chmod(row['path'],0o444)
for p in [index,target]:os.chmod(p,0o444)
print(json.dumps(dict(report=str(target),preservedFiles=len(rows),pendingManualTest=True)))
