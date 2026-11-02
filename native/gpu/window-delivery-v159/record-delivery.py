"""Qualify the single159 delivery and update only excluded UTF8 handoff files."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-callback-delivery-1.59.json';assert not target.exists()
 dp=ROOT/'artifacts/gpu-window-delivery-1.59.json';d=json.loads(dp.read_text(encoding='utf-8'));assert d['appVersion']=='1.59' and d['transferVerified'] and d['status']=='actual_game_candidate_uploaded_and_full_readback_verified'
 for k in ('packageReport','sessionReport','preservationIndex','preservedPackage','receiver','gameContentActivation'):assert binding(d[k]['path'])==d[k],k
 index=json.loads(Path(d['preservationIndex']['path']).read_text(encoding='utf-8'));mutable=[ROOT/'README.md',ROOT/'docs/agent-handoff.md'];originals={str(Path(r['originalPath']).resolve()) for r in index['files']};assert not originals&{str(p.resolve()) for p in mutable}
 before=[binding(p) for p in mutable]
 evidence={n:binding(ROOT/'artifacts'/n) for n in ('minecraft-console-1.58-crash.json','minecraft-callback-reference-v2.json','minecraft-linked-session-1.59.json','minecraft-console-reader-reference-1.59.json','minecraft-console-filename-reference-1.59.json','minecraft-socket-native-reference-v3.json','minecraft-socket-java-reference-v2.json','minecraft-socket-session-reference-v1.json','minecraft-source-jsse-reference-v4.json')}
 package=d['package'];doc=ROOT/'docs/native-minecraft-callback-1.59-delivery.md';assert not doc.exists()
 doc.write_text('# Native callback repair: GPU1.59 delivery\n\nUploaded and fully readback-verified at `/data/pkg/PS4-Java-GPU-Probe-1.59.pkg`, endpoint192.168.1.18:2121.\n\nPKG '+str(package['bytes'])+' bytes; SHA256 `'+package['sha256']+'`; build `'+d['buildId']+'`.\n\n[Actual158 crash and159 implementation](native-minecraft-callback-1.59-build.md).158 completed the socket gate and entered original Minecraft graphics initialization; its native probe left a C error callback that LWJGL then interpreted as a Java/libffi closure.159 restores the prior callback owner at every native probe return and records it. All34 host callback checks/12 return cases pass. The exact510-memberVM, image,4425JNI entries and64Java payloads remain unchanged.\n\nIt also saves v159-N-pregame.json after all prior411+19 and socket35 assertions, before Main. This is a checkpoint, not a title result.\n\nInstall159 manually and launch PS4 Java GPU Probe once, then let it finish automatically, allowing up to15min. Leave keyboard/mouse connected; no typing or movement exercise. Report actual Minecraft title visibility separately from home/crash. Leave FTP enabled, and on crash leave that screen without opening an older probe. No remote control, firmware/account/systemDNS changes.\n\nReceiver native/gpu/window-delivery-v159/record.py. Native title/world/performance/JIT/Fabric remain unverified until actual evidence. Production truststore/authentication remain unfinished and certificate validation is enabled.\n',encoding='utf-8')
 current='''
**Current: real Minecraft graphics initialization reached; GPU1.59 callback repair uploaded for testing.**
158 passed the socket gate and original Minecraft Main, then crashed because the
native window probe left a C error callback in GLFW's global slot.159 scopes
that callback to its original owner and saves a full pregame result checkpoint.
The510-memberVM, module image,4425JNI entries and64Java payloads are unchanged.
See [159 delivery](docs/native-minecraft-callback-1.59-delivery.md) and
[actual crash and repair](docs/native-minecraft-callback-1.59-build.md).
No PS4 title/world/performance/JIT success is claimed. Older status is historical.

'''
 head='# Orbis Java Launcher\n';p=mutable[0];t=p.read_text(encoding='utf-8');assert t.startswith(head);p.write_text(head+current+t[len(head):],encoding='utf-8')
 current='''
## Current,2026-10-21:158 callback crash;159 repair delivered, manual test pending

No build/stage/FTP job remains after this qualification. Do not rebuild or upload
completed outputs. gpu-window-delivery-1.59.json and minecraft-callback-delivery-
1.59.json bind exact package/hash/UUID. Manual launch and scope are in docs/
native-minecraft-callback-1.59-delivery.md and -build.md. No remote control or input
exercise; FTP192.168.1.18:2121 project logs only. Firmware/accounts/systemDNS stay.

NEXT collect native/gpu/window-delivery-v159/record.py. Set positive title/normal
return flags only when actually reported. New pregame.json is a regression
checkpoint before Main; cannot prove title or normal game exit. Reader keeps
fatal/memory context alongside checkpoints and requires callbackScope1/1/0 for
any eventual title acceptance. Standard prior-workload+socket35 gates remain.

158 run2121076, build52c49a44-8055-4537-87f3-6db8adc67fff: real Main reached after
all prior probes and new SocketStream35 gate by verified sequential control flow.
Authlib empty trust now fails closed as catchable SSLException, game sets demo
user and initializes LWJGL. Fatal SIGBUS PC0 in MemoryUtil.memGlobalRefToObject,
Callback.get -> GLFWErrorCallback.createSafe -> glfwSetErrorCallback -> GLX.
Saved pointer0x414b70 exactly maps to native probe glfw_error0x14b70+0x400000bias.
It is a C function, not a libffi Java closure. Raw/canonical evidence:
artifacts/minecraft-console-1.58-crash.json. No final summary/JVMexit/gamewindow.

159 native/minecraft-callback-v1/window_scope.c wraps only project's window probe,
observes/restores prior GLFWerrorfun, calls original unchanged native probe and
restores prior owner for every success/failure return. Return/errno retained;
mismatch stops success. No free of foreign callback, no error suppression.
GLFW keeps global error callback acrossTerminate; earlier Java pixel fixtures
never changed it, unlike Minecraft. No VM/driver bug inferred from this crash.
34hostchecks/12native return cases with actual GLFW+LWJGL+JNI/libffi verify null
and prior-Java owner restoration, dispatch and safe callback replacement/free.
First host fixture incorrectly compared Java Container identities; immutablev2
compares actual closure addresses and dispatch. Production scope unchanged.

Build-session159 preserves510VM members/image/4425registry/all64payloads and
working memory/socket code. Adds one wrapper object+--wrap=ps4java_gpu_window_probe,
identity/snapshot source changes only. Final ELF memory/socket/exit routes and
pregame ordering checked. Reader312negative/typed+7filenamechecks. Pregame JSON
contains actual prior results after411+19+35 before Main, no fabricated success.
Original signed Minecraft demo/client/assets/config and launcher scope preserved.
Production truststore remains absent, validation on; auth/world/performance/JIT/
controller-mod/Fabric/native title unverified. Simulation distance4 option warns
out of range[5:33] in158; not fatal. Do not overwrite existing user's options just
for that warning; future launcher default should be >=5.

Completed sources/reports/docs/builds immutable. Root README/handoff checked
absent from159 preservation index before this UTF8 update. Public source/binary
provenance and reproducibility qualifications unchanged; no publication. Older
Current/NEXT headings below are superseded.

'''
 head='# Continuation and release handoff\n';p=mutable[1];t=p.read_text(encoding='utf-8');assert t.startswith(head);p.write_text(head+current+t[len(head):],encoding='utf-8')
 result=dict(schema=1,status='native_callback_ownership_repair_uploaded_pending_manual_game_test',delivery=binding(dp),package=package,buildId=d['buildId'],evidence=evidence,deliveryDoc=binding(doc),buildDoc=binding(ROOT/'docs/native-minecraft-callback-1.59-build.md'),preservationIndex=d['preservationIndex'],rootMutableFilesExcludedFromIndex=True,rootBefore=before,rootAfter=[binding(p) for p in mutable],source=binding(__file__),consoleTitleVerified=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');(Path(d['preservationIndex']['path']).parent/'callback-delivery-qualification.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),package=package,buildId=d['buildId'])),flush=True)
if __name__=='__main__':main()
