from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile
target=ROOT/'artifacts/launcher-headless-color-integration-2.24-v2.json';assert not target.exists()
bp=ROOT/'artifacts/native-launcher-build-2.24-v2.json';b=json.loads(bp.read_text());pp=ROOT/'artifacts/launcher-headless-color-2.01-v1.json';p=json.loads(pp.read_text());out=Path(b['outputDirectory'])
t=(out/'zero_bootstrap_gpu.cpp').read_text()
gate='!orbiscraft_services_mode()&&orbiscraft_selected_legacy189()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes:/app0/runtime/legacy189/headless-geometry":!orbiscraft_services_mode()&&orbiscraft_selected_fabric()?"--patch-module=java.desktop=/app0/runtime/ps4-headless-color-classes":"-Dps4java.headlessColor.enabled=false"'
assert t.count(gate)==1 and '"-Djava.awt.headless=true"'in t
for name,row in p['payloads'].items():
 assert b['minecraftLaunchPayloads'][name]==row and bind(row['path'])==row
 checked='check_file("/app0/'+name+'",'+str(row['bytes'])+',"'+row['sha256']+'"'
 assert t.index(checked)<t.index('r->create_code=JNI_CreateJavaVM')
old=json.loads((ROOT/'artifacts/native-launcher-build-2.00-v4.json').read_text())
assert b['activeJvmArchive']==old['activeJvmArchive']and b['minecraftLaunchPayloads']['runtime/lib/modules']==old['minecraftLaunchPayloads']['runtime/lib/modules']
for name,row in old['minecraftLaunchPayloads'].items():
 if name not in ['runtime/ps4-real-minecraft-launch.jar','runtime/fabric/fabric-loader-0.16.14-orbis.2.jar']:assert b['minecraftLaunchPayloads'][name]==row
assert (HERE/'fabric/ControlifyProfilePolicy.java').read_text()==(ROOT/'native/launcher-v200/fabric/ControlifyProfilePolicy.java').read_text()
combinedPath=ROOT/'artifacts/native-fabric-combined-reference-2.24-v2.json';c=json.loads(combinedPath.read_text());assert c['finalBuild']==bind(bp)
logs=''.join(Path(row['log']['path']).read_text(errors='replace')for row in c['commands'])
assert 'YACL_COLOR_REFERENCE_PASS actualUpstreamMethod=true samples=2048'in logs
# Clone line endings may differ; compiled controller migration must remain exact.
prior=json.loads((ROOT/'artifacts/native-launcher-build-2.17-v2.json').read_text());assert (Path(b['outputDirectory'])/'classes/org/ps4java/fabric/ControlifyProfilePolicy.class').read_bytes()==(Path(prior['outputDirectory'])/'classes/org/ps4java/fabric/ControlifyProfilePolicy.class').read_bytes()
target.write_text(json.dumps(dict(schema=1,status='Fabric_and_legacy_game_only_headless_Color_patch_actual_YACL_checkbox_math_PC_pass',build=bind(bp),policy=bind(pp),combined=bind(combinedPath),physicalFailure=bind(ROOT/'artifacts/native-launcher-2.00-outcome-v1.json'),workingBootImageAndVmUnchanged=True,authenticationAndModernVanillaUnpatched=True,legacy189HeadlessColorEnabled=True,allOtherDependencyPayloadsUnchanged=True,controllerMigrationByteIdentical=True,upstreamModJarsUnchanged=True,nativeAwtOrWebpSupportClaimed=False,physicalSettingsPass=False),indent=2)+'\n');print(target)
