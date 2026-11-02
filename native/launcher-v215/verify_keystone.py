from common import ROOT,bind
from pathlib import Path
import json,zipfile

target=ROOT/'artifacts/launcher-keystone-reference-2.15-v1.json';assert not target.exists()
p=json.loads((ROOT/'artifacts/native-launcher-package-2.15-v1.json').read_text());tree=Path(p['outputDirectory'])/'extracted/uroot'
key=tree/'sce_sys/keystone';assert key.stat().st_size==96
assert bind(key)['sha256']=='d09eb8ab5f3b700164fc8ad85c54c2acbad71244e942aeedf7e3e7eb56408aac'
mods=list((tree/'runtime/fabric/fabulously-optimized-5.2.8/mods').glob('*.jar'));assert len(mods)==49
control=tree/'runtime/fabric/fabulously-optimized-5.2.8/mods/Controlify-1.6.0+1.20.jar';assert bind(control)['sha256']=='dc15458c8b628ae500533cab988122512ab58c0206ee49e253db837dbfa35eb7'
pool=json.loads((ROOT/'artifacts/launcher-archive-pool-1.99-v2.json').read_text())
for name,row in pool['payloads'].items():assert bind(tree/name)['sha256']==row['sha256']
font=tree/'launcher/font.bin';assert font.stat().st_size==137317
b=json.loads((ROOT/'artifacts/native-launcher-build-2.15-v1.json').read_text());bridge=tree/'runtime/ps4-real-minecraft-launch.jar';assert bind(bridge)['sha256']==b['observerJar']['sha256']
with zipfile.ZipFile(bridge)as z:
 names=set(z.namelist());assert 'org/ps4java/launch/MeshGrowth.class'in names and 'org/ps4java/launch/SodiumArena.class'in names
 assert 'org/ps4java/launch/ScreenshotPolicy.class'in names and 'org/ps4java/launch/UploadRingPolicy.class'in names
 assert not any(n.startswith(('org/lwjgl/','net/minecraft/','me/ramidzkh/','fabric/net/raphimc/'))or n.startswith(('org/ps4java/launch/GraphicsReference','org/ps4java/launch/GrowthFallbackReference','org/ps4java/launch/MeshAlignmentReference','GraphicsBoundaryReference','ScreenshotReference','RingReference'))or n=='enn.class'for n in names)
assert (ROOT/'native/launcher-v215/fabric/FramebufferGuard.java').read_bytes()==(ROOT/'native/launcher-v206/fabric/FramebufferGuard.java').read_bytes()
target.write_text(json.dumps(dict(schema=1,status='extracted_own_app_key_FO_Controlify_archive_pool_font_final_bridge_and_fixture_exclusion_verified',package=p['package'],keystoneBytes=96,keystoneSha256=bind(key)['sha256'],foModJars=49,archivePoolClasses=len(pool['payloads']),loadingFontBytes=font.stat().st_size,extractedBridge=bind(bridge),meshGrowthHelperPresent=True,referenceFixtureClassesExcluded=True,physical206FramebufferSourceByteIdentical=True,physicalPs4Verified=False),indent=2)+'\n');print(target)
