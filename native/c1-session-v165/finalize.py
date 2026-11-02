"""Add outcome/receiver handoff evidence after the completed verified upload."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 deliveryPath=ROOT/'artifacts/c1-standalone-delivery-1.65-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf-8'));assert delivery['transferVerified'];newindex=Path(delivery['preservationIndex']['path']);assert bind(newindex)==delivery['preservationIndex']
 target=ROOT/'artifacts/c1-performance-handoff-1.65-v1.json';assert not target.exists()
 doc=ROOT/'docs/native-minecraft-performance-1.64-outcome.md';sources=[bind(doc),bind(HERE/'collect-v2.py'),bind(HERE/'evidence.py'),bind(ROOT/'artifacts/c1-console-reader-reference-v2.json'),bind(ROOT/'artifacts/minecraft-performance-1.64-outcome-v1.json'),bind('D:/PS4-Java-Builds/world164-postrun/run-20261021T223014414810Z/report.json'),bind(__file__)]
 # Bind and protect all newly built target objects/archives and their inputs,
 # without touching any pre-existing frozen dependency or package receipt.
 rows={};reports=[ROOT/'artifacts'/n for n in ['hotspot-c1-orbis-core-v5.json','hotspot-c1-orbis-link-v6.json','hotspot-c1-orbis-link-v7.json','hotspot-c1-validation-v6.json','execution-progress-reference-v1.json','execution-progress-linked-v1.json','c1-standalone-build-1.65-v5.json','c1-standalone-package-1.65-v1.json']]
 def walk(value):
  if isinstance(value,dict):
   if {'path','sha256','bytes'}<=set(value):
    path=Path(value['path'])
    if path.is_file():
     key=str(path.resolve());old=rows.get(key)
     if old:assert old=={k:value[k] for k in ['path','bytes','sha256']}
     else:
      row=bind(path);assert all(row[k]==value[k] for k in ['path','bytes','sha256']),key;rows[key]=row
   for item in value.values():walk(item)
  elif isinstance(value,list):
   for item in value:walk(item)
 for report in reports:walk(json.loads(report.read_text(encoding='utf-8')));sources.append(bind(report))
 for row in sources:rows[row['path']]=row
 closure=newindex.with_name('new-build-output-index.json');assert not closure.exists();closure.write_text(json.dumps(dict(schema=1,files=list(rows.values()),scope='New build output and direct source bindings reverified after transfer; ancestor historical source freeze remains intact.'),indent=2)+'\n',encoding='utf-8')
 result=dict(schema=1,status='measured_164_outcome_and_verified_165_C1_test_ready_for_manual_install',createdUtc=datetime.now(timezone.utc).isoformat(),delivery=bind(deliveryPath),buildId=delivery['buildId'],packageSha256=delivery['package']['sha256'],receiver=bind(HERE/'collect-v2.py'),predicate=bind(HERE/'evidence.py'),readerTests=bind(ROOT/'artifacts/c1-console-reader-reference-v2.json'),outcome=bind(ROOT/'artifacts/minecraft-performance-1.64-outcome-v1.json'),documentation=bind(doc),newBuildIndex=bind(closure),sources=sources,consoleTestPending=True,c1CompiledJavaOnPs4=False,worldGameplayVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 # README/handoff are excluded from the prior and new immutable indexes.
 ancestor=Path('D:/PS4-Java-Builds/gpu-window-delivery-1.64/run-20261021T212804938839Z/preservation-index.json');frozen=json.loads(ancestor.read_text(encoding='utf-8'))['files'];frozen_names={str(Path(r['path']).resolve()) for r in frozen}
 notice='''## Current: 1.64 measured; standalone C1 1.65 ready for manual testing

Read docs/native-minecraft-performance-1.64-outcome.md and artifacts/c1-performance-handoff-1.65-v1.json.
1.64 run1909161/build5d69b3be-f47b-4aae-b16a-825d25f768ce: server first RUNNABLE in RSA, then WAITING on ChunkTaskPriorityQueueSorter.getProcessor during ChunkMap construction. Two RUNNABLE workers sample changing noise/biome code. Actual spawn listener remains0/529. No world/player confirmed. Isolated diagnostic recovery exit124, not clean game quit or a captured native crash.
Title bridge bounds502.796–512.811s; no valid steady menu sample after immediate automatic click. Loading1.944FPS, process2.966core equivalents, reported processors3, GC93ms/200.390s. No loading FPS gain over1.63. Native APIwall is not GPUbusy or full CPU attribution.
Correct saved profile was accessed: only LastPlayed changed in decodedlevel.dat, session.lock created; all529full/lit terrain chunks retain original bytes. Read-only postrun inventory under D:/PS4-Java-Builds/world164-postrun/run-20261021T223014414810Z/report.json.
PS4 generatedRX test passed100checks/121normal executions with restored actions/protection/unmap; this is not JavaC1. Separate actual x86/C1 build strictly links (hotspot-c1-orbis-link-v7), no Zero layout objects or success stubs. Actual target code-cache/VM/compiled-frame behavior remains unverified.
Standalone PS4 Java C1 Test1.65 uploaded/full-readback verified at /data/pkg/PS4-Java-C1-Test-1.65.pkg. PackageSHA ab589c742c9389cf9dd12fff8ecf583ebefdd343be1e5bb52699f6bba87d5377, build4b1bd6d3-66b5-4987-93f5-b3ec75a58012. It gates16MiBcodecache, starts separate64MiBheap x86VM, compiles only integerkernel, requires actual installed/in-use level1C1nmethod/status31/checksum-42015391744, logs timing, then exits; maximum180seconds. No game world opened. Manual install/launch only; do not remote-control console.
After user reports outcome, retrieve with python native/c1-session-v165/collect-v2.py. One FTP192.168.1.18:2121 only. Dedicated codecache/C1validation/bootstrap records are authoritative; inherited GPU/Zero summary fields describe unrun tests. Receiver malformed-output242cases, JNIcleanup19cases, codecache8cases and context97hostchecks passed. Host C1 result is3with native inspection skipped, never target7. Do not claim target JIT from host results or a successful link.
Independent native execution-progress counters implemented/tested/strictly linked in artifacts/execution-progress-linked-v1.json, not packaged. Own-thread backward-branch batches advance independently of Java/render observer; loops count too, never infer completed chunks. Preserve all completed source/outputs/.deps. New fixes use new revisions. No world performance or compiled GC/safepoint integration verified yet. No certificate/DNS/account/firmware changes.

Older status sections below are historical.

'''
 for relative in ['README.md','docs/agent-handoff.md']:
  path=ROOT/relative;assert str(path.resolve()) not in frozen_names and str(path.resolve()) not in rows
  text=path.read_text(encoding='utf-8');lines=text.splitlines(keepends=True);position=1 if lines and lines[0].startswith('# ') else 0;lines.insert(position,'\n'+notice);path.write_text(''.join(lines),encoding='utf-8',newline='\n')
 for row in list(rows.values())+sources:os.chmod(row['path'],0o444)
 os.chmod(closure,0o444);os.chmod(target,0o444)
 print(json.dumps(dict(report=str(target),preservedOutputs=len(rows),receiver=str(HERE/'collect-v2.py'))))
if __name__=='__main__':main()
