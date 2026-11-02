"""162 interactive delivery gates preserve161 closure and report actual gameplay evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 old=ROOT/'native/gpu/window-delivery-v161';new=ROOT/'native/gpu/window-delivery-v162';new.mkdir()
 fast=ROOT/'native/gpu/elf-fast-v162';fast.mkdir();(fast/'elf_fast.py').write_text((ROOT/'native/gpu/elf-fast-v161/elf_fast.py').read_text().replace('1.61','1.62'))
 def adapt(n):return (old/n).read_text().replace('1.61','1.62').replace('v161','v162')
 t=adapt('package.py');t=edit(t,'require, binding = base.require, base.binding',"MINECRAFT_FIELDS += ('interactiveJavaReference','interactiveHostReference','interactivePolicyReference','interactiveMilestone','interactivePreviousSession','interactiveNewObjects','interactiveMode','automaticMenuExit','gameplayDeadlineEnabled','startupRecoverySeconds','startupStaleSeconds','gameplayHangRecovery','telemetryIntervalSeconds','telemetryMaxRecords','performanceRewrite','interactiveSourcePatches')\nrequire, binding = base.require, base.binding")
 t=t.replace("for folder in ('native/minecraft-file-force-v1'","for folder in ('native/minecraft-interactive-v1','native/minecraft-file-force-v1'")
 t=edit(t,"        self.stage_text('notices/Java-GPU-probe-1.62.txt',", "        self.stage_text('notices/Java-GPU-probe-1.62.txt',\n            'Current mode: INTERACTIVE original Minecraft demo. The title observer never requests a menu-triggered stop in this mode. Startup recovery only applies before a responsive render loop; active gameplay has no forced deadline. A stalled responsive-game session is logged for manual PS4 system-close recovery. Native frame/input and Java heap/FPS metrics are sampled every10s, with bounded native records. This revision preserves161 native fixes, changes only the session lifecycle/observability and game bridge, and does not claim gameplay/save/performance success before real console testing.\\n\\n'")
 (new/'package.py').write_text(t)
 t=adapt('record.py');t=t.replace('memory\\.jsonl|pregame','memory\\.jsonl|telemetry\\.jsonl|pregame')
 marker='def callback_verified(value):'
 helper='''def interactive_verified(value,game):
    return type(value) is dict and value.get('mode')=='interactive' and value.get('automaticMenuExit') is False and value.get('gameplayDeadlineEnabled') is False and value.get('renderLoopObserved') is True and type(value.get('frameCompletions')) is int and value['frameCompletions']>=5 and type(game) is dict and game.get('vmExitHookCalled') is True and type(game.get('vmExitCode')) is int and game['vmExitCode']==0 and game.get('phaseError') is False and game.get('videoOpened')==game.get('videoClosed')==1 and game.get('videoErrors')==0

'''
 t=edit(t,marker,helper+marker)
 a="            native_title=durability_verified(value.get('javaDurability')) and callback_verified(value.get('nativeCallbackScope')) and socket_verified(value.get('javaSocket')) and direct_verified(value.get('gameDirectHeap')) and game_verified(game) and stage_ok and game_log_ok and fault==b'' and previous_groups_verified(value)"
 b="            session=value.get('interactiveSession');interactive_ok=interactive_verified(session,game)\n            native_title=durability_verified(value.get('javaDurability')) and callback_verified(value.get('nativeCallbackScope')) and socket_verified(value.get('javaSocket')) and direct_verified(value.get('gameDirectHeap')) and interactive_ok and 'REAL_MINECRAFT actual_title_first_seen_no_loading_overlay' in log and 'Stopping!' in log and 'diagnostic_normal_client_stop_requested' not in log and fault==b'' and previous_groups_verified(value)"
 t=edit(t,a,b)
 t=edit(t,"minecraftStartup=game,gameDirectHeap=", "interactiveSession=session,interactiveCompleted=interactive_ok,worldAndPlayerObserved=bool(session and session.get('worldAndPlayerObserved') is True),nativeGameplayVerified=False,minecraftStartup=game,gameDirectHeap=")
 (new/'record.py').write_text(t)
 t=adapt('test-reader.py');marker='    result=dict(schema=1,status='
 extra='''    for value in (None,{},host,baseline):
        assert not m.interactive_verified(value,host);checks+=1
    assert not m.interactive_verified(dict(mode='interactive',automaticMenuExit=True),host);checks+=1
'''
 t=edit(t,marker,extra+marker);(new/'test-reader.py').write_text(t);(new/'test-filenames.py').write_text(adapt('test-filenames.py'))
 freezer=(old/'freeze_160.py').read_text().replace('Reuse hash-verified immutable1.60 copies; freeze every new1.61 input.','Reuse hash-verified immutable1.61 copies; freeze every new1.62 input.').replace('gpu-window-delivery-1.60.json','gpu-window-delivery-1.61.json').replace("prior['appVersion']=='1.60'","prior['appVersion']=='1.61'")
 (new/'freeze_161.py').write_text(freezer)
 t=adapt('stage.py').replace('Validating161','Validating162').replace('Freezing161','Freezing162').replace('game161_immutable_copies','game162_immutable_copies')
 t=t.replace("reference=evidence('minecraft-real-native-session-reference-v1.json')","reference=evidence('minecraft-interactive-native-reference-v1.json')").replace("host=evidence('minecraft-real-launch-reference-v5.json')","host=evidence('minecraft-interactive-java-reference-v2.json')")
 t=edit(t,"require(policy['source']==reference['source'] and policy['checks']==1000046", "require(policy['source']==binding(ROOT/'native/minecraft-launch-v4/session.cpp') and policy['checks']==1000046")
 t=edit(t,"previous=evidence('gpu-java-window-build-1.60.json')","previous=evidence('gpu-java-window-build-1.61.json')").replace("oldpackage=evidence('gpu-java-package-1.60.json')","oldpackage=evidence('gpu-java-package-1.61.json')")
 t=edit(t,"require(set(newruntime)-set(oldruntime)=={'runtime/ps4-durability-probe.jar'} and set(oldruntime)<=set(newruntime),'Unexpected runtime payload addition/removal')","require(set(newruntime)==set(oldruntime),'Unexpected runtime payload addition/removal')")
 t=edit(t,"        require(newruntime[name]['originalCompiledBinding']==old['originalCompiledBinding'],'Existing Java workload payload changed: '+name)","        if name=='runtime/ps4-real-minecraft-launch.jar':require(newruntime[name]['originalCompiledBinding']==host['bridgeJar'],'Unverified interactive bridge')\n        else:require(newruntime[name]['originalCompiledBinding']==old['originalCompiledBinding'],'Existing Java workload payload changed: '+name)")
 t=edit(t,"replaced[oldactual['tableObject']['path']]=newactual['tableObject']['path']","require(oldactual['tableObject']==newactual['tableObject'],'Registry changed from161')")
 t=edit(t,"require(previous['minecraftLaunchObject']==session['minecraftLaunchObject'],'Unchanged game preflight object changed')","replaced[previous['minecraftLaunchObject']['path']]=session['minecraftLaunchObject']['path']")
 t=edit(t,"added=[r['path'] for r in session['durabilityNativeObjects']]+[session['durabilitySessionObject']['path']]","added=[r['path'] for r in session['interactiveNewObjects']]+['--wrap=glfwSwapBuffers','--wrap=glfwPollEvents']")
 t=edit(t,"require(previous['staticBindings']==4425 and session['staticBindings']==4431,'Unexpected registry delta')","require(previous['staticBindings']==session['staticBindings']==4431,'Unexpected registry delta')")
 a="    require(session['glProviderHostReference']==binding(ROOT/'artifacts/minecraft-real-launch-reference-v5.json') and host['source']==session['glProviderSource'],'GL provider bridge/source mismatch')"
 b="    require(session['interactiveJavaReference']==binding(ROOT/'artifacts/minecraft-interactive-java-reference-v2.json') and host['source']==binding(ROOT/'native/minecraft-interactive-v1/v2/RealMinecraftStart.java'),'Interactive bridge/source mismatch')"
 t=edit(t,a,b)
 marker="    # Reuse the exact tested immutable-copy algorithm"
 extra='''    ipolicy=evidence('minecraft-interactive-policy-v2.json');ihost=evidence('minecraft-interactive-host-v1.json');milestone=evidence('minecraft-title-milestone-1.61.json')
    require(ipolicy['checks']==725 and ipolicy['renderLoopPermanentlyDisarmsForcedTimeout'] and ipolicy['responsiveStartupExtended'] and ihost['interactiveIdleMs']>=15000 and not ihost['launcherAutomaticStopRequested'],'Interactive no-auto-exit references missing')
    require(milestone['consoleTitleVisuallyConfirmed'] and not milestone['nativeGameplayVerified'],'Visual161 milestone missing or overclaimed')
    require(session['interactiveMode']=='interactive' and session['automaticMenuExit'] is False and session['gameplayDeadlineEnabled'] is False and session['startupRecoverySeconds']==900 and session['startupStaleSeconds']==120 and session['telemetryIntervalSeconds']==10 and session['performanceRewrite'] is False,'Interactive policy mismatch')
    oldsource=Path(policy['source']['path']).read_text();newsource=Path(session['minecraftLaunchSource']['path']).read_text()
    def tracebody(text):return text[text.index('extern "C" int ps4java_mc_trace_keep'):text.index('extern "C" void ps4java_mc_json')]
    require(tracebody(oldsource)==tracebody(newsource),'Prior trace-coalescing function changed')
    for data in (ipolicy,ihost,milestone):
        for key in ('source','header','test','fixture','receipt','gameLog','control','userCapture'):
            if isinstance(data.get(key),dict) and 'path' in data[key]:bind(data[key])
'''
 t=edit(t,marker,extra+marker)
 start=t.index("    oldfreezer=ROOT/'native/gpu/window-delivery-v160/freeze_159.py'");end=t.index("    reuse=evidence('gpu-freeze-reference-1.54-ancestor153.json')",start)
 replacement='''    oldfreezer=ROOT/'native/gpu/window-delivery-v161/freeze_160.py';newfreezer=HERE/'freeze_161.py'
    expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.60 copies; freeze every new1.61 input.','Reuse hash-verified immutable1.61 copies; freeze every new1.62 input.').replace('gpu-window-delivery-1.60.json','gpu-window-delivery-1.61.json').replace("prior['appVersion']=='1.60'","prior['appVersion']=='1.61'")
    require(newfreezer.read_text()==expected,'Preservation implementation changed beyond selected ancestor')
'''
 t=t[:start]+replacement+t[end:];t=t.replace("HERE/'freeze_160.py'","HERE/'freeze_161.py'").replace('addedDurabilityPayloads=1','changedInteractiveBridgePayloads=1').replace('native-minecraft-durability-1.62-build.md','native-minecraft-interactive-1.62-build.md')
 t=t.replace('memory\\.jsonl)', 'memory\\.jsonl|telemetry\\.jsonl)')
 (new/'stage.py').write_text(t)
 t=(ROOT/'native/minecraft-durability-session-v1/test-linked.py').read_text().replace('1.61','1.62').replace('v161','v162')
 t=edit(t,"previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.60.json').read_text())","previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.61.json').read_text())")
 t=edit(t,"assert len(oldrows)==4425 and len(newrows)==4431 and set(newrows)-set(oldrows)==set(native['nativeBindings'])","assert oldrows==newrows and len(newrows)==4431")
 t=edit(t,"session['minecraftLaunchPayloads']==previous157['minecraftLaunchPayloads'] and session['minecraftLaunchObject']==previous157['minecraftLaunchObject']","session['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']!=previous157['minecraftLaunchPayloads']['runtime/ps4-real-minecraft-launch.jar']")
 marker='    result=dict(schema=1,status='
 extra='''    assert 'ps4java_session_startup_timeout(now)' in main and 'while(!atomic_load_explicit(&worker_done,memory_order_acquire))' in main
    assert '-Dps4java.launch.mode=interactive' in text and 'class+init=info,exceptions=info' not in text
    assert main.count('ps4java_session_json(out);')==3
    for name in ('glfwSwapBuffers','glfwPollEvents'):assert link.count('--wrap='+name)==1
    for row in session['interactiveNewObjects']:assert link.count(row['path'])==1
    hooks=subprocess.run([str(tool),'--disassemble-symbols=__wrap_glfwSwapBuffers,__wrap_glfwPollEvents,ps4java_session_startup_timeout,ps4java_mc_jvm_exit',session['executable']['path']],capture_output=True,text=True,timeout=60)
    assert not hooks.returncode
    for symbol in ('glfwSwapBuffers','glfwPollEvents','ps4java_session_frame','ps4java_session_poll'):assert re.search(r'(?:callq|jmp)[^\\n]+<'+symbol+r'>',hooks.stdout),symbol
    hooklog=out/'actual-interactive-hooks.txt';hooklog.write_text(hooks.stdout+hooks.stderr)
'''
 t=edit(t,marker,extra+marker).replace('gameBridgeChanged=False','gameBridgeChanged=True').replace('gameJarPackaged=False,','registryUnchangedFrom161=True,interactiveCallRoutesVerified=True,interactiveTargetDisassembly=binding(hooklog),gameJarPackaged=False,')
 (HERE/'test-linked.py').write_text(t)
 print(str(new))
if __name__=='__main__':main()
