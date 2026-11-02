"""Qualify the full-readback interactive delivery and update excluded handoffs."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[3]

def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    target=ROOT/'artifacts/minecraft-interactive-delivery-1.62.json'
    assert not target.exists(),'Completed delivery qualification is immutable'
    dp=ROOT/'artifacts/gpu-window-delivery-1.62.json';d=read(dp)
    assert d['transferVerified'] and d['status']=='actual_game_candidate_uploaded_and_full_readback_verified' and d['appVersion']=='1.62'
    for k in ('packageReport','sessionReport','preservationIndex','preservedPackage','receiver','gameContentActivation'):
        assert binding(d[k]['path'])==d[k],k
    s=read(d['sessionReport']['path'])
    assert s['interactiveMode']=='interactive' and s['automaticMenuExit'] is False and s['gameplayDeadlineEnabled'] is False
    assert s['startupRecoverySeconds']==900 and s['startupStaleSeconds']==120 and s['telemetryIntervalSeconds']==10 and s['telemetryMaxRecords']==8640
    assert s['staticBindings']==4431 and s['performanceRewrite'] is False
    index=read(d['preservationIndex']['path']);mutable=[ROOT/'README.md',ROOT/'docs/agent-handoff.md']
    originals={str(Path(r['originalPath']).resolve()) for r in index['files']}
    assert not originals&{str(p.resolve()) for p in mutable},'Root handoffs must remain excluded from freeze'
    before=[binding(p) for p in mutable]
    names=('minecraft-title-milestone-1.61.json','minecraft-interactive-policy-v2.json','minecraft-interactive-java-reference-v2.json','minecraft-interactive-host-v1.json','minecraft-interactive-native-reference-v1.json','minecraft-linked-session-1.62.json','minecraft-console-reader-reference-1.62-v2.json','minecraft-console-filename-reference-1.62-v2.json')
    evidence={n:binding(ROOT/'artifacts'/n) for n in names}
    milestone=read(ROOT/'artifacts'/names[0]);policy=read(ROOT/'artifacts'/names[1]);host=read(ROOT/'artifacts'/names[3])
    assert milestone['consoleTitleVisuallyConfirmed'] and not milestone['nativeGameplayVerified']
    assert policy['checks']==725 and policy['renderLoopPermanentlyDisarmsForcedTimeout'] and policy['responsiveStartupExtended']
    assert host['interactiveIdleMs']>=15000 and host['launcherAutomaticStopRequested'] is False
    package=d['package'];doc=ROOT/'docs/native-minecraft-interactive-1.62-delivery.md';assert not doc.exists()
    doc.write_text('''# GPU1.62 interactive delivery

Uploaded and fully readback-verified: `/data/pkg/PS4-Java-GPU-Probe-1.62.pkg` at '''+d['endpoint']+'''.

PKG '''+str(package['bytes'])+' bytes; SHA256 `'+package['sha256']+'`; build `'+d['buildId']+'''`.

The user image proves the original Minecraft Java1.20.1 Demo title on base PS4/FW11.00. It does not prove world loading or playable performance. Retrieved1.61 logs explain both short stays: stable title, launcher normal stop request and Minecraft `Stopping!` occur together at07:37:26/run1995265 and07:25:32/run2064942. Exit hooks are0; final JVM uptimes696.571/697.906s are below900s, with no watchdog timeout. The diagnostic observer requested shutdown after25 stable title observations. The raw acknowledgment counter0 remains recorded; no VideoOut acknowledgment is invented and the older strict reader remains unchanged.

1.62 sets interactive mode explicitly. Its title observer never requests automatic stop. Diagnostic mode retains its own bounded title test. Native recovery applies only before the original render loop, with900s elapsed plus120s of no progress; actual swaps/polls extend progressing startup. Entering the real render loop permanently disarms forced recovery. Later stalls are report-only so a world/save is not killed by a gameplay timer. A true hang requires manual system-close.

Existing4431 JNI registrations, exact510 VM members, module image, GPU/memory/socket/callback/file durability fixes and64 of65 runtime payloads remain. The bridge JAR changes, with three new policy/frame/telemetry objects and lifecycle integration. Prior411+19, Socket35, durability39 and48 game-file preflight gates remain before original signed Main. The existing official demo restrictions and certificate validation remain. No new controller/OBS/browser automation or system settings changes.

References:725 injected-clock/frame-policy checks; actual signed desktop title held open for at least15s with no launcher stop; explicit diagnostic and native-JNI title references;403 reader failure/schema checks and7 filename cases. These are PC/reference results, not1.62 hardware success. Frame completion FPS/intervals, owner-thread input counters and Java heap/FPS are sampled at10s intervals. Native telemetry is capped8640 records; no per-frame disk writes or performance rewrite. Frame-completion intervals are not GPU-only timings.

Manual next test: install1.62 and launch once. Startup previously took about12 minutes; this build should remain open after the title. Select Play Demo World using the connected keyboard/mouse. If it loads, try movement, mouse look and jumping. Escape → Save and Quit to Title, then Quit Game. Report title/input/world/movement/save/normal exit separately. Leave FTP enabled. A responsive game has no15-minute cutoff. Do not repeat standalone input drills. On a crash/hang, leave the logs without launching an older probe. World save/reload, sustained gameplay, performance, controller mods, Fabric and JIT remain unverified.

See [implementation and evidence](native-minecraft-interactive-1.62-build.md). Console receiver: `native/gpu/window-delivery-v162/record-v2.py`; raw telemetry is run-bound `v162-N-telemetry.jsonl`. Public binary redistribution and complete reproducibility remain unestablished.
''',encoding='utf-8')
    readme='''
**Current: first native Minecraft1.20.1 Demo title visually confirmed; interactive1.62 delivered.**
The1.61 diagnostic title observer deliberately stopped the game; logs exclude
watchdog expiry.1.62 keeps the menu/game open until manual quit and preserves
the working native runtime/render/input/network/file fixes. World loading and
playable performance are the next hardware checks, not established results.
See [interactive delivery](docs/native-minecraft-interactive-1.62-delivery.md)
and [implementation/evidence](docs/native-minecraft-interactive-1.62-build.md).
Older status below is historical.

'''
    handoff='''
## Current,2026-10-21: real PS4 title milestone; interactive1.62 delivered

NEXT user manually installs1.62 and launches once, uses Play Demo World, tries
movement/mouse/jump, Save and Quit to Title, then Quit Game. Startup on161 took
about12 minutes. Interactive mode has no15-minute gameplay cutoff and never
stops on menu detection. No remote controller/browser/OBS control or repeated
standalone input drills. FTP192.168.1.18:2121 one connection, project-only. Read
new logs with native/gpu/window-delivery-v162/record-v2.py; pass user-confirmation
flags only if actually reported. Preserve telemetry and original game logs.

The user's capture proves Minecraft Java1.20.1 Demo title on base PS4/FW11.00.
artifacts/minecraft-title-milestone-1.61.json binds image and FTP logs. Two161
runs1995265/2064942 build9f2598b5-74b6-480e-91d6-4a2a727f3845 show stable title,
launcher normal stop request and Stopping! at07:37:26/07:25:32. Exit hooks0,
VideoOut open/close1, no errors/faults or watchdog expiry, final class uptimes
696.571/697.906s. Cause: diagnostic observer calls original stop after25 stable
observations. Legacy reader rejects ack0; preserve that output and do not fake
acknowledgments. Visual title is confirmed, gameplay/world/save/performance not.

1.62 bridge native/minecraft-interactive-v1/v2/RealMinecraftStart.java accepts
explicit interactive/diagnostic. Console bootstrap property is interactive.
Only diagnostic mode automatically calls Minecraft stop. Actual game render
thread, first/stable title, world/player transitions and original stop are
read-only observations. A Java observer deadline logs once and keeps observing.
Native session_policy_v2.c forces recovery only before render loop and after
900s elapsed plus120s stale. Polls/swaps extend progressing startup. Phase3
permanently disables forced timeout, even if a later stall occurs; stall report
only allows manual PS system-close for a true hang without timer-killing saves.

Wrappers invoke actual GLFW SwapBuffers/PollEvents first and preserve errno.
Input snapshots run on GLFW owner thread. Frame-completion interval/FPS/mean/
max/logarithmic p95-upper-bound, startup/first-title and input counters sampled
every10s, capped8640 records. Java logs real heap and Minecraft FPS/frame time.
Timing is frame completion, not GPU-only. No optimization rewrite. Record and
measure first world before changing JVM/GPU or increasing memory. Zero remains
interpreter-only; no JIT claim. Earlier native direct-USB integration preserved;
actual in-game mouse/keys and save/reload still need hardware evidence.

Exact4431 JNI rows,510-member VM, module image, driver/GLFW/audio/native fixes
unchanged.64/65 payloads identical; only game bridge changes. New session.cpp
plus3 policy/frame/telemetry objects, main/bootstrap/fault identity integration,
two GLFW wrap flags and new bridge preflight hash are deliberate link deltas.
Native classifier accepts actual completed swaps/window lifecycle and exit0,
keeps raw ack counter, does not infer acknowledgments. No native gameplay claim
based solely on world/player observation. Prior411+19, Socket35, durability39
and48 preflight inputs precede original Main;3621 official external files held.

725 policy checks, actual signed desktop interactive title held15s then host-
only close injection (not packaged), diagnostic Java/native-JNI title tests,
403 typed/negative reader checks,7 filename cases. Host native reference rejects
VideoOut hardware gate as expected. Evidence artifacts minecraft-interactive-*
and minecraft-linked-session-1.62.json. Delivery and exact hashes/UUID:
gpu-window-delivery-1.62.json + minecraft-interactive-delivery-1.62.json. Docs
native-minecraft-interactive-1.62-build.md/-delivery.md. Completed source/builds/
reports immutable. README/handoff excluded from162 freeze before this update.
Do not edit .deps. Production truststore/auth unfinished; no HTTPS validation
bypass, firmware/accounts/systemDNS change or public redistribution claim.
Older Current/NEXT entries below are historical.

'''
    for p,head,addition in ((mutable[0],'# Orbis Java Launcher\n',readme),(mutable[1],'# Continuation and release handoff\n',handoff)):
        t=p.read_text(encoding='utf-8');assert t.startswith(head);p.write_text(head+addition+t[len(head):],encoding='utf-8')
    result=dict(schema=1,status='interactive_minecraft_candidate_uploaded_pending_world_test',delivery=binding(dp),package=package,buildId=d['buildId'],evidence=evidence,deliveryDoc=binding(doc),buildDoc=binding(ROOT/'docs/native-minecraft-interactive-1.62-build.md'),preservationIndex=d['preservationIndex'],rootMutableFilesExcludedFromIndex=True,rootBefore=before,rootAfter=[binding(p) for p in mutable],source=binding(__file__),previousRuntimePayloadsPreserved=64,changedBridgePayloads=1,registryRowsPreserved=4431,earlierConsoleTitleVisuallyConfirmed=True,interactiveConsoleTested=False,worldLoadingVerified=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    (Path(d['preservationIndex']['path']).parent/'interactive-delivery-qualification.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(report=str(target),package=package,buildId=d['buildId'])),flush=True)

if __name__=='__main__':main()
