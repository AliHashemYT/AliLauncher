"""Prepare a configuration-only overlay from the explicitly authorized baseline.

No console writes; no saves, identities, history or device calibration are copied.
Authentic FO49 mods/resources remain in the existing shared packaged seed.
"""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,sys

target=ROOT/'artifacts/launcher-standard-template-2.15-v1.json';assert not target.exists()
snapshot=Path(sys.argv[1]);source=json.loads(snapshot.read_text())
assert source['sourceInstance']=='i-bench204-fo' and source['allModSha256MatchDeliveredFO49'] and source['modCount']==49
for row in source['files']:assert bind(row['path'])=={k:row[k]for k in ['path','bytes','sha256']}
files={row['relative']:Path(row['path'])for row in source['files']}
seedPath=ROOT/'artifacts/fabulously-optimized-seed-1.96-v1.json';seed=json.loads(seedPath.read_text())
seedRoot=Path(seed['packageRoot'])/'runtime/fabric/fabulously-optimized-5.2.8'
out=Path('G:/OrbisCraft-Builds/standard-template-2.27')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');overlay=out/'overlay';overlay.mkdir(parents=True)

allowed={
 'version','autoJump','enableVsync','entityShadows','discrete_mouse_scroll','invertYMouse','showSubtitles',
 'directionalAudio','touchscreen','fullscreen','bobView','toggleCrouch','toggleSprint',
 'darkMojangStudiosBackground','hideLightningFlashes','mouseSensitivity','fov','screenEffectScale',
 'fovEffectScale','darknessEffectScale','glintSpeed','glintStrength','damageTiltStrength','highContrast',
 'gamma','renderDistance','simulationDistance','entityDistanceScaling','guiScale','particles','maxFps',
 'graphicsMode','ao','prioritizeChunkUpdates','biomeBlendRadius','renderClouds','pauseOnLostFocus',
 'overrideWidth','overrideHeight','mipmapLevels','useNativeTransport','mainHand','attackIndicator',
 'narrator','mouseWheelSensitivity','rawMouseInput','glDebugVerbosity','syncChunkWrites',
 'showAutosaveIndicator','panoramaScrollSpeed','fullscreenResolution'
}
def options(path):
 result={}
 for line in path.read_text(encoding='utf-8').splitlines():
  key,sep,value=line.partition(':');assert sep and key not in result
  result[key]=value
 return result
basePath=seedRoot/'options.txt'
if not basePath.exists():basePath=seedRoot/'config/yosbr/options.txt'
base=options(basePath)if basePath.exists()else{}
live=options(files['options.txt']);copied=[]
for key,value in live.items():
 if key in allowed or key.startswith(('key_','soundCategory_')):
  assert len(value)<1024 and '\x00'not in value
  base[key]=value;copied.append(key)
# These fields must never inherit a benchmark player's history or per-device state.
for key in ['lastServer','soundDevice']:base.pop(key,None)
for key in ['joinedFirstServer','tutorialStep','onboardAccessibility','hideBundleTutorial']:base.pop(key,None)
(overlay/'options.txt').write_text(''.join(k+':'+v+'\n'for k,v in base.items()),encoding='utf-8')
configNames=['orbiscraft-streaming.properties','sodium-options.json','sodium-extra-options.json',
 'sodium-extra.properties','ferritecore.mixin.properties','immediatelyfast.json','holdthatchunk.json',
 'entityculling.json','moreculling.toml','indium-renderer.properties','continuity.json',
 'modelfix-client.json','dynamic_fps.json','lambdynlights.toml','borderlessmining.json','iris.properties']
for name in configNames:
 relative='config/'+name
 if relative not in files:continue
 data=files[relative].read_text(encoding='utf-8');assert '\x00'not in data and len(data.encode())<=65536
 if name=='iris.properties':
  data='\n'.join(line for line in data.splitlines()if line and not line.startswith(('#','shaderPack=')))+'\n'
 p=overlay/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data,encoding='utf-8')
rows=[dict(relative=p.relative_to(overlay).as_posix(),packagePath='launcher/templates/fabric-1.20.1-standard/'+p.relative_to(overlay).as_posix(),**bind(p))for p in sorted(overlay.rglob('*'))if p.is_file()]
assert all(r['relative']=='options.txt' or r['relative'].startswith('config/')for r in rows)
header=HERE/'core/standard_template_files.h';header.write_text('#pragma once\nstatic const char*const lc_standard_files[]={\n'+''.join(' "'+r['relative']+'",\n'for r in rows)+'};\n',encoding='utf-8')
target.write_text(json.dumps(dict(schema=1,sourceSnapshot=bind(snapshot),sourceInstance='i-bench204-fo',physicalBaseline=bind(ROOT/'artifacts/native-launcher-2.14-outcome-v1.json'),baseSeed=bind(seedPath),files=rows,optionsKeysCopied=sorted(copied),header=bind(header),modJarsStillFromOriginalVerifiedSeed=49,sourceControllerDataCopied=False,controllerDefaults='Original FO seed plus unchanged genuine Controlify/Orbis GLFW identity and native calibration policy; no benchmark controller UID/calibration/history copied',excluded=['saves','playerdata','usercache.json','servers.dat','screenshots','logs','crash-reports','.fabric','data','config/controlify.orbis-*','benchmark controller IDs/calibration','accounts/tokens/vaults','lastServer','soundDevice','selected external shaderpack filename'],physicalFreshTemplateVerified=False),indent=2)+'\n')
print(target)
