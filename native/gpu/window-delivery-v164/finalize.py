"""Publish a new local delivery note only after complete FTP readback."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 source=ROOT/'artifacts/gpu-window-delivery-1.64.json';r=json.loads(source.read_text());assert r['transferVerified']is True and r['status']=='actual_game_candidate_uploaded_and_full_readback_verified'
 assert r['packageReadback']['bytes']==r['package']['bytes'] and r['packageReadback']['sha256']==r['package']['sha256'] and r['uploadedBytes']==r['package']['bytes']
 p=json.loads(Path(r['packageReport']['path']).read_text());assert binding(r['packageReport']['path'])==r['packageReport']and binding(r['package']['path'])==r['package']and r['package']==p['package']
 s=json.loads(Path(r['sessionReport']['path']).read_text());assert binding(r['sessionReport']['path'])==r['sessionReport']and s['buildId']==r['buildId']
 correction=ROOT/'artifacts/performance-session-metadata-1.64.json';assert json.loads(correction.read_text())['session']==r['sessionReport']
 index=json.loads(Path(r['preservationIndex']['path']).read_text());assert binding(r['preservationIndex']['path'])==r['preservationIndex'];frozen={Path(row['originalPath']).resolve()for row in index['files']}
 for path in(ROOT/'README.md',ROOT/'docs/agent-handoff.md'):assert path.resolve()not in frozen,'Mutable entry document unexpectedly frozen'
 doc=ROOT/'docs/native-minecraft-performance-1.64-delivery.md';target=ROOT/'artifacts/minecraft-performance-delivery-1.64.json';assert not doc.exists()and not target.exists()
 text=f'''# PS4 Java1.64: bounded saved-world performance test

Uploaded to `{r['remotePackage']}` on `{r['endpoint']}`. Full-file FTP readback
matches the local package. This is a private experimental test, not confirmed
PS4 gameplay or a public release.

Build `{r['buildId']}`;672,464,896bytes;
SHA256 `{r['package']['sha256']}`.
The completed package passed independent extraction, imports, SELF/OELF/TLS,
48 bound game-input preflight entries,69 runtime payload checks and preservation of
{index['preservedFileCount']} exact source/build/evidence files.

## Actual1.63 findings

The visible cursor is user-confirmed. Early responsive menu samples averaged
7.5FPS/137.45ms; prior1.62 averaged7.4FPS/133.34ms. No menu speedup is established.
Java bridge-to-title bounds were534.471–544.483seconds, excluding native pretests.
Loading completed about2frames/second, but that cadence does not measure chunk
generation throughput. GC used1.629seconds over410.424seconds. Recorded successful
submit logs fell15,235→99; current fsync calls total79/60.312ms. Native swap API
wall time was1.285ms per loading frame, not GPU-busy time.

The last server-owned message was Generating keypair. No server stacks or chunk
counters were captured; progress versus a stall remains unresolved. Existing
save inspection found level.dat and four empty region files, no persisted chunks.
The user used PS4 Close Application and reported a close-time crash. No final
exit/fatal evidence identifies its cause. See the1.63 outcome and phase-correct
evidence rather than treating absent records as proof of clean shutdown.

## Bundled implementation

- Three guarded Zero VM members add four exact raw-bit leaves;507 other members,
  including guarded O3 dispatch and image-size gate, remain identical. Same-VM
  original FFI versus leaf runs must both pass96checks and matching checksums.
- A guarded affinity query selects up to3 reported Java processors without
  changing affinity. The previous observed mask0x3f allowed six bits;1.63 forced
  pool sizing to1. Runtime results will record the actual selected count.
- Sparse SELF CPU/raw block-I/O/context-switch counters, bounded Java-name thread
  counters, server/render stacks, heap/GC and original chunk-listener progress.
  Unsupported counters remain explicit. API call times are not GPU utilization.
- A bounded232-byte native RX execution/throughput proof and pure Java arithmetic
  companion. This is not HotSpot C1. C1 still needs its separate x86 VM/code-cache,
  safepoint/deoptimization/compiled-frame GC integration and console validation.
- A separately generated, validated and fully readback-verified12MB saved demo
  world, with529 full/lit terrain chunks. Original PS4 saves/config are untouched.

The working native Zink/RADV Orbis/GNM GPU backend, Java17 image,4433 JNI rows,
original signed client, game restrictions, keyboard/mouse/cursor and prior
network/audio/storage repairs remain. No renderer rewrite, certificate bypass,
firmware/account/system-DNS change, remote control or claimed target speedup.
The inherited163 compatibility counters are corrected explicitly in
`artifacts/performance-session-metadata-1.64.json`; exact linked/runtime contents
were independently derived, not accepted from those old counter labels.

Host checks include33549 exact leaf/control assertions,399 native CPU checks across41cases,
59 observer/policy checks,8 native execution/error cases,96 Java vectors,
52 JNI/recovery cases with869 assertions and23 integration checks,
107 receiver checks and18 saved-world validation cases. These are host/static
results; all previous pregame console tests still run before Main.

## Manual console test

Install `{r['remotePackage']}` and launch PS4 Java GPU Probe once, leaving
keyboard/mouse connected. No typing, clicking or movement exercise is needed.
Previous startup took about12minutes; this build's startup time is unmeasured.

After a stable actual title, this explicit `world-diagnostic` queues Minecraft's
original Demo World action into the isolated saved game. If actual world/player
appear, it measures20seconds then requests normal quit. Loading gets180seconds
before a normal-stop request. An unresponsive original callback/stop has a
separate native recovery bound:360seconds after stable title, or90seconds after
world/player. Recovery writes a durable deliberate exit124 record; it is never
counted as successful game quit. The ordinary interactive mode remains untimed.

Let the automatic run finish. Report whether a real world landscape appeared,
whether it stayed at loading, and whether it returned home or crashed. Keep FTP
enabled. The bounded sample does not yet certify movement, safe save/reload or
sustained playable FPS.

Retrieve with `python native/gpu/window-delivery-v164/record-v2.py` after the run.
Multiple runs require trustworthy FTP timestamps or an explicit run ID. The
reader binds build/run/package and retrieves the correctly named class/fatal
logs, CPU benchmarks, progress and recovery evidence. Return-home is not gameplay.

No public GitHub release or binary-license/reproducibility qualification is
implied. Source/provenance limits remain recorded in the package receipts.
'''
 doc.write_text(text,encoding='utf-8')
 result=dict(schema=1,status='bounded_performance_world_candidate_uploaded_and_checked_pending_manual_console_run',delivery=binding(source),package=r['package'],buildId=r['buildId'],session=r['sessionReport'],note=binding(doc),counterCorrection=binding(correction),receiver=binding(ROOT/'native/gpu/window-delivery-v164/record-v2.py'),consoleTested=False,nativeGameplayVerified=False,performanceImprovementMeasured=False,hotspotJitEnabled=False,generator=binding(__file__));target.write_text(json.dumps(result,indent=2)+'\n')
 path=ROOT/'README.md';t=path.read_text();t=t.replace('**Current: 1.63 cursor confirmed; performance bundle 1.64 built, delivery validation in progress.**','**Current: 1.63 cursor confirmed; bounded performance1.64 uploaded and fully verified.**');t=t.replace('See [1.64 build and bounds]','See [1.64 delivery and manual test](docs/native-minecraft-performance-1.64-delivery.md),\n[1.64 build and bounds]');path.write_text(t)
 path=ROOT/'docs/agent-handoff.md';t=path.read_text().replace('## Current: 1.63 measured; bounded performance1.64 built, package validation pending','## Current: 1.63 measured; bounded performance1.64 uploaded and full-file verified');t=t.replace('164 actual session artifacts/', 'Read native-minecraft-performance-1.64-delivery.md and artifacts/minecraft-performance-delivery-1.64.json. PackageSHA '+r['package']['sha256']+'. Await manual test; retrieve with record-v2.py.\n\n164 actual session artifacts/');path.write_text(t)
 print(json.dumps(dict(report=str(target),note=str(doc),package=r['package'])),flush=True)
if __name__=='__main__':main()
