"""Bind real combined game/save results and native-boundary input tests to this exact candidate."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,os,subprocess,zipfile,datetime
bp=ROOT/'artifacts/native-launcher-build-2.27-v8.json';b=json.loads(bp.read_text());policy=json.loads(Path(b['legacyPolicy']['path']).read_text());controllerPath=ROOT/'artifacts/launcher-legacy-controller-2.27-v1.json';controller=json.loads(controllerPath.read_text());assert policy['controllerPolicy']==bind(controllerPath)
hostPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261031T195633620223Z/receipt.json');h=json.loads(hostPath.read_text());log=Path(h['log']['path']).read_text(encoding='utf8');assert bind(h['log']['path'])==h['log']
assert 'java.lang.AssertionError' not in log and 'FORGE_REFERENCE_ASSERTION_FAILED' not in log
assert 'minecraft_keybinding_states=true' in log
assert 'FORGE_REFERENCE REAL_CALIBRATION_UI all_six_axes_held_rest_clear_decrease_increase_save_close_PASS' in log and 'FORGE_REFERENCE GENUINE_JOYPAD_R2_L2_PRESS_RELEASE_DUAL_UNPLUG_RECONNECT_PASS' in log
assert h['busyWorldAgent'];assert bind(h['busyWorldAgent']['source']['path'])==h['busyWorldAgent']['source'] and bind(h['busyWorldAgent']['jar']['path'])==h['busyWorldAgent']['jar'];assert h['busyWorldStopFixture'];assert 'FORGE_REFERENCE BUSY_WORLD_QUIT_PENDING_OWNER_CHECKPOINT_NEXT' in log and 'LEGACY189_FORGE_SHUTDOWN server_boundary_original_task' in log and 'FORGE_REFERENCE ACTUAL_WORLD_TICK_INDEX_QUERY_PASS' in log
assert h['hostRootProductionOverridesRemoved'];assert 'FORGE_REFERENCE OWNER_THREAD_ORIGINAL_STOP_RETURNED' in log and 'Cannot validate Forge server owner' not in log and log.count('real_mouse_event_outside_task_queue=true')==2
assert h['orbisModuleMap'] and h['syntheticControllerActive'] and h['nativeParentSurface'];assert 'FORGE_REFERENCE ORBIS_PLATFORM_JNDI_CONFIRMED' in log and 'FORGE_REFERENCE GENUINE_JOYPAD_ACTIVE' in log
assert h['actualMenuStableAndNormalQuit'] and h['exitCode']==0 and not h['timedOut'] and h['ownerLocalOfflineTitleReference'] and not h['fullGameOwnershipClaim']
assert 'FORGE_REFERENCE TWO_WORLD_ENTRIES_SAVE_RELOAD_JOYPAD_OPTIFINE_PASS' in log and log.count('FORGE_REFERENCE ACTUAL_WORLD entries=')==2 and log.count('FORGE_REFERENCE SAVE_QUIT_RETURNED')==2
assert 'FORGE_REFERENCE genuine_Joypad_virtual_key_mouse_events_hold_release_cursor_camera_PASS' in log and 'JoypadSplitscreenMod@1.8.9-0.21' in log and 'OptiFine_1.8.9_HD_U_M5' in log and 'Stopping!'in log
for r in h['finalBuiltClassFiles']:assert bind(r['path'])==r and Path(r['path']).is_relative_to(Path(b['outputDirectory']))
for name in ['runtime/legacy189/forge-native-tweaker.jar','runtime/legacy189/controller-facade.jar']:
 assert policy['payloads'][name]in h['childFacades']
for name,row in controller['payloads'].items():
 assert policy['payloads'][name]==b['minecraftLaunchPayloads'][name]==row and bind(row['path'])==row
 with zipfile.ZipFile(row['path'])as z:assert not any(n.startswith(('com/shiny/','net/minecraft/','org/lwjgl/glfw/'))or 'Reference'in n for n in z.namelist())
for row in controller['sources']:assert bind(row['path'])==row
out=Path('G:/OrbisCraft-Builds/joypad-input-reference-2.27')/datetime.datetime.now(datetime.timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
testRoot=ROOT/'native/legacy-controller-v227/test';tests=sorted(testRoot.rglob('*.java'));cp=os.pathsep.join([*[r['path']for r in controller['payloads'].values()],*[r['path']for r in h['classpath']],*[r['path']for r in h['childFacades']]])
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=dict(os.environ)
for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(key,None)
commands=[]
for label,command in [('compile-native-boundary-fixture',[jdk/'javac.exe','-cp',cp,'-d',out/'classes',*tests]),('input-release-cache-reconnect',[jdk/'java.exe','-Xverify:all','-cp',str(out/'classes')+os.pathsep+cp,'ControllerReference'])]:
 command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True,env=env,timeout=40);p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=command,exitCode=r.returncode,log=bind(p)));assert r.returncode==0,str(p)
 assert label!='input-release-cache-reconnect' or 'CONTROLLER_REFERENCE_PASS'in r.stdout
boot=(Path(b['outputDirectory'])/'zero_bootstrap_gpu.cpp').read_text();assert '/app0/runtime/legacy189/controller-backend.jar:'in boot and 'orbiscraft_selected_forge189()?"--add-opens=java.base/java.net=ALL-UNNAMED"'in boot
for name,row in controller['payloads'].items():assert 'check_file("/app0/'+name+'",'+str(row['bytes'])+',"'+row['sha256']+'"'in boot
source=(Path(b['outputDirectory'])/'java-source/LegacyGame.java').read_text();assert 'LegacyJoypad.prepare(CONTENT,game,identity.username())'in source and 'if(controller){urls.add' in source and 'LauncherAccount.game(false)'in source
store=(HERE/'core/store.cpp').read_text();assert 'i-legacy189-controller'in store and 'worldsCopied=false'in store
with zipfile.ZipFile(policy['payloads']['runtime/legacy189/forge-native-tweaker.jar']['path'])as z:assert set(n for n in z.namelist()if n.endswith('.class'))=={'org/ps4java/legacyforge/NativeTweaker.class','org/ps4java/legacyforge/NativeTransformer.class','org/ps4java/legacyforge/NativeFinalTransformer.class'}
result=dict(schema=1,status='PC_genuine_Forge_OptiFine_Joypad_title_world_save_reopen_input_pass_physical_pending',build=bind(bp),controllerPolicy=bind(controllerPath),host=bind(hostPath),hostActualWorldEntries=2,hostNormalSaveReloadExit=True,hostGenuineJoypadVersion='1.8.9-0.21',nativeBoundaryFixture=True,commands=commands,testSources=[bind(p)for p in tests],gameAndOptiFineAndJoypadBinariesExcludedFromPackage=True,modObtainedFromAuthorLinkedRelease=True,officialPage='https://retro-hack.blogspot.com/p/minecraft-joypad-mod.html',upstreamSource='https://github.com/ljsimin/MinecraftJoypadSplitscreenMod/tree/055d3e15a7772d57bccd3d5506f7b0192ded3243',existingOptimizedAndModernProfilesUnchanged=True,newProfile='i-legacy189-controller',newProfileHeapMiB=1536,worldsCopied=False,physicalPS4Verified=False,hostOwnershipOrMicrosoftAuthenticationClaimed=False,namingRepair=bind(ROOT/'artifacts/launcher-forge-naming-reference-2.27-v1.json'),orbisPlatformJndiWorldSaveReloadPass=True,genuineJoypadActiveWithSyntheticController=True,genuineCalibrationUiAllAxesAndSavePassed=True,actualFinalCompiledHelpersUsed=True,busyWorldPendingQuitCheckpointPass=True,actualOriginalWorldSaveQueryOrderedEquivalencePass=True,serverWorkReference=bind(ROOT/"artifacts/launcher-server-work-reference-2.27-v8.json"),ownerThreadOriginalShutdownPass=True,realSaveQuitMouseEventsOutsideQueueLock=True,genuineAttackUseReleaseAndUnplugPassed=True,controllerContract=bind(ROOT/'artifacts/launcher-controller-contract-2.27-v8.json'),source=bind(__file__),outputDirectory=str(out))
target=ROOT/'artifacts/launcher-joypad-integration-2.27-v8.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(target)
