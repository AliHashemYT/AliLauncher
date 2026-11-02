"""Qualify160 only after full readback; update excluded UTF8 handoff files."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-gl-provider-delivery-1.60.json';assert not target.exists()
 dp=ROOT/'artifacts/gpu-window-delivery-1.60.json';d=json.loads(dp.read_text(encoding='utf-8'));assert d['transferVerified'] and d['status']=='actual_game_candidate_uploaded_and_full_readback_verified' and d['appVersion']=='1.60'
 for k in ('packageReport','sessionReport','preservationIndex','preservedPackage','receiver','gameContentActivation'):assert binding(d[k]['path'])==d[k],k
 index=json.loads(Path(d['preservationIndex']['path']).read_text(encoding='utf-8'));mutable=[ROOT/'README.md',ROOT/'docs/agent-handoff.md'];originals={str(Path(r['originalPath']).resolve()) for r in index['files']};assert not originals&{str(p.resolve()) for p in mutable}
 before=[binding(p) for p in mutable]
 evidence={n:binding(ROOT/'artifacts'/n) for n in ('minecraft-console-1.59-blocked.json','minecraft-real-launch-reference-v5.json','minecraft-gl-provider-lifecycle-v1.json','minecraft-linked-session-1.60.json','minecraft-console-reader-reference-1.60.json','minecraft-console-filename-reference-1.60.json')}
 supplemental=ROOT/'artifacts/minecraft-gl-provider-interpreter-v1.json'
 assert supplemental.exists();interpreter=json.loads(supplemental.read_text());assert interpreter['interpreterOnly'] and interpreter['exitCode']==0 and not interpreter['consoleTested'];evidence[supplemental.name]=binding(supplemental)
 package=d['package'];doc=ROOT/'docs/native-minecraft-gl-provider-1.60-delivery.md';assert not doc.exists()
 doc.write_text('# GPU1.60 delivery: Minecraft OpenGL provider\n\nUploaded with full-file readback verification: `/data/pkg/PS4-Java-GPU-Probe-1.60.pkg` at192.168.1.18:2121.\n\nPKG '+str(package['bytes'])+' bytes; SHA256 `'+package['sha256']+'`; build `'+d['buildId']+'`.\n\n[Console159 evidence and repair](native-minecraft-gl-provider-1.60-build.md).159 passed prior workload and callback/socket repairs, entered actual Minecraft window initialization, then exited -1 because the explicit OpenGL provider was absent.160 installs the real GLFW resolver before original Main. Host tests reach the real signed demo title with explicit initialization both normally and with interpreter-only/single-CPU SerialGC settings. Twenty real GLFW/OpenGL lifecycle checks pass. These are host results, not PS4 title/performance proof.\n\nAll510 VM members, image,4425 JNI entries, native repair objects and GPU libraries remain unchanged. Of64 runtime payloads,63 are unchanged; only the game bridge changes, with updated hash preflight. All3621 staged external content bindings remain. Existing411+19 and SocketStream35 regressions execute before Main.\n\nInstall160 manually, launch once, allow up to15 minutes, leave keyboard/mouse connected. No input exercise or remote control. Report actual title visibility independently from home/crash. Keep FTP enabled; on crash leave that screen without launching another probe. Receiver: native/gpu/window-delivery-v160/record.py.\n\nNative title/world/playable performance/JIT/Fabric remain unverified. Authentication and production truststore are unfinished; certificate validation remains enabled. Public binary provenance/reproducibility/redistribution qualifications remain unchanged.\n',encoding='utf-8')
 readme='''
**Current: GPU1.60 explicit OpenGL provider repair uploaded for manual testing.**
159 passed the prior workload, socket and native callback gates, reached actual
Minecraft window initialization, then exited -1: OpenGL provider not loaded.
160 supplies the real GLFW resolver. The real signed demo reaches its title in
host tests with explicit initialization and interpreter-only settings;20 provider
lifecycle checks pass. Native title/gameplay/performance remain unverified.
See [160 delivery](docs/native-minecraft-gl-provider-1.60-delivery.md) and
[repair evidence](docs/native-minecraft-gl-provider-1.60-build.md).
Older status below is historical.

'''
 handoff='''
## Current,2026-10-21:159 explicit OpenGL blocker;160 delivered, manual run pending

NEXT retrieve native/gpu/window-delivery-v160/record.py after the user's manual
run. FTP192.168.1.18:2121, one connection/project logs only. No remote console,
browser, OBS or controller control. Do not repeat input exercises. Set title and
normal-return reader flags only when actually reported. Pregame snapshots prove
prior regressions, never game success. A return home can be System.exit(-1).

159 run1771331 build7b855a5f-4b3e-463d-9ae3-af6f641ed759 has verified pregame and
actual Minecraft-exit records: prior411+19 and Socket35 pass; callbackScope1/1/0;
48 inputs pass; actual Main enters window initialization then exits -1 with
IllegalStateException OpenGL library has not been loaded at GL.createCapabilities.
Canonical artifacts/minecraft-console-1.59-blocked.json; raw receipt D:/PS4-Java-
Builds/minecraft-console-1.59/run-20261021T043907983711Z/console-receipt.json.
No native fatal signal, title or normal successful game shutdown is claimed.

160 native/minecraft-gl-provider-v1/RealMinecraftStart.java installs a real
GLFW function provider only if GL has none, before unchanged signed Main. A
java.lang.reflect.Proxy delegates both actual FunctionProvider overloads to real
GLFW entrypoints from the same loader. No game shadow, fabricated functions or
certificate-validation exception. Normal return destroys only its owned provider;
preexisting/replaced providers survive. Host normal+interpreter-only references
reach actual stable demo title. Lifecycle20 actual GLFW/OpenGL checks pass.

VM510 members/image4425registry/callback/socket/nativeGPU objects unchanged.
There are64 runtime payloads:63 unchanged and one new game bridge JAR. Native
preflight object is recompiled solely for the bridge's updated size/hash; other
compiled differences are three version/identity objects. Linked strict--no-
undefined proofs and reader312+filename7 references pass. Existing native/JNI
adapter is unchanged. All3621 external content bindings stay; mutable game options
are excluded. Full validation, immutable preservation and FTP readback precede
the canonical gpu-window-delivery-1.60.json receipt. Qualification:
artifacts/minecraft-gl-provider-delivery-1.60.json; docs/native-minecraft-gl-
provider-1.60-build.md and -delivery.md. No active build/upload job after receipt.

The160 builder scope string inherited a loose claim of64 prior payloads; exact
stage proof and this qualification correct it to63 preserved plus changed bridge.
Production truststore remains absent, TLS validates and fails closed; demo may
continue past catchable Authlib errors. No native title/world/performance/JIT,
controller-mod or Fabric success. SystemDNS/firmware/accounts untouched. Completed
sources/scripts/reports/builds are immutable; use new revisions for further fixes.
Only README/handoff are mutable after checking exclusion from latest freeze index.
Public binary provenance/reproducibility/redistribution remain unestablished.
Older Current/NEXT headings are superseded.

'''
 for p,head,addition in ((mutable[0],'# Orbis Java Launcher\n',readme),(mutable[1],'# Continuation and release handoff\n',handoff)):
  t=p.read_text(encoding='utf-8');assert t.startswith(head);p.write_text(head+addition+t[len(head):],encoding='utf-8')
 result=dict(schema=1,status='real_minecraft_gl_provider_repair_uploaded_pending_manual_test',delivery=binding(dp),package=package,buildId=d['buildId'],evidence=evidence,deliveryDoc=binding(doc),buildDoc=binding(ROOT/'docs/native-minecraft-gl-provider-1.60-build.md'),preservationIndex=d['preservationIndex'],rootMutableFilesExcludedFromIndex=True,rootBefore=before,rootAfter=[binding(p) for p in mutable],source=binding(__file__),previousRuntimePayloadsPreserved=63,changedGameBridgePayloads=1,consoleTitleVerified=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');(Path(d['preservationIndex']['path']).parent/'gl-provider-delivery-qualification.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),package=package,buildId=d['buildId'])),flush=True)
if __name__=='__main__':main()
