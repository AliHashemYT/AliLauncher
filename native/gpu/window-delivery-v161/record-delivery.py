"""Bind161 full-readback delivery; update only excluded README and handoff."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-durability-delivery-1.61.json';assert not target.exists()
 dp=ROOT/'artifacts/gpu-window-delivery-1.61.json';d=json.loads(dp.read_text(encoding='utf-8'));assert d['transferVerified'] and d['status']=='actual_game_candidate_uploaded_and_full_readback_verified' and d['appVersion']=='1.61'
 for k in ('packageReport','sessionReport','preservationIndex','preservedPackage','receiver','gameContentActivation'):assert binding(d[k]['path'])==d[k],k
 index=json.loads(Path(d['preservationIndex']['path']).read_text(encoding='utf-8'));mutable=[ROOT/'README.md',ROOT/'docs/agent-handoff.md'];originals={str(Path(r['originalPath']).resolve()) for r in index['files']};assert not originals&{str(p.resolve()) for p in mutable}
 before=[binding(p) for p in mutable]
 names=('minecraft-console-1.60-blocked.json','minecraft-file-force-native-v1.json','minecraft-file-force-native-reference-v1.json','minecraft-durability-java-reference-v1.json','minecraft-durability-session-reference-v1.json','minecraft-linked-session-1.61.json','minecraft-console-reader-reference-1.61.json','minecraft-console-filename-reference-1.61.json')
 evidence={n:binding(ROOT/'artifacts'/n) for n in names};nr=json.loads((ROOT/'artifacts/minecraft-file-force-native-reference-v1.json').read_text());assert nr['checks']>0
 package=d['package'];doc=ROOT/'docs/native-minecraft-durability-1.61-delivery.md';assert not doc.exists()
 doc.write_text('# GPU1.61 delivery: Minecraft file sync and locking\n\nUploaded and fully readback-verified: `/data/pkg/PS4-Java-GPU-Probe-1.61.pkg` at192.168.1.18:2121.\n\nPKG '+str(package['bytes'])+' bytes; SHA256 `'+package['sha256']+'`; build `'+d['buildId']+'`.\n\n[Actual160 blocker and bundled repair](native-minecraft-durability-1.61-build.md).160 created the real GPU context and began vanilla resource reload, then exited -1 during TitleScreen initialization because FileChannel.force0 was absent.161 adds that method plus truncate, lock/release and FileKey native methods required by the same file-lock path. All4425 earlier JNI rows remain; total4431.\n\nNative error/layout/JNI reference checks: '+str(nr['checks'])+'. Real host file-operation checks:39; JNI wrapper scenarios:8. All64 earlier runtime payloads, exact510 VM members, module image and game bridge remain unchanged; the new durability probe is payload65. These are reference results, not target durability/title success. Existing411+19 and Socket35 gates execute before durability39, pregame snapshot and original Main.\n\nManually install161 and launch PS4 Java GPU Probe once. Allow up to15 minutes with keyboard/mouse connected; no input exercise. Report actual Minecraft title visibility separately from home/crash. Leave FTP enabled; on crash leave that screen without opening an older probe. Receiver: native/gpu/window-delivery-v161/record.py.\n\nNo native title/world/playable performance/JIT/Fabric claim. HTTPS validation remains enabled; production truststore/authentication unfinished. No firmware/account/systemDNS changes or remote controller/UI automation. Public binary redistribution/reproducibility qualifications unchanged.\n',encoding='utf-8')
 readme='''
**Current: GPU1.61 file-sync and locking repair uploaded for manual testing.**
160 initialized the real GPU OpenGL context and began vanilla resource reload,
then stopped in Minecraft TitleScreen setup at the missing FileChannel.force JNI
method.161 bundles six related natives and a39-check real-file regression.
The VM, image, GPU libraries, actual game bridge and all64 old payloads remain.
See [161 delivery](docs/native-minecraft-durability-1.61-delivery.md) and
[implementation/evidence](docs/native-minecraft-durability-1.61-build.md).
Native title, world and gameplay performance remain unverified. Older status below is historical.

'''
 handoff='''
## Current,2026-10-21:160 file-force blocker;161 bundled repair delivered

NEXT collect161 with native/gpu/window-delivery-v161/record.py after the manual
run. FTP192.168.1.18:2121 one connection/project logs only. No console/browser/OBS/
controller control. No repeated keyboard/mouse exercise. User reports title and
home/crash separately. Only pass positive reader flags actually reported. Home
may be System.exit(-1); pregame snapshot never proves title or normal game exit.

160 run1898214 buildd5eae152-1d09-4ba8-9892-d256eeb2a2be passed prior411+19,
Socket35, callback1/1/0 and48 preflight inputs. Original signed Minecraft used
the new actual GLFW resolver, reported Zink/Vulkan1.3/RADV Liverpool/Mesa26.3
OpenGL4.6 renderer and began vanilla resource reload. TitleScreen initialization
failed at FileDispatcherImpl.force0(FileDescriptor,boolean), native absent.
Mapping: aog DirectoryLock.create, LevelStorageAccess constructor, TitleScreen.
Game exit hook-1 and user returned home without title. Canonical
artifacts/minecraft-console-1.60-blocked.json; raw D:/PS4-Java-Builds/minecraft-
console-1.60/run-20261021T054939513152Z/console-receipt.json. Narrator/OSHI/empty
trust errors were nonfatal before this blocker; no native fatal signal claimed.

161 supplies six missing JNI methods: FileDispatcherImpl.force0/truncate0/
lock0/release0 and FileKey.initIDs/init. Source pinned public OpenJDK BSD.
native/minecraft-file-force-v1 has guarded FreeBSD32byteflock, commands12/13,
types1/3/2 and actual fcntl path; SDK Linux-style flock is never passed. Real
fsync and ftruncate; FileKey uses guarded120byte native stat/device/inode.
Native injected error/layout/JNI fixtures preserve errno, canary and failure
semantics. Existing compat fcntl forwards commands12/13 to _fcntl. Final ELF
routes to fsync/ftruncate/fcntl->_fcntl/sceKernelFstat checked, not symbol-only.
No fake flush, lock or power-loss durability claim.

Java DurabilityProbe.run(String) returns31,checks39 after real force/reopen,
truncate/append, exclusive/shared locks, overlap rejection, release/reacquire,
closed/read-only errors and exception cleanup. It creates/deletes only a unique
fixture under /data/ps4java/gpu-probe, never game session.lock. JNI wrapper8
injected failure scenarios pass and redact exception messages. Durability39 runs
after preserved Socket35 and before the pregame snapshot and actual Main. JSON
javaDurability is required for any future native title acceptance. Reader339
typed/negative checks and7 filename cases pass. Host references are not target
evidence. New native title remains unverified until actual receipt+user report.

Exact510 VM/image/native GPU/socket/callback repair objects, unchanged actual
game Java bridge and all64 old runtime payloads preserved. Registry adds6 rows
to4425(total4431), new durability JAR is65th payload. Main/bootstrap/fault identity,
new registry, four native objects and JNI session are the precise link delta.
All3621 external content bindings and48-game-input preflight unchanged.
Delivery artifacts/gpu-window-delivery-1.61.json + minecraft-durability-delivery-
1.61.json bind hash/UUID/package/source preservation/readback. Docs/native-
minecraft-durability-1.61-build.md and -delivery.md. No active build/upload after
qualification. Completed recipes/evidence/builds immutable. First generator
ambiguous source anchor failed; v2 resumed only unbuilt drafts. Native early
compile/reference fixture attempts preserved as separate revisions. Do not
rebuild completed outputs. README/handoff checked excluded from161 index before
this UTF8 update. Public binary provenance/reproducibility/redistribution remain
unestablished. Production truststore/auth unfinished, certificate validation on.
Firmware/systemDNS/accounts untouched. World/performance/JIT/controller-mod/
Fabric/native title unverified. Older Current/NEXT entries are historical.

'''
 for p,head,addition in ((mutable[0],'# Orbis Java Launcher\n',readme),(mutable[1],'# Continuation and release handoff\n',handoff)):
  t=p.read_text(encoding='utf-8');assert t.startswith(head);p.write_text(head+addition+t[len(head):],encoding='utf-8')
 result=dict(schema=1,status='minecraft_file_durability_repair_uploaded_pending_manual_test',delivery=binding(dp),package=package,buildId=d['buildId'],evidence=evidence,deliveryDoc=binding(doc),buildDoc=binding(ROOT/'docs/native-minecraft-durability-1.61-build.md'),preservationIndex=d['preservationIndex'],rootMutableFilesExcludedFromIndex=True,rootBefore=before,rootAfter=[binding(p) for p in mutable],source=binding(__file__),previousRuntimePayloadsPreserved=64,addedDurabilityPayloads=1,priorRegistryRowsPreserved=4425,addedNativeBindings=6,consoleTitleVerified=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');(Path(d['preservationIndex']['path']).parent/'durability-delivery-qualification.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),package=package,buildId=d['buildId'])),flush=True)
if __name__=='__main__':main()
