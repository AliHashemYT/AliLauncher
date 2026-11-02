"""Bind the real host title, reviewed content/Forge and final Orbis inputs. No physical pass inferred."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile,sys

target=ROOT/'artifacts/launcher-legacy-integration-2.24-v2.json';assert not target.exists()
def load(p):return json.loads(Path(p).read_text())
def checked(row):assert bind(row['path'])==row,row['path'];return Path(row['path'])
bp=ROOT/'artifacts/native-launcher-build-2.24-v2.json';b=load(bp);out=Path(b['outputDirectory'])
payload=load(checked(b['legacyPolicy']))
for name,row in payload['payloads'].items():assert b['minecraftLaunchPayloads'][name]==row;checked(row)
for row in b['sources']+b['javaSources']:checked(row)

# These execute production algorithms/real upstream game classes, not a surrogate menu.
contentPath=Path('G:/OrbisCraft-Builds/legacy189/run-20261025T063631684333Z/receipt.json');content=load(contentPath)
assert content['status']=='PC_only_official_content_and_fixture_pass' and not content['physicalPs4']
for row in content['sources']:checked(row)
assert all(c['exitCode']==0 for c in content['commands'])
typed=load(checked(payload['typed']));generation=load(checked(typed['generation']))
assert generation['unmappedReferencedMethods']==[] and generation['referencedMethods']==208
assert generation['mappedMethods']==2591
profilesPath=sorted(Path('G:/OrbisCraft-Builds/launcher-legacy-profiles-2.24').glob('*/receipt.json'))[-1];profiles=load(profilesPath)
assert profiles['fourCleanTargetsCreated'] and profiles['nonForgeResavesAcceptedByOriginal215Parser'] and profiles['existingStandardDefaultPreserved']
for row in profiles['sources']:checked(row)
hostPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T144557531290Z/receipt.json');host=load(hostPath)
assert host['actualOriginalMainCalled'] and host['actualMenuStableAndNormalQuit'] and host['observedMainMenuClass']=='aya'
assert host['exitCode']==0 and host['worldTested'] and host['officialDemoArgument'] and not host['fullGameOwnershipClaim']
for row in host['sources']:checked(row)
hostLog=checked(host['log']).read_text(errors='replace');assert 'TWO_WORLD_ENTRIES_SAVE_QUIT_PASS' in hostLog and 'REAL_GUI_MAIN_MENU' in hostLog and 'Stopping!' in hostLog and 'SoundSystem shutting down' in hostLog
forgePath=checked(payload['forge']);forge=load(forgePath)
assert forge['adaptedHostPreflight']['exitCode']==0 and not forge['modsInitialized'] and not forge['physicalPS4Verified']
adaptation=load(checked(forge['build']));assert adaptation['instructionsChanged']==4 and adaptation['allOtherMethodAttributesByteIdentical'] and adaptation['classVersionsPreserved']
assert adaptation['adaptation']==payload['payloads']['runtime/legacy189/forge17-adaptation.jar']
forgeMainPath=Path('G:/OrbisCraft-Builds/legacy189-host-title/run-20261025T070531600083Z/receipt.json');forgeMain=load(forgeMainPath)
assert forgeMain['mode']=='forge' and forgeMain['officialDemoArgument'] and not forgeMain['actualMenuStableAndNormalQuit']
forgeLog=checked(forgeMain['log']).read_text(errors='replace');assert 'FML will not run in demo mode' in forgeLog

source=(out/'java-source/LegacyGame.java').read_text();boot=(out/'zero_bootstrap_gpu.cpp').read_text()
assert 'LauncherAccount.game(false)' in source and source.index('if(!identity.ownershipVerified())')<source.index('content.prepare(identity::ownershipVerified)')
assert '--demo' not in source and 'official_Minecraft_1_8_9_Main_invoked' in source
assert 'identity.arguments(base.toArray' in source and 'identity.guarded(file)' in source
assert 'instance.resolve("game")' in source and 'CONTENT=ROOT.resolve("legacy189")' in source
assert 'net.minecraft.launchwrapper.Launch' in source and 'org.ps4java.legacyforge.NativeTweaker' in source
assert 'if(orbiscraft_selected_legacy189()){r->code=orbiscraft_legacy189_register(env)' in boot
assert '-Djava.class.path=/app0/runtime/legacy189/platform-backend.jar:/app0/runtime/legacy189/gl-backend.jar:/app0/runtime/legacy189/supplement-backend.jar:' in boot
assert '/app0/runtime/legacy189/platform-facade.jar' not in boot.split('-Djava.class.path=',1)[1].split('"',1)[0]
native=(ROOT/'native/legacy-runtime-v224/legacy_bridge.cpp').read_text();assert 'RegisterNatives' in native
delta=load(ROOT/'artifacts/launcher-mesh-alignment-reference-2.24-v2.json');assert delta['build']==bind(bp) and delta['modernGameBodyRetained'] and delta['nativeArchivesByteIdenticalTo216']
with zipfile.ZipFile(b['observerJar']['path'])as z:
 names=set(z.namelist())
 for n in ['org/ps4java/launch/LegacyGame.class','org/ps4java/legacy/LegacyLoader.class','org/ps4java/legacy189/Legacy189Content.class','org/ps4java/forge189/Forge189Content.class']:assert n in names,n
 assert not any(n.startswith(('org/lwjgl/','net/minecraft/','org/ps4java/legacyforge/','org/ps4java/legacy/reference/')) for n in names)
result=dict(schema=1,status='PC_real_Vanilla_world_save_reopen_exit_and_Forge_preflight_bound_physical_pending',build=bind(bp),legacyPolicy=b['legacyPolicy'],contentReference=bind(contentPath),profileReference=bind(profilesPath),hostVanillaTitle=bind(hostPath),forgePreflight=bind(forgePath),forgeDemoMainRejection=bind(forgeMainPath),generatedApiCoverage=typed['generation'],hostVanillaActualTitlePassed=True,hostVanillaTitleMilliseconds=host['millisecondsToObservedMenu'],hostForgeTitlePassed=False,forgeDemoRejectionPreserved=True,modernMainBodyPreserved=True,ownershipRequiredBeforeDownloads=True,gameAssetsExcludedFromNewPayloads=True,physicalPs4Verified=False,physicalWorldVerified=False,physicalAudioVerified=False,optifineIncluded=False,optifineCompatibilityVerified=False,legacyControllerModIncluded=False,source=bind(__file__))
repairPath=ROOT/'artifacts/launcher-legacy-repair-2.24-v2.json';repair=load(repairPath);assert repair['build']==bind(bp) and repair['originalMissingTransferableReproduced'] and repair['actualOriginalGuiCopyPasteWithoutDesktopModules'] and repair['actualOldLog4jGuardAndFiltersPass'];result.update(repair=bind(repairPath),physical216Failure=bind(ROOT/'artifacts/native-launcher-2.16-outcome-v1.json'),clipboardIsApplicationLocal=True)
gameplayPath=ROOT/'artifacts/launcher-legacy-gameplay-2.24-v2.json';gameplay=load(gameplayPath);assert gameplay['build']==bind(bp) and gameplay['worldSavedReopenedTwice'] and gameplay['originalStopRaceReproduced'] and gameplay['actualVboUploadsObserved'];result.update(legacyGameplay=bind(gameplayPath),hostVanillaWorldSaveReopenPassed=True,physical217WorldEntryAlreadyVerified=True,physical218RepairVerified=False)
optifinePath=ROOT/'artifacts/launcher-optifine-reference-2.24-v1.json';optifine=load(optifinePath);assert optifine['build']==bind(bp) and optifine['actualOriginalOptiFineTitleWorldSaveReloadPass'] and optifine['genuineM5Loaded'] and optifine['native1080AndF8HostPass'];result.update(optifineReference=bind(optifinePath),optifineHostWorldVerified=True,optifineDownloadedSeparately=True)

failurePath=ROOT/'artifacts/launcher-legacy-failure-reference-2.24-v1.json';failure=load(failurePath);assert failure['build']==bind(bp) and failure['vanillaTransformationByteIdentical'] and failure['reportWithoutGLContextWritten'];result.update(failureReference=bind(failurePath),primaryPs4OptiFineFailureKnown=True,physicalVanilla219UserConfirmed=True)
geometryPath=ROOT/'artifacts/launcher-geometry-integration-2.24-v1.json';geometry=load(geometryPath);assert geometry['build']==bind(bp) and geometry['legacyOnlyNativeGate'] and geometry['realSettingsAndWorldReferencePassed'] and not geometry['physicalSettingsVerified'];result.update(headlessGeometry=bind(geometryPath))

joypadPath=ROOT/'artifacts/launcher-joypad-integration-2.24-v1.json';joypad=load(joypadPath);assert joypad['build']==bind(bp) and joypad['hostActualWorldEntries']==2 and joypad['hostNormalSaveReloadExit'] and not joypad['physicalPS4Verified'];result.update(joypadReference=bind(joypadPath),hostForgeTitlePassed=True,hostForgeJoypadOptiFineWorldSaveReloadPassed=True,legacyControllerDownloadedSeparately=True,legacyControllerPhysicalPS4Verified=False)
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
