from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,os,zipfile
target=ROOT/'artifacts/launcher-controlify-integration-2.17-v2.json';assert not target.exists()
bp=ROOT/'artifacts/native-launcher-build-2.17-v2.json';b=json.loads(bp.read_text());out=Path('G:/OrbisCraft-Builds/controlify-integration-2.17')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
policy=json.loads((ROOT/'artifacts/launcher-controlify-reference-2.17-v2.json').read_text());assert policy['upstreamJarUnmodified'] and not policy['customControllerMod']
for row in policy['source']:assert bind(row['path'])==row
cp=b['observerJar']['path'];jdk=ROOT/'.deps/jdk-17.0.16+8/bin';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def javap(klass):
 c=[str(jdk/'javap.exe'),'-p','-c','-cp',cp,klass];p=subprocess.run(c,env=env,capture_output=True,text=True,timeout=60);log=out/(klass.rsplit('.',1)[-1]+'.txt');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode;return p.stdout
boot=javap('org.ps4java.fabric.FabricBoot');assert boot.index('knot/Knot.init:')<boot.index('ControlifyProfilePolicy.initialize:')
selection=javap('org.ps4java.launch.InstanceSelection');assert 'safe-mode-empty-mods'not in selection and 'legacyRecoveryFlagIgnored=true'in selection
inventory=javap('org.ps4java.launch.ControllerInventory');assert 'GLFW.glfwJoystickPresent' in inventory and 'GLFW.glfwJoystickIsGamepad'in inventory and 'glfwGetGamepadState'not in inventory
events=javap('org.ps4java.launch.FabricEvents');assert 'ControllerInventory.capture:'in events
for name in ['ControlifyProfilePolicy','ControllerInventory','FabricBoot','FabricEvents']:
 source=HERE/'fabric'/(name+'.java')
 if name=='ControlifyProfilePolicy':
  # Copied generated Java used LF; restore the exact original CRLF source without
  # changing a single character or class byte. Bind both facts explicitly.
  assert source.read_bytes()==(ROOT/'native/launcher-v200/fabric/ControlifyProfilePolicy.java').read_bytes()
  generated=next(Path(row['path'])for row in b['javaSources']if Path(row['path']).name==source.name)
  assert generated.read_text()==source.read_text()
  prior=json.loads((ROOT/'artifacts/native-launcher-build-2.03-v6.json').read_text())
  assert (Path(b['outputDirectory'])/'classes/org/ps4java/fabric/ControlifyProfilePolicy.class').read_bytes()==(Path(prior['outputDirectory'])/'classes/org/ps4java/fabric/ControlifyProfilePolicy.class').read_bytes()
 else:assert bind(source)in b['javaSources'] or any(Path(row['path']).name==source.name and Path(row['path']).read_bytes()==source.read_bytes()for row in b['javaSources'])
native=(HERE/'core/platform.cpp').read_text();ui=(HERE/'core/ui.cpp').read_text();store=(HERE/'core/store.cpp').read_text()
assert 'ui.safe'not in native+ui and 'Safe Mode'not in ui and 'installed mods stay enabled'in native
assert 'safe=0\\n' in store and 'lc_select(&s,out,0)'in ui
mods={k:v for k,v in b['minecraftLaunchPayloads'].items()if '/fabulously-optimized-5.2.8/mods/'in k}
assert len(mods)==49
control=next(v for k,v in mods.items()if k.endswith('/Controlify-1.6.0+1.20.jar'));assert control==policy['upstreamJar']
combined=json.loads((ROOT/'artifacts/native-fabric-combined-reference-2.17-v2.json').read_text());assert combined['finalBuild']==bind(bp)and combined['legacyRecoveryFlagIgnoredAndModsRetained']
target.write_text(json.dumps(dict(schema=1,status='final_native_mod_selection_and_production_Controlify_hook_bound_PC',build=bind(bp),configurationReference=bind(ROOT/'artifacts/launcher-controlify-reference-2.17-v2.json'),combinedReference=bind(ROOT/'artifacts/native-fabric-combined-reference-2.17-v2.json'),commands=commands,upstreamControlifyJar=control,safeModeRemoved=True,automaticModExclusionRemoved=True,installedPackJarsUnchanged=49,oneTimeInventoryWithoutInputStateLogs=True,physicalPs4ControllerInputVerified=False),indent=2)+'\n');print(target)
