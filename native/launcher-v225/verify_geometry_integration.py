"""Actual M5 tooltip failure, full settings rendering, world resize and native patch binding."""
from common import ROOT,HERE,bind
from pathlib import Path
import json
bp=ROOT/'artifacts/native-launcher-build-2.25-v4.json';b=json.loads(bp.read_text());out=Path(b['outputDirectory'])
policyPath=ROOT/'artifacts/launcher-headless-geometry-2.25-v1.json';p=json.loads(policyPath.read_text());assert not p['physicalPS4Verified']
native=(out/'zero_bootstrap_gpu.cpp').read_text()
gate='!orbiscraft_services_mode()&&orbiscraft_selected_legacy189()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes:/app0/runtime/legacy189/headless-geometry":!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes":"-Dps4java.headlessColor.enabled=false"'
assert native.count(gate)==1 and '"-Djava.awt.headless=true"'in native
for name,row in p['payloads'].items():
 assert b['minecraftLaunchPayloads'][name]==row and bind(row['path'])==row
 checked='check_file("/app0/'+name+'",'+str(row['bytes'])+',"'+row['sha256']+'"'
 assert native.index(checked)<native.index('r->create_code=JNI_CreateJavaVM')
hostPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T144705873259Z/receipt.json');h=json.loads(hostPath.read_text());log=Path(h['log']['path']).read_text(errors='replace')
assert bind(h['log']['path'])==h['log'] and h['actualMenuStableAndNormalQuit'] and h['exitCode']==0 and h['nativeVmPolicy'] and h['toolkitUnavailableFixture'] and h['settingsMenusTested'] and not h['timedOut']
for marker in ['ALL_SIX_SCREENS_PASS hoveredButtons=101','IN_WORLD_DISTANCE_ROUNDTRIP_PASS','TWO_WORLD_ENTRIES_SAVE_QUIT_PASS','NATIVE1080_AND_F8_MINECRAFT_RESIZE_PASS']:
 assert marker in log,marker
assert log.count('ACTUAL_M5_TOOLTIP_SCREEN_PASS')==12
assert log.count('genuineTooltipManager=true')==10 and log.count('genuineTooltipManager=false')==2
for value in [10,16,12,8]:assert 'ACTUAL_DISTANCE_SET chunks='+str(value)in log
assert log.count('WORLD_FIXTURE GL_ERROR 0')==2
assert not h['physicalPS4Verified'] and h['hostOpenALDriver']=='null'
for row in h['geometryPatch']:assert bind(row['path'])==row and row in p['payloads'].values()
oldPath=Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T144538674739Z/receipt.json');old=json.loads(oldPath.read_text());oldlog=Path(old['log']['path']).read_text(errors='replace');assert not old['actualMenuStableAndNormalQuit'] and old['settingsMenusTested'] and not old['geometryPatch']
assert 'java.awt.Rectangle.<clinit>'in oldlog and 'TooltipProviderOptions.getTooltipBounds'in oldlog and 'java/awt/Toolkit'in oldlog
for row in b['javaSources']+b['sources']:assert bind(row['path'])==row
mapping=(out/'java-source/LegacyClassMapping.java').read_text();assert 'legacy/headless/Dimension'not in mapping
assert 'import java.awt.Dimension;'in(out/'java-source/LegacyOptiFineImages.java').read_text()
prior=json.loads((ROOT/'artifacts/native-launcher-build-2.21-v2.json').read_text());assert b['activeJvmArchive']==prior['activeJvmArchive'] and b['minecraftLaunchPayloads']['runtime/lib/modules']==prior['minecraftLaunchPayloads']['runtime/lib/modules']
target=ROOT/'artifacts/launcher-geometry-integration-2.25-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(bp),policy=bind(policyPath),physical221=bind(ROOT/'artifacts/native-launcher-2.21-outcome-v1.json'),reproducedOldTooltipFailure=bind(oldPath),actualGameSettingsWorld=bind(hostPath),legacyOnlyNativeGate=True,allNewClassesVerifiedBeforeVm=True,realSettingsAndWorldReferencePassed=True,realRenderDistanceValues=[10,16,12,8],tooltipScreensPerPass=5,animationScreenWithoutTooltipManagerPerPass=1,hoveredControlsPerPass=101,passes=2,worldSavedAndReopened=True,bootstrapImageAndNativeVmUnchanged=True,modernFabricPatchGateRetained=True,dimensionUsesOriginalApi=True,nativeAwtImplemented=False,physicalSettingsVerified=False,physicalHighDistanceMemorySafetyVerified=False,source=bind(__file__)),indent=2)+'\n');print(target)
