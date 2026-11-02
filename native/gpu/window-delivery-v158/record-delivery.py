"""Bind158 upload, extra empty-trust evidence and root handoff exclusions."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-socket-delivery-1.58.json';assert not target.exists()
 dp=ROOT/'artifacts/gpu-window-delivery-1.58.json';d=json.loads(dp.read_text());assert d['appVersion']=='1.58' and d['transferVerified'] and d['status']=='actual_game_candidate_uploaded_and_full_readback_verified'
 for k in ('packageReport','sessionReport','preservationIndex','preservedPackage','receiver','gameContentActivation'):assert binding(d[k]['path'])==d[k],k
 index=json.loads(Path(d['preservationIndex']['path']).read_text());mutable=[ROOT/'README.md',ROOT/'docs/agent-handoff.md'];originals={str(Path(r['originalPath']).resolve()) for r in index['files']};assert not originals&{str(p.resolve()) for p in mutable}
 evidence={n:binding(ROOT/'artifacts'/n) for n in ('minecraft-console-1.57-blocked.json','minecraft-console-reader-1.57-v2.json','minecraft-socket-native-v1.json','minecraft-socket-native-reference-v3.json','minecraft-socket-java-reference-v2.json','minecraft-socket-session-reference-v1.json','minecraft-linked-session-1.58.json','minecraft-console-reader-reference-1.58.json','minecraft-console-filename-reference-1.58.json','minecraft-empty-trust-cleanup-reference-v1.json','minecraft-source-jsse-reference-v4.json')}
 extra=json.loads((ROOT/'artifacts/minecraft-empty-trust-cleanup-reference-v1.json').read_text());assert extra['certificateValidationEnabled'] and extra['noTrustAnchorAdded'] and not extra['productionPolicyChanged']
 for key in ('source','test'):
  assert binding(extra[key]['path'])==extra[key]
 for row in extra['inputs']:assert binding(row['path'])==row
 jsse=json.loads((ROOT/'artifacts/minecraft-source-jsse-reference-v4.json').read_text());assert jsse['classCount']==927 and len(jsse['results'])==2 and all(r['actualTargetJsseBytecodeLoaded'] for r in jsse['results'])
 for row in jsse['inputs']+jsse['classFiles']:assert binding(row['path'])==row
 package=d['package'];doc=ROOT/'docs/native-minecraft-socket-1.58-delivery.md';assert not doc.exists()
 doc.write_text('# Minecraft socket startup repair: GPU1.58 delivery\n\nUploaded and fully readback-verified at `/data/pkg/PS4-Java-GPU-Probe-1.58.pkg`, endpoint192.168.1.18:2121.\n\nPKG '+str(package['bytes'])+' bytes; SHA256 `'+package['sha256']+'`; build `'+d['buildId']+'`.\n\n[Implementation and regression scope](native-minecraft-socket-1.58-build.md).157 now runs original Minecraft Main and datafixer initialization, but its missing Net.available native crashes Java during TLS cleanup.158 adds that real native binding and35 Socket/SSLSocket assertions before repeating full original game startup. All510 VM members, the module image and old63 Java payloads are unchanged.\n\nAn additional host reference reproduces the exact empty-trust precursor recorded in157 class logs. Standard SSLSocket rejects it as SSLException and closes its peer, allowing ordinary caller error handling. No production trust anchor or verification bypass is added. This remains a host reference; external HTTPS/auth are not established.\n\nInstall158 and launch PS4 Java GPU Probe once, then let the automatic run finish, allowing up to15 minutes. Keyboard/mouse remain connected; no input exercise. Report actual title visibility separately from home/crash outcome. Leave FTP enabled. On crash leave its error screen without opening an older probe. No remote control, firmware/account/system-DNS changes.\n\nReceiver: native/gpu/window-delivery-v158/record.py. Set positive user flags only after actual confirmation. A normal home return alone is not a title or normal Minecraft exit result. Native Play/world/performance/JIT/Fabric remain unverified.\n',encoding='utf-8')
 result=dict(schema=1,status='missing_socket_native_repair_uploaded_pending_manual_game_test',delivery=binding(dp),package=package,buildId=d['buildId'],evidence=evidence,deliveryDoc=binding(doc),buildDoc=binding(ROOT/'docs/native-minecraft-socket-1.58-build.md'),sourceJsseDoc=binding(ROOT/'docs/native-minecraft-socket-1.58-source-jsse-reference.md'),extraSourceBindings=[extra['source'],extra['test']]+jsse['inputs'],preservationIndex=d['preservationIndex'],rootMutableFilesExcludedFromIndex=True,consoleTitleVerified=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');(Path(d['preservationIndex']['path']).parent/'socket-delivery-qualification.json').write_bytes(target.read_bytes())
 title='# Orbis Java Launcher\n';p=mutable[0];text=p.read_text();assert text.startswith(title)
 current='\n**Current: original Minecraft1.20.1 Main runs on PS4; GPU1.58 socket repair is uploaded for the next automatic test.**\n1.57 passed its1GB heap audit and previous411+19 assertions, then failed during\nreal game initialization on missing `sun.nio.ch.Net.available`.158 adds the\nactual JNI implementation and35 real Socket/SSLSocket assertions; the510-member\nVM, image, renderer/input/audio and original63 Java payloads remain unchanged.\nSee [158 delivery](docs/native-minecraft-socket-1.58-delivery.md) and\n[actual157 result and implementation](docs/native-minecraft-socket-1.58-build.md).\nNo PS4 title/world/performance/JIT success is claimed. Returning home alone is\nnot a game pass;157 exited Java with-1. Older status paragraphs are historical.\n\n'
 p.write_text(title+current+text[len(title):],encoding='utf-8')
 p=mutable[1];text=p.read_text();head='# Continuation and release handoff\n';assert text.startswith(head)
 current='''
## Current,2026-10-21:157 actual Main blocked;158 socket repair delivered

No active build/stage/FTP job remains after this qualification. Do not restart
completed builds or upload again. Canonical gpu-window-delivery-1.58.json and
minecraft-socket-delivery-1.58.json bind exact PKG/UUID, preservation and sources.
Manual launch details: docs/native-minecraft-socket-1.58-delivery.md. No keyboard/
mouse exercise or remote control. FTP192.168.1.18:2121 for project evidence only;
firmware/account/systemDNS unchanged. Retrieve158 using its record.py; do not
set --user-saw-title unless actually reported. Home alone never proves title.

157 two runs1706557/1737983, build8d169f0c-d557-4473-b973-6c39d99cf7ea, passed
direct1GB audit and411+19 prior assertions includingTLS53. Complete48 game inputs
opened; original Main/datafixer/bootstrap/render-thread initialization ran.
Fatal Java UnsatisfiedLinkError Net.available during SSLSocket cleanup of Authlib
user-property request. No game window; actual JVM exit hook requested-1. User
returned home without title. Raw/canonical minecraft-console-1.57-blocked.json.
Original reader stopped at8MB class-log cap after saving small records; immutable
record-v2.py accepts only class logs up to64MB, stable full reads, and captured
both runs. Existing sources/failed attempts retained. No new hardware claim.

158 compiled native/minecraft-socket-v1/build-native.py: exact pinned OpenJDK
Net.available JNI body; helper routes ioctl through existing guarded BSD
ps4jvm_io_pending with unchanged retry/error semantics. One new static registry
row4424->4425; all old rows byte-identical.73 injected native/canary/retry/error
checks. Five real host Socket/SSLSocket scenarios35checks, standard PKIX/HTTPS
and deliberately public fixture identity, no production trust change. Target
NativePRNGNonBlocking; host DRBG.8 real JNI adapter cases with injected results.
Both summary/actual game exit JSON record javaSocket; reader305checks plus7
filenames requires typed35-success before title acceptance.

Additional host-only empty-trust cleanup reference reproduces the precise
trustAnchors-empty exception preceding157's missing native. Standard SSLSocket
rejects it as catchable SSLException and closes peer. Production truststore is
still absent, no validation bypass. Host evidence supports testing available
repair before changing that policy; external HTTPS/auth remain unverified.

All510 VM members/image/old63 payloads unchanged from157; one socket probe JAR
added. Original411+19 workload, new35 then real Minecraft demo Main. Strict
final ELF verifies memory/exit/socket routes and registry delta. Direct ownership
repair/observer retained byte-identically. Zero interpreter; no JIT or title/
world/performance/Fabric success. Complete external3621-file official content,
original signed client and game bridge unchanged. Mutable options not rewritten.

Completed sources/reports/builds/docs immutable. Root README/handoff checked
absent from158 preservation index before this update. Public distribution and
reproducibility qualifications unchanged; nothing published. Older headings
below are superseded.

'''
 p.write_text(head+current+text[len(head):],encoding='utf-8');print(json.dumps(dict(report=str(target),package=package,buildId=d['buildId'])),flush=True)
if __name__=='__main__':main()
