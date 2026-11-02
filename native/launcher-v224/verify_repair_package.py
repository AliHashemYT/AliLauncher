"""Verify this packaged loader repair and bind the real two-world regression test."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,zipfile
def load(p):return json.loads(Path(p).read_text(encoding='utf8'))
bp=ROOT/'artifacts/native-launcher-build-2.24-v2.json';b=load(bp);pp=ROOT/'artifacts/native-launcher-package-2.24-v2.json';p=load(pp);tree=Path(p['outputDirectory'])/'extracted/uroot'
assert p['sourceSession']==bind(bp)
proofPath=ROOT/'artifacts/launcher-joypad-integration-2.24-v1.json';proof=load(proofPath);assert proof['build']==bind(bp) and proof['orbisPlatformJndiWorldSaveReloadPass'] and proof['genuineJoypadActiveWithSyntheticController']
namingPath=ROOT/'artifacts/launcher-forge-naming-reference-2.24-v1.json';naming=load(namingPath);assert naming['oldFailureReproduced'] and naming['realMojangNettyInitialized'] and naming['mojangBlockerInstalled']
policy=load(b['legacyPolicy']['path'])
for n,r in policy['payloads'].items():assert bind(tree/n)['sha256']==r['sha256']
with zipfile.ZipFile(tree/'runtime/legacy189/forge-native-tweaker.jar')as z:
 data=z.read('org/ps4java/legacyforge/NativeTweaker.class');assert b'javax.naming.'in data and b'com.sun.jndi.'in data
 assert len([n for n in z.namelist()if n.endswith('.class')])==3
for n in ['runtime/ps4-real-minecraft-launch.jar','runtime/legacy189/controller-backend.jar','runtime/legacy189/controller-facade.jar']:
 with zipfile.ZipFile(tree/n)as z:
  assert not any('reference/'in s or s.startswith(('net/minecraft/','com/shiny/'))for s in z.namelist())
for r in p['payloads']:
 assert r['actualSha256']not in ['068b372c337e7bf1a62ec18a308e76b04afe7b19bbbe3c2793e6fa4453d003df','2739760a70fca6ae5c7dc817bcc6283f18f55e38fa23778da7f387a6b724b2c4']
prior=load(ROOT/'artifacts/native-launcher-build-2.23-v2.json')
for name in ['runtime/legacy189/controller-backend.jar','runtime/legacy189/controller-facade.jar','runtime/lib/modules']:
 assert b['minecraftLaunchPayloads'][name]==prior['minecraftLaunchPayloads'][name]
for pth in ['native/launcher-v223','native/legacy-runtime-v223','native/legacy-controller-v223']:
 assert (ROOT/pth).is_dir()
target=ROOT/'artifacts/launcher-joypad-package-2.24-v1.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,build=bind(bp),package=bind(pp),joypadReference=bind(proofPath),namingReference=bind(namingPath),restrictedNativeDesktopSurfaceWorldSaveReloadPass=True,orbisPlatformJndiConfirmed=True,genuineJoypadControllerActiveWithSyntheticNativeBoundary=True,actualDS4GameplayPhysicallyVerified=False,upstreamJoypadNotBundled=True,originalControllerPollingAndNativeArchivesRetained=True,userSavesModified=False,source=bind(__file__)),indent=2)+'\n',encoding='utf8');print(target)
